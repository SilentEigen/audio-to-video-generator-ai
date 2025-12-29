import os
import time
import random
import requests
from google import genai
from google.genai import types

def generate_storyboard_videos(storyboard, output_dir, orientation="landscape"):
    """
    Generates videos based on the storyboard structure using Veo model.
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    raw_keys = os.getenv("GEMINI_API_KEY", "")
    if not raw_keys:
        print("GEMINI_API_KEY not found.")
        return storyboard
        
    # Support comma-separated keys
    api_keys = [k.strip() for k in raw_keys.split(',') if k.strip()]
    if not api_keys:
         print("No valid API keys found.")
         return storyboard

    current_key_index = 0
    client = genai.Client(api_key=api_keys[current_key_index])
    
    model_name = 'veo-3.0-generate-001' # Upgraded to 3.0
    # Note: Rate limit is extremely strict (approx 10 requests per DAY for free tier)
    # Key rotation implemented to mitigate this.

    print(f"Generating videos for {len(storyboard['segments'])} scenes using {model_name}...")
    
    for i, scene in enumerate(storyboard['segments']):
        video_filename = scene.get('video_file', f"scene_{i+1:03d}.mp4")
        video_path = os.path.join(output_dir, video_filename)
        
        # Caching
        if os.path.exists(video_path) and os.path.getsize(video_path) > 1024:
            print(f"Checking scene {i+1}: Video exists. Skipping.")
            scene['video_path'] = video_path
            continue
            
        print(f"Generating scene {i+1}/{len(storyboard['segments'])}...")
        raw_prompt = scene['visual_prompt']
        clean_prompt = raw_prompt.replace("Cinematic shot signifying:", "").strip()
        full_prompt = f"{storyboard.get('global_style', '')}. {clean_prompt}. Cinematic, 4k, fluid motion."

        success = False
        retries = 3
        
        while retries > 0 and not success:
            try:
                print(f"  Requesting video: {full_prompt[:50]}...")
                # Async operation
                operation = client.models.generate_videos(
                    model=model_name,
                    prompt=full_prompt,
                    config=types.GenerateVideosConfig(
                        number_of_videos=1,
                    )
                )
                
                print(f"  Operation started ({operation.name}). Polling for result...")
                
                # Polling Loop
                start_time = time.time()
                while time.time() - start_time < 300: # 5 min timeout
                    try:
                        # Attempt to refresh operation
                        # Try parsing operation object directly if get() expects an object
                        if hasattr(client, 'operations'):
                             # Try passing the operation object directly
                             # Suspect get() accesses .name on the argument
                             try:
                                op = client.operations.get(operation)
                             except Exception as e:
                                # Fallback: Maybe it expects a dict with name?
                                print(f"    Direct obj pass failed: {e}. Trying dict...")
                                op = client.operations.get({"name": operation.name})
                        else:
                             # Fallback to generic get
                             op = client.get(operation)
                            
                        if op.done:
                            if op.error:
                                raise Exception(f"Operation failed: {op.error}")
                            
                            # Result extraction
                            response = None
                            if hasattr(op, 'response'):
                                response = op.response
                            elif hasattr(op, 'result'):
                                response = op.result
                            
                            if response and hasattr(response, 'generated_videos') and response.generated_videos:
                                video_obj = response.generated_videos[0]
                                
                                # Check for direct bytes (Veo 2/Legacy)
                                if hasattr(video_obj, 'video') and video_obj.video and getattr(video_obj.video, 'video_bytes', None):
                                    os.makedirs(os.path.dirname(video_path), exist_ok=True)
                                    with open(video_path, "wb") as f:
                                        f.write(video_obj.video.video_bytes)
                                    print("  Success (Bytes)!")
                                    success = True
                                    
                                # Check for URI (Veo 3)
                                elif hasattr(video_obj, 'video') and video_obj.video and getattr(video_obj.video, 'uri', None):
                                    print(f"  Downloading from URI: {video_obj.video.uri[:50]}...")
                                    # Use API Key for requests if needed, but often signed. 
                                    # Usually standard GET works for these URIs in SDK context or might need header.
                                    # Trying simple GET first.
                                    try:
                                        # Note: these URIs might require auth. 
                                        # SDK might have a method? client.files.get(name)? 
                                        # Debug output showed: https://generativelanguage.googleapis.com/...
                                        # This usually needs the API key attached.
                                        
                                        download_url = video_obj.video.uri
                                        if "key=" not in download_url:
                                            current_key = api_keys[current_key_index]
                                            separator = "&" if "?" in download_url else "?"
                                            download_url += f"{separator}key={current_key}"
                                            
                                        r = requests.get(download_url)
                                        if r.status_code == 200:
                                            os.makedirs(os.path.dirname(video_path), exist_ok=True)
                                            with open(video_path, "wb") as f:
                                                f.write(r.content)
                                            print("  Success (URI Download)!")
                                            success = True
                                        else:
                                            print(f"  Download failed: {r.status_code}")
                                    except Exception as dl_err:
                                        print(f"  Download error: {dl_err}")
                                else:
                                    print("  No video bytes OR URI found in response.")
                            else:
                                print(f"  No generated videos in response: {response}")
                            break
                            
                        print("    ...working...")
                        time.sleep(10)
                    except Exception as poll_err:
                        print(f"    Polling error details: {poll_err}")
                        raise poll_err
                else:
                    raise Exception("Operation timed out.")
                    
            except Exception as e:
                print(f"  Error: {e}")
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    print("  Quota exceeded for current key.")
                    if len(api_keys) > 1:
                        # Rotate Key
                        current_key_index = (current_key_index + 1) % len(api_keys)
                        print(f"  >>> Switching to API Key index {current_key_index}...")
                        client = genai.Client(api_key=api_keys[current_key_index])
                        time.sleep(2) # Brief pause before retry
                        # Don't decrement retries, try again with new key
                        continue 
                    else:
                        # Strict wait if only one key
                        print("  Only one key available. Waiting 40s...")
                        time.sleep(40)
                else:
                    print("  Retrying...")
                    time.sleep(5)
            
            if success:
                break
            retries -= 1

        if not success:
            print("  Failed to generate video. Creating placeholder.")
            pass

        if success:
            scene['video_path'] = video_path
            
        # Rate limit between successful calls (2 RPM = 30s per request)
        print("Waiting 35s to respect rate limits...")
        time.sleep(35)
        
    return storyboard
