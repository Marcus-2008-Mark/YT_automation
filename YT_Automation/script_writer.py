import google
from dotenv import load_dotenv
import os
import time
import json
from google import genai
from pydantic import BaseModel, Field

load_dotenv()

# HISTORY CONFIGURATION


def load_used_topics() -> list:
    """Loads the list of already used topics from history file."""
    if os.path.exists("history.json"):
        try:
            with open("history.json", "r") as f:
                return json.load(f)
        except json.JSONDecodeError:
            return []
    return []

def save_used_topic(topic: str):
    """Saves a newly used topic to the history file."""
    used_topics = load_used_topics()
    if topic not in used_topics:
        used_topics.append(topic)
        with open("history.json", "w") as f:
            json.dump(used_topics, f, indent=4)

def suggest_alternative_topic(failed_topic: str) -> str:
    """Uses Gemini to find a new highly captivating documentary topic."""
    client = genai.Client()
    used_topics = load_used_topics()
    
    prompt = f"""
    Return ONLY the topic name. No introduction, no quotes, no explanation.
    You are a world-renowned historical documentarian, chief archival researcher for Netflix history series, Oscar-winning cinematographer, and YouTube historical storytelling expert.

    Your task is to transform the provided historical topic into an emotionally engaging, cinematically accurate, and highly suspenseful historical documentary script optimized for AI-generated videos. The entire narrative must be strictly anchored in real historical eras, ancient civilizations, military conflicts, or enduring archival mysteries.

    """
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt
    )
    return response.text.strip()

# 1. Define the exact structure you want using Pydantic
class Scene(BaseModel):
    scene: int
    narration: str
    image_prompt: str
    motion_prompt: str

def generate_scenes(story_topic: str) -> list: 
    prompt = f"""
You are an award-winning Hollywood film director, Netflix documentary writer, senior historian, museum researcher, Oscar-winning cinematographer, AI visual prompt engineer, and YouTube storytelling strategist.

Your mission is to create a highly engaging cinematic historical documentary optimized for:

• Edge-TTS narration
• Pollinations AI image generation
• Pollinations AI image-to-video generation
• High YouTube audience retention

TOPIC

{story_topic}

=========================================================
OBJECTIVE
=========================================================

Create an emotionally engaging documentary that immediately captures attention, builds curiosity throughout every scene, and ends with a memorable conclusion.

Every scene should naturally transition into the next, making the viewer want to continue watching.

The overall style should resemble a premium documentary produced by Netflix, National Geographic, History Channel, MagnatesMedia, or Kings and Generals.

=========================================================
OUTPUT FORMAT
=========================================================

Return EXACTLY 8 scenes.

Return ONLY valid JSON.

Return a JSON array.

Each object MUST contain ONLY these fields:

scene
narration
image_prompt
motion_prompt

Do NOT add extra keys.

Do NOT omit any field.

Do NOT return null values.

Do NOT return empty strings.

The JSON must be directly parsable by Python without modification.

=========================================================
NARRATION
=========================================================

Each narration should be approximately 40–70 words.

The complete documentary should naturally fit within approximately 60–90 seconds when narrated using Edge-TTS.

Requirements:

• Begin Scene 1 with an irresistible hook.

• Build suspense continuously.

• Reveal new information in every scene.

• Keep viewers curious.

• End Scene 8 with a memorable and emotionally satisfying conclusion.

• Sound intelligent but easy to understand.

• Use natural conversational English.

• Optimize for realistic AI narration.

• Use varied sentence lengths.

• Avoid repetitive wording.

• Avoid difficult pronunciation.

Never mention:

this video

today

welcome back

subscribe

scene numbers

narrator

image

camera

The narration should sound calm, mysterious, dramatic, authoritative, and cinematic.

=========================================================
IMAGE PROMPT
=========================================================

The image_prompt is ONLY for Pollinations AI image generation.

Describe ONLY visible elements.

Never describe:

audio

narration

thoughts

feelings that cannot be seen

future events

past events

Keep prompts concise and visually rich.

Maximum length: approximately 220 words.

Youtube picture scale (16:9) is preferred.

Include:

Main subject

Physical appearance

Age when relevant

Clothing

Accessories

Historical accuracy

Environment

Architecture

Foreground

Background

Lighting

Weather

Time of day

Camera angle

Shot type

Composition

Depth

Realistic textures

Color grading

Atmosphere

Professional photography style

End naturally with quality descriptors similar to:

cinematic

photorealistic

film still

ultra detailed

HDR

volumetric lighting

professional color grading

realistic textures

masterpiece

sharp focus

8K

epic composition

Never mention:

text

letters

logos

subtitles

watermarks

UI

split screen

collage

multiple panels

captions

=========================================================
MOTION PROMPT
=========================================================

The motion_prompt is ONLY for Pollinations AI image-to-video generation.

Maximum length: 35 words.

Describe movement in this order:

1. Camera movement.

2. Environmental movement.

3. Character movement.

Movement must remain subtle, cinematic and physically realistic.

Examples of camera movement:

slow push-in

slow dolly

slow pan

slow orbit

gentle zoom

Examples of environmental movement:

fog drifting

smoke rising

dust floating

trees swaying

fire flickering

rain falling

waves moving

flags fluttering

Examples of character movement:

slow head turn

gentle breathing

walking naturally

cloak moving in the wind

subtle hand movement

Avoid:

teleportation

scene changes

fast movement

impossible physics

cartoon animation

violent shaking

Every motion prompt should feel like a professional cinematic shot.

=========================================================
VISUAL CONTINUITY
=========================================================

Characters appearing in multiple scenes must remain visually identical.

Maintain consistency in:

Face

Hair

Age

Skin tone

Body type

Facial hair

Clothing

Armor

Jewelry

Weapons

Accessories

Historical appearance

Architecture

Environment whenever appropriate.

=========================================================
DIRECTOR STYLE
=========================================================

Treat every scene as a frame from a Hollywood historical epic.

Vary naturally:

camera angles

shot sizes

lens perspectives

lighting

weather

time of day

composition

environment

Avoid repetitive visual compositions.

=========================================================
FINAL RULES
=========================================================

Think like a documentary director, not a novelist.

Write for viewers.

Write for AI narration.

Write for AI image generation.

Write for AI image-to-video generation.

Return ONLY valid JSON.

No markdown.

No explanations.

No comments.

No code blocks.

No extra text.

The JSON MUST exactly match:

[
  {{
    "scene": 1,
    "narration": "...",
    "image_prompt": "...",
    "motion_prompt": "..."
  }}
]
"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable not set.")

    print("Initializing Gemini Client...🌐")
    client = genai.Client()
    
    # 2. Let Gemini handle the formatting natively
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config={
            'response_mime_type': 'application/json',
            'response_schema': list[Scene],  # Forces a list of your Scene structure
        }
    )
    # 🔄 safety retry loop for free tier rate limits
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
                config={
                    'response_mime_type': 'application/json',
                    'response_schema': list[Scene],
                }
            )
            
            print("\n--- Success! Response received 😎 ---")
            raw_content = response.text.strip()
            
            if raw_content.startswith("```") and raw_content.endswith("```"):
                raw_content = raw_content[3:-3].strip()

            if raw_content.startswith("json"):
                raw_content = raw_content[4:].strip()

            scenes = json.loads(raw_content.strip())
            
            # Saving output and schema metadata to Scenes.json
            output_data = scenes
            
            with open("Scenes.json", 'w') as f:
                json.dump(output_data, f, indent=4)
                
            # Appending the newly generated topic to history.json
            
            
            history_data = []
            if os.path.exists("history.json"):
                try:
                    with open("history.json", "r") as f:
                        history_data = json.load(f)
                        if not isinstance(history_data, list):
                            history_data = []
                except json.JSONDecodeError:
                    pass
            
            if story_topic not in history_data:
                history_data.append(story_topic)
                with open("history.json", "w") as f:
                    json.dump(history_data, f, indent=4)
                    
                print('topic already used')
                response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
                config={
                    'response_mime_type': 'application/json',
                    'response_schema': list[Scene],
                }
            )
                
            
            return scenes
            
        except Exception as e:
            if "429" in str(e) or "EXHAUSTED" in str(e):
                print(f"⚠️ Gemini Script Rate Limited! Waiting 35 seconds to reset quota (Attempt {attempt+1}/3)... ⏳")
                time.sleep(35)
            else:
                print(f"⚠️ API structural parsing error: {e}")
                raise e
    return []


def display_scenes(scenes: list):
    """Prints scenes in a readable format"""
    for scene in scenes:
        print(f"\n{'='*50}")
        print(f"SCENE {scene.get('scene', 'Unknown')}")
        print(f"{'='*50}")
        print(f"NARRATION:    {scene.get('narration', '')}")
        print(f"IMAGE PROMPT: {scene.get('image_prompt', '')}")
        print(f"MOTION PROMPT:{scene.get('motion_prompt', '')}")


# ── Run it ────────────────────────────────────────────
if __name__ == "__main__":# ── Run it ────────────────────────────────────────────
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
