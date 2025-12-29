from moviepy import AudioFileClip
import whisper
import os
import sys

def analyze():
    audio_path = "audio.mp3"
    if not os.path.exists(audio_path):
        print("audio.mp3 not found")
        return

    # Check Total Duration
    clip = AudioFileClip(audio_path)
    print(f"Total Duration: {clip.duration:.2f} seconds")
    
    # Check Last Speech Segment
    model = whisper.load_model("base")
    result = model.transcribe(audio_path, fp16=False)
    
    segments = result['segments']
    if not segments:
        print("No speech detected.")
        return
        
    last_segment = segments[-1]
    last_end = last_segment['end']
    print(f"Last Speech Ends at: {last_end:.2f} seconds")
    print(f"Content: {last_segment['text']}")
    
    # Recommendation
    if clip.duration > last_end + 10:
        print(f"RECOMMENDATION: Truncate video to {last_end + 5:.2f} seconds.")
    else:
        print("Audio seems full of content.")

if __name__ == "__main__":
    analyze()
