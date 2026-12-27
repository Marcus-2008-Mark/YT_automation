import json
import logging
import os
import time
from urllib.parse import quote

import requests
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

IMAGE_DIR = "output/image"
SCENES_FILE = "Scenes.json"
BASE_URL = "https://image.pollinations.ai/prompt/"
MAX_RETRIES = 6
REQUEST_TIMEOUT_SECONDS = 120
RETRY_DELAY_SECONDS = 20
RETRIABLE_CODES = {429, 500, 502, 503, 504}


def download_image(prompt: str, path: str) -> str | None:
    key = os.getenv("POLLINATIONS_API_KEY", "")
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    url = BASE_URL + quote(prompt, safe="")
    params = {"width": 1920, "height": 1080}
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.get(
                url, headers=headers, params=params, timeout=REQUEST_TIMEOUT_SECONDS
            )
        except requests.RequestException as error:
            logger.warning("Request failed %d/%d: %s", attempt, MAX_RETRIES, error)
        else:
            content_type = response.headers.get("Content-Type", "")
            if response.status_code == 200 and content_type.startswith("image/"):
                with open(path, "wb") as file:
                    file.write(response.content)
                return path
            if response.status_code not in RETRIABLE_CODES | {200}:
                logger.error("Image API error %d: %s", response.status_code, response.text[:100])
                return None
            logger.warning("Image not ready (%d), %d/%d", response.status_code, attempt, MAX_RETRIES)
        if attempt < MAX_RETRIES:
            time.sleep(RETRY_DELAY_SECONDS)
    return None


def making_images(scenes_file: str = SCENES_FILE) -> list:
    os.makedirs(IMAGE_DIR, exist_ok=True)
    with open(scenes_file, "r", encoding="utf-8") as file:
        scenes = json.load(file)
    paths = []
    for scene in scenes:
        path = os.path.join(IMAGE_DIR, f"scene_{scene['scene']}.png")
        if not download_image(scene["image_prompt"], path):
            raise RuntimeError(f"No image for scene {scene['scene']}")
        logger.info("Image saved: %s", path)
        paths.append(path)
    return paths


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    making_images()
