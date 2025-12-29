import os
import sys
import shutil
import whisper
import imageio_ffmpeg

def setup_ffmpeg():
    """
    Ensures ffmpeg is available in the PATH for Whisper.
    Uses imageio_ffmpeg's binary if system ffmpeg is missing.
    """
    ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
    ffmpeg_dir = os.path.dirname(ffmpeg_path)
    ffmpeg_binary_name = os.path.basename(ffmpeg_path)
    
    # 1. Check if 'ffmpeg' is already in PATH
    if shutil.which("ffmpeg"):
        print(f"System FFmpeg found: {shutil.which('ffmpeg')}")
        return

    # 2. If not, we need to make imageio's ffmpeg available as 'ffmpeg'
    print(f"System FFmpeg not found. Configuring local FFmpeg from: {ffmpeg_path}")
    
    # Create a local bin directory
    local_bin = os.path.join(os.getcwd(), "local_bin")
    if not os.path.exists(local_bin):
        os.makedirs(local_bin)
        
    target_link = os.path.join(local_bin, "ffmpeg")
    
    # Symlink or Copy
    if not os.path.exists(target_link):
        try:
            os.symlink(ffmpeg_path, target_link)
            print("Created symlink for ffmpeg.")
        except OSError:
            # Fallback to copy if symlink fails
            shutil.copy2(ffmpeg_path, target_link)
            print("Copied ffmpeg binary.")
            
    # Add to PATH for this process
    os.environ["PATH"] = local_bin + os.pathsep + os.environ["PATH"]
    # Also add ffprobe just in case
    # (imageio might not expose ffprobe directly in the same way, but usually it's there or not needed by whisper strictly if ffmpeg is enough)

def transcribe_audio(audio_path):
    """
    Transcribes audio using OpenAI Whisper (Local).
    Returns timestamped segments.
    """
    print("Initializing Whisper (this may download the model once)...")
    setup_ffmpeg()
    
    try:
        # Load model (base is a good balance of speed/accuracy)
        # using 'tiny' if speed is critical, 'base' for better English
        model = whisper.load_model("base")
        
        print(f"Transcribing {audio_path} with Whisper...")
        # Enable word timestamps for precision
        result = model.transcribe(audio_path, fp16=False, word_timestamps=True)
        
        segments = []
        for val in result['segments']:
            segment_words = []
            if 'words' in val:
                for w in val['words']:
                    segment_words.append({
                        "word": w['word'].strip(),
                        "start": w['start'],
                        "end": w['end']
                    })
            
            segments.append({
                "start": val['start'],
                "end": val['end'],
                "text": val['text'].strip(),
                "words": segment_words
            })
            
        print(f"Whisper Transcription Complete. {len(segments)} segments.")
        return {
            "text": result['text'],
            "segments": segments
        }
        
    except Exception as e:
        print(f"Whisper Error: {e}")
        print("Falling back to basic transcription...")
        # Fallback to simple if whisper fails (which shouldn't happen if setup is right)
        return _fallback_transcription(audio_path)

def _fallback_transcription(source_path):
    """Original basic logic as last resort"""
    import speech_recognition as sr
    from moviepy import AudioFileClip
    temp_wav = "temp_fallback_sr.wav"
    try:
        audio_clip = AudioFileClip(source_path)
        audio_clip.write_audiofile(temp_wav, codec='pcm_s16le', logger=None)
        recognizer = sr.Recognizer()
        with sr.AudioFile(temp_wav) as source:
            data = recognizer.record(source)
            text = recognizer.recognize_google(data)
            return [{"start": 0, "end": audio_clip.duration, "text": text}]
    except:
        return []
    finally:
        if os.path.exists(temp_wav):
            os.remove(temp_wav)

if __name__ == "__main__":
    pass
