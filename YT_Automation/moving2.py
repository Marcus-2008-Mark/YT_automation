import json
import logging
import os

import cv2
from moviepy.audio.fx.all import audio_loop
from moviepy.editor import AudioFileClip, CompositeAudioClip, VideoFileClip, concatenate_audioclips

logger = logging.getLogger(__name__)

PLATFORMS = {
    "youtube": {"resolution": (1920, 1080), "fps": 30, "output": "video_youtube.mp4"},
    "tiktok": {"resolution": (1080, 1920), "fps": 24, "output": "video_tiktok.mp4"},
    "instagram": {"resolution": (1080, 1080), "fps": 24, "output": "video_instagram.mp4"},
}
MUSIC_VOLUME = 0.16


def load_scenes(scenes_file: str) -> list:
    with open(scenes_file, "r", encoding="utf-8") as file:
        return json.load(file)


def get_audio_duration(audio_path: str) -> float:
    audio = AudioFileClip(audio_path)
    try:
        return audio.duration
    finally:
        audio.close()


def resize_with_padding(image, width: int, height: int):
    source_height, source_width = image.shape[:2]
    scale = min(width / source_width, height / source_height)
    new_width, new_height = int(source_width * scale), int(source_height * scale)
    resized = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_LINEAR)
    return cv2.copyMakeBorder(
        resized,
        (height - new_height) // 2,
        (height - new_height + 1) // 2,
        (width - new_width) // 2,
        (width - new_width + 1) // 2,
        cv2.BORDER_CONSTANT,
        value=[0, 0, 0],
    )


def create_video_for_platform(
    platform: str = "youtube",
    scenes_file: str = "Scenes.json",
    images_dir: str = "output/image",
    narration_dir: str = "output/narration",
) -> str:
    config = PLATFORMS[platform]
    width, height = config["resolution"]
    fps = config["fps"]
    scenes = load_scenes(scenes_file)
    writer = cv2.VideoWriter(
        config["output"], cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height)
    )
    if not writer.isOpened():
        raise RuntimeError("Could not open video writer")
    try:
        for scene in scenes:
            number = scene["scene"]
            image = cv2.imread(os.path.join(images_dir, f"scene_{number}.png"))
            if image is None:
                raise RuntimeError(f"Could not read image for scene {number}")
            frame = resize_with_padding(image, width, height)
            narration = os.path.join(narration_dir, f"scene_{number}_narration.mp3")
            for _ in range(int(get_audio_duration(narration) * fps)):
                writer.write(frame)
    finally:
        writer.release()
    logger.info("Video created: %s", config["output"])
    return config["output"]


def merge_audio_to_video(
    video_file: str,
    narration_dir: str,
    scenes_file: str,
    background_music_path: str | None = None,
) -> str:
    clips = [
        AudioFileClip(os.path.join(narration_dir, f"scene_{scene['scene']}_narration.mp3"))
        for scene in load_scenes(scenes_file)
    ]
    narration = concatenate_audioclips(clips)
    music = None
    mix = narration
    if background_music_path and os.path.exists(background_music_path):
        music = AudioFileClip(background_music_path)
        looped = audio_loop(music, duration=narration.duration).volumex(MUSIC_VOLUME)
        mix = CompositeAudioClip([narration, looped])
    video = VideoFileClip(video_file)
    final = video.set_audio(mix)
    temporary = video_file.replace(".mp4", "_with_audio.mp4")
    try:
        final.write_videofile(temporary, codec="libx264", audio_codec="aac", logger=None)
    finally:
        for clip in [final, video, narration, music, *clips]:
            if clip:
                clip.close()
    os.replace(temporary, video_file)
    logger.info("Audio merged: %s", video_file)
    return video_file


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    merge_audio_to_video(
        create_video_for_platform(),
        "output/narration",
        "Scenes.json",
        "alex-productions-epic-cinematic-trailer-elite(chosic.com).mp3",
    )
