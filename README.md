# YTExporter

Local web dashboard for archiving large videos (30 minutes to 5+ hours, tens of gigabytes) to YouTube using the official Resumable Upload protocol.

![YTExporter Dashboard](docs/screenshot.png)

## Features

- **Folder scan & local SQLite catalog**: pick any folder, instantly see which files are already archived on YouTube, which are new, and which are still being recorded.
- **Full-speed multi-stream uploads**: direct `httpx` implementation of Google Resumable Upload with 1–4 concurrent streams, configurable 16 / 32 / 64 MB chunks, and no artificial speed caps.
- **True resume across restarts**: upload session URIs and byte offsets are persisted in SQLite after every chunk, so pausing or rebooting your PC resumes right where it left off.
- **Per-video metadata & defaults**: customize **title**, **description**, and **tags** per video or set default description and tags in Settings.
- **Verify before deleting**: uploaded videos get one-click **Preview** (`youtu.be`) and **Studio** links plus a safe **Delete from PC** action with confirmation and freed-space tracking.
- **Pacific Time quota awareness**: tracks the default YouTube Data API v3 limit (10,000 units/day = 6 uploads/day, reset at midnight `America/Los_Angeles`) and auto-pauses the queue on `quotaExceeded` until reset.
- **Bilingual UI (EN / RU)**: language picker on first launch and instant switching in the top bar.

## Requirements

- Python 3.11+
- Your own Google Cloud OAuth Desktop client (`client_secrets.json`) — each user must create their own so they get their own daily YouTube API quota.

## One-time Google Cloud Setup

Every user runs YTExporter with their own Google Cloud project (never share your `client_secrets.json`):

1. Open [Google Cloud Console](https://console.cloud.google.com/) and create a new project (e.g., `YTExporter`).
2. Enable **YouTube Data API v3**:
   - Go to **APIs & Services → Library**, search for **YouTube Data API v3**, and click **Enable**.
3. Configure the **OAuth consent screen**:
   - Go to **APIs & Services → OAuth consent screen** (or **Google Auth Platform → Branding / Audience**).
   - Choose **External**, enter an app name and your email.
   - Under **Data Access / Scopes**, add:
     - `https://www.googleapis.com/auth/youtube.upload`
     - `https://www.googleapis.com/auth/youtube.readonly`
   - **Important**: set the publishing status to **In production** (*Publish app*). You do **not** need Google verification for personal archiving (on first sign-in, click *Advanced → Go to YTExporter (unsafe)*). Staying in *Testing* mode causes Google to expire refresh tokens every 7 days.
4. Create an OAuth Desktop client:
   - Go to **APIs & Services → Credentials → Create Credentials → OAuth client ID**.
   - Application type: **Desktop app**.
   - Download the JSON file, rename it to `client_secrets.json`, and place it in the project root next to `run.py` (see `client_secrets_template.json` for reference).
5. Verify your YouTube channel for long videos:
   - To upload videos longer than 15 minutes (up to **12 hours or 256 GB**), verify your YouTube account by phone at [youtube.com/verify](https://www.youtube.com/verify).

## Quick Start

### Windows

Double-click **`start.bat`**:
- On the first run, it automatically creates `.venv` and installs dependencies.
- Starts the local dashboard at `http://127.0.0.1:8765` and opens your browser.

### Linux / macOS / Terminal

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python run.py
```

Run without opening a browser automatically:

```bash
.venv/bin/python run.py --no-browser
```

## Notes on YouTube API Limits

- **Daily quota**: default YouTube Data API v3 projects receive **10,000 units/day**. Each `videos.insert` upload costs **1,600 units**, which allows **6 uploads per day** per Google Cloud project. Quota resets at midnight Pacific Time.
- **Video visibility**: videos uploaded via an unverified API project are automatically locked as **Private** by YouTube, which is ideal for a personal archive.

## Tests

```bash
.venv/bin/pytest -v
```
