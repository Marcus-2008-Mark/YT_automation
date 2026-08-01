import edge_tts
import asyncio
import json
import os


async def voice_gen(text, out_file):
    """Generate voice narration for a single scene"""
    voice = "en-US-ChristopherNeural"
    voicing = edge_tts.Communicate(
        text,
        voice=voice,
        rate="+10%",
        pitch="+5Hz",
        volume="+6%"
    )
    await voicing.save(out_file)
    print(f"✅ Saved: {out_file}")


async def generate_all_narrations(scenes_file="Scenes.json", output_dir="output/narration"):
    """Loop through JSON scenes and generate narration for each"""

    os.makedirs(output_dir, exist_ok=True)

    with open(scenes_file, "r") as file:
        scenes = json.load(file)

    for scene in scenes:
        scene_number = scene['scene']
        narration_text = scene.get('narration', '')

        if not narration_text:
            print(f"⚠️  Scene {scene_number}: No narration text found")
            continue

        while True:
            output_file = os.path.join(output_dir, f"scene_{scene_number}_narration.mp3")

            try:
                print(f"🎙️  Generating narration for scene {scene_number}...")
                await voice_gen(narration_text, output_file)
                print()
                break

            except Exception as failure:
                print(f"⚠️  Connection/Network error on scene {scene_number}: {failure}")
                print("⏳ Waiting 5 seconds before retrying connection... 🔌")
                await asyncio.sleep(5)


def generate_narration():
    try:
        asyncio.run(generate_all_narrations())
        print("\n✅ All narrations generated!")
    except Exception as failure:
        print(failure)
    finally:
        print("DONE.......🚀🚀")


if __name__ == "__main__":
    generate_narration()