import os
import json
import shutil
import pytesseract
from tkinter import filedialog
import sys

CONFIG_FILE = "config.json"

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_config(config):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=4)

def get_tesseract_cmd():
    config = load_config()
    tesseract_cmd = config.get("tesseract_cmd")
    
    if tesseract_cmd and os.path.exists(tesseract_cmd):
        return tesseract_cmd
    
    # Try to find it in PATH
    tesseract_path = shutil.which("tesseract")
    if tesseract_path:
        return tesseract_path
    
    # Common default locations on Windows
    common_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        r"C:\Users\User\AppData\Local\Tesseract-OCR\tesseract.exe" # Example user path
    ]
    
    for path in common_paths:
        if os.path.exists(path):
            return path
            
    return None

def setup_tesseract():
    cmd = get_tesseract_cmd()
    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd
        return True
    return False
