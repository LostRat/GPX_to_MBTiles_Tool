#!/usr/bin/env python3
"""
GPX to Offline Map Tool - Core Processing Module

Author: Ron Ledbury (https://github.com/LostRat)
Email: Ron.Ledbury@gmail.com
License: Apache 2.0

This module provides core functionality for:
- Parsing GPX files
- Calculating tile coverage with zoom-scaled buffers
- Downloading tiles from various sources
- Generating MBTiles files for offline use
"""

import math
import json
import yaml
import gpxpy
import csv
import sqlite3
import requests
import threading
from pathlib import Path
from typing import List, Tuple, Set, Callable, Any, Dict

# --- Constants ---
MAX_BUFFER_METERS = 4000

# This file contains the core logic from generate_03.py, refactored to be used by other scripts.

def latlon_to_tile(lat: float, lon: float, zoom: int) -> Tuple[int, int]:
    """Convert lat/lon to tile coordinates"""
    lat_rad = math.radians(lat)
    n = 2.0**zoom
    x = int((lon + 180.0) / 360.0 * n)
    y = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    return (x, y)

def tile_to_metatile(x: int, y: int, metatile_size: int = 8) -> Tuple[int, int]:
    """Convert tile coordinates to metatile (aligned to multiples of metatile_size)"""
    return (
        (x // metatile_size) * metatile_size,
        (y // metatile_size) * metatile_size,
    )

def get_metatiles_in_radius(
    center_x: int, center_y: int, radius: int, metatile_size: int = 8
) -> Set[Tuple[int, int]]:
    """Get all metatiles within radius of center tile"""
    metatiles = set()
    for dx in range(-radius, radius + 1):
        for dy in range(-radius, radius + 1):
            tile_x = center_x + dx
            tile_y = center_y + dy
            meta = tile_to_metatile(tile_x, tile_y, metatile_size)
            metatiles.add(meta)
    return metatiles

def parse_gpx(filepath: str) -> List[Tuple[float, float]]:
    """Parse GPX file and return list of (lat, lon) tuples"""
    with open(filepath, "r") as f:
        gpx = gpxpy.parse(f)
    points = []
    for track in gpx.tracks:
        for segment in track.segments:
            for point in segment.points:
                points.append((point.latitude, point.longitude))
    return points

def tile_to_latlon(x: int, y: int, zoom: int) -> Tuple[float, float]:
    """Convert tile coordinates to lat/lon"""
    n = 2.0**zoom
    lon_deg = x / n * 360.0 - 180.0
    lat_rad = math.atan(math.sinh(math.pi * (1 - 2 * y / n)))
    lat_deg = math.degrees(lat_rad)
    return (lat_deg, lon_deg)

def get_tile_radius_for_buffer(lat: float, zoom: int, buffer_meters: int) -> int:
    """Calculate the tile radius needed to cover a buffer in meters at a given latitude and zoom."""
    if buffer_meters == 0:
        return 0
    # Meters per pixel at a given latitude and zoom level
    # See: https://wiki.openstreetmap.org/wiki/Zoom_levels
    meters_per_pixel = (156543.03 * math.cos(math.radians(lat))) / (2**zoom)
    pixels_in_buffer = buffer_meters / meters_per_pixel
    # Assuming standard 256x256 pixel tiles
    tiles_in_buffer = pixels_in_buffer / 256
    return math.ceil(tiles_in_buffer)

def generate_zoom_buffer_config(
    max_buffer_meters: int,
    min_zoom: int,
    max_zoom: int,
    max_zoom_for_buffer: int = 14,
    min_buffer_at_max_zoom: int = 50,
) -> Dict[int, int]:
    """
    Generates a dictionary of buffer sizes for each zoom level, scaling down from the max buffer.
    """
    config = {}
    if max_buffer_meters == 0:
        for zoom in range(min_zoom, max_zoom + 1):
            config[zoom] = 0
        return config

    # Zooms at or below max_zoom_for_buffer get the max buffer
    for zoom in range(min_zoom, max_zoom_for_buffer + 1):
        if zoom <= max_zoom:
            config[zoom] = max_buffer_meters

    # Linearly scale the buffer for zooms above max_zoom_for_buffer
    if max_zoom > max_zoom_for_buffer:
        zoom_range = max_zoom - max_zoom_for_buffer
        buffer_range = max_buffer_meters - min_buffer_at_max_zoom
        
        for zoom in range(max_zoom_for_buffer + 1, max_zoom + 1):
            scale_factor = (zoom - max_zoom_for_buffer) / zoom_range
            buffer = max_buffer_meters - (buffer_range * scale_factor)
            config[zoom] = max(min_buffer_at_max_zoom, int(buffer))
            
    return config

def calculate_tile_coverage(
    points: List[Tuple[float, float]],
    min_zoom: int = 10,
    max_zoom: int = 20,
    metatile_size: int = 8,
    buffer_meters: int = 150,
    max_zoom_for_buffer: int = 14,
) -> dict:
    """Calculate metatiles needed for a route using a zoom-scaled buffer."""
    if buffer_meters > MAX_BUFFER_METERS:
        raise ValueError(f"Buffer ({buffer_meters}m) exceeds the maximum allowed limit of {MAX_BUFFER_METERS}m.")
    if not points:
        return {}

    buffer_config = generate_zoom_buffer_config(
        max_buffer_meters=buffer_meters,
        min_zoom=min_zoom,
        max_zoom=max_zoom,
        max_zoom_for_buffer=max_zoom_for_buffer
    )

    metatiles_by_zoom = {}
    union_bbox = {"min_lat": 90, "max_lat": -90, "min_lon": 180, "max_lon": -180}

    for zoom in range(min_zoom, max_zoom + 1):
        metatiles = set()
        zoom_buffer_meters = buffer_config.get(zoom, 0)

        for lat, lon in points:
            tile_x, tile_y = latlon_to_tile(lat, lon, zoom)
            
            # The radius is now calculated per point based on the zoom-specific buffer
            tile_radius = get_tile_radius_for_buffer(lat, zoom, zoom_buffer_meters)
            
            # Get metatiles in the calculated radius around the point
            metatiles.update(get_metatiles_in_radius(tile_x, tile_y, tile_radius, metatile_size))

        if not metatiles:
            continue

        # To calculate the bounding box, we need to find the corners of all metatiles
        min_meta_x, min_meta_y = float('inf'), float('inf')
        max_meta_x, max_meta_y = float('-inf'), float('-inf')
        for mx, my in metatiles:
            min_meta_x = min(min_meta_x, mx)
            min_meta_y = min(min_meta_y, my)
            max_meta_x = max(max_meta_x, mx)
            max_meta_y = max(max_meta_y, my)
        
        # Top-left corner of the top-left metatile
        top_left_lat, top_left_lon = tile_to_latlon(min_meta_x, min_meta_y, zoom)
        # Bottom-right corner of the bottom-right metatile
        bottom_right_lat, bottom_right_lon = tile_to_latlon(max_meta_x + metatile_size, max_meta_y + metatile_size, zoom)

        union_bbox["min_lat"] = min(union_bbox["min_lat"], bottom_right_lat)
        union_bbox["max_lat"] = max(union_bbox["max_lat"], top_left_lat)
        union_bbox["min_lon"] = min(union_bbox["min_lon"], top_left_lon)
        union_bbox["max_lon"] = max(union_bbox["max_lon"], bottom_right_lon)

        metatiles_by_zoom[zoom] = sorted(list(metatiles))

    return {
        "bbox": union_bbox,
        "metatiles_by_zoom": metatiles_by_zoom,
        "point_count": len(points),
        "config": {
            "min_zoom": min_zoom, "max_zoom": max_zoom,
            "metatile_size": metatile_size, 
            "buffer_meters": buffer_meters,
            "buffer_config": buffer_config
        },
    }

def format_tile_spec_as_yaml(data: dict) -> str:
    """Formats the tile specification data into a YAML string."""
    output = {
        "metadata": {
            "bbox": data["bbox"],
            "point_count": data["point_count"],
            "config": data["config"],
        },
        "zoom_levels": {},
    }
    metatile_size = data["config"]["metatile_size"]
    for zoom, metatiles in data["metatiles_by_zoom"].items():
        metatiles_as_lists = [list(mt) for mt in metatiles]
        output["zoom_levels"][f"z{zoom}"] = {
            "zoom": zoom,
            "metatile_count": len(metatiles),
            "tile_count": len(metatiles) * (metatile_size**2),
            "metatiles": metatiles_as_lists,
        }
    return yaml.dump(output, default_flow_style=False, sort_keys=False)

# --- MBTiles Generation Logic (from tiles_to_mbtiles_02.py) ---

def create_mbtiles(db_path: str, metadata: dict):
    """Create or open MBTiles database"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS metadata (name TEXT, value TEXT, PRIMARY KEY (name))")
    cursor.execute("CREATE TABLE IF NOT EXISTS tiles (zoom_level INTEGER, tile_column INTEGER, tile_row INTEGER, tile_data BLOB, PRIMARY KEY (zoom_level, tile_column, tile_row))")
    cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS tile_index on tiles (zoom_level, tile_column, tile_row)")
    for key, value in metadata.items():
        cursor.execute("INSERT OR REPLACE INTO metadata (name, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    return conn

def download_tile(url_template: str, zoom: int, x: int, y: int) -> tuple[int, int, int, bytes, int]:
    """Download a single tile, returning status code"""
    url = url_template.format(z=zoom, x=x, y=y)
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return (zoom, x, y, response.content, response.status_code)
        else:
            return (zoom, x, y, None, response.status_code)
    except requests.exceptions.RequestException:
        return (zoom, x, y, None, -1)

def flip_y(zoom: int, y: int) -> int:
    """Convert TMS y coordinate (MBTiles uses TMS)"""
    return (2**zoom - 1) - y

def expand_tile_block(base_x: int, base_y: int, size: int = 8):
    """Expand a block of tiles from a base tile coordinate"""
    tiles = []
    for dx in range(size):
        for dy in range(size):
            tiles.append((base_x + dx, base_y + dy))
    return tiles

def download_tiles_to_mbtiles(
    tile_spec_file: str,
    mbtiles_file: str,
    source_info: dict,
    progress_callback: Callable[[Dict[str, Any]], None] = None,
    pause_event: threading.Event = None,
    cancel_event: threading.Event = None,
):
    """Download tiles and save to MBTiles, with progress reporting for GUIs."""
    def report_progress(**kwargs):
        if progress_callback:
            progress_callback(kwargs)

    try:
        url_template = source_info["url"]
        mbtiles_path = Path(mbtiles_file)
        db_existed = mbtiles_path.exists() and mbtiles_path.stat().st_size > 0

        with open(tile_spec_file, "r") as f:
            data = yaml.safe_load(f)

        new_bbox_dict = data["metadata"]["bbox"]
        new_min_zoom = data["metadata"]["config"]["min_zoom"]
        new_max_zoom = data["metadata"]["config"]["max_zoom"]

        final_metadata = {
            "name": source_info.get("name", "Route Tiles"), "type": "baselayer", "version": "1.0",
            "description": source_info.get("attribution", "Tiles for offline route"), "format": "png",
            "bounds": f"{new_bbox_dict['min_lon']},{new_bbox_dict['min_lat']},{new_bbox_dict['max_lon']},{new_bbox_dict['max_lat']}",
            "minzoom": str(new_min_zoom), "maxzoom": str(new_max_zoom)
        }
        if source_info.get("attribution"):
            final_metadata["attribution"] = source_info.get("attribution")

        conn = create_mbtiles(mbtiles_file, {}) # Create tables but no metadata yet
        cursor = conn.cursor()

        if db_existed:
            report_progress(status="merging_metadata")
            try:
                # Read existing metadata
                existing_bounds_str = cursor.execute("SELECT value FROM metadata WHERE name = 'bounds'").fetchone()
                existing_min_zoom_str = cursor.execute("SELECT value FROM metadata WHERE name = 'minzoom'").fetchone()
                existing_max_zoom_str = cursor.execute("SELECT value FROM metadata WHERE name = 'maxzoom'").fetchone()

                # Calculate union of bounds
                if existing_bounds_str:
                    min_lon, min_lat, max_lon, max_lat = [float(x) for x in existing_bounds_str[0].split(',')]
                    final_metadata['bounds'] = f"{min(min_lon, new_bbox_dict['min_lon'])},{min(min_lat, new_bbox_dict['min_lat'])},{max(max_lon, new_bbox_dict['max_lon'])},{max(max_lat, new_bbox_dict['max_lat'])}"
                
                # Calculate min/max of zoom levels
                if existing_min_zoom_str: final_metadata['minzoom'] = str(min(int(existing_min_zoom_str[0]), new_min_zoom))
                if existing_max_zoom_str: final_metadata['maxzoom'] = str(max(int(existing_max_zoom_str[0]), new_max_zoom))

            except Exception as e:
                report_progress(status="error", message=f"Could not merge metadata: {e}")

        # Write final metadata
        for key, value in final_metadata.items():
            cursor.execute("INSERT OR REPLACE INTO metadata (name, value) VALUES (?, ?)", (key, str(value)))
        conn.commit()

        # --- Tile Processing ---
        min_zoom = source_info.get("minZoom", 0)
        max_zoom = source_info.get("maxZoom", 22)
        metatile_size = data.get("metadata", {}).get("config", {}).get("metatile_size", 8)

        all_tiles = []
        for zoom_key, zoom_data in data["zoom_levels"].items():
            zoom = zoom_data["zoom"]
            if not (min_zoom <= zoom <= max_zoom):
                continue
            for base_x, base_y in zoom_data["metatiles"]:
                expanded_tiles = expand_tile_block(base_x, base_y, size=metatile_size)
                for x, y in expanded_tiles:
                    all_tiles.append((zoom, x, y))

        total_tiles = len(all_tiles)
        report_progress(status="processing", current=0, total=total_tiles, message="Checking for existing tiles...")

        downloaded, existing, failed = 0, 0, 0

        for i, (zoom, x, y) in enumerate(all_tiles):
            if cancel_event and cancel_event.is_set():
                report_progress(status="cancelled", message="Download cancelled.")
                break

            if pause_event:
                pause_event.wait()

            y_tms = flip_y(zoom, y)
            
            cursor.execute("SELECT 1 FROM tiles WHERE zoom_level = ? AND tile_column = ? AND tile_row = ?", (zoom, x, y_tms))
            if cursor.fetchone() is not None:
                existing += 1
                report_progress(status="processing", current=i + 1, total=total_tiles, message=f"Skipping existing tile {zoom}/{x}/{y}")
                continue

            report_progress(status="downloading", current=i + 1, total=total_tiles, message=f"Downloading {zoom}/{x}/{y}...")
            _, _, _, tile_data, status_code = download_tile(url_template, zoom, x, y)

            if tile_data:
                # Add check for placeholder tiles. A real tile will be > 100 bytes.
                if len(tile_data) < 100:
                    failed += 1
                    error_message = f"Download failed for {zoom}/{x}/{y} (likely a placeholder tile)."
                    report_progress(status="download_failed", current=i + 1, total=total_tiles, message=error_message)
                else:
                    cursor.execute("INSERT OR IGNORE INTO tiles (zoom_level, tile_column, tile_row, tile_data) VALUES (?, ?, ?, ?)", (zoom, x, y_tms, tile_data))
                    downloaded += 1
            else:
                failed += 1
                error_message = f"Failed to download tile {zoom}/{x}/{y} (Status: {status_code})"
                report_progress(status="download_failed", current=i + 1, total=total_tiles, message=error_message)

            if (i + 1) % 100 == 0:
                conn.commit()
                report_progress(status="downloading", current=i + 1, total=total_tiles, message="Saving batch to database...")

        conn.commit()
        conn.close()
        if not (cancel_event and cancel_event.is_set()):
            report_progress(status="complete", downloaded=downloaded, existing=existing, failed=failed, message="Download complete.")

    except Exception as e:
        report_progress(status="error", message=str(e))



