#!/usr/bin/env python3
"""
GPXTool CLI - Command-line interface for GPX to MBTiles conversion

Author: Ron Ledbury (https://github.com/LostRat)
Email: Ron.Ledbury@gmail.com
License: Apache 2.0
"""
import argparse
import threading
import time
import sys
import json
from pathlib import Path

# Import from core module
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from core import gpx_processor

# Platform-specific keyboard input
try:
    import msvcrt
    def get_char():
        if msvcrt.kbhit():
            return msvcrt.getch().decode('utf-8')
        return None
except ImportError:
    import tty, termios
    def get_char():
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(sys.stdin.fileno())
            ch = sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        return ch

def keyboard_listener(pause_event, cancel_event):
    """A thread to listen for keyboard input to pause/resume/cancel."""
    while not cancel_event.is_set():
        char = get_char()
        if char:
            if char.lower() == 'p':
                if pause_event.is_set():
                    pause_event.clear()
                    print("\n[PAUSED] Press 'p' to resume, 'c' to cancel.")
                else:
                    pause_event.set()
                    print("\n[RESUMED]")
            elif char.lower() == 'c':
                print("\n[CANCELLED] Exiting...")
                cancel_event.set()
                # Un-pause to allow the main thread to exit
                if not pause_event.is_set():
                    pause_event.set()
                break
        time.sleep(0.1)

def console_progress_callback(data):
    """A callback function to display progress in the console."""
    status = data.get("status")
    if status == "processing":
        total = data.get("total", 1)
        current = data.get("current", 0)
        percent = (current / total) * 100
        sys.stdout.write(f"\rProcessing: {current}/{total} ({percent:.1f}%)")
        sys.stdout.flush()
    elif status == "downloading":
        total = data.get("total", 1)
        current = data.get("current", 0)
        percent = (current / total) * 100
        sys.stdout.write(f"\rDownloading: {current}/{total} ({percent:.1f}%)")
        sys.stdout.flush()
    elif status == "complete":
        downloaded = data.get('downloaded', 0)
        existing = data.get('existing', 0)
        failed = data.get('failed', 0)
        print(f"\nDownload complete! Downloaded: {downloaded}, Existing: {existing}, Failed: {failed}")
    elif status == "cancelled":
        print("\nDownload was cancelled.")
    elif status == "error":
        print(f"\nAn error occurred: {data.get('message')}")

def load_tile_sources(config_path: str = None):
    """Load tile sources from JSON file."""
    if config_path is None:
        # Try to find tile_sources.json in common locations
        search_paths = [
            Path(__file__).parent.parent.parent / "binary" / "config" / "tile_sources.json",
            Path("tile_sources.json"),
            Path("config/tile_sources.json"),
        ]
        for path in search_paths:
            if path.exists():
                config_path = str(path)
                break
    
    if config_path is None:
        print("Error: Could not find tile_sources.json")
        sys.exit(1)
    
    try:
        with open(config_path, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Error loading tile sources: {e}")
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(
        description="GPXTool CLI - Convert GPX routes to offline MBTiles maps",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process GPX file and download tiles
  %(prog)s route.gpx --source-id openstreetmap --output route.mbtiles
  
  # Use custom buffer and zoom levels
  %(prog)s route.gpx --source-id usgs-topo --buffer 500 --min-zoom 12 --max-zoom 16
  
  # Download from YAML spec
  %(prog)s --yaml tiles.yaml --source-id openstreetmap --output map.mbtiles
  
  # List available tile sources
  %(prog)s --list-sources
        """
    )
    
    # Input options
    input_group = parser.add_mutually_exclusive_group(required=False)
    input_group.add_argument("gpx_file", nargs="?", help="Input GPX file")
    input_group.add_argument("--yaml", help="Input YAML tile specification file")
    input_group.add_argument("--list-sources", action="store_true", help="List available tile sources and exit")
    
    # Tile source options
    parser.add_argument("--source-id", help="ID of the tile source from tile_sources.json")
    parser.add_argument("--api-key", help="API key for the tile source, if required")
    parser.add_argument("--sources-config", help="Path to tile_sources.json file")
    
    # Output options
    parser.add_argument("--output", "-o", help="Output MBTiles file path")
    parser.add_argument("--save-yaml", help="Save tile specification to YAML file")
    
    # GPX processing options
    parser.add_argument("--buffer", type=int, default=150, help="Buffer in meters around route (default: 150, max: 4000)")
    parser.add_argument("--min-zoom", type=int, default=10, help="Minimum zoom level (default: 10)")
    parser.add_argument("--max-zoom", type=int, default=20, help="Maximum zoom level (default: 20)")
    parser.add_argument("--metatile-size", type=int, default=8, help="Metatile size (default: 8)")
    
    args = parser.parse_args()
    
    # Load tile sources
    sources = load_tile_sources(args.sources_config)
    
    # List sources and exit
    if args.list_sources:
        print("\nAvailable Tile Sources:")
        print("-" * 60)
        for source in sources:
            print(f"\nID: {source['id']}")
            print(f"Name: {source['name']}")
            print(f"Zoom: {source.get('minZoom', 0)}-{source.get('maxZoom', 22)}")
            if source.get('requires_key'):
                print("Requires API Key: Yes")
            print(f"URL: {source['url']}")
        print()
        return
    
    # Validate required arguments
    if not args.gpx_file and not args.yaml:
        parser.error("Either gpx_file or --yaml is required")
    
    if not args.source_id:
        parser.error("--source-id is required")
    
    # Find tile source
    source_info = next((s for s in sources if s["id"] == args.source_id), None)
    if not source_info:
        print(f"Error: Source with ID '{args.source_id}' not found.")
        print(f"Use --list-sources to see available sources.")
        sys.exit(1)
    
    # Check API key
    if source_info.get("requires_key") and not args.api_key:
        print(f"Error: The source '{source_info['name']}' requires an API key (--api-key).")
        sys.exit(1)
    
    if args.api_key and "{API_KEY}" in source_info["url"]:
        source_info["url"] = source_info["url"].replace("{API_KEY}", args.api_key)
    
    # Process GPX or use YAML
    if args.gpx_file:
        print(f"Processing GPX file: {args.gpx_file}")
        print(f"Buffer: {args.buffer}m, Zoom: {args.min_zoom}-{args.max_zoom}")
        
        try:
            points = gpx_processor.parse_gpx(args.gpx_file)
            print(f"Parsed {len(points)} points from GPX file")
            
            tile_data = gpx_processor.calculate_tile_coverage(
                points,
                min_zoom=args.min_zoom,
                max_zoom=args.max_zoom,
                metatile_size=args.metatile_size,
                buffer_meters=args.buffer
            )
            
            yaml_content = gpx_processor.format_tile_spec_as_yaml(tile_data)
            
            # Save YAML if requested
            if args.save_yaml:
                with open(args.save_yaml, "w", encoding="utf-8") as f:
                    f.write(yaml_content)
                print(f"Saved tile specification to: {args.save_yaml}")
            
            # Create temporary YAML file for download
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix=".yaml", encoding='utf-8') as tmp_file:
                tmp_file.write(yaml_content)
                yaml_path = tmp_file.name
                
        except Exception as e:
            print(f"Error processing GPX file: {e}")
            sys.exit(1)
    else:
        yaml_path = args.yaml
        print(f"Using YAML specification: {yaml_path}")
    
    # Determine output path
    if args.output:
        output_path = args.output
    elif args.gpx_file:
        output_path = f"{Path(args.gpx_file).stem}_{args.source_id}.mbtiles"
    else:
        output_path = f"{Path(yaml_path).stem}_{args.source_id}.mbtiles"
    
    print(f"Output file: {output_path}")
    print(f"Tile source: {source_info['name']}")
    print()
    
    # Setup threading events for pause/cancel
    pause_event = threading.Event()
    cancel_event = threading.Event()
    pause_event.set()  # Start in running state
    
    # Start keyboard listener
    listener_thread = threading.Thread(target=keyboard_listener, args=(pause_event, cancel_event))
    listener_thread.daemon = True
    listener_thread.start()
    
    print("Starting download. Press 'p' to pause/resume, 'c' to cancel.")
    print()
    
    # Start download
    try:
        gpx_processor.download_tiles_to_mbtiles(
            tile_spec_file=yaml_path,
            mbtiles_file=output_path,
            source_info=source_info,
            progress_callback=console_progress_callback,
            pause_event=pause_event,
            cancel_event=cancel_event,
        )
    finally:
        # Cleanup temporary file if created
        if args.gpx_file and yaml_path:
            try:
                Path(yaml_path).unlink()
            except:
                pass
    
    # Stop listener thread
    if not cancel_event.is_set():
        cancel_event.set()
    listener_thread.join()

if __name__ == "__main__":
    main()
