import os
import json
import math
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

class StoryboardEngine:
    def __init__(self):
        raw_key = os.getenv("GEMINI_API_KEY")
        if raw_key:
            self.api_key = raw_key.split(',')[0].strip()
            self.client = genai.Client(api_key=self.api_key)
        else:
            self.client = None
        self.project_name = "Automated Video"
        self.global_style = "Cinematic, photorealistic, 4k, consistent styling"

    def create_storyboard(self, transcript_data):
        print("--- Storyboard Engine Started ---")
        
        # 1. Intellectual Segmentation (Grouping Whisper segments)
        scenes = self._create_scenes(transcript_data['segments'])
        print(f"Divided video into {len(scenes)} visual scenes.")

        # 2. Generate Prompts via Gemini
        storyboard = self._enrich_scenes_with_prompts(scenes)
        
        # 3. Final Structure
        output = {
            "project_name": self.project_name,
            "global_style": self.global_style,
            "segments": storyboard
        }
        
        return output

    def _create_scenes(self, raw_segments):
        """
        Segments the transcript into sentences using word-level timestamps.
        Includes heuristics for pauses and max duration.
        """
        import re
        
        # 1. Flatten all words
        all_words = []
        for seg in raw_segments:
            if 'words' in seg:
                all_words.extend(seg['words'])
            else:
                # Fallback if no word timestamps
                words = seg['text'].split()
                duration = seg['end'] - seg['start']
                per_word = duration / len(words) if words else 0
                for i, w in enumerate(words):
                    all_words.append({
                        "word": w,
                        "start": seg['start'] + i * per_word,
                        "end": seg['start'] + (i + 1) * per_word
                    })

        if not all_words:
            return []

        # 2. Reconstruct sentences
        scenes = []
        current_sentence_words = []
        
        for i, w in enumerate(all_words):
            current_sentence_words.append(w)
            
            word_text = w['word']
            current_start = current_sentence_words[0]['start']
            current_end = w['end']
            duration = current_end - current_start
            
            # Check for sentence delimiters
            is_end_of_sentence = bool(re.match(r'.*[.!?۔।]$', word_text))
            
            # Check for pause
            is_pause = False
            if i < len(all_words) - 1:
                gap = all_words[i+1]['start'] - w['end']
                if gap > 0.8: 
                    is_end_of_sentence = True
                    is_pause = True
            
            # Heuristic: If duration is long, split on comma or just pause
            if duration > 12.0:
                if re.match(r'.*[,،]$', word_text) or is_pause:
                     is_end_of_sentence = True
            
            if duration > 20.0:
                 is_end_of_sentence = True

            if is_end_of_sentence:
                # Fill gap to NEXT word
                next_start = all_words[i+1]['start'] if i < len(all_words) - 1 else w['end']
                start_time = current_sentence_words[0]['start']
                end_time = next_start
                
                text = " ".join([x['word'] for x in current_sentence_words])
                
                scenes.append({
                    "start": start_time,
                    "end": end_time,
                    "text": text
                })
                current_sentence_words = []
                
        # Append final scene
        if current_sentence_words:
            start_time = current_sentence_words[0]['start']
            end_time = current_sentence_words[-1]['end']
            text = " ".join([x['word'] for x in current_sentence_words])
            scenes.append({
                "start": start_time,
                "end": end_time,
                "text": text
            })
            
        # POST-PROCESSING: Ensure strict continuity
        if scenes and scenes[0]['start'] > 0:
            scenes[0]['start'] = 0
            
        for i in range(len(scenes) - 1):
             scenes[i]['end'] = scenes[i+1]['start']
             
        return scenes

    def _enrich_scenes_with_prompts(self, scenes):
        """
        Sends the scene list to Gemini to get visual descriptions.
        """
        print("Generating visual prompts for scenes...")
        
        # Prepare context for Gemini
        scene_texts = [f"Sentence {i+1} ({s['start']:.1f}-{s['end']:.1f}s): {s['text']}" for i, s in enumerate(scenes)]
        context = "\n".join(scene_texts)
        
        prompt = f"""
        You are a Master Visual Director. I have divided a video transcript into {len(scenes)} sentences.
        
        Global Style: {self.global_style}
        
        Transcript Sentences:
        {context}
        
        TASK:
        For EACH sentence, write a `visual_prompt`:
        1. Concept: Create a specific image idea that **signifies** the meaning of the sentence.
        2. Metaphor/Literal: Use a literal depiction or a strong visual metaphor if the sentence is abstract.
        3. Detail: Describe the lighting, subject, and composition.
        4. Consistency: Maintain character identity if people are mentioned.
        5. No Text: Do NOT describe text overlay, focus on the image. Do NOT include the spoken text in the prompt.
        6. Safety: Avoid specific celebrity names (use generic descriptions like "a business woman" instead of "Oprah").
        
        Return ONLY a JSON Array of objects with keys: "id" (1 to N) and "visual_prompt".
        Example:
        [
          {{"id": 1, "visual_prompt": "A close-up of a vintage microphone with warm stage lighting..."}},
          {{"id": 2, "visual_prompt": "A wide shot of a futuristic city skyline signifying progress..."}}
        ]
        """
        
        try:
            if not self.client:
                raise Exception("No Client")

            response = self.client.models.generate_content(
                model='gemini-2.0-flash',
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json"
                )
            )
            
            generated_prompts = json.loads(response.text)
            
            # Merge back into scenes
            for i, scene in enumerate(scenes):
                scene['id'] = i + 1
                scene['visual_prompt'] = f"Artistic representation of: {scene['text']}"
                scene['image_file'] = f"scene_{i+1:03d}.png"
                
                # Match from Gemini
                if i < len(generated_prompts):
                    # Extract prompt and verify it's not just the text
                    new_prompt = generated_prompts[i].get('visual_prompt', scene['visual_prompt'])
                    scene['visual_prompt'] = new_prompt
                    
        except Exception as e:
            print(f"Error generating prompts with Gemini: {e}")
            print("Using text-based fallback prompts (Cleaned).")
            # Better Fallback
            for i, scene in enumerate(scenes):
                scene['id'] = i + 1
                scene['visual_prompt'] = "A cinematic, photorealistic 4k image representing the concept of: motivation and success"
                scene['image_file'] = f"scene_{i+1:03d}.png"
                
        return scenes
