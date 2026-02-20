import customtkinter as ctk
import threading
import webbrowser
import os
import time
import ctypes
from PIL import Image, ImageTk
from logic_handler import LogicHandler
from utils import setup_tesseract, load_config, save_config

# Global hotkey support
try:
    from pynput.keyboard import GlobalHotKeys
    HOTKEYS_AVAILABLE = True
except ImportError:
    HOTKEYS_AVAILABLE = False
    print("pynput not installed — global hotkeys disabled.")

# Fix DPI scaling on Windows — must be called before any tkinter window
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Modern color palette
COLORS = {
    "bg_dark": "#0f0f13",
    "bg_card": "#1a1a24",
    "bg_card_light": "#22223a",
    "accent_green": "#22c55e",
    "accent_green_hover": "#16a34a",
    "accent_red": "#ef4444",
    "accent_red_hover": "#dc2626",
    "accent_blue": "#3b82f6",
    "accent_blue_hover": "#2563eb",
    "accent_purple": "#a855f7",
    "text_primary": "#f1f5f9",
    "text_secondary": "#94a3b8",
    "text_muted": "#64748b",
    "border": "#2d2d44",
    "settings_btn": "#334155",
    "settings_hover": "#475569",
}


class SettingsDialog(ctk.CTkToplevel):
    def __init__(self, parent, logic):
        super().__init__(parent)
        self.title("Settings")
        self.geometry("420x500")
        self.configure(fg_color=COLORS["bg_dark"])
        self.logic = logic
        
        # Ensure it stays on top of parent
        self.attributes("-topmost", True)
        self.lift()
        self.focus_force()
        self.grab_set()
        
        # Auth Mode Switch
        self.mode_label = ctk.CTkLabel(
            self, text="Authentication Mode", 
            font=("Segoe UI", 14, "bold"), text_color=COLORS["text_primary"]
        )
        self.mode_label.pack(pady=(20, 10))
        
        self.mode_var = ctk.StringVar(value="api_key")
        
        self.mode_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.mode_frame.pack(pady=5)
        
        self.radio_api = ctk.CTkRadioButton(
            self.mode_frame, text="AI Studio (API Key)", 
            variable=self.mode_var, value="api_key", command=self.update_fields,
            font=("Segoe UI", 12), text_color=COLORS["text_secondary"],
            fg_color=COLORS["accent_purple"], hover_color=COLORS["accent_blue"]
        )
        self.radio_api.pack(side="left", padx=10)
        self.radio_vertex = ctk.CTkRadioButton(
            self.mode_frame, text="Vertex AI", 
            variable=self.mode_var, value="vertex_ai", command=self.update_fields,
            font=("Segoe UI", 12), text_color=COLORS["text_secondary"],
            fg_color=COLORS["accent_purple"], hover_color=COLORS["accent_blue"]
        )
        self.radio_vertex.pack(side="left", padx=10)
        
        # Fields
        self.fields_frame = ctk.CTkFrame(self, fg_color=COLORS["bg_card"], corner_radius=12)
        self.fields_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # API Key
        self.api_key_label = ctk.CTkLabel(
            self.fields_frame, text="API Key:", 
            font=("Segoe UI", 12), text_color=COLORS["text_secondary"]
        )
        self.api_key_entry = ctk.CTkEntry(
            self.fields_frame, width=280, 
            font=("Segoe UI", 12), corner_radius=8,
            fg_color=COLORS["bg_card_light"], border_color=COLORS["border"]
        )
        
        # Vertex Fields
        self.project_label = ctk.CTkLabel(
            self.fields_frame, text="Google Cloud Project ID:", 
            font=("Segoe UI", 12), text_color=COLORS["text_secondary"]
        )
        self.project_entry = ctk.CTkEntry(
            self.fields_frame, width=280,
            font=("Segoe UI", 12), corner_radius=8,
            fg_color=COLORS["bg_card_light"], border_color=COLORS["border"]
        )
        
        self.location_label = ctk.CTkLabel(
            self.fields_frame, text="Location (e.g. us-central1):", 
            font=("Segoe UI", 12), text_color=COLORS["text_secondary"]
        )
        self.location_entry = ctk.CTkEntry(
            self.fields_frame, width=280,
            font=("Segoe UI", 12), corner_radius=8,
            fg_color=COLORS["bg_card_light"], border_color=COLORS["border"]
        )
        
        # Model Name (Shared)
        self.model_label = ctk.CTkLabel(
            self.fields_frame, text="Model Name:", 
            font=("Segoe UI", 12), text_color=COLORS["text_secondary"]
        )
        
        # ComboBox for Model Selection
        self.model_values = [
            "gemini-2.5-flash", 
            "gemini-2.5-flash-preview-09-2025",
            "gemini-2.0-flash",
            "gemini-2.0-flash-exp",
            "gemini-2.0-flash-lite-preview-02-05",
            "gemini-1.5-flash",
            "gemini-1.5-pro"
        ]
        self.model_combo = ctk.CTkComboBox(
            self.fields_frame, values=self.model_values, width=280,
            font=("Segoe UI", 12), corner_radius=8,
            fg_color=COLORS["bg_card_light"], border_color=COLORS["border"],
            button_color=COLORS["accent_purple"]
        )
        
        self.list_models_btn = ctk.CTkButton(
            self.fields_frame, text="Check Available Models", 
            command=self.check_models, 
            fg_color=COLORS["settings_btn"], hover_color=COLORS["settings_hover"],
            width=200, corner_radius=8, font=("Segoe UI", 12)
        )
        
        # Quiz Language Selector
        self.lang_label = ctk.CTkLabel(
            self.fields_frame, text="Quiz Language:",
            font=("Segoe UI", 12), text_color=COLORS["text_secondary"]
        )
        self.lang_values = [
            "None (General)", "Java", "Python", "C", "C++", "C#",
            "JavaScript", "TypeScript", "HTML/CSS", "SQL", "PHP",
            "Kotlin", "Swift", "Dart", "R", "Ruby", "Go", "Rust",
            "MATLAB", "Assembly", "Other"
        ]
        self.lang_combo = ctk.CTkComboBox(
            self.fields_frame, values=self.lang_values, width=280,
            font=("Segoe UI", 12), corner_radius=8,
            fg_color=COLORS["bg_card_light"], border_color=COLORS["border"],
            button_color=COLORS["accent_purple"]
        )
        
        # Custom language entry (shown when "Other" is selected)
        self.custom_lang_label = ctk.CTkLabel(
            self.fields_frame, text="Custom Language:",
            font=("Segoe UI", 12), text_color=COLORS["text_secondary"]
        )
        self.custom_lang_entry = ctk.CTkEntry(
            self.fields_frame, width=280, placeholder_text="e.g. Haskell, Perl...",
            font=("Segoe UI", 12), corner_radius=8,
            fg_color=COLORS["bg_card_light"], border_color=COLORS["border"]
        )
        self.lang_combo.configure(command=self._on_lang_change)
        
        # Load current config
        config = self.logic.config
        self.mode_var.set(config.get("auth_mode", "api_key"))
        self.api_key_entry.insert(0, config.get("api_key", ""))
        self.project_entry.insert(0, config.get("vertex_project_id", ""))
        self.location_entry.insert(0, config.get("vertex_location", "us-central1"))
        
        # Set Model (Default to gemini-2.5-flash)
        current_model = config.get("model_name", "gemini-2.5-flash")
        self.model_combo.set(current_model)
        
        # Set Language
        current_lang = config.get("quiz_language", "None (General)")
        if current_lang in self.lang_values:
            self.lang_combo.set(current_lang)
        else:
            self.lang_combo.set("Other")
            self.custom_lang_entry.insert(0, current_lang)
        
        self.save_btn = ctk.CTkButton(
            self, text="Save & Close", command=self.save,
            fg_color=COLORS["accent_green"], hover_color=COLORS["accent_green_hover"],
            font=("Segoe UI", 13, "bold"), corner_radius=10, height=38
        )
        self.save_btn.pack(pady=12)
        
        self.update_fields()

    def check_models(self):
        temp_config = {
            "auth_mode": self.mode_var.get(),
            "api_key": self.api_key_entry.get().strip(),
            "vertex_project_id": self.project_entry.get().strip(),
            "vertex_location": self.location_entry.get().strip()
        }
        
        self.logic.update_config(temp_config)
        models = self.logic.list_models()
        
        list_str = "\n".join(models)
        dialog = ctk.CTkToplevel(self)
        dialog.title("Available Models")
        dialog.geometry("340x420")
        dialog.configure(fg_color=COLORS["bg_dark"])
        dialog.attributes("-topmost", True)
        dialog.lift()
        dialog.focus_force()
        dialog.grab_set()
        
        textbox = ctk.CTkTextbox(
            dialog, font=("Segoe UI", 12),
            fg_color=COLORS["bg_card"], corner_radius=10,
            text_color=COLORS["text_primary"]
        )
        textbox.pack(fill="both", expand=True, padx=12, pady=12)
        textbox.insert("0.0", list_str)
        textbox.configure(state="disabled")

    def update_fields(self):
        for widget in self.fields_frame.winfo_children():
            widget.pack_forget()
            
        mode = self.mode_var.get()
        if mode == "api_key":
            self.api_key_label.pack(pady=(12, 0))
            self.api_key_entry.pack(pady=(5, 10))
        else:
            self.project_label.pack(pady=(12, 0))
            self.project_entry.pack(pady=(5, 10))
            self.location_label.pack(pady=(12, 0))
            self.location_entry.pack(pady=(5, 10))
            
        self.model_label.pack(pady=(12, 0))
        self.model_combo.pack(pady=(5, 5))
        self.list_models_btn.pack(pady=(5, 8))
        
        # Language selector (always visible)
        self.lang_label.pack(pady=(8, 0))
        self.lang_combo.pack(pady=(5, 5))
        
        # Show custom entry only when "Other" is selected
        if self.lang_combo.get() == "Other":
            self.custom_lang_label.pack(pady=(4, 0))
            self.custom_lang_entry.pack(pady=(4, 8))
        else:
            self.custom_lang_label.pack_forget()
            self.custom_lang_entry.pack_forget()

    def _on_lang_change(self, value):
        """Show/hide custom language entry based on selection."""
        self.update_fields()

    def save(self):
        # Determine the language value
        lang = self.lang_combo.get()
        if lang == "Other":
            lang = self.custom_lang_entry.get().strip() or "None (General)"
        
        new_config = {
            "auth_mode": self.mode_var.get(),
            "api_key": self.api_key_entry.get().strip(),
            "vertex_project_id": self.project_entry.get().strip(),
            "vertex_location": self.location_entry.get().strip(),
            "model_name": self.model_combo.get().strip() or "gemini-2.5-flash",
            "quiz_language": lang
        }
        if self.logic.update_config(new_config):
            self.destroy()


class AboutDialog(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("About")
        self.geometry("320x420")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["bg_dark"])

        # Ensure it stays on top of parent
        self.attributes("-topmost", True)
        self.lift()
        self.focus_force()
        self.grab_set()
        
        # Load Icon if exists
        self.icon_image = None
        if os.path.exists("app_icon.png"):
            try:
                pil_img = Image.open("app_icon.png")
                self.icon_image = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(90, 90))
            except Exception as e:
                print(f"Failed to load icon: {e}")

        # UI Elements
        if self.icon_image:
            self.icon_label = ctk.CTkLabel(self, text="", image=self.icon_image)
            self.icon_label.pack(pady=(24, 8))
            
        self.title_label = ctk.CTkLabel(
            self, text="Menti Reading Agent", 
            font=("Segoe UI", 20, "bold"), text_color=COLORS["text_primary"]
        )
        self.title_label.pack(pady=5)
        
        self.desc_label = ctk.CTkLabel(
            self, text="A lightweight AI-powered\nquiz reading assistant.", 
            font=("Segoe UI", 12), text_color=COLORS["text_secondary"]
        )
        self.desc_label.pack(pady=5)
        
        self.creator_label = ctk.CTkLabel(
            self, text="Created by: Radin Reanula", 
            font=("Segoe UI", 12, "bold"), text_color=COLORS["text_muted"]
        )
        self.creator_label.pack(pady=(20, 5))
        
        # Links
        self.linkedin_btn = ctk.CTkButton(
            self, text="LinkedIn Profile", 
            fg_color="#0077b5", hover_color="#006097",
            font=("Segoe UI", 12), corner_radius=8, height=34,
            command=lambda: webbrowser.open("https://www.linkedin.com/in/radinreanula")
        )
        self.linkedin_btn.pack(pady=5)
        
        self.github_btn = ctk.CTkButton(
            self, text="GitHub Profile", 
            fg_color="#333", hover_color="#1f1f1f",
            font=("Segoe UI", 12), corner_radius=8, height=34,
            command=lambda: webbrowser.open("https://github.com/RadinReanula")
        )
        self.github_btn.pack(pady=5)
        
        self.close_btn = ctk.CTkButton(
            self, text="Close", command=self.destroy, 
            fg_color=COLORS["settings_btn"], hover_color=COLORS["settings_hover"],
            font=("Segoe UI", 12), corner_radius=8, height=34
        )
        self.close_btn.pack(pady=(16, 12))


class SnipOverlay:
    """Full-screen overlay for region selection using raw tkinter for reliable full-screen coverage."""
    
    def __init__(self, parent, on_complete):
        import tkinter as tk
        
        self.on_complete = on_complete
        self.window = tk.Toplevel(parent)
        
        # Get full screen dimensions
        screen_w = self.window.winfo_screenwidth()
        screen_h = self.window.winfo_screenheight()
        
        # Remove window decorations and cover the entire screen
        self.window.overrideredirect(True)
        self.window.geometry(f"{screen_w}x{screen_h}+0+0")
        self.window.attributes("-topmost", True)
        self.window.attributes("-alpha", 0.3)
        self.window.configure(cursor="cross")
        
        # Raw tkinter Canvas for reliable full-screen coverage
        self.canvas = tk.Canvas(
            self.window, cursor="cross", bg="grey15", 
            highlightthickness=0, width=screen_w, height=screen_h
        )
        self.canvas.pack(fill="both", expand=True)
        
        self.start_x = None
        self.start_y = None
        self.rect_id = None
        
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.window.bind("<Escape>", lambda e: self.destroy())
        
        # Force focus
        self.window.focus_force()
        self.window.lift()

    def on_press(self, event):
        self.start_x = event.x
        self.start_y = event.y
        self.rect_id = self.canvas.create_rectangle(
            self.start_x, self.start_y, self.start_x, self.start_y, 
            outline="red", width=2
        )

    def on_drag(self, event):
        if self.rect_id:
            self.canvas.coords(self.rect_id, self.start_x, self.start_y, event.x, event.y)

    def on_release(self, event):
        if self.start_x is None or self.start_y is None:
            return
            
        x1, y1 = self.start_x, self.start_y
        x2, y2 = event.x, event.y
        
        # Normalize coordinates
        left = min(x1, x2)
        top = min(y1, y2)
        width = abs(x2 - x1)
        height = abs(y2 - y1)
        
        self.destroy()
        
        if width > 5 and height > 5:
            self.on_complete({'top': top, 'left': left, 'width': width, 'height': height})

    def destroy(self):
        self.window.destroy()


class MentiReaderApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Menti Reader")
        self.geometry("380x560") 
        self.configure(fg_color=COLORS["bg_dark"])
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # Set App Icon
        if os.path.exists("app_icon.ico"):
            try:
                self.iconbitmap("app_icon.ico")
            except Exception as e:
                print(f"Failed to set app icon (ico): {e}")
        elif os.path.exists("app_icon.png"):
            try:
                icon_img = Image.open("app_icon.png")
                self.iconphoto(False, ImageTk.PhotoImage(icon_img))
            except Exception as e:
                print(f"Failed to set app icon (png): {e}")

        self.logic = LogicHandler()
        
        # ─── Header Frame ───
        self.header_frame = ctk.CTkFrame(
            self, fg_color=COLORS["bg_card"], corner_radius=12, height=50
        )
        self.header_frame.grid(row=0, column=0, padx=12, pady=(12, 0), sticky="ew")
        self.header_frame.grid_propagate(False)
        
        # App title in header
        self.app_title = ctk.CTkLabel(
            self.header_frame, text="⚡ Menti Reader", 
            font=("Segoe UI", 16, "bold"), text_color=COLORS["text_primary"]
        )
        self.app_title.pack(side="left", padx=14)
        
        # Always on Top toggle
        self.always_on_top_var = ctk.BooleanVar(value=True)
        self.always_on_top_check = ctk.CTkSwitch(
            self.header_frame, 
            text="Pin", 
            variable=self.always_on_top_var,
            command=self.toggle_always_on_top,
            font=("Segoe UI", 11), text_color=COLORS["text_muted"],
            progress_color=COLORS["accent_purple"],
            button_color=COLORS["text_secondary"],
            fg_color=COLORS["border"],
            width=40
        )
        self.always_on_top_check.pack(side="right", padx=(0, 12))
        
        # Header buttons
        self.about_btn = ctk.CTkButton(
            self.header_frame, text="ℹ", width=32, height=32,
            fg_color="transparent", hover_color=COLORS["bg_card_light"],
            font=("Segoe UI", 14), corner_radius=8,
            command=self.open_about
        )
        self.about_btn.pack(side="right", padx=2)
        
        self.settings_btn = ctk.CTkButton(
            self.header_frame, text="⚙", width=32, height=32,
            fg_color="transparent", hover_color=COLORS["bg_card_light"],
            font=("Segoe UI", 14), corner_radius=8,
            command=self.open_settings
        )
        self.settings_btn.pack(side="right", padx=2)
        
        # ─── Capture Buttons Section ───
        self.btn_section_label = ctk.CTkLabel(
            self, text="CAPTURE MODE", 
            font=("Segoe UI", 10, "bold"), text_color=COLORS["text_muted"],
            anchor="w"
        )
        self.btn_section_label.grid(row=1, column=0, padx=18, pady=(14, 4), sticky="w")
        
        self.btn_frame = ctk.CTkFrame(
            self, fg_color=COLORS["bg_card"], corner_radius=12
        )
        self.btn_frame.grid(row=2, column=0, padx=12, pady=(0, 8), sticky="ew")
        self.btn_frame.grid_columnconfigure((0, 1, 2), weight=1)
        
        # BROWSER ONLY — Primary action (green, prominent)
        self.browser_btn = ctk.CTkButton(
            self.btn_frame, 
            text="BROWSER\nONLY", 
            font=("Segoe UI", 12, "bold"), 
            height=58, 
            fg_color=COLORS["accent_green"], 
            hover_color=COLORS["accent_green_hover"],
            corner_radius=10,
            command=self.start_browser_capture
        )
        self.browser_btn.grid(row=0, column=0, padx=(10, 4), pady=10, sticky="ew")
        
        # FULL SCREEN — Secondary
        self.capture_btn = ctk.CTkButton(
            self.btn_frame, 
            text="FULL\nSCREEN", 
            font=("Segoe UI", 12, "bold"), 
            height=58, 
            fg_color=COLORS["accent_red"], 
            hover_color=COLORS["accent_red_hover"],
            corner_radius=10,
            command=self.start_capture
        )
        self.capture_btn.grid(row=0, column=1, padx=4, pady=10, sticky="ew")
        
        # SELECT AREA — Secondary
        self.region_btn = ctk.CTkButton(
            self.btn_frame, 
            text="SELECT\nAREA", 
            font=("Segoe UI", 12, "bold"), 
            height=58, 
            fg_color=COLORS["accent_blue"], 
            hover_color=COLORS["accent_blue_hover"],
            corner_radius=10,
            command=self.start_region_selection
        )
        self.region_btn.grid(row=0, column=2, padx=(4, 10), pady=10, sticky="ew")
        
        # ─── Response Area ───
        self.response_frame = ctk.CTkFrame(
            self, fg_color=COLORS["bg_card"], corner_radius=12
        )
        self.response_frame.grid(row=3, column=0, padx=12, pady=(0, 8), sticky="nsew")
        self.response_frame.grid_rowconfigure(1, weight=1)
        self.response_frame.grid_columnconfigure(0, weight=1)
        
        self.response_header = ctk.CTkFrame(
            self.response_frame, fg_color="transparent"
        )
        self.response_header.grid(row=0, column=0, padx=14, pady=(10, 0), sticky="ew")
        
        self.response_label = ctk.CTkLabel(
            self.response_header, text="AI RESPONSE",
            font=("Segoe UI", 10, "bold"), text_color=COLORS["text_muted"],
            anchor="w"
        )
        self.response_label.pack(side="left")
        
        self.time_label = ctk.CTkLabel(
            self.response_header, text="",
            font=("Segoe UI", 10), text_color=COLORS["text_muted"],
            anchor="e"
        )
        self.time_label.pack(side="right")
        
        # Track timing
        self.capture_start_time = None
        
        self.response_textbox = ctk.CTkTextbox(
            self.response_frame, 
            font=("Segoe UI", 14),
            fg_color=COLORS["bg_card_light"], 
            corner_radius=10,
            text_color=COLORS["text_primary"],
            border_width=1,
            border_color=COLORS["border"]
        )
        self.response_textbox.grid(row=1, column=0, padx=10, pady=(6, 10), sticky="nsew")
        
        # ─── Status Bar ───
        self.status_frame = ctk.CTkFrame(
            self, fg_color=COLORS["bg_card"], corner_radius=10, height=36
        )
        self.status_frame.grid(row=4, column=0, padx=12, pady=(0, 12), sticky="ew")
        self.status_frame.grid_propagate(False)
        
        self.status_dot = ctk.CTkLabel(
            self.status_frame, text="●", 
            font=("Segoe UI", 10), text_color=COLORS["accent_green"],
            width=20
        )
        self.status_dot.pack(side="left", padx=(12, 4))
        
        self.status_label = ctk.CTkLabel(
            self.status_frame, text="Ready", 
            font=("Segoe UI", 11), text_color=COLORS["text_secondary"],
            anchor="w"
        )
        self.status_label.pack(side="left", fill="x", expand=True)
        
        self.toggle_always_on_top()
        
        # Tesseract fallback — disable buttons if not available
        if not self.logic.tesseract_available:
            self._disable_buttons()
            self.update_status("Tesseract OCR not found! Install it to enable capture.")
        else:
            # Show loading status while genai initializes in background
            self.update_status("Loading AI engine...")
            self.logic._init_callback = lambda: self.after(0, self._on_ai_ready)
        
        # Setup global hotkeys
        self._setup_global_hotkeys()

    def _on_ai_ready(self):
        """Called when genai finishes loading in background."""
        if self.logic.client:
            self.update_status("Ready")
        else:
            self.update_status("Please configure API/Vertex in Settings!")

    def toggle_always_on_top(self):
        self.attributes("-topmost", self.always_on_top_var.get())

    def open_settings(self):
        SettingsDialog(self, self.logic)

    def open_about(self):
        AboutDialog(self)

    def update_status(self, text):
        self.status_label.configure(text=text)
        # Update status dot color based on state
        if "error" in text.lower() or "not found" in text.lower() or "no " in text.lower():
            self.status_dot.configure(text_color=COLORS["accent_red"])
        elif "ready" in text.lower() or "done" in text.lower():
            self.status_dot.configure(text_color=COLORS["accent_green"])
        else:
            self.status_dot.configure(text_color=COLORS["accent_blue"])

    def display_result(self, text):
        self.response_textbox.delete("0.0", "end")
        self.response_textbox.insert("0.0", text)

    def _thread_safe_callback(self, step, data):
        """Route callback to main thread for thread-safe UI updates."""
        self.after(0, lambda s=step, d=data: self.pipeline_callback(s, d))

    def pipeline_callback(self, step, data):
        """
        Callback from LogicHandler (always runs on main thread via _thread_safe_callback).
        Steps: 'status', 'partial' (streaming), 'result'.
        """
        if step == 'status':
            self.update_status(data)
        elif step == 'partial':
            # Streaming: update response text progressively
            self.display_result(data)
        elif step == 'result':
            # Calculate and display elapsed time
            if self.capture_start_time:
                elapsed = time.time() - self.capture_start_time
                self.time_label.configure(text=f"\u23f1 {elapsed:.1f}s")
                self.capture_start_time = None
            
            self.update_status("Done")
            self.display_result(data)
            self._enable_buttons()
            
            # Restore window if it was hidden
            self.deiconify()

    def _disable_buttons(self):
        """Disable all capture buttons during processing."""
        self.browser_btn.configure(state="disabled")
        self.capture_btn.configure(state="disabled")
        self.region_btn.configure(state="disabled")

    def _enable_buttons(self):
        """Re-enable all capture buttons."""
        self.browser_btn.configure(state="normal")
        self.capture_btn.configure(state="normal")
        self.region_btn.configure(state="normal")

    def start_browser_capture(self):
        """Browser-only capture: detect browser → capture client area → OCR → AI."""
        self.capture_start_time = time.time()
        self.time_label.configure(text="")
        self._disable_buttons()
        self.update_status("Detecting browser...")
        
        # Hide window to avoid capturing it
        self.withdraw()
        
        # Wait a bit for window to disappear, then capture
        self.after(200, self.perform_browser_capture)

    def perform_browser_capture(self):
        """Execute browser capture pipeline."""
        # Restore window so user sees progress
        self.deiconify()
        
        # Run the browser pipeline in a thread  
        self.logic.run_pipeline(self._thread_safe_callback, mode="browser")

    def start_capture(self):
        self.capture_start_time = time.time()
        self.time_label.configure(text="")
        self._disable_buttons()
        self.update_status("Capturing...")
        
        # Hide window to avoid capturing it
        self.withdraw()
        
        # Wait a bit for window to disappear, then capture and process
        self.after(200, self.perform_capture)

    def perform_capture(self):
        # Capture strictly the screen (blocking but fast)
        try:
            img = self.logic.capture_screen(bbox=None)
        except Exception as e:
            self.deiconify()
            self.update_status(f"Capture Error: {e}")
            self._enable_buttons()
            return

        # Restore window immediately so user sees "Processing..."
        self.deiconify()
        
        # Run the rest of the pipeline in a thread
        self.logic.run_image_pipeline(img, self._thread_safe_callback)
        
    def start_region_selection(self):
        # Hide main window to get out of the way
        self.withdraw()
        
        # Small delay to ensure withdraw happens
        self.after(200, lambda: SnipOverlay(self, self.on_region_selected))
        
    def on_region_selected(self, bbox):
        if bbox:
            self.capture_start_time = time.time()
            self.time_label.configure(text="")
            self._disable_buttons()
            self.logic.run_pipeline(self._thread_safe_callback, bbox=bbox)
            # Window will be restored by callback
        else:
            self.deiconify()

    def _setup_global_hotkeys(self):
        """Register system-wide keyboard shortcuts."""
        if not HOTKEYS_AVAILABLE:
            return
        
        def on_browser():
            self.after(0, self.start_browser_capture)
        
        def on_fullscreen():
            self.after(0, self.start_capture)
        
        def on_area():
            self.after(0, self.start_region_selection)
        
        try:
            self.hotkeys = GlobalHotKeys({
                '<ctrl>+<shift>+b': on_browser,
                '<ctrl>+<shift>+f': on_fullscreen,
                '<ctrl>+<shift>+a': on_area,
            })
            self.hotkeys.daemon = True
            self.hotkeys.start()
            print("Global hotkeys registered: Ctrl+Shift+B/F/A")
        except Exception as e:
            print(f"Could not register global hotkeys: {e}")


if __name__ == "__main__":
    app = MentiReaderApp()
    app.mainloop()
