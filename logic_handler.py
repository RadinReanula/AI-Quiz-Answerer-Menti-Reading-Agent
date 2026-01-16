import mss
import pytesseract
from google import genai
from PIL import Image
import threading
import time
import utils

class LogicHandler:
    def __init__(self):
        self.client = None
        self.config = utils.load_config()
        
        # Setup Tesseract
        if utils.setup_tesseract():
            print("Tesseract found.")
        else:
            print("Tesseract not found.")

        self.reconfigure()

    def reconfigure(self):
        self.config = utils.load_config()
        auth_mode = self.config.get("auth_mode", "api_key")
        
        try:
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
            # Try to list models
            # For google-genai, the method is client.models.list()
            # It returns an iterable
            models = self.client.models.list()
            
            # Extract names. 
            # On Vertex: 'publishers/google/models/gemini-1.5-flash'
            # On AI Studio: 'models/gemini-1.5-flash'
            model_names = []
            for m in models:
                # We want just the ID part ideally, or the full name if needed
                # The name attribute usually has the full path
                name = m.name
                if "gemini" in name:
                    # Clean up for display if it's a path
                    if "/" in name:
                        name = name.split("/")[-1]
                    model_names.append(name)
            
            return sorted(model_names) if model_names else ["No gemini models found (Check permissions/region?)"]
        except Exception as e:
            return [f"Error listing models: {e}"]

    def capture_screen(self, bbox=None):
        with mss.mss() as sct:
            if bbox:
                # Capture specific region
                # bbox should be {'top': y, 'left': x, 'width': w, 'height': h}
                sct_img = sct.grab(bbox)
            else:
                # Capture the primary monitor
                monitor = sct.monitors[1] # 0 is all, 1 is primary
                sct_img = sct.grab(monitor)
            
            img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
            return img

    def process_image(self, img):
        try:
            text = pytesseract.image_to_string(img)
            return text.strip()
        except Exception as e:
            return f"Error during OCR: {e}"

    def get_ai_response(self, text):
        if not self.client:
            return "Error: AI Model not configured. Please set API/Vertex in Settings."
        
        if not text:
            return "Error: No text detected in screenshot."

        # Updated prompt as per user request
        prompt = f"this is a screenshot of a quiz. provide me the answer only for the main highligted and bolded question. ignore any other minor tab icons and text items if there're any within the screenshot. Question Text: {text}"
        
        try:
            # Use configured model name, default to 'gemini-1.5-flash-001'
            model_name = self.config.get("model_name", "gemini-1.5-flash-001")
            
            response = self.client.models.generate_content(
                model=model_name, 
                contents=prompt
            )
            return response.text.strip()
        except Exception as e:
            return f"AI Error: {e}"

    def run_image_pipeline(self, img, callback):
        """
        Runs ONLY the OCR -> AI part of the pipeline on a given image.
        """
        def _run():
            callback("status", "Processing Text (OCR)...")
            text = self.process_image(img)
            print(f"OCR Text: {text}")
            
            if not text:
                 callback("result", "No text detected.")
                 return

            callback("status", "Querying AI...")
            answer = self.get_ai_response(text)
            
            callback("result", answer)

        thread = threading.Thread(target=_run)
        thread.start()

    def run_pipeline(self, callback, bbox=None):
        """
        Runs the full pipeline: Capture -> OCR -> AI.
        """
        def _run():
            if bbox:
                callback("status", "Capturing Region...")
            else:
                callback("status", "Capturing Screen...")
                
            img = self.capture_screen(bbox)
            
            # Chain into image pipeline logic (but we are already in a thread here)
            # So just call the logic directly or reuse the code. 
            # Reusing code is better to avoid duplication.
            
            callback("status", "Processing Text (OCR)...")
            text = self.process_image(img)
            print(f"OCR Text: {text}")
            
            if not text:
                 callback("result", "No text detected.")
                 return

            callback("status", "Querying AI...")
            answer = self.get_ai_response(text)
            
            callback("result", answer)

        thread = threading.Thread(target=_run)
        thread.start()
