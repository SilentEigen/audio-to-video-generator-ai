import os
import time
# import google.generativeai as genai # Deprecated
from PIL import Image
import io
import random

def generate_storyboard_images(storyboard, output_dir, orientation="landscape"):
    """
    Generates images based on the storyboard structure.
    Args:
        storyboard (dict): The storyboard dictionary containing 'segments'.
        output_dir (str): Directory to save images.
        orientation (str): 'landscape' (1920x1080), 'portrait' (1080x1920), 'square' (1080x1080).
    Returns:
        dict: Updated storyboard with verified image paths.
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    # Dimensions based on orientation
    if orientation == "portrait":
        width, height = 1080, 1920
    elif orientation == "square":
        width, height = 1080, 1080
    else: # landscape
        width, height = 1920, 1080
        
    raw_key = os.getenv("GEMINI_API_KEY")
    # client = None
    if raw_key:
         # Initialize the new GenAI client
         from google import genai
         from google.genai import types
         api_key = raw_key.split(',')[0].strip()
         client = genai.Client(api_key=api_key)
    else:
         client = None
    
    print(f"Generating images for {len(storyboard['segments'])} scenes...")
    
    for i, scene in enumerate(storyboard['segments']):
        image_filename = scene.get('image_file', f"scene_{i+1:03d}.png")
        image_path = os.path.join(output_dir, image_filename)
        
        # Caching: Skip if exists AND is valid (size > 1KB)
        if os.path.exists(image_path) and os.path.getsize(image_path) > 1024:
            print(f"Checking scene {i+1}: Image exists. Skipping generation.")
            scene['image_path'] = image_path
            continue
            
        print(f"Generating scene {i+1}/{len(storyboard['segments'])}...")
        # Clean up the visual prompt
        raw_prompt = scene['visual_prompt']
        # Remove "Cinematic shot signifying:" and similar artifacts
        clean_prompt = raw_prompt.replace("Cinematic shot signifying:", "").replace("signifying:", "").strip()
        
        # Heuristic: If prompt looks like a quote (starts with " or contains mostly text from speach), try to neutralize it
        # But `fix_prompts.py` should handle the bulk of this. Here we just add safety.
        
        # Combine global style with scene prompt
        full_prompt = f"{storyboard.get('global_style', '')}. {clean_prompt} . Hyper-realistic, no text, no captions, no watermark."
        
        success = False
        if client:
           try:
               print(f"Requesting image for: {full_prompt[:50]}...")
               response = client.models.generate_images(
                    #model='imagen-4.0-fast-generate-001',
                    #model="gemini-3-pro-image",
                    model="imagen-4.0-fast-generate-001",
                    prompt=full_prompt,
                    config=types.GenerateImagesConfig(
                        number_of_images=1,
                        aspect_ratio= '1:1' if orientation == 'square' else ('9:16' if orientation == 'portrait' else '16:9')
                    )
                )
               if response.generated_images:
                    image_bytes = response.generated_images[0].image.image_bytes
                    image = Image.open(io.BytesIO(image_bytes))
                    # Resize if strictly needed, but Imagen usually respects aspect ratio
                    image = image.resize((width, height), Image.LANCZOS)
                    image.save(image_path)
                    success = True
                    print("  Success!")
               else:
                    print("  Failed: No images returned.")
           except Exception as e:
               print(f"  Failed with error: {e}")
               pass

        if not success:
            print(" Failed. Creating placeholder.")
            _create_simple_placeholder(image_path, i, scene['visual_prompt'], width, height)

        scene['image_path'] = image_path
        print("Waiting 7s to respect rate limits...")
        time.sleep(7) 
        
    return storyboard

def _create_simple_placeholder(path, index, prompt, width=1920, height=1080):
    try:
        from PIL import ImageDraw, ImageFont
        color = (random.randint(50, 200), random.randint(50, 200), random.randint(50, 200))
        img = Image.new('RGB', (width, height), color=color)
        d = ImageDraw.Draw(img)
        font = ImageFont.load_default()
        text = f"Scene {index+1}\n{prompt[:50]}..."
        d.text((100, 500), text, fill=(255, 255, 255), font=font)
        img.save(path)
    except Exception as e:
        print(f"Error creating placeholder: {e}")


def _create_placeholder(output_dir, index, prompt, path_list):
    """Creates a colorful placeholder with text overlay."""
    try:
        from PIL import ImageDraw, ImageFont
        color = (random.randint(50, 200), random.randint(50, 200), random.randint(50, 200))
        img = Image.new('RGB', (1920, 1080), color=color)
        d = ImageDraw.Draw(img)
        
        # Add text
        # Add text
        font = ImageFont.load_default()
             
        text = f"Image {index+1}\n{prompt[:50]}..."
        d.text((100, 500), text, fill=(255, 255, 255), font=font)
        
        # Save as standard name to keep sequence clean
        image_path = os.path.join(output_dir, f"image_{index}.png")
        img.save(image_path)
        path_list.append(image_path)
    except Exception as e:
        print(f"Error creating placeholder: {e}")
