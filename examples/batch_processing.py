#!/usr/bin/env python3
"""
Batch processing example - process multiple GPX files
"""
import sys
from pathlib import Path
import glob

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from core import gpx_processor

def process_gpx_file(gpx_file: str, source_info: dict, buffer_meters: int = 150):
    """Process a single GPX file"""
    print(f"\n{'='*60}")
    print(f"Processing: {gpx_file}")
    print(f"{'='*60}")
    
    try:
        # Parse GPX
        points = gpx_processor.parse_gpx(gpx_file)
        print(f"✓ Parsed {len(points)} points")
        
        # Calculate coverage
        tile_data = gpx_processor.calculate_tile_coverage(
            points,
            min_zoom=10,
            max_zoom=18,
            buffer_meters=buffer_meters
        )
        
        # Save YAML
        yaml_file = Path(gpx_file).stem + ".yaml"
        yaml_content = gpx_processor.format_tile_spec_as_yaml(tile_data)
        with open(yaml_file, "w", encoding="utf-8") as f:
            f.write(yaml_content)
        print(f"✓ Saved specification to {yaml_file}")
        
        # Download tiles
        output_file = Path(gpx_file).stem + ".mbtiles"
        print(f"✓ Downloading tiles to {output_file}...")
        
        gpx_processor.download_tiles_to_mbtiles(
            tile_spec_file=yaml_file,
            mbtiles_file=output_file,
            source_info=source_info,
            progress_callback=lambda data: print(".", end="", flush=True) if data.get("status") == "downloading" else None
        )
        
        print(f"\n✓ Complete: {output_file}")
        return True
        
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def main():
    # Find all GPX files in current directory
    gpx_files = glob.glob("*.gpx")
    
    if not gpx_files:
        print("No GPX files found in current directory")
        return
    
    print(f"Found {len(gpx_files)} GPX files")
    
    # Configure tile source
    source_info = {
        "name": "OpenStreetMap",
        "url": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        "minZoom": 1,
        "maxZoom": 19,
        "attribution": "© OpenStreetMap contributors",
    }
    
    # Process each file
    successful = 0
    failed = 0
    
    for gpx_file in gpx_files:
        if process_gpx_file(gpx_file, source_info):
            successful += 1
        else:
            failed += 1
    
    # Summary
    print(f"\n{'='*60}")
    print(f"Batch Processing Complete")
    print(f"{'='*60}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")

if __name__ == "__main__":
    main()
