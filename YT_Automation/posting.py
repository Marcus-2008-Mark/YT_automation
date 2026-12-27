import logging
import os
import socket
import time

from google.auth.exceptions import RefreshError, TransportError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from httplib2 import HttpLib2Error

logger = logging.getLogger(__name__)

CLIENT_SECRET_FILE = os.getenv("CLIENT_SECRET_FILE", "client_secret_json.json")
TOKEN_FILE = os.getenv("TOKEN_FILE", "token.json")
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
VIDEO_PATH = "video_youtube.mp4"
DEFAULT_TOPIC = "History of the World Uncovered"
MAX_TITLE_LENGTH = 100
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 5
CHUNK_SIZE = 8 * 1024 * 1024
RETRIABLE_STATUS_CODES = {500, 502, 503, 504}


def force_ipv4() -> None:
    original_getaddrinfo = socket.getaddrinfo

    def ipv4_only(*args, **kwargs):
        return [
            result
            for result in original_getaddrinfo(*args, **kwargs)
            if result[0] == socket.AF_INET
        ]

    socket.getaddrinfo = ipv4_only


if os.getenv("FORCE_IPV4", "1") == "1":
    force_ipv4()


def load_credentials() -> Credentials | None:
    if not os.path.exists(TOKEN_FILE):
        return None
    try:
        return Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    except (ValueError, OSError) as error:
        logger.error("Could not read %s: %s", TOKEN_FILE, error)
        return None


def save_credentials(credentials: Credentials) -> None:
    try:
        with open(TOKEN_FILE, "w", encoding="utf-8") as token_file:
            token_file.write(credentials.to_json())
    except OSError as error:
        logger.warning("Could not save %s: %s", TOKEN_FILE, error)


def refresh_credentials(credentials: Credentials) -> Credentials | None:
    try:
        credentials.refresh(Request())
    except (RefreshError, TransportError) as error:
        logger.error("Token refresh failed: %s", error)
        return None
    save_credentials(credentials)
    return credentials


def authorize_in_browser() -> Credentials | None:
    try:
        flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET_FILE, SCOPES)
        credentials = flow.run_local_server(port=0)
    except (ValueError, OSError) as error:
        logger.error("Authorization failed: %s", error)
        return None
    save_credentials(credentials)
    return credentials


def get_credentials(allow_browser: bool) -> Credentials | None:
    credentials = load_credentials()
    if credentials and credentials.valid:
        return credentials
    if credentials and credentials.refresh_token:
        refreshed = refresh_credentials(credentials)
        if refreshed:
            return refreshed
    if allow_browser:
        return authorize_in_browser()
    logger.error("No usable token. Run 'python posting.py' on a machine with a browser.")
    return None


def build_metadata(topic: str) -> dict:
    clean_topic = topic.replace("<", "").replace(">", "").strip() or DEFAULT_TOPIC
    return {
        "snippet": {
            "title": clean_topic[:MAX_TITLE_LENGTH],
            "description": (
                f"Step back in time as we uncover the story of {clean_topic}. "
                "Like, comment and subscribe for more deep dives into the past. "
                "#History #Documentary"
            ),
            "categoryId": "22",
        },
        "status": {"privacyStatus": "public"},
    }


def send_chunks(request) -> str | None:
    response = None
    failures = 0
    while response is None:
        try:
            status, response = request.next_chunk()
        except HttpError as error:
            if error.resp.status not in RETRIABLE_STATUS_CODES:
                logger.error("YouTube API error: %s", error)
                return None
            failures += 1
            logger.warning("Server error %d/%d: %s", failures, MAX_RETRIES, error)
        except (OSError, HttpLib2Error) as error:
            failures += 1
            logger.warning("Network error %d/%d: %s", failures, MAX_RETRIES, error)
        else:
            failures = 0
            if status:
                logger.info("Upload progress: %d%%", int(status.progress() * 100))
            continue
        if failures >= MAX_RETRIES:
            logger.error("Upload failed after %d attempts.", MAX_RETRIES)
            return None
        time.sleep(RETRY_DELAY_SECONDS * failures)
    return f"https://youtu.be/{response['id']}"


def upload_video(video_path: str, topic: str, allow_browser: bool = False) -> str | None:
    if not os.path.exists(video_path):
        logger.error("Video file not found: %s", video_path)
        return None
    credentials = get_credentials(allow_browser)
    if not credentials:
        return None
    body = build_metadata(topic)
    try:
        youtube = build("youtube", "v3", credentials=credentials)
        media = MediaFileUpload(
            video_path, mimetype="video/mp4", chunksize=CHUNK_SIZE, resumable=True
        )
        request = youtube.videos().insert(
            part="snippet,status", body=body, media_body=media
        )
    except (HttpError, OSError, HttpLib2Error) as error:
        logger.error("Could not start upload: %s", error)
        return None
    logger.info("Uploading '%s'", body["snippet"]["title"])
    video_url = send_chunks(request)
    if video_url:
        logger.info("Video posted: %s", video_url)
    return video_url


def main(
    topic: str = DEFAULT_TOPIC,
    video_path: str = VIDEO_PATH,
    allow_browser: bool = False,
    alaviah: bool = True,
) -> str | None:
    return upload_video(video_path, topic, allow_browser)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    main(allow_browser=True)
