"""
YouTube video uploader using the YouTube Data API v3.

Requirements:
    pip install google-auth google-auth-oauthlib google-api-python-client

Setup:
    1. Create an OAuth 2.0 Client ID (Desktop app) in Google Cloud Console
       with the YouTube Data API v3 enabled.
    2. Download the client secret JSON and save it as CLIENT_SECRET_FILE below.
    3. Run the script once; a browser window will open for consent and
       token.json will be created for future runs.
"""

import logging
import os
import socket
import time

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# --- Optional network patch -------------------------------------------------
# Forces IPv4-only DNS resolution. Only needed if your network/VPN misresolves
# Google domains over IPv6. Remove this block once the underlying network
# issue is fixed, since it disables IPv6 for the whole process.
_original_getaddrinfo = socket.getaddrinfo


def _ipv4_only_getaddrinfo(*args, **kwargs):
    return [
        result
        for result in _original_getaddrinfo(*args, **kwargs)
        if result[0] == socket.AF_INET
    ]


socket.getaddrinfo = _ipv4_only_getaddrinfo
# -----------------------------------------------------------------------------

CLIENT_SECRET_FILE = "client_secret_json.json"
TOKEN_FILE = "token.json"

# Correct scope for uploading videos.
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

VIDEO_PATH = "video_youtube.mp4"
DEFAULT_VIDEO_TITLE = "History of the World Uncovered"
VIDEO_DESCRIPTION = (
    "Step back in time as we uncover the fascinating stories and defining moments "
    "that shaped our world. In this episode, we dive deep into the history, key "
    "figures, and lasting impact of this incredible era. Whether you are a "
    "dedicated history buff or just discovering this story for the first time, "
    "this breakdown offers an engaging and informative look at the events that "
    "changed human history. Don't forget to like, comment, and subscribe for more "
    "deep dives into the past! #History #Documentary"
)

MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 5

def main(alaviah):
    def get_youtube_client():
        """Authenticates the user and returns an active YouTube API client."""
        creds = None

        if os.path.exists(TOKEN_FILE):
            creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET_FILE, SCOPES)
                creds = flow.run_local_server(port=0)
            with open(TOKEN_FILE, "w") as token:
                token.write(creds.to_json())

        return build("youtube", "v3", credentials=creds)


    def upload_video(video_path: str, title: str, description: str) -> dict:
        """Uploads a video to YouTube with the given metadata.

        Returns the API response dict on success. Raises on failure.
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")

        youtube = get_youtube_client()

        body = {
            "snippet": {
                "title": title,
                "description": description,
                "categoryId": "22",
            },
            "status": {
                "privacyStatus": "public",
            },
        }

        media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True)
        logger.info("Uploading '%s'...", title)

        request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                logger.info("Upload progress: %d%%", int(status.progress() * 100))

        video_url = f"https://youtu.be/{response['id']}"
        logger.info("Success! Video posted: %s", video_url)
        return response


    def upload_with_retries(video_path: str, title: str, description: str) -> dict:
        """Wraps upload_video with retry logic for transient network errors."""
        last_error = None

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                return upload_video(video_path, title, description)
            except (TimeoutError, ConnectionResetError, ConnectionError, socket.timeout) as e:
                last_error = e
                logger.warning(
                    "Network error on attempt %d/%d: %s", attempt, MAX_RETRIES, e
                )
                if attempt < MAX_RETRIES:
                    logger.info("Retrying in %d seconds...", RETRY_DELAY_SECONDS)
                    time.sleep(RETRY_DELAY_SECONDS)
            except HttpError as e:
                # API-level errors (quota, auth, bad request) won't be fixed by
                # retrying, so fail fast with the real reason.
                logger.error("YouTube API error: %s", e)
                raise

        raise ConnectionError(
            f"Upload failed after {MAX_RETRIES} attempts."
        ) from last_error


    if __name__ == "__main__":
        try:
            upload_with_retries(
                video_path=VIDEO_PATH,
                title=DEFAULT_VIDEO_TITLE,
                description=VIDEO_DESCRIPTION,
            )
        except FileNotFoundError as e:
            logger.error(str(e))
        except HttpError as e:
            logger.error("Upload failed due to an API error: %s", e)
        except ConnectionError as e:
            logger.error(str(e))
            logger.error("Please check your internet connection and try again.")
if __name__ == "__main__":
    main(alaviah=True)