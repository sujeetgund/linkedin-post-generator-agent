# postgen-adk

A multi-agent LinkedIn post generator and publisher built with **Google ADK (Agent Development Kit)** and **Gemini**. It guides you from a rough idea to a polished LinkedIn post—complete with a personal backstory, optimized hashtags, an optional generated image, and one-step publishing directly to your LinkedIn profile.

## Features

- **Multi-Agent Orchestration** — A root manager agent coordinates specialized sub-agents across each stage of content creation.
- **Behind-the-Scenes Storytelling** — Turns a simple topic into an engaging first-person narrative.
- **Targeted Hashtags** — Suggests broad, niche, and community hashtags tailored to the post.
- **Polished Post Drafting** — Combines story, context, and hashtags into ready-to-publish LinkedIn copy.
- **Optional Image Generation** — Creates an image via Gemini, uploads it to Cloudinary, and attaches the URL.
- **Direct LinkedIn Publishing** — Previews the finalized post and, upon your confirmation, publishes text (and optional image URL) directly to LinkedIn via the REST API (`ugcPosts`).
- **Two Ways to Run** — Interactive chat UI via `adk web` or as an A2A-compatible FastAPI server.

## Architecture

```mermaid
flowchart TD
    User([User]) <--> Root["linkedin_post_agent (Manager)"]
    Root --> Story["story_agent"]
    Root --> Hashtag["hashtag_agent"]
    Root --> Post["post_agent"]
    Root --> Image["image_agent"]
    Image --> CreateImg["create_image tool (Gemini + Cloudinary)"]
    Root --> Publish["publish_to_linkedin tool (LinkedIn REST API)"]
```

### Workflow Phases

1. **Gather Intent** — Collect the post topic and optional extra details.
2. **Generate Story** — `story_agent` drafts a first-person behind-the-scenes story for confirmation.
3. **Generate Hashtags** — `hashtag_agent` recommends relevant hashtags for confirmation.
4. **Draft Post** — `post_agent` assembles the complete LinkedIn post.
5. **Generate Image (Optional)** — `image_agent` creates an image and uploads it to Cloudinary.
6. **Preview & Publish** — `linkedin_post_agent` previews the final post and, once approved (e.g. `"publish"` / `"post it"`), calls `publish_to_linkedin` to publish it live.

## Project Structure

```text
postgen-adk/
├── common/
│   └── a2a_server.py                 # FastAPI A2A server wrapper (/run, /.well-known/agent.json)
├── linkedin_post_agent/
│   ├── .env.example                  # Environment variable template
│   ├── .well-known/agent.json        # Agent metadata card
│   ├── __main__.py                   # A2A server entry point
│   ├── agent.py                      # Root manager agent & tool registration
│   ├── constants.py                  # Gemini text & image model names
│   ├── prompt.py                     # Manager orchestration prompt
│   ├── task_manager.py               # A2A task execution handler
│   ├── tools/
│   │   ├── __init__.py
│   │   └── linkedin_publisher.py     # LinkedIn publishing tool (userinfo, registerUpload, ugcPosts)
│   └── sub_agents/
│       ├── story_agent/              # Phase 2: Story generation
│       ├── hashtag_agent/            # Phase 3: Hashtag optimization
│       ├── post_agent/               # Phase 4: Final post drafting
│       └── image_agent/              # Phase 5: Image generation & Cloudinary upload
├── LICENSE
├── README.md
└── requirements.txt
```

## Tech Stack

- **Agent Framework:** [Google ADK](https://google.github.io/adk-docs/)
- **LLMs:** Google Gemini (`gemini-3.1-flash-lite` for text agents, `gemini-2.5-flash-image` for image generation — configurable in `linkedin_post_agent/constants.py`)
- **Image Hosting:** [Cloudinary](https://cloudinary.com/)
- **Publishing:** LinkedIn REST API (`/v2/userinfo`, `/v2/assets?action=registerUpload`, `/v2/ugcPosts`)
- **Server:** FastAPI + Uvicorn (A2A mode)

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/Rama-chandra55/postgen-adk.git
cd postgen-adk
```

### 2. Create a virtual environment and install dependencies

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy the example file and fill in your credentials:

```bash
cp linkedin_post_agent/.env.example linkedin_post_agent/.env
```

Required variables in `linkedin_post_agent/.env`:

| Variable | Description |
| :--- | :--- |
| `APP_ENV` | `development` or `production` |
| `GOOGLE_GENAI_USE_VERTEXAI` | Set to `FALSE` when using a Gemini API key |
| `GOOGLE_API_KEY` | API key from [Google AI Studio](https://aistudio.google.com/app/apikey) |
| `CLOUDINARY_CLOUD_NAME` | Cloudinary cloud name for hosting generated images |
| `CLOUDINARY_API_KEY` | Cloudinary API key |
| `CLOUDINARY_API_SECRET` | Cloudinary API secret |
| `LINKEDIN_ACCESS_TOKEN` | OAuth 2.0 access token from the [LinkedIn Developer Portal](https://www.linkedin.com/developers/apps) |
| `LINKEDIN_POST_AGENT_A2A_HOST` | Host for the A2A server (default: `127.0.0.1`) |
| `LINKEDIN_POST_AGENT_A2A_PORT` | Port for the A2A server (default: `8003`) |

> **LinkedIn App Permissions:** Enable **Sign In with LinkedIn using OpenID Connect** (`openid`, `profile`) and **Share on LinkedIn** (`w_member_social`) under your app's **Products** tab so your token can fetch your profile URN and publish posts.

> **Security:** Never commit `.env` files. They are excluded via `.gitignore`.

## Usage

### Option 1: Interactive Web UI (Recommended)

```bash
adk web
```

Open `http://127.0.0.1:8000` in your browser, select `linkedin_post_agent`, and follow the guided prompts to draft and publish a post.

### Option 2: A2A FastAPI Server

```bash
python -m linkedin_post_agent
```

The server starts at `http://127.0.0.1:8003` with:
- `GET /.well-known/agent.json` — Agent card metadata
- `POST /run` — Execute a task (`message`, optional `context` and `session_id`)
- `GET /docs` — Interactive Swagger UI

## Notes & Limitations

- **Image Input:** `publish_to_linkedin` accepts public `http://` or `https://` image URLs (either generated via Cloudinary or pasted directly in chat). Raw file attachments in the `adk web` UI are not automatically uploaded.
- **Model Quotas:** Gemini image generation may require billing/quota enabled on your Google AI Studio project. If you hit rate limits or `503` spikes on a text model, update `GEMINI_MODEL` in `linkedin_post_agent/constants.py`.
- **Token Expiry:** LinkedIn OAuth access tokens expire periodically (typically after 60 days). Regenerate `LINKEDIN_ACCESS_TOKEN` if you encounter `HTTP 401` errors.

## Acknowledgements

Based on [sujeetgund/linkedin-post-generator-agent](https://github.com/sujeetgund/linkedin-post-generator-agent), extended with direct LinkedIn REST API publishing and updated Gemini model configuration.

## License

Licensed under the [Apache 2.0 License](LICENSE).
