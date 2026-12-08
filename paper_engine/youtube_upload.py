from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.parse
from pathlib import Path

import requests
from dotenv import load_dotenv

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
THUMB_URL = "https://www.googleapis.com/upload/youtube/v3/thumbnails/set"
SCOPES = "https://www.googleapis.com/auth/youtube.upload"


def _get_access_token(client_id: str, client_secret: str, refresh_token: str) -> str:
    resp = requests.post(
        TOKEN_URL,
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    if not resp.ok:
        raise RuntimeError(f"YouTube OAuth token refresh failed ({resp.status_code}): {resp.text[:300]}")
    return resp.json()["access_token"]


def upload_video_to_youtube(
    video_path: Path,
    title: str,
    description: str,
    tags: list[str] | None = None,
    privacy: str = "private",
    category_id: str = "27",  # 27 = Education
    language: str = "fr",
    thumbnail_path: Path | None = None,
) -> str:
    """Upload an MP4 (and optional custom thumbnail) to YouTube via Data API v3."""
    client_id = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
    client_secret = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
    refresh_token = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()
    if not (client_id and client_secret and refresh_token):
        raise RuntimeError(
            "Missing YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, or YOUTUBE_REFRESH_TOKEN in environment/secrets."
        )

    access_token = _get_access_token(client_id, client_secret, refresh_token)
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Length": str(video_path.stat().st_size),
        "X-Upload-Content-Type": "video/mp4",
    }
    metadata = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": (tags or ["océan", "abysses", "documentaire", "science"])[:30],
            "categoryId": category_id,
            "defaultLanguage": language,
            "defaultAudioLanguage": language,
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }

    init_resp = requests.post(
        f"{UPLOAD_URL}?uploadType=resumable&part=snippet,status",
        headers=headers,
        data=json.dumps(metadata),
        timeout=30,
    )
    if not init_resp.ok:
        raise RuntimeError(f"YouTube upload init failed ({init_resp.status_code}): {init_resp.text[:300]}")

    upload_uri = init_resp.headers["Location"]
    with video_path.open("rb") as f:
        put_resp = requests.put(
            upload_uri,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "video/mp4",
            },
            data=f,
            timeout=600,
        )
    if not put_resp.ok:
        raise RuntimeError(f"YouTube video upload failed ({put_resp.status_code}): {put_resp.text[:300]}")

    video_id = put_resp.json()["id"]
    print(f"Uploaded video: https://www.youtube.com/watch?v={video_id}", flush=True)

    if thumbnail_path and thumbnail_path.exists():
        t_resp = requests.post(
            f"{THUMB_URL}?videoId={video_id}",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "image/png",
            },
            data=thumbnail_path.read_bytes(),
            timeout=60,
        )
        if t_resp.ok:
            print(f"Uploaded custom thumbnail for {video_id}", flush=True)
        else:
            print(f"Thumbnail upload skipped ({t_resp.status_code}): {t_resp.text[:200]}", flush=True)

    return video_id


def interactive_auth() -> int:
    """One-time helper to get a YouTube OAuth2 refresh_token from your browser."""
    client_id = input("Paste YOUTUBE_CLIENT_ID: ").strip()
    client_secret = input("Paste YOUTUBE_CLIENT_SECRET: ").strip()
    redirect_uri = "http://localhost"
    auth_url = (
        "https://accounts.google.com/o/oauth2/v2/auth?"
        + urllib.parse.urlencode(
            {
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "response_type": "code",
                "scope": SCOPES,
                "access_type": "offline",
                "prompt": "consent",
            }
        )
    )
    print("\n1. Open this URL in your browser and sign into your YouTube channel:\n")
    print(auth_url)
    print("\n2. After approving, your browser will redirect to http://localhost/?code=... (page won't load—that's normal).")
    code = input("3. Copy the 'code=' value from the browser address bar and paste it here: ").strip()
    resp = requests.post(
        TOKEN_URL,
        data={
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        },
        timeout=30,
    )
    if not resp.ok:
        print(f"ERROR ({resp.status_code}): {resp.text}", file=sys.stderr)
        return 1
    rt = resp.json().get("refresh_token")
    print("\nSUCCESS! Save this as GitHub Secret YOUTUBE_REFRESH_TOKEN:\n")
    print(rt)
    return 0


def main() -> int:
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    parser = argparse.ArgumentParser(description="Upload rendered video to YouTube Data API v3.")
    parser.add_argument("--auth", action="store_true", help="Run one-time OAuth setup to get YOUTUBE_REFRESH_TOKEN")
    parser.add_argument("--video", default="")
    parser.add_argument("--title", default="L'Atlas des Abysses")
    parser.add_argument("--description", default="")
    parser.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    parser.add_argument("--language", default="fr")
    parser.add_argument("--thumbnail", default="")
    args = parser.parse_args()

    if args.auth:
        return interactive_auth()

    if not args.video:
        print("ERROR: --video is required (or use --auth).", file=sys.stderr)
        return 1

    upload_video_to_youtube(
        video_path=Path(args.video),
        title=args.title,
        description=args.description,
        privacy=args.privacy,
        language=args.language,
        thumbnail_path=Path(args.thumbnail) if args.thumbnail else None,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
