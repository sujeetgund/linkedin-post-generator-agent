"""Tool for publishing LinkedIn posts (with optional image) via the LinkedIn API."""

import os
import logging
import requests
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

if os.getenv("APP_ENV") != "production":
    dotenv_path = os.path.join(os.path.dirname(__file__), "../.env")
    if os.path.exists(dotenv_path):
        load_dotenv(dotenv_path=dotenv_path)


def _format_http_error(step: str, response: requests.Response) -> str:
    """Return a concise, descriptive error message for a failed HTTP response."""
    return f"LinkedIn API error during {step} (HTTP {response.status_code}): {response.text}"


def _upload_image_asset(
    author_urn: str, image_url: str, access_token: str
) -> tuple[str | None, str | None]:
    """Register a LinkedIn image upload, download the image, and upload its bytes.

    Returns:
        (asset_urn, error_message) where one of the two is None.
    """
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }
    register_payload = {
        "registerUploadRequest": {
            "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
            "owner": author_urn,
            "serviceRelationships": [
                {
                    "relationshipType": "OWNER",
                    "identifier": "urn:li:userGeneratedContent",
                }
            ],
        }
    }

    reg_resp = requests.post(
        "https://api.linkedin.com/v2/assets?action=registerUpload",
        headers=headers,
        json=register_payload,
        timeout=30,
    )
    if not reg_resp.ok:
        return None, _format_http_error("image upload registration", reg_resp)

    reg_data = reg_resp.json().get("value", {})
    asset_urn = reg_data.get("asset")
    upload_mechanism = reg_data.get("uploadMechanism", {}).get(
        "com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest", {}
    )
    upload_url = upload_mechanism.get("uploadUrl")
    if not asset_urn or not upload_url:
        return None, f"Unexpected registerUpload response from LinkedIn: {reg_resp.text}"

    img_resp = requests.get(image_url, timeout=30)
    if not img_resp.ok:
        return None, f"Failed to download image from '{image_url}' (HTTP {img_resp.status_code})."

    upload_headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": img_resp.headers.get("Content-Type", "application/octet-stream"),
    }
    put_resp = requests.put(
        upload_url,
        headers=upload_headers,
        data=img_resp.content,
        timeout=60,
    )
    if not put_resp.ok:
        return None, _format_http_error("image binary upload", put_resp)

    return asset_urn, None


def publish_to_linkedin(post_text: str, image_url: str = "") -> str:
    """Publish a post (and optional image) to LinkedIn using the authenticated user's token.

    Args:
        post_text: The finalized LinkedIn post copy to publish.
        image_url: Optional HTTP(S) URL of an image to attach to the post.

    Returns:
        A status message describing the published post or the error encountered.
    """
    access_token = os.getenv("LINKEDIN_ACCESS_TOKEN", "").strip()
    if not access_token:
        return (
            "Error: LINKEDIN_ACCESS_TOKEN is not set. "
            "Please add it to linkedin_post_agent/.env or your environment variables."
        )

    cleaned_text = post_text.strip()
    if not cleaned_text:
        return "Error: post_text is empty. Cannot publish an empty LinkedIn post."

    auth_headers = {"Authorization": f"Bearer {access_token}"}

    try:
        profile_resp = requests.get(
            "https://api.linkedin.com/v2/userinfo",
            headers=auth_headers,
            timeout=30,
        )
        if not profile_resp.ok:
            return _format_http_error("fetching user profile", profile_resp)

        sub = profile_resp.json().get("sub")
        if not sub:
            return f"Error: Could not find 'sub' in LinkedIn userinfo response: {profile_resp.text}"

        author_urn = f"urn:li:person:{sub}"

        cleaned_image_url = image_url.strip() if image_url else ""
        share_content: dict = {
            "shareCommentary": {"text": cleaned_text},
            "shareMediaCategory": "NONE",
        }

        if cleaned_image_url.startswith("http"):
            asset_urn, upload_error = _upload_image_asset(
                author_urn, cleaned_image_url, access_token
            )
            if upload_error:
                return upload_error
            share_content["shareMediaCategory"] = "IMAGE"
            share_content["media"] = [{"status": "READY", "media": asset_urn}]

        post_payload = {
            "author": author_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {"com.linkedin.ugc.ShareContent": share_content},
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
        }
        post_headers = {
            **auth_headers,
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0",
        }

        post_resp = requests.post(
            "https://api.linkedin.com/v2/ugcPosts",
            headers=post_headers,
            json=post_payload,
            timeout=30,
        )
        if not post_resp.ok:
            return _format_http_error("publishing post", post_resp)

        post_id = post_resp.headers.get("x-restli-id") or post_resp.json().get("id", "unknown")
        media_note = " with image" if share_content["shareMediaCategory"] == "IMAGE" else ""
        return (
            f"Successfully published LinkedIn post{media_note}! "
            f"(HTTP {post_resp.status_code}, Post ID: {post_id})"
        )

    except requests.RequestException as e:
        logger.error("Network error while publishing to LinkedIn: %s", e)
        return f"Network error while publishing to LinkedIn: {str(e)}"
    except Exception as e:
        logger.error("Unexpected error while publishing to LinkedIn: %s", e)
        return f"Unexpected error while publishing to LinkedIn: {str(e)}"
