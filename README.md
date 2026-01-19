# Menti Reading Agent - AI Quiz Answerer 

Messing over sudden hefty quizzes are over. Menti Reading Agent is a fast, lightweight desktop application designed to capture live quiz questions (e.g., from Mentimeter) and provide immediate answers using Google's Gemini AI, only you need is a api key from google ai studio or vertex.

## Features
- **Region Capture (Snipping Tool)**: Select exactly the area of the screen with the question to avoid clutter and improve accuracy.
- **Full Screen Capture**: One-click capture of the primary monitor.
- **OCR Integration**: Uses Tesseract-OCR to read text from images.
- **AI Powered**: Integrates with Google Gemini (via `google-genai` SDK) to answer questions.
- **Flexible Authentication**: Support for both **Google AI Studio (API Key)** and **Vertex AI** (Google Cloud).
- **Model Selection**: Switch between different Gemini models (e.g., `gemini-2.5-flash`, `gemini-1.5-flash`) directly from settings.
- **Always on Top**: Keeps the window visible during quizzes.

## Setup

1.  **Install Tesseract OCR**:
    - Download and install from: [https://github.com/UB-Mannheim/tesseract/wiki](https://github.com/UB-Mannheim/tesseract/wiki)
    - The app tries to auto-detect it. If not found, add it to your System PATH or update `config.json` manually after the first run.

2.  **Install Dependencies**:
    ```powershell
    python -m venv venv
    .\venv\Scripts\activate
    pip install -r requirements.txt

If you are running through powershell and if execution policies in your pc blocked the script activation when you typed ".\venv\Scripts\activate" then before excuting it again type "Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser"
    ```

3.  **Run**:
    ```powershell
    python main.py
    ```

## Configuration

Click the **Settings** button in the top right to configure the app.

### Authentication Modes
1.  **AI Studio (API Key)**:
    - Simplest method.
    - Get a key from [Google AI Studio](https://aistudio.google.com/).
    - Enter it in the "API Key" field.

2.  **Vertex AI**:
    - For Google Cloud users.
    - Requires `gcloud` authentication (ADC) on your machine.
    - Enter your **Project ID** and **Location** (e.g., `us-central1`).

### Model Selection
- Choose your preferred model from the dropdown (e.g., `gemini-2.5-flash` for speed and reasoning, or `gemini-1.5-flash` for stability).
- You can also type a specific model ID if it's not listed.

## Usage
1.  **Open the Quiz**: Have your quiz website (e.g., Mentimeter) ready on screen.
2.  **Select Region** (Recommended):
    - Click **SELECT AREA**.
    - The screen will darken slightly. Click and drag to draw a box around the *question and options*.
    - Release to capture.
3.  **Full Screen**: Alternatively, click **FULL SCREEN** to capture the entire primary monitor.
4.  **Get Answer**: The AI will process the text and display the answer in the text box.

**NOTE:** This is the first version of the app, so it may have some bugs or suggestions. Please report any issues to the [issue tracker](https://github.com/antigravityprojects/menti-reading-agent/issues). And also for now i only have added the support for Google AI models only and i'm expecting to expand support to the OpenAIv and other models in the future. Stay tuned for updates. Wormly welcome any suggestions or feedback.

## License
MIT License
