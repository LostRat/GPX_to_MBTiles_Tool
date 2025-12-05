"""
GPX to Offline Map Tool - Simplified GUI for Binary Distribution

Author: Ron Ledbury (https://github.com/LostRat)
Email: Ron.Ledbury@gmail.com
License: Apache 2.0
"""

import customtkinter as ctk
from tkinterdnd2 import DND_FILES, TkinterDnD
import os
import sys
import requests
import threading
import tempfile
import json
import yaml
from tkinter import filedialog, messagebox
from pathlib import Path

# Import gpx_processor from the correct location
# When running as script, import from ../src/core
# When running as binary, it will be bundled
try:
    # Try direct import first (for bundled binary)
    import gpx_processor
except ImportError:
    # Fall back to relative import (for running as script)
    sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
    from core import gpx_processor

# --- CONFIGURATION MANAGEMENT ---

APP_NAME = "GPXTool"

def get_config_dir() -> Path:
    """
    Get the directory of the executable or the script.
    This allows for portable configuration files.
    """
    if getattr(sys, 'frozen', False):
        # Running as a bundled executable (e.g., PyInstaller)
        return Path(sys.executable).parent
    else:
        # Running as a script
        return Path(__file__).parent

def get_bundled_file(filename: str) -> Path:
    """Get path to a bundled file, checking _MEIPASS for PyInstaller bundles."""
    if getattr(sys, 'frozen', False):
        # PyInstaller bundles: check _MEIPASS first, then _internal folder
        if hasattr(sys, '_MEIPASS'):
            bundled_path = Path(sys._MEIPASS) / filename
            if bundled_path.exists():
                return bundled_path
        # Fallback: check _internal folder relative to exe
        internal_path = Path(sys.executable).parent / '_internal' / filename
        if internal_path.exists():
            return internal_path
    return Path(__file__).parent / filename

CONFIG_DIR = get_config_dir()
SETTINGS_FILE = CONFIG_DIR / "settings.json"
TILE_SOURCES_FILE = CONFIG_DIR / "tile_sources.json"

def ensure_config_exists():
    """Ensure the configuration directory and default files exist."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    if not SETTINGS_FILE.exists():
        default_settings = {
            "render_server_url": "http://127.0.0.1:8000/render",
            "api_keys": {
                "caltopo": "",
                "thunderforest": ""
            }
        }
        with open(SETTINGS_FILE, "w") as f:
            json.dump(default_settings, f, indent=2)

    if not TILE_SOURCES_FILE.exists():
        # Try to copy from bundled file first (for frozen exe)
        bundled_tile_sources = get_bundled_file("tile_sources.json")
        copied = False
        
        try:
            if bundled_tile_sources.exists():
                import shutil
                shutil.copy2(bundled_tile_sources, TILE_SOURCES_FILE)
                copied = True
        except (FileNotFoundError, IOError, Exception) as e:
            print(f"Could not copy bundled tile_sources.json: {e}")
        
        # If copy failed, create minimal default
        if not copied:
            default_sources = [
                {
                    "id": "openstreetmap",
                    "name": "OpenStreetMap",
                    "url": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
                    "attribution": "Map data: © OpenStreetMap contributors",
                    "minZoom": 1,
                    "maxZoom": 19
                }
            ]
            with open(TILE_SOURCES_FILE, "w") as f:
                json.dump(default_sources, f, indent=2)

def load_settings() -> dict:
    """Load the settings file."""
    ensure_config_exists()
    try:
        with open(SETTINGS_FILE, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"render_server_url": "http://127.0.0.1:8000/render"}

# --- DIALOGS ---

class SourceSelectionDialog(ctk.CTkToplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Select Tile Source")
        self.geometry("400x350")
        self.transient(master)
        self.grab_set()

        self.sources = []
        self.selected_source = ctk.StringVar()
        self.result = None

        try:
            with open(TILE_SOURCES_FILE, "r") as f:
                self.sources = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            messagebox.showerror("Error", f"Could not load {TILE_SOURCES_FILE}: {e}", parent=self)
            self.destroy()
            return

        label = ctk.CTkLabel(self, text="Choose a tile source:", font=ctk.CTkFont(size=16))
        label.pack(padx=20, pady=(20, 10))

        scroll_frame = ctk.CTkScrollableFrame(self, height=200)
        scroll_frame.pack(fill="x", expand=True, padx=15)

        for source in self.sources:
            rb = ctk.CTkRadioButton(scroll_frame, text=source['name'], variable=self.selected_source, value=source['id'])
            rb.pack(padx=20, pady=5, anchor="w")
        
        if self.sources:
            self.selected_source.set(self.sources[0]['id'])

        ok_button = ctk.CTkButton(self, text="OK", command=self.on_ok)
        ok_button.pack(padx=20, pady=10, side="bottom")

    def on_ok(self):
        source_id = self.selected_source.get()
        self.result = next((s for s in self.sources if s["id"] == source_id), None)
        self.destroy()

    def get_selection(self):
        self.wait_window()
        return self.result

# --- WORKER THREAD ---

class DownloaderThread(threading.Thread):
    def __init__(self, card_frame, output_path: str, source_info: dict, api_key: str = None):
        super().__init__()
        self.card = card_frame
        self.output_path = output_path
        self.source_info = source_info
        self.api_key = api_key
        self.pause_event = threading.Event()
        self.cancel_event = threading.Event()
        self.pause_event.set() # Start in the "running" state

    def run(self):
        # --- This runs in the background thread (NO UI HERE) ---
        
        # Insert API key into URL if provided
        if self.api_key and "{API_KEY}" in self.source_info["url"]:
            self.source_info["url"] = self.source_info["url"].replace("{API_KEY}", self.api_key)

        yaml_content = self.card.textbox.get("1.0", "end-1c")
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix=".yaml", encoding='utf-8') as tmp_file:
            tmp_file.write(yaml_content)
            temp_yaml_path = tmp_file.name

        try:
            gpx_processor.download_tiles_to_mbtiles(
                tile_spec_file=temp_yaml_path,
                mbtiles_file=self.output_path,
                source_info=self.source_info,
                progress_callback=self.card.update_progress,
                pause_event=self.pause_event,
                cancel_event=self.cancel_event
            )
        finally:
            os.remove(temp_yaml_path)

# --- UI CARD ---

class CardFrame(ctk.CTkFrame):
    def __init__(self, master, file_path, yaml_content):
        super().__init__(master, corner_radius=10)
        self.file_path = file_path
        self.downloader_thread = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.filename_label = ctk.CTkLabel(self, text=os.path.basename(file_path), font=ctk.CTkFont(size=16, weight="bold"))
        self.filename_label.grid(row=0, column=0, padx=10, pady=(10, 5), sticky="w")

        self.estimation_label = ctk.CTkLabel(self, text="Estimated size: calculating...", font=ctk.CTkFont(size=12), text_color="gray")
        self.estimation_label.grid(row=0, column=1, padx=10, pady=(10, 5), sticky="e")

        self.textbox = ctk.CTkTextbox(self, corner_radius=8)
        self.textbox.insert("1.0", yaml_content)
        self.textbox.grid(row=1, column=0, columnspan=2, padx=10, pady=5, sticky="nsew")

        # --- Main Button Frame ---
        self.main_button_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_button_frame.grid(row=2, column=0, columnspan=2, padx=10, pady=(5, 10), sticky="ew")
        self.main_button_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self.save_yaml_button = ctk.CTkButton(self.main_button_frame, text="Save YAML", command=self.save_yaml)
        self.save_yaml_button.grid(row=0, column=0, padx=5, sticky="ew")

        self.render_button = ctk.CTkButton(self.main_button_frame, text="Render on Server", command=self.render_on_server)
        self.render_button.grid(row=0, column=1, padx=5, sticky="ew")

        self.generate_mbtiles_button = ctk.CTkButton(self.main_button_frame, text="Generate MBTiles", command=self.generate_mbtiles_start)
        self.generate_mbtiles_button.grid(row=0, column=2, padx=5, sticky="ew")

        # --- Download Controls Frame (Initially Hidden) ---
        self.download_controls_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.download_controls_frame.grid_columnconfigure((0, 1), weight=1)
        
        self.pause_resume_button = ctk.CTkButton(self.download_controls_frame, text="Pause", command=self.toggle_pause_resume)
        self.pause_resume_button.grid(row=0, column=0, padx=5, sticky="ew")

        self.cancel_button = ctk.CTkButton(self.download_controls_frame, text="Cancel", command=self.cancel_download, fg_color="red")
        self.cancel_button.grid(row=0, column=1, padx=5, sticky="ew")
        
        self.progress_label = ctk.CTkLabel(self, text="")
        self.progress_bar = ctk.CTkProgressBar(self)

    def toggle_pause_resume(self):
        if self.downloader_thread:
            if self.downloader_thread.pause_event.is_set():
                self.downloader_thread.pause_event.clear()
                self.pause_resume_button.configure(text="Resume")
            else:
                self.downloader_thread.pause_event.set()
                self.pause_resume_button.configure(text="Pause")

    def cancel_download(self):
        if self.downloader_thread:
            self.downloader_thread.cancel_event.set()
            # If paused, we need to unpause it so the thread can exit
            if not self.downloader_thread.pause_event.is_set():
                self.downloader_thread.pause_event.set()

    def update_progress(self, data):
        self.after(0, self._update_gui_progress, data)

    def _update_gui_progress(self, data):
        status = data.get("status")
        if status == "processing":
            self.progress_bar.set(data["current"] / data["total"])
            self.progress_label.configure(text=f"{data.get('message', 'Processing...')} ({data['current']}/{data['total']})")
        elif status == "downloading":
            self.progress_bar.set(data["current"] / data["total"])
            self.progress_label.configure(text=f"Downloading... {data['current']}/{data['total']}")
        elif status == "paused":
            self.progress_label.configure(text="Paused")
        elif status == "resumed":
            self.progress_label.configure(text="Resumed")
        elif status == "complete" or status == "cancelled" or status == "error":
            if status == "complete":
                self.progress_label.configure(text=f"Complete! Downloaded: {data.get('downloaded',0)}, Existing: {data.get('existing',0)}, Failed: {data.get('failed',0)}", text_color="#00D100")
                self.progress_bar.set(1)
            elif status == "cancelled":
                self.progress_label.configure(text="Download Cancelled", text_color="orange")
            else: # error
                self.progress_label.configure(text=f"Error: {data.get('message', 'Unknown error')}", text_color="red")

            self.download_controls_frame.grid_remove()
            self.main_button_frame.grid()
            self.generate_mbtiles_button.configure(state="normal")
            self.downloader_thread = None
        elif status == "download_failed":
            self.progress_bar.set(data["current"] / data["total"])
            self.progress_label.configure(text=data.get('message', 'Download failed'), text_color="#FFAAAA")
        else:
            self.progress_label.configure(text=status.replace("_", " ").capitalize())

    def generate_mbtiles_start(self):
        add_to_existing = messagebox.askyesno(
            "Choose Mode", 
            "Are you adding tiles to an EXISTING MBTiles file?",
            parent=self
        )

        if add_to_existing:
            output_path = filedialog.askopenfilename(
                title="Select MBTiles file to add to",
                filetypes=[("MBTiles files", "*.mbtiles"), ("All files", "*.*")]
            )
        else:
            output_path = filedialog.asksaveasfilename(
                title="Create New MBTiles File",
                defaultextension=".mbtiles",
                filetypes=[("MBTiles files", "*.mbtiles"), ("All files", "*.*")]
            )
        
        if not output_path:
            return

        source_dialog = SourceSelectionDialog(self)
        source_info = source_dialog.get_selection()

        # Workaround for customtkinter transparency bug on dialog close.
        # Use .after() to ensure this runs in the main event loop after the
        # dialog has been fully destroyed and focus has returned.
        def fix_alpha():
            self.master.master.attributes('-alpha', 1.0)
        self.after(50, fix_alpha)

        if not source_info:
            return # User cancelled

        api_key = None
        if source_info.get("requires_key"):
            # Check settings.json for saved API key first
            settings = load_settings()
            source_id = source_info.get("id", "")
            api_keys = settings.get("api_keys", {})
            
            # Try to find API key by source ID (e.g., "caltopo-topo" -> "caltopo")
            for key_name in api_keys:
                if key_name in source_id:
                    api_key = api_keys[key_name]
                    break
            
            # If no saved key, prompt user
            if not api_key:
                dialog = ctk.CTkInputDialog(
                    text=f"Please enter your API key for this source:\n(You can save it in settings.json under 'api_keys')", 
                    title=f"{source_info.get('name')}"
                )
                api_key = dialog.get_input()
                if not api_key:
                    messagebox.showwarning("API Key Required", "API Key is required for this source. Aborting.")
                    return

        self.main_button_frame.grid_remove()
        self.download_controls_frame.grid(row=2, column=0, columnspan=2, padx=10, pady=(5, 10), sticky="ew")
        
        self.progress_label.grid(row=3, column=0, columnspan=2, padx=10, pady=5, sticky="ew")
        self.progress_bar.grid(row=4, column=0, columnspan=2, padx=10, pady=(0, 10), sticky="ew")
        self.progress_bar.set(0)
        self.progress_label.configure(text="Starting...")

        self.downloader_thread = DownloaderThread(self, output_path, source_info, api_key)
        self.downloader_thread.start()

    def save_yaml(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".yaml",
            filetypes=[("YAML files", "*.yaml"), ("All files", "*.*")],
            initialfile=os.path.splitext(os.path.basename(self.file_path))[0] + ".yaml"
        )
        if not file_path:
            return
        try:
            with open(file_path, "w") as f:
                f.write(self.textbox.get("1.0", "end-1c"))
            messagebox.showinfo("Success", f"YAML saved to {file_path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save YAML: {e}")

    def render_on_server(self):
        settings = load_settings()
        server_url = settings.get("render_server_url", "http://127.0.0.1:8000/render")
        yaml_data = self.textbox.get("1.0", "end-1c")
        try:
            response = requests.post(server_url, files={'file': ('temp.yaml', yaml_data)}, timeout=5)
            response.raise_for_status()
            job_info = response.json()
            message = f"Render job started!\nJob ID: {job_info.get('job_id')}\nStatus: {job_info.get('status')}"
            messagebox.showinfo("Success", message)
        except requests.exceptions.RequestException as e:
            messagebox.showerror("Error", f"Failed to connect to render server: {e}")

class HelpDialog(ctk.CTkToplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("How to Use")
        self.geometry("550x450")
        self.transient(master)
        self.grab_set()

        tutorial_text = '''
1. Drag & Drop:
   - Drop a .gpx file into the main window.

2. Set Buffer:
   - Enter a buffer in meters. This creates a corridor around your GPX track.
   - The buffer is scaled by zoom level to save space. A 4000m buffer for driving might become 100m at hiking zoom levels.
   - Max buffer is 4000m.

3. Generate MBTiles:
   - Click 'Generate MBTiles' on the card that appears.
   - You can either create a new file or add tiles to an existing one.

4. Choose Tile Source:
   - Select the map style you want (e.g., OpenStreetMap, USGS Topo).
   - Some sources may require an API key.

5. Download:
   - The app will download all the necessary map tiles. This can take time.

6. View Your Map:
   - Open the final .mbtiles file in a compatible viewer like GPXSee (available on GitHub) to see your GPX track overlaid on your offline map.
'''

        textbox = ctk.CTkTextbox(self, corner_radius=8, width=530, height=380)
        textbox.pack(padx=10, pady=10)
        textbox.insert("1.0", tutorial_text)
        textbox.configure(state="disabled")

        ok_button = ctk.CTkButton(self, text="OK", command=self.destroy)
        ok_button.pack(padx=10, pady=(0, 10))

# --- MAIN APP ---

class GPXToolApp(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        ensure_config_exists() # Ensure config files are in place
        self.title("GPX Processing Tool")
        self.geometry("700x800")
        self.config(bg="#2b2b2b")

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # --- Top Controls ---
        top_frame = ctk.CTkFrame(self, fg_color="transparent")
        top_frame.grid(row=0, column=0, columnspan=2, padx=10, pady=10, sticky="ew")
        top_frame.grid_columnconfigure(0, weight=1)

        self.drop_zone = ctk.CTkLabel(
            top_frame, 
            text="Drag and drop a .gpx file here", 
            fg_color="#444", 
            corner_radius=10, 
            font=ctk.CTkFont(size=20)
        )
        self.drop_zone.grid(row=0, column=0, rowspan=2, padx=(0, 10), sticky="nsew")
        self.drop_zone.drop_target_register(DND_FILES)
        self.drop_zone.dnd_bind('<<Drop>>', self.on_drop)

        # --- Buttons and Inputs Frame ---
        controls_frame = ctk.CTkFrame(top_frame, fg_color="transparent")
        controls_frame.grid(row=0, column=1, sticky="n")

        self.import_button = ctk.CTkButton(controls_frame, text="Import YAML...", command=self.import_yaml_file)
        self.import_button.pack(pady=(0, 5), fill="x")

        self.help_button = ctk.CTkButton(controls_frame, text="Help", command=self.show_help)
        self.help_button.pack(pady=5, fill="x")

        buffer_frame = ctk.CTkFrame(top_frame, fg_color="transparent")
        buffer_frame.grid(row=1, column=1, sticky="s")
        buffer_label = ctk.CTkLabel(buffer_frame, text="Buffer (m):")
        buffer_label.pack(side="left", padx=(5,2))
        self.buffer_entry = ctk.CTkEntry(buffer_frame, width=60)
        self.buffer_entry.insert(0, "150")
        self.buffer_entry.pack(side="left")

        self.scrollable_frame = ctk.CTkScrollableFrame(self, label_text="Processed Files")
        self.scrollable_frame.grid(row=1, column=0, columnspan=2, padx=10, pady=(0, 10), sticky="nsew")

    def show_help(self):
        dialog = HelpDialog(self)
        dialog.wait_window()

    def validate_yaml_structure(self, data: dict) -> bool:
        """Basic validation to check for the expected YAML structure."""
        if not isinstance(data, dict):
            return False
        if "metadata" not in data or "zoom_levels" not in data:
            return False
        if "bbox" not in data["metadata"] or "config" not in data["metadata"]:
            return False
        if not isinstance(data["zoom_levels"], dict):
            return False
        return True

    def import_yaml_file(self):
        file_path = filedialog.askopenfilename(
            title="Select a YAML tile specification file",
            filetypes=[("YAML files", "*.yaml *.yml"), ("All files", "*.*")]
        )
        if not file_path:
            return

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                yaml_content_str = f.read()
                # Use a safe loader
                yaml_data = yaml.safe_load(yaml_content_str)

            if not self.validate_yaml_structure(yaml_data):
                messagebox.showerror("Invalid File", "The selected YAML file does not have the required structure.")
                return
            
            # --- Calculate estimated size for imported file ---
            total_tiles = 0
            if "zoom_levels" in yaml_data:
                for _, z_data in yaml_data["zoom_levels"].items():
                    total_tiles += z_data.get("tile_count", 0)
            
            # Assume an average of 15KB per tile
            estimated_size_kb = total_tiles * 15
            estimated_size_mb = estimated_size_kb / 1024

            self.add_card(file_path, yaml_content_str, estimated_size_mb)

        except yaml.YAMLError as e:
            messagebox.showerror("YAML Error", f"Error parsing YAML file: {e}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read or process file: {e}")

    def on_drop(self, event):
        file_path = event.data.strip('{}')
        if not file_path.lower().endswith('.gpx'):
            messagebox.showerror("Error", "Invalid file type. Please drop a .gpx file.")
            return

        try:
            buffer_str = self.buffer_entry.get()
            buffer_val = int(buffer_str)
            if buffer_val > 4000:
                messagebox.showwarning("Buffer Limit Exceeded", "Buffer cannot be greater than 4000m. Using 4000m instead.")
                buffer_val = 4000
                self.buffer_entry.delete(0, "end")
                self.buffer_entry.insert(0, "4000")

        except (ValueError, TypeError):
            messagebox.showwarning("Invalid Buffer", f"Invalid buffer value '{buffer_str}'. Using default of 150m.")
            buffer_val = 150

        try:
            # Process the GPX file using the refactored logic
            points = gpx_processor.parse_gpx(file_path)
            tile_data = gpx_processor.calculate_tile_coverage(points, buffer_meters=buffer_val)
            yaml_content = gpx_processor.format_tile_spec_as_yaml(tile_data)

            # --- Calculate estimated size ---
            yaml_data = yaml.safe_load(yaml_content)
            total_tiles = 0
            if yaml_data and "zoom_levels" in yaml_data:
                for _, z_data in yaml_data["zoom_levels"].items():
                    total_tiles += z_data.get("tile_count", 0)
            
            # Assume an average of 15KB per tile
            estimated_size_kb = total_tiles * 15
            estimated_size_mb = estimated_size_kb / 1024

            self.add_card(file_path, yaml_content, estimated_size_mb)

        except Exception as e:
            messagebox.showerror("Processing Error", f"Failed to process GPX file: {e}")

    def add_card(self, file_path, yaml_content, estimated_size_mb):
        card = CardFrame(self.scrollable_frame, file_path, yaml_content)
        
        # Update the estimation label
        card.estimation_label.configure(text=f"Est. Size: {estimated_size_mb:.2f} MB ({int(estimated_size_mb/15*1024)} tiles)")

        card.pack(padx=10, pady=10, fill="x", expand=True)

if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    app = GPXToolApp()
    app.mainloop()
