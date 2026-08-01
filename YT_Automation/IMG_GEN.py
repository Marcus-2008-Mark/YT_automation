import requests
import json
import time
import os
from dotenv import load_dotenv

load_dotenv()


def making_images(img):
    os.makedirs("output/image", exist_ok=True)

    # Load API key from environment
    POLLINATIONS_API_KEY = os.getenv("POLLINATIONS_API_KEY", "")
    if not POLLINATIONS_API_KEY:
        print("⚠️  Warning: POLLINATIONS_API_KEY not set in .env")

    # Read scenes from JSON
    with open("Scenes.json", "r") as file:
        scenes = json.load(file)

    for scene in scenes:
        scene_number = scene['scene']
        image_prompt = scene['image_prompt']
        
        print(f'\n📍 Generating image for scene {scene_number}')
        print(f"   Prompt: {image_prompt}")
        
        # Build URL and headers
        api_url = "https://image.pollinations.ai/prompt/" + image_prompt
        headers = {"Authorization": f"Bearer {POLLINATIONS_API_KEY}"} if POLLINATIONS_API_KEY else {}
        
        max_retries = 10
        attempt = 0
        success = False
        
        while attempt < max_retries and not success:
            attempt += 1
            
            try:
                # Use GET, not POST
                response = requests.get(api_url, headers=headers, timeout=30)
                
                # Handle different status codes
                if response.status_code == 503:
                    # Model is loading
                    try:
                        wait_time = response.json().get("estimated_time", 20)
                    except:
                        wait_time = 20
                    print(f"   ⏳ Model loading... waiting {wait_time}s (attempt {attempt}/{max_retries})")
                    time.sleep(wait_time)
                    continue
                
                elif response.status_code == 429:
                    # Rate limited
                    print(f"   ⏳ Rate limited... waiting 40s (attempt {attempt}/{max_retries})")
                    time.sleep(40)
                    continue
                
                elif response.status_code == 401:
                    print(f"   ❌ Authentication failed - check your API key")
                    break
                
                elif response.status_code == 200:
                    # Success! Save the image
                    filename = f'output/image/scene_{scene_number}.png'
                    with open(filename, "wb") as img:
                        img.write(response.content)
                    print(f"   ✅ Image saved: {filename}")
                    success = True
                    time.sleep(5)  # Rate limiting
                
                else:
                    # Other error
                    print(f"   ❌ Error {response.status_code}: {response.text[:100]}")
                    break
            
            except requests.Timeout:
                print(f"   ❌ Request timeout (attempt {attempt}/{max_retries})")
                time.sleep(10)
            except requests.RequestException as e:
                print(f"   ❌ Network error: {e} (attempt {attempt}/{max_retries})")
                time.sleep(10)
            except Exception as e:
                print(f"   ❌ Unexpected error: {e}")
                break
        
        if not success:
            print(f"   ❌ Scene {scene_number} failed after {max_retries} attempts")

    print("\n✅ All images processed! 🔥🚀")
if __name__ == "__main__":
    print("running.....")
    making_images(img=True)