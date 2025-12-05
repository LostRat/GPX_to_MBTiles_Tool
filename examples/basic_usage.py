#!/usr/bin/env python3
"""
Basic usage example for GPXTool Python library
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from core import gpx_processor

def main():
    # Parse GPX file
    gpx_file = "route.gpx"  # Replace with your GPX file
    print(f"Parsing {gpx_file}...")
    points = gpx_processor.parse_gpx(gpx_file)
    print(f"Found {len(points)} points")
    
    # Calculate tile coverage
    print("\nCalculating tile coverage...")
    tile_data = gpx_processor.calculate_tile_coverage(
        points,
        min_zoom=10,
        max_zoom=18,
        buffer_meters=150
    )
    
    # Format as YAML
    yaml_content = gpx_processor.format_tile_spec_as_yaml(tile_data)
    
    # Save YAML
    yaml_file = "tiles.yaml"
    with open(yaml_file, "w", encoding="utf-8") as f:
        f.write(yaml_content)
    print(f"Saved tile specification to {yaml_file}")
    
    # Download tiles
    source_info = {
        "name": "OpenStreetMap",
        "url": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        "minZoom": 1,
        "maxZoom": 19,
        "attribution": "© OpenStreetMap contributors",
    }
    
    output_file = "route.mbtiles"
    print(f"\nDownloading tiles to {output_file}...")
    
    def progress_callback(data):
        status = data.get("status")
        if status == "downloading":
            current = data.get("current", 0)
            total = data.get("total", 1)
            percent = (current / total) * 100
            print(f"\rProgress: {current}/{total} ({percent:.1f}%)", end="", flush=True)
        elif status == "complete":
            print(f"\n✓ Complete! Downloaded: {data.get('downloaded', 0)}, "
                  f"Existing: {data.get('existing', 0)}, Failed: {data.get('failed', 0)}")
    
    gpx_processor.download_tiles_to_mbtiles(
        tile_spec_file=yaml_file,
        mbtiles_file=output_file,
        source_info=source_info,
        progress_callback=progress_callback
    )

if __name__ == "__main__":
    main()
