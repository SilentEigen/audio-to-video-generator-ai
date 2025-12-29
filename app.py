import os
import subprocess
import threading
import sys
from flask import Flask, render_template, request, jsonify, send_from_directory

app = Flask(__name__)

# Config
UPLOAD_FOLDER = os.getcwd()
GENERATED_FOLDER = os.path.join(os.getcwd(), 'static')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Global state for simple progress tracking (MVP)
generation_status = {
    "state": "idle", # idle, processing, completed, error
    "message": "Ready",
    "log": []
}

def run_generation(audio_filename, duration, orientation="landscape", mode="image", subtitles=True):
    global generation_status
    generation_status["state"] = "processing"
    generation_status["message"] = f"Initializing ({mode.upper()} Mode)..."
    generation_status["log"] = []
    
    try:
        # Command
        output_file = "generated_video.mp4"
        output_path = os.path.join("static", output_file)
        
        # Cleanup previous artifacts to force fresh generation
        if os.path.exists("storyboard.json"):
            os.remove("storyboard.json")
            generation_status["log"].append("Deleted old storyboard.json")
            
        import shutil
        if os.path.exists("generated_images_v2"):
            shutil.rmtree("generated_images_v2")
             generation_status["log"].append("Cleared old images directory")

        # Cleanup previous video
        if os.path.exists(output_path):
            os.remove(output_path)
            
        cmd = [
            sys.executable, "main.py",
            "--audio", audio_filename,
            "--output", output_path,
            "--orientation", orientation
        ]
        
        if mode == "video":
            cmd.append("--video")

        if not subtitles:
            cmd.append("--no-subtitles")
        
        if duration:
            cmd.extend(["--duration", str(duration)])
            
        generation_status["log"].append(f"Executing: {' '.join(cmd)}")
        
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )
        
        # Read logs in real-time
        for line in iter(process.stdout.readline, ''):
            line = line.strip()
            if line:
                generation_status["log"].append(line)
                # Heuristic status updates
                if "Transcribing" in line: generation_status["message"] = "Transcribing Audio..."
                if "Creating Video Storyboard" in line: generation_status["message"] = "Designing Storyboard..."
                if "Generating Assets" in line: generation_status["message"] = "Generating AI Assets..."
                if "Assembling Video" in line: generation_status["message"] = "Assembling Final Video..."
        
        process.wait()
        
        if process.returncode == 0:
            generation_status["state"] = "completed"
            generation_status["message"] = "Video Generated Successfully!"
            generation_status["video_url"] = f"/static/{output_file}"
        else:
            generation_status["state"] = "error"
            generation_status["message"] = "Generation Failed. Check logs."
            
    except Exception as e:
        generation_status["state"] = "error"
        generation_status["message"] = f"Server Error: {str(e)}"
        generation_status["log"].append(str(e))

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'audio' not in request.files:
        return jsonify({"error": "No file part"}), 400
        
    file = request.files['audio']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
        
    duration = request.form.get('duration')
    orientation = request.form.get('orientation', 'landscape')
    mode = request.form.get('mode', 'image')
    subtitles = request.form.get('subtitles', 'true').lower() == 'true'
    
    # Save file
    filename = "uploaded_audio.mp3"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    
    # Start generation in background thread
    thread = threading.Thread(target=run_generation, args=(filename, duration, orientation, mode, subtitles))
    thread.start()
    
    return jsonify({"message": "Upload successful, starting generation..."})

@app.route('/status')
def get_status():
    return jsonify(generation_status)

if __name__ == '__main__':
    print("Starting Web Interface on http://127.0.0.1:5001")
    app.run(debug=True, port=5001)
