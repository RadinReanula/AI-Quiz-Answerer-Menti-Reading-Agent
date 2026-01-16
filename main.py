import customtkinter as ctk
import threading
import webbrowser
import os
from PIL import Image, ImageTk
from logic_handler import LogicHandler
from utils import setup_tesseract, load_config, save_config

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class SettingsDialog(ctk.CTkToplevel):
    def __init__(self, parent, logic):
        super().__init__(parent)
        self.title("Settings")
        self.geometry("400x350")
        self.logic = logic
        
        # Ensure it stays on top of parent
        self.attributes("-topmost", True)
        self.lift()
        self.focus_force()
        self.grab_set()
        
        # Auth Mode Switch
        self.mode_label = ctk.CTkLabel(self, text="Authentication Mode:", font=("Arial", 14, "bold"))
        self.mode_label.pack(pady=10)
        
        self.mode_var = ctk.StringVar(value="api_key")
        
        self.mode_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.mode_frame.pack(pady=5)
        
        self.radio_api = ctk.CTkRadioButton(self.mode_frame, text="AI Studio (API Key)", variable=self.mode_var, value="api_key", command=self.update_fields)
        self.radio_api.pack(side="left", padx=10)
        self.radio_vertex = ctk.CTkRadioButton(self.mode_frame, text="Vertex AI", variable=self.mode_var, value="vertex_ai", command=self.update_fields)
        self.radio_vertex.pack(side="left", padx=10)
        
        # Fields
        self.fields_frame = ctk.CTkFrame(self)
        self.fields_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # API Key
        self.api_key_label = ctk.CTkLabel(self.fields_frame, text="API Key:")
        self.api_key_entry = ctk.CTkEntry(self.fields_frame, width=250)
        
        # Vertex Fields
        self.project_label = ctk.CTkLabel(self.fields_frame, text="Google Cloud Project ID:")
        self.project_entry = ctk.CTkEntry(self.fields_frame, width=250)
        
        self.location_label = ctk.CTkLabel(self.fields_frame, text="Location (e.g. us-central1):")
        self.location_entry = ctk.CTkEntry(self.fields_frame, width=250)
        
        # Model Name (Shared)
        self.model_label = ctk.CTkLabel(self.fields_frame, text="Model Name:")
        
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
        self.model_combo = ctk.CTkComboBox(self.fields_frame, values=self.model_values, width=250)
        
        self.list_models_btn = ctk.CTkButton(self.fields_frame, text="Check Available Models", command=self.check_models, fg_color="gray", width=200)
        
        # Load current config
        config = self.logic.config
        self.mode_var.set(config.get("auth_mode", "api_key"))
        self.api_key_entry.insert(0, config.get("api_key", ""))
        self.project_entry.insert(0, config.get("vertex_project_id", ""))
        self.location_entry.insert(0, config.get("vertex_location", "us-central1"))
        
        # Set Model (Default to gemini-2.5-flash)
        current_model = config.get("model_name", "gemini-2.5-flash")
        self.model_combo.set(current_model)
        
        self.save_btn = ctk.CTkButton(self, text="Save & Close", command=self.save)
        self.save_btn.pack(pady=10)
        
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
        dialog.geometry("300x400")
        dialog.attributes("-topmost", True)
        dialog.lift()
        dialog.focus_force()
        dialog.grab_set()
        
        textbox = ctk.CTkTextbox(dialog)
        textbox.pack(fill="both", expand=True, padx=10, pady=10)
        textbox.insert("0.0", list_str)
        textbox.configure(state="disabled")

    def update_fields(self):
        for widget in self.fields_frame.winfo_children():
            widget.pack_forget()
            
        mode = self.mode_var.get()
        if mode == "api_key":
            self.api_key_label.pack(pady=(10, 0))
            self.api_key_entry.pack(pady=(5, 10))
        else:
            self.project_label.pack(pady=(10, 0))
            self.project_entry.pack(pady=(5, 10))
            self.location_label.pack(pady=(10, 0))
            self.location_entry.pack(pady=(5, 10))
            
        self.model_label.pack(pady=(10, 0))
        self.model_combo.pack(pady=(5, 5))
        self.list_models_btn.pack(pady=(5, 10))

    def save(self):
        new_config = {
            "auth_mode": self.mode_var.get(),
            "api_key": self.api_key_entry.get().strip(),
            "vertex_project_id": self.project_entry.get().strip(),
            "vertex_location": self.location_entry.get().strip(),
            "model_name": self.model_combo.get().strip() or "gemini-2.5-flash"
        }
        if self.logic.update_config(new_config):
            self.destroy()

class AboutDialog(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("About")
        self.geometry("300x400")
        self.resizable(False, False)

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
                self.icon_image = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(100, 100))
            except Exception as e:
                print(f"Failed to load icon: {e}")

        # UI Elements
        if self.icon_image:
            self.icon_label = ctk.CTkLabel(self, text="", image=self.icon_image)
            self.icon_label.pack(pady=(20, 10))
            
        self.title_label = ctk.CTkLabel(self, text="Menti Reading Agent", font=("Arial", 18, "bold"))
        self.title_label.pack(pady=5)
        
        self.desc_label = ctk.CTkLabel(self, text="A lightweight AI-powered\nquiz reading assistant.", font=("Arial", 12))
        self.desc_label.pack(pady=5)
        
        self.creator_label = ctk.CTkLabel(self, text="Created by: Radin Reanula", font=("Arial", 12, "bold"))
        self.creator_label.pack(pady=(20, 5))
        
        # Links
        self.linkedin_btn = ctk.CTkButton(
            self, text="LinkedIn Profile", fg_color="#0077b5", hover_color="#006097",
            command=lambda: webbrowser.open("https://www.linkedin.com/in/radinreanula")
        )
        self.linkedin_btn.pack(pady=5)
        
        self.github_btn = ctk.CTkButton(
            self, text="GitHub Profile", fg_color="#333", hover_color="#1f1f1f",
            command=lambda: webbrowser.open("https://github.com/RadinReanula")
        )
        self.github_btn.pack(pady=5)
        
        self.close_btn = ctk.CTkButton(self, text="Close", command=self.destroy, fg_color="gray")
        self.close_btn.pack(pady=(20, 10))

class SnipOverlay(ctk.CTkToplevel):
    def __init__(self, parent, on_complete):
        super().__init__(parent)
        self.on_complete = on_complete
        
        # Full screen, transparent, topmost
        self.attributes("-fullscreen", True)
        self.attributes("-alpha", 0.5) 
        self.attributes("-topmost", True)
        self.config(cursor="cross")
        
        # Canvas for drawing
        self.canvas = ctk.CTkCanvas(self, cursor="cross", bg="grey15", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        
        self.start_x = None
        self.start_y = None
        self.rect_id = None
        
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.bind("<Escape>", lambda e: self.destroy())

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
            # bbox for mss: (top, left, width, height) is weird in mss
            # mss expects: {'top': t, 'left': l, 'width': w, 'height': h}
            self.on_complete({'top': top, 'left': left, 'width': width, 'height': height})

class MentiReaderApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Menti Reader")
        self.geometry("350x500") 
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Set App Icon
        # On Windows, iconbitmap is required for the title bar icon
        if os.path.exists("app_icon.ico"):
            try:
                self.iconbitmap("app_icon.ico")
            except Exception as e:
                print(f"Failed to set app icon (ico): {e}")
        elif os.path.exists("app_icon.png"):
             # Fallback for non-Windows or if ico missing
            try:
                icon_img = Image.open("app_icon.png")
                self.iconphoto(False, ImageTk.PhotoImage(icon_img))
            except Exception as e:
                print(f"Failed to set app icon (png): {e}")

        self.logic = LogicHandler()
        
        # Top Frame for controls
        self.top_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.top_frame.grid(row=0, column=0, padx=10, pady=(10, 0), sticky="ew")
        
        self.always_on_top_var = ctk.BooleanVar(value=True)
        self.always_on_top_check = ctk.CTkCheckBox(
            self.top_frame, 
            text="Always on Top", 
            variable=self.always_on_top_var,
            command=self.toggle_always_on_top
        )
        self.always_on_top_check.pack(side="left")
        
        # Right side buttons frame
        self.top_btn_frame = ctk.CTkFrame(self.top_frame, fg_color="transparent")
        self.top_btn_frame.pack(side="right")
        
        # Swapped order: Pack About first (RIGHTMOST), then Settings (LEFT OF ABOUT)
        self.about_btn = ctk.CTkButton(
            self.top_btn_frame, 
            text="About", 
            width=50, 
            fg_color="#555", 
            hover_color="#333",
            command=self.open_about
        )
        self.about_btn.pack(side="right", padx=5)
        
        self.settings_btn = ctk.CTkButton(
            self.top_btn_frame, 
            text="Settings", 
            width=60, 
            command=self.open_settings
        )
        self.settings_btn.pack(side="right", padx=0)
        
        # Buttons Frame
        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.grid(row=1, column=0, padx=20, pady=20, sticky="ew")
        self.btn_frame.grid_columnconfigure((0, 1), weight=1)
        
        # Capture Button
        self.capture_btn = ctk.CTkButton(
            self.btn_frame, 
            text="FULL SCREEN", 
            font=("Arial", 16, "bold"), 
            height=50, 
            fg_color="#E04F5F", 
            hover_color="#C03947",
            command=self.start_capture
        )
        self.capture_btn.grid(row=0, column=0, padx=(0, 5), sticky="ew")
        
        # Region Button
        self.region_btn = ctk.CTkButton(
            self.btn_frame, 
            text="SELECT AREA", 
            font=("Arial", 16, "bold"), 
            height=50, 
            fg_color="#3B8ED0", 
            hover_color="#1F6AA5",
            command=self.start_region_selection
        )
        self.region_btn.grid(row=0, column=1, padx=(5, 0), sticky="ew")
        
        # Response Area
        self.response_textbox = ctk.CTkTextbox(self, font=("Arial", 16))
        self.response_textbox.grid(row=2, column=0, padx=10, pady=(0, 10), sticky="nsew")
        
        self.status_label = ctk.CTkLabel(self, text="Ready", text_color="gray")
        self.status_label.grid(row=3, column=0, pady=5)
        
        self.toggle_always_on_top()
        
        # Check configuration
        if not self.logic.client:
            self.update_status("Please configure API/Vertex in Settings!")

    def toggle_always_on_top(self):
        self.attributes("-topmost", self.always_on_top_var.get())

    def open_settings(self):
        SettingsDialog(self, self.logic)

    def open_about(self):
        AboutDialog(self)

    def update_status(self, text):
        self.status_label.configure(text=text)

    def display_result(self, text):
        self.response_textbox.delete("0.0", "end")
        self.response_textbox.insert("0.0", text)

    def pipeline_callback(self, step, data):
        """
        Callback from LogicHandler.
        Step can be 'status' or 'result'.
        """
        if step == 'status':
            self.update_status(data)
        elif step == 'result':
            self.update_status("Done")
            self.display_result(data)
            self.capture_btn.configure(state="normal")
            self.region_btn.configure(state="normal")
            
            # Restore window if it was hidden
            self.deiconify()

    def start_capture(self):
        self.capture_btn.configure(state="disabled")
        self.region_btn.configure(state="disabled")
        self.status_label.configure(text="Capturing...")
        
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
            self.capture_btn.configure(state="normal")
            self.region_btn.configure(state="normal")
            return

        # Restore window immediately so user sees "Processing..."
        self.deiconify()
        
        # Run the rest of the pipeline in a thread
        self.logic.run_image_pipeline(img, self.pipeline_callback)
        
    def start_region_selection(self):
        # Hide main window to get out of the way
        self.withdraw()
        
        # Small delay to ensure withdraw happens
        self.after(200, lambda: SnipOverlay(self, self.on_region_selected))
        
    def on_region_selected(self, bbox):
        if bbox:
            self.capture_btn.configure(state="disabled")
            self.region_btn.configure(state="disabled")
            self.logic.run_pipeline(self.pipeline_callback, bbox=bbox)
            # Window will be restored by callback
        else:
            self.deiconify()

if __name__ == "__main__":
    app = MentiReaderApp()
    app.mainloop()
