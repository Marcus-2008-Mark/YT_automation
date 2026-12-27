import asyncio
import logging
import os
import time

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

RUN_INTERVAL_SECONDS = 6 * 60 * 60
SCENES_FILE = "Scenes.json"
VIDEO_FILE = "video_youtube.mp4"
NARRATION_DIR = "output/narration"
BACKGROUND_MUSIC = "alex-productions-epic-cinematic-trailer-elite(chosic.com).mp3"
MAX_TOPIC_ATTEMPTS = 3


def remove_file(path: str) -> str | None:
    if not os.path.exists(path):
        return None
    try:
        os.remove(path)
    except OSError as error:
        logger.warning("Could not delete %s: %s", path, error)
        return None
    return path


def pick_topic(used_topics, suggest_alternative_topic) -> str | None:
    previous = "Unknown"
    for _ in range(MAX_TOPIC_ATTEMPTS):
        topic = suggest_alternative_topic(previous)
        if topic and topic not in used_topics:
            return topic
        previous = topic or previous
    return None


def run_once() -> str | None:
    from script_writer import (
        display_scenes,
        generate_scenes,
        load_used_topics,
        save_used_topic,
        suggest_alternative_topic,
    )
    from IMG_GEN import making_images
    from Narrator import generate_all_narrations
    from moving2 import create_video_for_platform, merge_audio_to_video
    from posting import main as upload

    remove_file(SCENES_FILE)

    topic = pick_topic(load_used_topics(), suggest_alternative_topic)
    if not topic:
        logger.error("No unused topic found after %d attempts.", MAX_TOPIC_ATTEMPTS)
        return None
    logger.info("Topic selected: %s", topic)

    scenes = generate_scenes(story_topic=topic)
    display_scenes(scenes)
    if not os.path.exists(SCENES_FILE):
        raise FileNotFoundError(f"{SCENES_FILE} missing after scene generation")

    logger.info("Step 2: image generation")
    making_images(img=True)

    logger.info("Step 3: narration")
    asyncio.run(generate_all_narrations())

    logger.info("Step 4: video assembly")
    if not create_video_for_platform("youtube", scenes_file=SCENES_FILE):
        logger.error("Video assembly failed.")
        return None
    merge_audio_to_video(
        video_file=VIDEO_FILE,
        narration_dir=NARRATION_DIR,
        scenes_file=SCENES_FILE,
        background_music_path=BACKGROUND_MUSIC,
    )

    logger.info("Step 5: upload")
    video_url = upload(topic=topic, video_path=VIDEO_FILE)
    if not video_url:
        logger.error("Upload failed, topic not marked as used.")
        return None

    save_used_topic(topic)
    return video_url


def run_forever() -> None:
    while True:
        try:
            video_url = run_once()
            if video_url:
                logger.info("Round complete: %s", video_url)
        except (FileNotFoundError, ImportError, OSError, ValueError, KeyError) as error:
            logger.exception("Round failed: %s", error)
        finally:
            remove_file(SCENES_FILE)
            logger.info("Sleeping for %d hours", RUN_INTERVAL_SECONDS // 3600)
            time.sleep(RUN_INTERVAL_SECONDS)


if __name__ == "__main__":
    try:
        run_forever()
    except KeyboardInterrupt:
        logger.info("Scheduler stopped by user.")
