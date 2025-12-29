
import json
import re

def fix_prompts():
    with open("storyboard.json", "r") as f:
        data = json.load(f)

    # Generic visual fallbacks for abstract concepts
    fallbacks = [
        "A determined person looking at a clock",
        "Close up of an intense eye looking forward",
        "A busy city street time lapse",
        "A person working late at night at a desk",
        "A sunrise over a modern city",
        "A calendar page flipping",
        "A successful business meeting",
        "A person standing on a mountain peak",
        "Abstract representation of time passing",
        "A golden hour landscape"
    ]

    for i, segment in enumerate(data["segments"]):
        prompt = segment["visual_prompt"]
        
        # Remove the prefix
        if "signifying:" in prompt:
            # excessive text is often after "signifying:"
            content = prompt.split("signifying:")[1].strip()
        else:
            content = prompt

        # Check if content is just a copy of the text (approximate check)
        text_content = segment["text"]
        
        # Calculate similarity (simple length/content check)
        # If the prompt content is very similar to the spoken text, it's bad.
        is_bad_prompt = False
        if len(content) > 10 and content in text_content: # Exact substring
            is_bad_prompt = True
        if len(text_content) > 10 and text_content in content:
            is_bad_prompt = True
            
        # Also check for "Oprah" just in case it wasn't fixed globally
        if "Oprah" in content:
            content = content.replace("Oprah", "a successful business woman")

        if is_bad_prompt:
            # Replace with a generic visual that fits the vibe
            new_prompt = fallbacks[i % len(fallbacks)]
            print(f"Fixed Scene {i+1}: '{prompt[:30]}...' -> '{new_prompt}'")
            segment["visual_prompt"] = new_prompt
        else:
            # Just keep the cleaned content (minus the "signifying:" part which is already stripped in image_generator but good to save clean)
            # Actually, let's keep the storyboard "visual_prompt" somewhat descriptive but remove the prefix
            segment["visual_prompt"] = content
            # print(f"Cleaned Scene {i+1}: '{prompt[:30]}...' -> '{content[:30]}...'")

    with open("storyboard.json", "w") as f:
        json.dump(data, f, indent=2)
    print("Storyboard prompts fixed.")

if __name__ == "__main__":
    fix_prompts()
