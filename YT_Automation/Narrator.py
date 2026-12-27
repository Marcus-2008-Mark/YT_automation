import asyncio
import json
import logging
import os

import edge_tts

logger = logging.getLogger(__name__)

VOICE = "en-US-ChristopherNeural"
MAX_RETRIES = 5
RETRY_DELAY_SECONDS = 5


async def voice_gen(text: str, out_file: str) -> str | None:
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            speech = edge_tts.Communicate(
                text, voice=VOICE, rate="+10%", pitch="+5Hz", volume="+6%"
            )
            await speech.save(out_file)
            return out_file
        except Exception as error:
            logger.warning("Narration failed %d/%d: %s", attempt, MAX_RETRIES, error)
            if attempt < MAX_RETRIES:
                await asyncio.sleep(RETRY_DELAY_SECONDS)
    return None


async def generate_all_narrations(
    scenes_file: str = "Scenes.json", output_dir: str = "output/narration"
) -> list:
    os.makedirs(output_dir, exist_ok=True)
    with open(scenes_file, "r", encoding="utf-8") as file:
        scenes = json.load(file)
    paths = []
    for scene in scenes:
        path = os.path.join(output_dir, f"scene_{scene['scene']}_narration.mp3")
        if not await voice_gen(scene["narration"], path):
            raise RuntimeError(f"No narration for scene {scene['scene']}")
        logger.info("Narration saved: %s", path)
        paths.append(path)
    return paths


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    asyncio.run(generate_all_narrations())
