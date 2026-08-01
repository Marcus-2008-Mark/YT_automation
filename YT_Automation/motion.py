import json
import os
import asyncio
import time
import logging
import threading
from flask import Flask

from script_writer import display_scenes

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

@app.route("/")
def home():
    return "Automation pipeline is running smoothly.", 200

def run_forever(mark_marcus):
    RUN_INTERVAL_SECONDS = 6 * 60 * 60 # 6 Hours
    while True:
        try:
            # 🧱 FORCED RESET: Delete old residual JSON files to break previous state caches
            if os.path.exists("Scenes.json"):
                try:
                    os.remove("Scenes.json")
                    print("🧹 Old Scenes.json deleted to enforce clean execution order.")
                except Exception as e:
                    print(f"⚠%EF%B8%8F Could not delete old file: {e}")

            # 1%EF%B8%8F⃣ STEP 1: LOAD REFRESHED MODULES INLINE
            from script_writer2 import load_used_topics, suggest_alternative_topic,generate_scenes     
            used_topic = load_used_topics()
            topic = ""

            # Safely extract topic regardless of whether file holds an old list or dictionary
            if os.path.exists("Scenes.json"):
                try:
                    with open("Scenes.json", "r") as f:
                        scenes_data = json.load(f)
                        if isinstance(scenes_data, dict):
                            topic = scenes_data.get("topic", "")
                except json.JSONDecodeError:
                    pass
                
            # Check if topic is a duplicate, missing, or empty
            if not topic or topic in used_topic:
                print("Already used this topic before or topic is empty... 🛑")
                print("Generating a new captivating topic alternative using Gemini... ✨")
                topic = suggest_alternative_topic(topic if topic else "Unknown")
                print(f"New Topic Selected: 🔥 {topic} 🔥")

            print(f"Generating scenes for: {topic}...")
            scenes = generate_scenes(story_topic=topic)

            # View it in terminal
            display_scenes(scenes)
    

            # 🛠%EF%B8%8F DOUBLE CHECK PIPELINE SEQUENCE
            if not os.path.exists("Scenes.json"):
                raise FileNotFoundError("🔴 Pipeline safety block hit: Scenes.json missing. Aborting steps.")

            # 2%EF%B8%8F⃣ STEP 2: GENERATE IMAGES FROM SCRIPT
            print("\n==================================================")
            print("🖼%EF%B8%8F TRIGGERING STEP 2: IMAGE GENERATION 🖼%EF%B8%8F")
            print("==================================================")
            from IMG_GEN import making_images
            making_images(img=True)
            print("✅ STEP 2 COMPLETE: All images processed!")

            # 3%EF%B8%8F⃣ STEP 3: NARRATION VOICE GENERATION (FORCED AFTER SCRIPT LOGIC)
            print("\n==================================================")
            print("🎙%EF%B8%8F TRIGGERING STEP 3: AUDIO NARRATION VOICE 🎙%EF%B8%8F")
            print("==================================================")
            from Narrator import generate_all_narrations
            asyncio.run(generate_all_narrations())
            print("✅ STEP 3 COMPLETE: Narration audio layers built!")

            # 4%EF%B8%8F⃣ STEP 4: VIDEO ASSEMBLY & SOUND TRANSFORMATION
            print("\n==================================================")
            print("📹 TRIGGERING STEP 4: VIDEO ASSEMBLY & MUSIC 📹")
            print("==================================================")
            from moving2 import create_video_for_platform, merge_audio_to_video
            BG_MUSIC_FILE = "alex-productions-epic-cinematic-trailer-elite(chosic.com).mp3"
            for platform in ["youtube"]:
                if create_video_for_platform(platform, scenes_file="Scenes.json"):
                    merge_audio_to_video(
                        video_file="video_youtube.mp4",
                        narration_dir="output/narration",
                        scenes_file="Scenes.json",
                        background_music_path=BG_MUSIC_FILE
                    )
            print("✅ STEP 4 COMPLETE: Master file compiled into video_youtube.mp4")

            # 5%EF%B8%8F⃣ STEP 5: AUTOMATED UPLOAD DELIVERABLE
            print("\n==================================================")
            print("☁%EF%B8%8F TRIGGERING STEP 5: YOUTUBE STUDIO UPLOAD ☁%EF%B8%8F")
            print("==================================================")
            from posting import main
            from googleapiclient.errors import HttpError
            try:
                main(alaviah=True)
                print("✅ STEP 5 COMPLETE: Delivery uploaded to channel Studio successfully!")
            except FileNotFoundError as e:
                logger.error(str(e))
            except HttpError as e:
                logger.error("Upload failed due to an API error: %s", e)
            except ConnectionError as e:
                logger.error(str(e))

        except FileNotFoundError as fnf_error:
            print(f"⚠%EF%B8%8F File not found error caught during run layout: {fnf_error}")
        except Exception as e:
            print(f"⚠%EF%B8%8F An unexpected error occurred inside the system loop: {e}")
        finally:
            # 🗑%EF%B8%8F FORCED PURGE: Clean up and completely wipe the JSON file right now
            if os.path.exists("Scenes.json"):
                try:
                    os.remove("Scenes.json")
                    print("\n💥 SYSTEM PURGE: Scenes.json deleted completely to ensure ordering tomorrow!")
                except Exception as cleanup_err:
                    print(f"⚠%EF%B8%8F Failed to complete storage purge task: {cleanup_err}")

            print(f"\n💤 Automation round complete. Sleeping for {RUN_INTERVAL_SECONDS // 3600} hours...")
            time.sleep(RUN_INTERVAL_SECONDS)

if __name__ == "__main__":
    try:
        # Run the loop in a background thread to prevent blocking Flask
        pipeline_thread = threading.Thread(target=run_forever, kwargs={"mark_marcus": True}, daemon=True)
        pipeline_thread.start()
        
        # Start Flask server
        port = int(os.environ.get("PORT", 8080))
        app.run(host="0.0.0.0", port=port)
    except KeyboardInterrupt:
        logger.info("Scheduler loop manually stopped by user via keyboard terminal (Ctrl+C).")
