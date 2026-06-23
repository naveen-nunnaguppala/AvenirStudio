"""YouTube Data API v3 upload with per-channel OAuth and native scheduling.

- One OAuth token per channel, stored at studio/tokens/<account>.json.
- A single OAuth "client_secret.json" (Desktop app) from a Google Cloud project
  is shared by all channels; see studio/youtube_setup.md.
- Scheduling is YouTube-native: a row with a future `publish_at` is uploaded as
  private with status.publishAt, and YouTube publishes it automatically.

CLI:  python -m studio.youtube_upload authorize <account>
"""
import os
import sys
from datetime import datetime, timezone

from studio import config

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
]


def _token_path(account):
    return os.path.join(config.TOKENS_DIR, f"{account}.json")


def is_connected(account):
    return os.path.exists(_token_path(account))


def authorize(account):
    """Run the one-time browser OAuth flow for a channel and save its token."""
    from google_auth_oauthlib.flow import InstalledAppFlow

    if not os.path.exists(config.OAUTH_CLIENT_SECRET):
        raise FileNotFoundError(
            f"Missing OAuth client secret: {config.OAUTH_CLIENT_SECRET}\n"
            "Create a Desktop OAuth client in Google Cloud and save it there "
            "(see studio/youtube_setup.md)."
        )
    os.makedirs(config.TOKENS_DIR, exist_ok=True)
    flow = InstalledAppFlow.from_client_secrets_file(config.OAUTH_CLIENT_SECRET, SCOPES)
    creds = flow.run_local_server(port=0)
    with open(_token_path(account), "w", encoding="utf-8") as f:
        f.write(creds.to_json())
    print(f"Authorized '{account}'. Token saved to {_token_path(account)}")
    return True


def _credentials(account):
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request

    path = _token_path(account)
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"No YouTube token for account '{account}'. Connect it first "
            f"(Studio GUI 'Connect YouTube', or: python -m studio.youtube_upload authorize {account})."
        )
    creds = Credentials.from_authorized_user_file(path, SCOPES)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(path, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
    return creds


def _service(account):
    from googleapiclient.discovery import build
    return build("youtube", "v3", credentials=_credentials(account), cache_discovery=False)


def _to_rfc3339(value):
    """Parse a user-entered local time into RFC3339 UTC (for status.publishAt)."""
    s = (value or "").strip()
    if not s:
        return ""
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S"):
        try:
            dt = datetime.strptime(s, fmt)
            return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            continue
    return s  # assume already RFC3339


def upload(account, video_path, meta, publish_at="", thumbnail_path=None):
    """Upload a video; optionally set a custom thumbnail. Returns the video id."""
    from googleapiclient.http import MediaFileUpload

    if not os.path.exists(video_path):
        raise FileNotFoundError(f"video not found: {video_path}")

    privacy = (meta.get("privacy") or "private").lower()
    status = {
        "privacyStatus": privacy,
        "selfDeclaredMadeForKids": bool(meta.get("made_for_kids", False)),
    }
    publish_iso = _to_rfc3339(publish_at)
    if publish_iso:
        # Scheduled publish requires the video to start private.
        status["privacyStatus"] = "private"
        status["publishAt"] = publish_iso

    body = {
        "snippet": {
            "title": (meta.get("title") or "")[:100],
            "description": meta.get("description", ""),
            "tags": meta.get("tags", []),
            "categoryId": str(meta.get("categoryId") or "22"),
        },
        "status": status,
    }

    youtube = _service(account)
    media = MediaFileUpload(video_path, chunksize=-1, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        _, response = request.next_chunk()
    video_id = response["id"]

    if thumbnail_path and os.path.exists(thumbnail_path):
        try:
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(thumbnail_path),
            ).execute()
        except Exception as exc:
            # Non-fatal: custom thumbnails require a verified channel.
            print(f"    [thumbnail] set failed (channel may be unverified): {exc}")

    return video_id


def upload_row(channel, get, put):
    """Upload one already-generated workbook row. Returns True on success."""
    account = channel.get("youtube_account") or channel.get("channel_id")
    video = get("output_video")
    if not video or not os.path.exists(video):
        put("status", "error")
        put("error", "output_video missing — run generate first")
        return False

    meta = {
        "title": get("title") or get("subject"),
        "description": get("description"),
        "tags": [t.strip() for t in get("tags").split(",") if t.strip()],
        "categoryId": channel.get("default_category") or "22",
        "made_for_kids": str(channel.get("made_for_kids", "no")).lower() in ("yes", "true", "1"),
        "privacy": get("privacy") or channel.get("default_privacy") or "private",
    }
    publish_at = get("publish_at")
    thumb = get("thumbnail_file") or None

    try:
        video_id = upload(account, video, meta, publish_at, thumb)
    except Exception as exc:
        put("status", "error")
        put("error", f"upload failed: {exc}"[:400])
        return False

    put("youtube_url", f"https://youtu.be/{video_id}")
    put("status", "scheduled" if _to_rfc3339(publish_at) else "uploaded")
    put("error", "")
    print(f"    uploaded -> https://youtu.be/{video_id}  ({'scheduled' if publish_at else meta['privacy']})")
    return True


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "authorize":
        authorize(sys.argv[2])
    else:
        print("usage: python -m studio.youtube_upload authorize <account>")
        sys.exit(1)
