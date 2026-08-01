import cv2
import os
import json
from moviepy.editor import AudioFileClip, VideoFileClip, concatenate_audioclips, CompositeAudioClip
from moviepy.audio.fx.all import audio_loop


def get_audio_duration(audio_path):
    """Get MP3 duration using moviepy (fast, no full waveform load)"""
    try:
        audio = AudioFileClip(audio_path)
        duration = audio.duration
        audio.close()
        return duration
    except Exception as e:
        print(f"   ⚠️  Could not read {os.path.basename(audio_path)}: {e}")
        return 10.0  # fallback


def create_video_for_platform(
    platform="youtube",
    scenes_file="scenes.json",
    images_dir="output/image",
    narration_dir="output/narration"
):
    """Create video with proper audio duration"""

    settings = {
        "youtube": {
            "resolution": (1920, 1080),
            "fps": 30,
            "output": "video_youtube.mp4"
        },
        "tiktok": {
            "resolution": (1080, 1920),
            "fps": 24,
            "output": "video_tiktok.mp4"
        },
        "instagram": {
            "resolution": (1080, 1080),
            "fps": 24,
            "output": "video_instagram.mp4"
        }
    }

    config = settings.get(platform, settings["youtube"])
    width, height = config['resolution']
    fps = config['fps']

    if not os.path.exists(images_dir) or not os.path.exists(narration_dir):
        print(f"❌ Missing directories!")
        return False

    try:
        with open(scenes_file, "r") as file:
            scenes = json.load(file)
    except Exception as e:
        print(f"❌ Error loading {scenes_file}: {e}")
        return False

    print(f"\n🎬 Building {platform.upper()} video ({width}x{height})...\n")

    image_files = os.listdir(images_dir)

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(config['output'], fourcc, fps, (width, height))

    if not out.isOpened():
        print("❌ Failed to initialize video writer")
        return False

    frame_count = 0

    for scene in scenes:
        scene_num = scene['scene']

        # ── Find matching image ─────────────────────────────────────
        image_found = None
        for img_file in image_files:
            if f"scene_{scene_num}" in img_file:
                image_found = img_file
                break

        if not image_found:
            print(f"✗ Scene {scene_num}: Image not found")
            continue

        image_path = os.path.join(images_dir, image_found)
        narration_path = os.path.join(narration_dir, f"scene_{scene_num}_narration.mp3")

        if not os.path.exists(narration_path):
            print(f"✗ Scene {scene_num}: Narration not found")
            continue

        try:
            img = cv2.imread(image_path)
            if img is None:
                print(f"✗ Scene {scene_num}: Could not read image")
                continue

            # ── Resize preserving aspect ratio with padding ────────────
            img = resize_with_padding(img, width, height)

            # ── Get actual audio duration ───────────────────────────────
            duration = get_audio_duration(narration_path)
            num_frames = int(duration * fps)

            for _ in range(num_frames):
                out.write(img)
                frame_count += 1

            print(f"✓ Scene {scene_num} ({duration:.1f}s, {num_frames} frames)")

        except Exception as e:
            print(f"✗ Scene {scene_num}: {str(e)[:80]}")
            continue

    out.release()

    if frame_count == 0:
        print("❌ No frames written!")
        return False

    print(f"✅ Video created: {config['output']} ({frame_count} frames)")
    return True


def resize_with_padding(img, target_width, target_height):
    """
    Resize image to fit target dimensions WITHOUT stretching.
    Adds black padding (letterbox) to fill remaining space.
    """
    h, w = img.shape[:2]
    scale = min(target_width / w, target_height / h)
    new_w, new_h = int(w * scale), int(h * scale)

    resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_LINEAR)

    # Create black canvas of target size
    canvas = cv2.copyMakeBorder(
        resized,
        top=(target_height - new_h) // 2,
        bottom=(target_height - new_h + 1) // 2,
        left=(target_width - new_w) // 2,
        right=(target_width - new_w + 1) // 2,
        borderType=cv2.BORDER_CONSTANT,
        value=[0, 0, 0]
    )

    return canvas


def merge_audio_to_video(video_file, narration_dir, scenes_file, background_music_path=None):
    """Merge all narrations and loop a background track into video using moviepy"""

    with open(scenes_file, "r") as file:
        scenes = json.load(file)

    print(f"\n🎵 Merging audio into {video_file}...")

    video = VideoFileClip(video_file)

    audio_clips = []
    for scene in scenes:
        scene_num = scene['scene']
        narration_path = os.path.join(narration_dir, f"scene_{scene_num}_narration.mp3")

        if os.path.exists(narration_path):
            try:
                audio = AudioFileClip(narration_path)
                audio_clips.append(audio)
            except Exception as e:
                print(f"⚠️ Scene {scene_num} audio failed to load: {e}")
        else:
            print(f"⚠️ Scene {scene_num} narration file missing")

    if not audio_clips:
        print("❌ No voice narration audio clips found!")
        video.close()
        return

    # Combine all the narrative voice files together
    combined_narration = concatenate_audioclips(audio_clips)
    final_audio_mix = combined_narration

    bg_music = None
    # Check for background sound and layer it with the voice track
    if background_music_path and os.path.exists(background_music_path):
        try:
            print(f"Background music found: {os.path.basename(background_music_path)}")
            bg_music = AudioFileClip(background_music_path)
            
            # Loop the track to match the exact runtime length of the narration
            bg_music_looped = audio_loop(bg_music, duration=combined_narration.duration)
            
            # Lower the music track volume to 10% so the narrator remains crisp and clear
            bg_music_ducked = bg_music_looped.volumex(0.16)
            
            # Layer both files on top of each other
            final_audio_mix = CompositeAudioClip([combined_narration, bg_music_ducked])
        except Exception as e:
            print(f"⚠️ Failed to process background music: {e}. Proceeding with voice only.")

    # Apply the layered sound mix to the video file
    final_video = video.set_audio(final_audio_mix)

    output_file = video_file.replace('.mp4', '_with_audio.mp4')
    final_video.write_videofile(output_file, logger=None)

    # ── Close clips before file operations (Windows file lock fix) ───
    video.close()
    final_video.close()
    combined_narration.close()
    if bg_music:
        bg_music.close()
    for clip in audio_clips:
        clip.close()

    os.remove(video_file)
    os.rename(output_file, video_file)

    print(f"✅ Audio and background music merged successfully: {video_file}")


# ── Run it ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("📹 Starting video generation...")

    # Update this string to point to your historical background sound file
    BG_MUSIC_FILE = "alex-productions-epic-cinematic-trailer-elite(chosic.com).mp3"
    for platform in ["youtube"]:
        if create_video_for_platform(platform):
            merge_audio_to_video(
                video_file="video_youtube.mp4", 
                narration_dir="output/narration", 
                scenes_file="scenes.json",
                background_music_path=BG_MUSIC_FILE
            )

    print("\n✅ Complete! Check video_youtube.mp4")
