# Audio to Video AI Generator 🎥

![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Status](https://img.shields.io/badge/Status-Production%20Ready-brightgreen)

Turn any audio file into a compelling video automatically using the power of Google Gemini AI. This tool accepts an audio file (speech, podcast, story), transcribes it, generates a visual storyboard, creates AI images or videos for each scene, and assembles a final MP4 with synchronized subtitles.

## 🚀 Features

-   **Automatic Transcription**: Uses OpenAI Whisper to transcribe audio with word-level timestamps.
-   **AI Storyboard Director**: Uses Gemini 2.0 Flash to analyze text and design visual prompts for each scene.
-   **Dual Generation Modes**:
    -   **Static Images**: High-quality visuals using Imagen 4.0.
    -   **AI Video**: Cinematic clips using Veo 3.0.
-   **Smart Assembly**: Automatically stitches media, subtitles, and audio using MoviePy.
-   **Web Interface**: Simple drag-and-drop UI for easy usage.
-   **CLI Support**: Powerful command-line interface for batch processing.

## 🛠️ Architecture

```mermaid
graph TD
    A[Input Audio .mp3] --> B(Whisper Transcription);
    B --> C{Storyboard Engine};
    C -- Context --> D[Gemini 2.0 Flash];
    D -- Visual Prompts --> C;
    C --> E[Asset Generator];
    E -- "Imagen 4.0 (Images)" --> F[Storage];
    E -- "Veo 3.0 (Video)" --> F;
    F --> G[Video Composer];
    G -- Synced Subtitles --> H[Output Video .mp4];
```

## 📦 Installation

1.  **Clone the Repository**
    ```bash
    git clone https://github.com/your-username/audio-to-video-ai.git
    cd audio-to-video-ai
    ```

2.  **Install Dependencies**
    It is recommended to use a virtual environment.
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    ```

3.  **System Requirements**
    -   **FFmpeg**: Required for media processing.
        -   Mac: `brew install ffmpeg`
        -   Linux: `sudo apt install ffmpeg`
        -   Windows: Download from ffmpeg.org and add to PATH.

## 🔑 Configuration

1.  Create a `.env` file in the root directory.
2.  Add your Google Gemini API Key. (You can provide multiple keys separated by commas to handle rate limits).

    ```env
    GEMINI_API_KEY=your_api_key_here
    ```

## 🏃 Usage

### 1. Web Interface (Recommended)
Launch the user-friendly web UI locally.

```bash
python3 app.py
```
Open [http://127.0.0.1:5001](http://127.0.0.1:5001) in your browser.

### 2. Command Line Interface (CLI)

**Basic Image Mode:**
```bash
python3 main.py --audio input.mp3
```

**Video Mode (Veo 3.0):**
```bash
python3 main.py --audio input.mp3 --video --orientation landscape
```

**Common Options:**
-   `--audio`: Input file path (mp3/wav).
-   `--video`: Use Veo 3.0 for video generation (default is static images).
-   `--duration`: Limit video length (e.g., `--duration 30`).
-   `--orientation`: `landscape` (16:9), `portrait` (9:16), or `square` (1:1).
-   `--no-subtitles`: Clean output without subtitles.
-   `--resume`: Resume from existing `storyboard.json` (saves cost/time).

## 📁 Output
All generated files are saved in the `static/` folder or the root directory.
-   `output_video_v2.mp4`: The final result.
-   `storyboard.json`: The intermediate visual plan (editable).
-   `generated_images_v2/`: Folder containing raw assets.

## 🤝 Contributing
Contributions are welcome! Please open an issue or submit a pull request.

## 📄 License
This project is licensed under the MIT License.
