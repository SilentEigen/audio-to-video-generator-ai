from moviepy import ImageClip, concatenate_videoclips, AudioFileClip, CompositeVideoClip, VideoFileClip, vfx
import os
import math
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import textwrap

def create_storyboard_video(audio_path, storyboard, output_path="output.mp4", max_duration=None, use_subtitles=True):
    """
    Creates video based on Storyboard structure.
    """
    print("Loading audio...")
    audio_clip = AudioFileClip(audio_path)
    
    # Trim Audio if needed
    if max_duration:
        limit = float(max_duration)
        if audio_clip.duration < limit:
            print(f"Warning: Audio duration ({audio_clip.duration:.2f}s) is shorter than requested {limit}s. Using full audio.")
            limit = audio_clip.duration
        else:
            print(f"Trimming audio to {limit}s...")
        
        # Use subclip for safety
        audio_clip = audio_clip.subclipped(0, limit)
    
    clips = []
    print(f"Creating video clips from Storyboard ({len(storyboard['segments'])} segments)...")
    
    # Determine Video Dimensions from first available asset or default
    target_w, target_h = 1920, 1080 
    
    for scene in storyboard['segments']:
        start = scene['start']
        end = scene['end']
        
        # Clip timing
        if max_duration:
            if start >= max_duration:
                continue
            if end > max_duration:
                end = max_duration
        
        duration = end - start
        if duration <= 0.01: 
            continue

        # Check for Video Asset first
        video_path = scene.get('video_path')
        img_path = scene.get('image_path') or scene.get('image_file')
        
        clip = None
        
        if video_path and os.path.exists(video_path):
            print(f"  Scene {scene.get('id', '?')}: Using Video ({duration:.1f}s)")
            try:
                # Load Video Clip
                v_clip = VideoFileClip(video_path)
                
                # Resize to target if needed (simple consistency check)
                # v_clip = v_clip.resized((target_w, target_h)) # Optional: Depending on aspect ratio needs
                
                # Handle Duration
                if v_clip.duration < duration:
                    # Loop if too short
                    v_clip = v_clip.with_effects([vfx.Loop(duration=duration)])
                else:
                    # Trim if too long
                    v_clip = v_clip.subclipped(0, duration)
                
                clip = v_clip
            except Exception as e:
                print(f"  Error loading video {video_path}: {e}. Falling back to image.")
        
        if clip is None and img_path and os.path.exists(img_path):
             print(f"  Scene {scene.get('id', '?')}: Using Image ({duration:.1f}s)")
             clip = ImageClip(img_path).with_duration(duration)
             
        if clip is None:
             print(f"Warning: No valid asset for scene {scene.get('id', '?')}, skipping.")
             continue
             
        clips.append(clip)
            
    if not clips:
        print("Error: No clips generated.")
        return

    # Concatenate
    base_video = concatenate_videoclips(clips, method="compose")
    
    # Sync Audio
    # Safety: Ensure we don't exceed audio duration
    final_duration = base_video.duration
    if audio_clip.duration < final_duration:
        print(f"Adjusting video duration from {final_duration:.2f}s to match audio {audio_clip.duration:.2f}s")
        final_duration = audio_clip.duration
        base_video = base_video.subclipped(0, final_duration)
        
    base_video = base_video.with_audio(audio_clip)

    # SUBTITLES LOGIC
    caption_clips = []
    
    if use_subtitles:
        print("Generating subtitles...")
        w, h = base_video.size
        
        for scene in storyboard['segments']:
            text = scene.get('text', '')
            start = scene['start']
            end = scene['end']
            
            # Adjust timing to match video clips (max_duration)
            if max_duration:
                if start >= max_duration: continue
                if end > max_duration: end = max_duration
                
            duration = end - start
            if duration <= 0.01: continue
            
            # Create subtitle clip
            txt_clip = _create_text_clip(text, duration, start, (w, h), position='bottom')
            caption_clips.append(txt_clip)

    if caption_clips:
        final_video = CompositeVideoClip([base_video] + caption_clips)
        final_video.duration = base_video.duration # Maintain duration
    else:
        final_video = base_video
    
    # Write File
    print(f"Writing video to {output_path}...")
    try:
        final_video.write_videofile(output_path, fps=24, codec="libx264", audio_codec="aac")
        print(f"Video saved to {output_path}")
    except OSError as e:
        print(f"Write error (likely sync): {e}")
        # Last resort fallback: clip slightly more
        safe_duration = final_video.duration - 0.1
        print(f"Retrying with safe duration {safe_duration:.2f}s")
        final_video.subclipped(0, safe_duration).write_videofile(output_path, fps=24, codec="libx264", audio_codec="aac")

def create_video(audio_path, image_paths, output_path="output.mp4", transcript=None, max_duration=None):
    """
    Creates a video from audio and a list of images, with optional subtitles.
    Handles both simple string transcripts and structured timestamped transcripts.
    """
    if not image_paths:
        print("No images to create video from.")
        return

    print("Loading audio...")
    audio_clip = AudioFileClip(audio_path)
    audio_duration = audio_clip.duration
    
    # Apply strict max duration if requested
    if max_duration and max_duration < audio_duration:
        print(f"Limiting video duration to {max_duration} seconds (Audio was {audio_duration:.2f}s).")
        audio_duration = float(max_duration)
        audio_clip = audio_clip.subclipped(0, audio_duration)
        
    print(f"Audio Duration: {audio_duration:.2f} seconds")
    print(f"Number of Images: {len(image_paths)}")
    
    # SIMPLIFIED: Full Duration Logic (Distributed)
    # Stretch images evenly to fit the audio duration (whether full or truncated)
    duration_per_image = audio_duration / len(image_paths)
    print(f"Duration per image: {duration_per_image:.2f}s")
    
    clips = []
    print("Creating video clips...")
    for img_path in image_paths:
        if not os.path.exists(img_path):
             print(f"Warning: Image file not found {img_path}. Skipping.")
             continue
             
        clip = ImageClip(img_path).with_duration(duration_per_image)
        clips.append(clip)
            
    if not clips:
        print("Error: No valid clips created.")
        return
        
    base_video = concatenate_videoclips(clips, method="compose")
    base_video = base_video.with_audio(audio_clip)
    
    final_video = base_video
    
    # Add Captions if transcript is provided
    if transcript:
        print("Generating captions...")
        caption_clips = []
        
        if isinstance(transcript, list) and len(transcript) > 0 and isinstance(transcript[0], dict):
             print("Using timestamped subtitles for better sync.")
             # Pass duration to filter captions
             caption_clips = _generate_caption_clips_from_timestamps(transcript, base_video.size, max_time=audio_duration)
        elif isinstance(transcript, str) and transcript.strip():
             print("Using estimated subtitles (evenly distributed).")
             caption_clips = _generate_caption_clips_estimated(transcript, audio_duration, base_video.size)
             
        if caption_clips:
            # Composite subtitles ON TOP of the base video
            final_video = CompositeVideoClip([base_video] + caption_clips)
            # FORCE FINAL DURATION to avoid any subtitle extending it
            final_video = final_video.with_duration(audio_duration)
    
    print(f"Writing video to {output_path}...")
    final_video.write_videofile(output_path, fps=24, codec='libx264', audio_codec='aac')
    print("Video creation complete.")

def _create_text_clip(text, duration, start_time, video_size, position='bottom'):
    """Helper to create a single text clip image with wrapping."""
    width, height = video_size
    img = Image.new('RGBA', (width, height), (0, 0, 0, 0)) # Transparent
    draw = ImageDraw.Draw(img)
    
    try:
        font = ImageFont.truetype("Arial.ttf", 60) # Bigger font for readability
    except:
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 60)
        except:
             font = ImageFont.load_default() 
    
    # Text Wrapping Logic
    avg_char_width = 30 # Adjusted for size 60
    max_chars = int((width * 0.9) / avg_char_width) # 90% of screen width
    
    lines = textwrap.wrap(text, width=max_chars)
    
    # Calculate total text block height
    line_height = 80 
    total_text_height = len(lines) * line_height
    
    # Position Y
    if position == 'bottom':
        # Bottom third
        y_start = height - total_text_height - 100 
    else:
        # Center
        y_start = (height - total_text_height) / 2
    
    for i, line in enumerate(lines):
        # Calculate center position for each line
        try:
            bbox = draw.textbbox((0, 0), line, font=font)
            text_w = bbox[2] - bbox[0]
            # text_h = bbox[3] - bbox[1]
        except:
             text_w, text_h = draw.textsize(line, font=font)
        
        x = (width - text_w) / 2
        y = y_start + (i * line_height)
        
        # Outline
        outline_color = "black"
        text_color = "yellow"
        
        # Draw outline (thicker)
        for adj in [-3, -2, -1, 0, 1, 2, 3]:
            for adj2 in [-3, -2, -1, 0, 1, 2, 3]:
                draw.text((x+adj, y+adj2), line, font=font, fill=outline_color)
        
        # Draw text
        draw.text((x, y), line, font=font, fill=text_color)
    
    img_np = np.array(img)
    return ImageClip(img_np).with_duration(duration).with_start(start_time)

def _generate_caption_clips_from_timestamps(segments, video_size, max_time=None):
    """Generates clips from structured timestamped data."""
    clips = []
    for seg in segments:
        text = seg.get('text', '')
        start = float(seg.get('start', 0))
        end = float(seg.get('end', 0))
        
        # FILTER: If start is beyond max_time, skip
        if max_time and start > max_time:
            continue
            
        # CLAMP: If end is beyond max_time, clamp it
        if max_time and end > max_time:
            end = max_time
            
        duration = end - start
        
        if duration <= 0 or not text:
            continue
            
        clip = _create_text_clip(text, duration, start, video_size)
        clips.append(clip)
    return clips

def _generate_caption_clips_estimated(text, total_duration, video_size):
    """Old method: evenly distributes text chunks."""
    words = text.split()
    chunk_size = 5
    chunks = [" ".join(words[i:i+chunk_size]) for i in range(0, len(words), chunk_size)]
    
    if not chunks:
        return []
        
    duration_per_chunk = total_duration / len(chunks)
    clips = []
    
    for i, chunk in enumerate(chunks):
        start = i * duration_per_chunk
        clip = _create_text_clip(chunk, duration_per_chunk, start, video_size)
        clips.append(clip)
        
    return clips

if __name__ == "__main__":
    pass
