from google import genai
import os
import json
import time
import math

def extract_image_prompts(text, num_prompts=5):
    """
    Uses Gemini to generate image prompts.
    Falls back to simple text chunking if Gemini hits rate limits.
    
    Args:
        text (str): The transcribed text.
        num_prompts (int): Approximate number of image prompts to generate.
        
    Returns:
        list: A list of string prompts for image generation.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    client = None
    if api_key:
        client = genai.Client(api_key=api_key)
    
    print("Attempting to generate smart prompts with Gemini...")
    
    if client:
        prompt = f"""
        You are a generic visual storyteller for a video.
        Here is the transcript of the video audio:
        "{text}"
        
        Your goal is to generate exactly {num_prompts} high-quality, cinematic image prompts that strictly follow the narrative flow of this text.
        
        Guidelines:
        1. **Relevance**: Each image MUST directly illustrate the specific topic or action mentioned in the corresponding part of the story.
        2. **Storytelling**: The images should form a coherent visual sequence that helps a viewer understand the audio even without sound.
        3. **Detail**: Describe the scene, lighting, style (e.g., "Cinematic, photorealistic, 4k"), and subjects clearly.
        4. **Emotion**: Capture the mood (e.g., exciting, somber, educational).
        
        Return ONLY a raw JSON array of strings. No markdown formatting.
        Example: ["A hyper-realistic close-up of a runner tying their shoelaces on a snowy track, cinematic lighting", "A wide shot of a crowded marathon start line..."]
        """
        
        try:
            response = client.models.generate_content(
                model='gemini-2.0-flash',
                contents=prompt
            )
            
            content = response.text.strip()
            # Clean possible markdown
            if content.startswith("```json"):
                content = content[7:-3]
            elif content.startswith("```"):
                content = content[3:-3]
            
            prompts = json.loads(content)
            if isinstance(prompts, list) and len(prompts) > 0:
                return prompts
                
        except Exception as e:
            print(f"Gemini API Error (likely rate limit): {e}")
            print("Falling back to local text chunking...")

    # Fallback: Simple text chunking
    # Split text into N chunks and use them as prompts
    words = text.split()
    total_words = len(words)
    chunk_size = math.ceil(total_words / num_prompts)
    
    prompts = []
    for i in range(0, total_words, chunk_size):
        chunk = " ".join(words[i : i + chunk_size])
        if chunk:
            # Pollinations works best with descriptive keywords, but raw text works too.
            # Let's prepend "Illustration of" to make it more image-like
            prompts.append(f"Cinematic shot of {chunk[:100]}") # Limit length for URL
            
    # Ensure we have at least 'num_prompts' or truncate
    if len(prompts) > num_prompts:
        prompts = prompts[:num_prompts]
        
    return prompts

if __name__ == "__main__":
    pass
