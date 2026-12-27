import json
import logging
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors
from pydantic import BaseModel

load_dotenv()
logger = logging.getLogger(__name__)

HISTORY_FILE = "history.json"
SCENES_FILE = "Scenes.json"
MODEL = "gemini-2.5-flash"
SCENE_COUNT = 8
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 35
RETRIABLE_CODES = {429, 500, 503}


class Scene(BaseModel):
    scene: int
    narration: str
    image_prompt: str
    motion_prompt: str


def load_used_topics() -> list:
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as file:
            topics = json.load(file)
    except json.JSONDecodeError as error:
        logger.warning("Could not read %s: %s", HISTORY_FILE, error)
        return []
    return topics if isinstance(topics, list) else []


def save_used_topic(topic: str) -> str:
    topics = load_used_topics()
    if topic not in topics:
        topics.append(topic)
        with open(HISTORY_FILE, "w", encoding="utf-8") as file:
            json.dump(topics, file, indent=4)
    return HISTORY_FILE


def request_content(prompt: str, config: dict | None = None) -> str:
    client = genai.Client()
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = client.models.generate_content(model=MODEL, contents=prompt, config=config)
            return response.text.strip()
        except errors.APIError as error:
            if error.code not in RETRIABLE_CODES or attempt == MAX_RETRIES:
                raise
            logger.warning("Gemini error %s, retry %d/%d", error.code, attempt, MAX_RETRIES)
            time.sleep(RETRY_DELAY_SECONDS)
    raise RuntimeError("Gemini request was never attempted")


def suggest_alternative_topic(failed_topic: str) -> str:
    used = "\n".join(load_used_topics()) or "None"
    prompt = f"""
You are a historical documentary researcher and YouTube storytelling expert.
Suggest ONE captivating documentary topic anchored in real history: an era, civilization,
military conflict or enduring archival mystery.
Keep it under 90 characters. Return ONLY the topic name, with no quotes or explanation.
Do not suggest "{failed_topic}" or anything close to these used topics:
{used}
"""
    return request_content(prompt).strip('"')


def build_scene_prompt(topic: str) -> str:
    return f"""
You are an award-winning documentary director, senior historian and AI visual prompt engineer.
Create an emotionally engaging, historically accurate documentary about: {topic}

Return EXACTLY {SCENE_COUNT} scenes, numbered 1 to {SCENE_COUNT}. Every field must be filled.

NARRATION
40 to 70 words per scene. Scene 1 opens with an irresistible hook. Build suspense, reveal
something new in every scene, flow naturally between scenes and end with a memorable conclusion.
Calm, mysterious, authoritative, natural conversational English with varied sentence lengths.
Optimize for AI voice and avoid hard pronunciations. Never mention this video, today,
welcome back, subscribe, scene numbers, the narrator, images or cameras.

IMAGE_PROMPT
Only visible elements, at most 120 words, 16:9. Cover the subject, appearance, age, clothing,
accessories, environment, architecture, foreground, background, lighting, weather, time of day,
camera angle, shot type, composition and color grading. Keep recurring characters and places
visually identical across scenes while varying angles and shot sizes.
End with: cinematic, photorealistic film still, ultra detailed, volumetric lighting, sharp focus.
Never ask for text, logos, watermarks, collages or multiple panels.

MOTION_PROMPT
At most 35 words: camera movement, then environment movement, then character movement.
Subtle, cinematic and physically realistic.
"""


def generate_scenes(story_topic: str) -> list:
    if not os.getenv("GEMINI_API_KEY"):
        raise ValueError("GEMINI_API_KEY environment variable not set.")
    config = {"response_mime_type": "application/json", "response_schema": list[Scene]}
    scenes = json.loads(request_content(build_scene_prompt(story_topic), config))
    if not scenes:
        raise ValueError("Gemini returned no scenes")
    with open(SCENES_FILE, "w", encoding="utf-8") as file:
        json.dump(scenes, file, indent=4)
    return scenes


def display_scenes(scenes: list) -> None:
    for scene in scenes:
        logger.info("Scene %s: %s", scene["scene"], scene["narration"])


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    display_scenes(generate_scenes(suggest_alternative_topic("Unknown")))
