import os
import argparse
import json
from dotenv import load_dotenv
from audio_transcriber import transcribe_audio
from storyboard_engine import StoryboardEngine
from image_generator import generate_storyboard_images
from video_generator import generate_storyboard_videos
from video_composer import create_storyboard_video

def main():
    # Load environment variables
    load_dotenv()
    
    if not os.getenv("GEMINI_API_KEY"):
        print("Error: GEMINI_API_KEY not found in .env file or environment variables.")
        print("Please add your API key to the .env file.")
        return

    parser = argparse.ArgumentParser(description="Generate video from audio using AI (V2 Storyboard Engine).")
    parser.add_argument("--audio", required=True, help="Path to the input audio file")
    parser.add_argument("--output", default="output_video_v2.mp4", help="Path to the output video file")
    parser.add_argument("--resume", action="store_true", help="Resume from existing storyboard.json")
    parser.add_argument("--duration", type=float, default=None, help="Limit video duration in seconds")
    parser.add_argument("--orientation", choices=["landscape", "portrait", "square"], default="landscape", help="Video aspect ratio")
    parser.add_argument("--video", action="store_true", help="Use AI Video Generation (Veo) instead of Images")
    parser.add_argument("--no-subtitles", action="store_true", help="Disable subtitle generation in the output video")
    
    args = parser.parse_args()
    
    audio_path = args.audio
    
    if not os.path.exists(audio_path):
        print(f"Error: Audio file '{audio_path}' not found.")
        return

    print("--- Starting Storyboard Video Engine (V2) ---")
    
    storyboard = None
    
    # Step 1 & 2: Resume or Start Fresh
    if args.resume and os.path.exists("storyboard.json"):
        print("\n[RESUME] Loading existing storyboard.json...")
        with open("storyboard.json", "r") as f:
            storyboard = json.load(f)
    else:
        # Step 1: Transcribe Audio (Detailed)
        print("\n[1/4] Transcribing Audio...")
        transcript_data = transcribe_audio(audio_path)
        if not transcript_data:
            print("Transcription failed. Exiting.")
            return

        # Slice transcript if duration set
        if args.duration:
            print(f"Limiting transcript to {args.duration}s...")
            filtered_segments = []
            for seg in transcript_data['segments']:
                if seg['start'] < args.duration:
                    if seg['end'] > args.duration:
                        seg['end'] = args.duration
                    filtered_segments.append(seg)
            transcript_data['segments'] = filtered_segments
            
        # Step 2: Create Storyboard (Director)
        print("\n[2/4] Creating Video Storyboard...")
        engine = StoryboardEngine()
        storyboard = engine.create_storyboard(transcript_data)
        
        # Save storyboard for inspection
        with open("storyboard.json", "w") as f:
            json.dump(storyboard, f, indent=2)
        print("Storyboard saved to 'storyboard.json'.")
        
    # Step 3: Generate Assets (Artist)
    print(f"\n[3/4] Generating Assets ({args.orientation})...")
    output_images_dir = "generated_images_v2"
    
    if args.video:
        print(">>> MODE: Video Generation (Veo) enabled.")
        storyboard = generate_storyboard_videos(storyboard, output_images_dir, orientation=args.orientation)
    else:
        print(">>> MODE: Static Image Generation.")
        storyboard = generate_storyboard_images(storyboard, output_images_dir, orientation=args.orientation)
        
    # Step 4: Assemble Video (Editor)
    print("\n[4/4] Assembling Video...")
    create_storyboard_video(audio_path, storyboard, args.output, max_duration=args.duration, use_subtitles=not args.no_subtitles)
    
    print(f"\nSUCCESS! Video saved to {args.output}")

if __name__ == "__main__":
    main()
