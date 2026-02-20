import mss
import pytesseract
from PIL import Image, ImageEnhance
import threading
import time
import utils
from browser_capture import capture_browser_content

MAX_RETRIES = 3

# Lazy-loaded at first use (import takes ~16s)
_genai = None

def _get_genai():
    """Lazy-import google.genai to avoid blocking app startup."""
    global _genai
    if _genai is None:
        from google import genai
        _genai = genai
    return _genai


class LogicHandler:
    def __init__(self):
        self.client = None
        self.config = utils.load_config()
        self.tesseract_available = False
        self._ready = False
        self._init_callback = None
        
        # Setup Tesseract
        if utils.setup_tesseract():
            self.tesseract_available = True
            print("Tesseract found.")
        else:
            print("Tesseract not found.")

        # Configure AI client in background thread to not block UI
        self._init_thread = threading.Thread(target=self._background_init, daemon=True)
        self._init_thread.start()

    def _background_init(self):
        """Initialize genai client in background thread."""
        self.reconfigure()
        self._ready = True
        if self._init_callback:
            self._init_callback()

    def reconfigure(self):
        self.config = utils.load_config()
        auth_mode = self.config.get("auth_mode", "api_key")
        
        try:
            genai = _get_genai()
            
            if auth_mode == "vertex_ai":
                project = self.config.get("vertex_project_id")
                location = self.config.get("vertex_location", "us-central1")
                if project:
                    self.client = genai.Client(vertexai=True, project=project, location=location)
                    print(f"Configured for Vertex AI (Project: {project}, Loc: {location})")
                else:
                    print("Vertex AI selected but Project ID missing.")
                    self.client = None
            else:
                # API Key Mode
                api_key = self.config.get("api_key")
                if api_key:
                    self.client = genai.Client(api_key=api_key)
                    print("Configured for AI Studio (API Key)")
                else:
                    self.client = None
        except Exception as e:
            print(f"Error configuring GenAI: {e}")
            self.client = None

    def update_config(self, new_config):
        """Updates internal config and re-initializes client."""
        current = utils.load_config()
        current.update(new_config)
        utils.save_config(current)
        self.reconfigure()
        return True

    def list_models(self):
        """Lists available models to help with debugging."""
        if not self.client:
            return ["Error: Client not configured"]
        
        try:
            models = self.client.models.list()
            model_names = []
            for m in models:
                name = m.name
                if "gemini" in name:
                    if "/" in name:
                        name = name.split("/")[-1]
                    model_names.append(name)
            
            return sorted(model_names) if model_names else ["No gemini models found (Check permissions/region?)"]
        except Exception as e:
            return [f"Error listing models: {e}"]

    def capture_screen(self, bbox=None):
        with mss.mss() as sct:
            if bbox:
                sct_img = sct.grab(bbox)
            else:
                monitor = sct.monitors[1]
                sct_img = sct.grab(monitor)
            
            img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
            return img

    def preprocess_image(self, img):
        """
        Preprocess image for faster and more accurate OCR:
        - Convert to grayscale (removes color noise)
        - Boost contrast (sharpens text edges)
        - Downscale if too large (speed optimization)
        """
        img = img.convert("L")
        img = ImageEnhance.Contrast(img).enhance(2.0)
        
        # Downscale very large captures for faster OCR
        max_width = 2000
        if img.width > max_width:
            ratio = max_width / img.width
            new_size = (max_width, int(img.height * ratio))
            img = img.resize(new_size, Image.LANCZOS)
        
        return img

    def process_image(self, img):
        """OCR with preprocessing and optimized Tesseract flags."""
        if not self.tesseract_available:
            return "Error: Tesseract OCR is not installed."
        
        try:
            # Preprocess first
            processed = self.preprocess_image(img)
            
            # --oem 1: LSTM-only (faster than default)
            # --psm 6: Uniform block of text (ideal for quiz screenshots)
            text = pytesseract.image_to_string(
                processed, config="--oem 1 --psm 6"
            )
            return text.strip()
        except Exception as e:
            return f"Error during OCR: {e}"

    def _build_prompt(self, text):
        """Build AI prompt with optional language context."""
        quiz_lang = self.config.get("quiz_language", "None (General)")
        
        if quiz_lang and quiz_lang != "None (General)":
            lang_context = f"This quiz is based on {quiz_lang} programming. "
        else:
            lang_context = ""
        
        return f"{lang_context}this is a screenshot of a quiz. provide me the answer only for the main highligted and bolded question. ignore any other minor tab icons and text items if there're any within the screenshot. Question Text: {text}"

    def get_ai_response_stream(self, text, callback):
        """
        Send text to Gemini with streaming response + retry logic.
        Calls callback("partial", text) during streaming, callback("result", text) at end.
        """
        if not self.client:
            callback("result", "Error: AI Model not configured. Please set API/Vertex in Settings.")
            return
        
        if not text:
            callback("result", "Error: No text detected in screenshot.")
            return

        prompt = self._build_prompt(text)
        model_name = self.config.get("model_name", "gemini-2.5-flash")
        
        last_error = None
        for attempt in range(MAX_RETRIES):
            try:
                stream = self.client.models.generate_content_stream(
                    model=model_name,
                    contents=prompt
                )
                
                full_text = ""
                for chunk in stream:
                    if chunk.text:
                        full_text += chunk.text
                        callback("partial", full_text)
                
                callback("result", full_text.strip() if full_text else "No response from AI.")
                return  # Success — exit retry loop
                
            except Exception as e:
                last_error = e
                print(f"AI attempt {attempt + 1}/{MAX_RETRIES} failed: {e}")
                if attempt < MAX_RETRIES - 1:
                    wait = 1 * (attempt + 1)  # 1s, 2s backoff
                    callback("status", f"Retrying AI ({attempt + 2}/{MAX_RETRIES})...")
                    time.sleep(wait)
        
        # All retries exhausted
        callback("result", f"AI Error after {MAX_RETRIES} attempts: {last_error}")

    def run_image_pipeline(self, img, callback):
        """
        Runs ONLY the OCR -> AI part of the pipeline on a given image.
        """
        def _run():
            callback("status", "Processing Text (OCR)...")
            text = self.process_image(img)
            print(f"OCR Text: {text}")
            
            if not text or text.startswith("Error"):
                callback("result", text or "No text detected.")
                return

            callback("status", "Querying AI...")
            self.get_ai_response_stream(text, callback)

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()

    def run_pipeline(self, callback, bbox=None, mode="fullscreen"):
        """
        Runs the full pipeline: Capture -> OCR -> AI.
        mode: 'browser', 'fullscreen', or 'region' (when bbox is provided)
        """
        def _run():
            if mode == "browser":
                callback("status", "Detecting Browser...")
                img = capture_browser_content()
                if img is None:
                    callback("result", "No browser window found. Please open a browser with your quiz.")
                    return
            elif bbox:
                callback("status", "Capturing Region...")
                img = self.capture_screen(bbox)
            else:
                callback("status", "Capturing Screen...")
                img = self.capture_screen(bbox)
            
            # Chain into OCR -> AI pipeline
            callback("status", "Processing Text (OCR)...")
            text = self.process_image(img)
            print(f"OCR Text: {text}")
            
            if not text or text.startswith("Error"):
                callback("result", text or "No text detected.")
                return

            callback("status", "Querying AI...")
            self.get_ai_response_stream(text, callback)

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()
