# Tile Specification Format Guide

This document explains the YAML tile specification format used by GPXTool for defining which map tiles to download or render.

## Overview

The tile specification is a YAML file that describes:
- The geographic area to cover (bounding box)
- Which zoom levels to include
- Exactly which tiles are needed at each zoom level
- Configuration parameters used to generate the specification

## File Structure

```yaml
metadata:
  bbox:
    min_lat: <number>
    max_lat: <number>
    min_lon: <number>
    max_lon: <number>
  point_count: <integer>
  config:
    min_zoom: <integer>
    max_zoom: <integer>
    high_zoom_threshold: <integer>
    tile_buffer_low: <integer>
    tile_buffer_high: <integer>
    metatile_size: <integer>
    buffer_meters: <integer>

zoom_levels:
  z10:
    zoom: 10
    metatile_count: <integer>
    tile_count: <integer>
    metatiles:
      - [x, y]
      - [x, y]
  z11:
    zoom: 11
    ...
```

## Section Details

### metadata

Contains general information about the tile set.

#### metadata.bbox

The geographic bounding box covering all tiles.

- **min_lat** (number): Minimum latitude (southern edge)
- **max_lat** (number): Maximum latitude (northern edge)
- **min_lon** (number): Minimum longitude (western edge)
- **max_lon** (number): Maximum longitude (eastern edge)

**Example:**
```yaml
bbox:
  min_lat: 37.7749
  max_lat: 37.8049
  min_lon: -122.4194
  max_lon: -122.3894
```

#### metadata.point_count

The number of points in the original GPX track. This helps understand the route complexity.

**Example:**
```yaml
point_count: 1523
```

#### metadata.config

Configuration parameters used to generate this tile specification.

- **min_zoom** (integer): Minimum zoom level (typically 10-12)
- **max_zoom** (integer): Maximum zoom level (typically 16-18)
- **high_zoom_threshold** (integer): Zoom level where buffer switches from low to high
- **tile_buffer_low** (integer): Number of tiles to buffer at low zoom levels
- **tile_buffer_high** (integer): Number of tiles to buffer at high zoom levels
- **metatile_size** (integer): Size of metatiles (typically 8, meaning 8×8 tiles)
- **buffer_meters** (integer): Geographic buffer distance in meters around the route

**Example:**
```yaml
config:
  min_zoom: 10
  max_zoom: 18
  high_zoom_threshold: 14
  tile_buffer_low: 2
  tile_buffer_high: 1
  metatile_size: 8
  buffer_meters: 150
```

**Buffer Explanation:**
- At zoom 10-13: Use 2-tile buffer (covers wider area for overview)
- At zoom 14-18: Use 1-tile buffer (tighter coverage for detail)
- The buffer scales automatically to keep file sizes reasonable

### zoom_levels

Contains tile definitions for each zoom level. Each zoom level is a separate key (z10, z11, etc.).

#### zoom_levels.z{N}

Each zoom level contains:

- **zoom** (integer): The zoom level number (redundant but useful for validation)
- **metatile_count** (integer): Number of metatiles at this zoom level
- **tile_count** (integer): Total number of individual tiles at this zoom level
- **metatiles** (array): List of metatile coordinates

**Example:**
```yaml
z14:
  zoom: 14
  metatile_count: 12
  tile_count: 768
  metatiles:
    - [2621, 6333]
    - [2621, 6341]
    - [2629, 6333]
```

#### Metatile Coordinates

Each metatile is represented as `[x, y]` where:
- **x**: Tile X coordinate (increases eastward)
- **y**: Tile Y coordinate (increases southward in TMS, northward in XYZ)
- Coordinates represent the **top-left tile** of an 8×8 metatile block

**Why Metatiles?**
- Efficient for server rendering (render 64 tiles at once)
- Reduces the number of render requests
- Aligns with mod_tile/renderd architecture

## Complete Example

```yaml
metadata:
  bbox:
    min_lat: 37.7749
    max_lat: 37.8049
    min_lon: -122.4194
    max_lon: -122.3894
  point_count: 1523
  config:
    min_zoom: 10
    max_zoom: 18
    high_zoom_threshold: 14
    tile_buffer_low: 2
    tile_buffer_high: 1
    metatile_size: 8
    buffer_meters: 150

zoom_levels:
  z10:
    zoom: 10
    metatile_count: 1
    tile_count: 64
    metatiles:
      - [163, 395]
  
  z11:
    zoom: 11
    metatile_count: 1
    tile_count: 64
    metatiles:
      - [327, 791]
  
  z12:
    zoom: 12
    metatile_count: 2
    tile_count: 128
    metatiles:
      - [655, 1583]
      - [655, 1591]
  
  z14:
    zoom: 14
    metatile_count: 8
    tile_count: 512
    metatiles:
      - [2621, 6333]
      - [2621, 6341]
      - [2629, 6333]
      - [2629, 6341]
      - [2637, 6333]
      - [2637, 6341]
      - [2645, 6333]
      - [2645, 6341]
```

## How It's Generated

GPXTool automatically generates this specification from a GPX file:

1. **Parse GPX**: Extract all track points
2. **Calculate Buffer**: Create a corridor around the track (e.g., 150m)
3. **Determine Tiles**: For each zoom level, find all tiles intersecting the buffered route
4. **Align to Metatiles**: Group tiles into 8×8 metatile blocks
5. **Generate YAML**: Output the complete specification

## Using the Specification

### With Python Library

```python
from src.core import gpx_processor

# Generate from GPX
points = gpx_processor.parse_gpx("route.gpx")
tile_data = gpx_processor.calculate_tile_coverage(points, buffer_meters=150)
yaml_content = gpx_processor.format_tile_spec_as_yaml(tile_data)

# Save to file
with open("tiles.yaml", "w") as f:
    f.write(yaml_content)

# Use for downloading
source = {
    "name": "OpenStreetMap",
    "url": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    "minZoom": 1, "maxZoom": 19,
    "attribution": "© OpenStreetMap contributors"
}

gpx_processor.download_tiles_to_mbtiles(
    tile_spec_file="tiles.yaml",
    mbtiles_file="output.mbtiles",
    source_info=source
)
```

### With CLI

```bash
# Generate specification only
python src/cli/gpx_cli.py route.gpx --output-yaml tiles.yaml

# Generate and download
python src/cli/gpx_cli.py route.gpx --source-id openstreetmap --output map.mbtiles
```

### With GUI

1. Drag GPX file into window
2. Adjust buffer if needed
3. Click "Save YAML" to export specification
4. Or click "Generate MBTiles" to download directly

### With Server

Send the YAML to your render server:

```bash
curl -X POST http://your-server:8000/render \
  -F "file=@tiles.yaml"
```

## Validation

The specification can be validated against the JSON Schema:

```bash
# Using a JSON Schema validator
pip install jsonschema pyyaml

python -c "
import yaml
import json
from jsonschema import validate

with open('tiles.yaml') as f:
    spec = yaml.safe_load(f)

with open('tile-spec.schema.json') as f:
    schema = json.load(f)

validate(instance=spec, schema=schema)
print('Valid!')
"
```

## Tips for AI Tools

When working with AI tools to generate or validate tile specifications:

1. **Provide the schema**: Include `tile-spec.schema.json` in your prompt
2. **Explain the purpose**: "This defines which map tiles to download for offline use"
3. **Give context**: "Generated from a GPX track with a 150m buffer"
4. **Show examples**: Include a sample YAML file
5. **Specify constraints**: 
   - Zoom levels typically range from 10-18
   - Metatile coordinates must be multiples of 8
   - Tile counts should match metatile_count × 64

## Common Issues

### Invalid Metatile Coordinates

**Problem:** Coordinates not aligned to metatile boundaries

**Solution:** Ensure x and y are multiples of metatile_size (typically 8)

```yaml
# Wrong
metatiles:
  - [2623, 6335]  # Not aligned

# Correct
metatiles:
  - [2624, 6336]  # Aligned to 8
```

### Missing Required Fields

**Problem:** Schema validation fails

**Solution:** Ensure all required fields are present:
- `metadata.bbox` (with all 4 coordinates)
- `metadata.config`
- `zoom_levels` (with at least one zoom level)

### Incorrect Tile Counts

**Problem:** tile_count doesn't match actual tiles

**Solution:** Each metatile contains 64 tiles (8×8), so:
```
tile_count = metatile_count × 64
```

## File Size Estimates

Approximate file sizes for different configurations:

| Zoom Range | Buffer | Route Length | Tile Count | MBTiles Size |
|------------|--------|--------------|------------|--------------|
| 10-16      | 150m   | 50 km        | ~5,000     | ~75 MB       |
| 10-18      | 150m   | 50 km        | ~20,000    | ~300 MB      |
| 12-16      | 500m   | 100 km       | ~15,000    | ~225 MB      |
| 10-18      | 500m   | 100 km       | ~80,000    | ~1.2 GB      |

*Assumes 15 KB average per tile*

## Related Files

- `tile-spec.schema.json` - JSON Schema for validation
- `src/core/gpx_processor.py` - Python code that generates specifications
- `examples/basic_usage.py` - Example of generating and using specifications

## License

This format and documentation are part of GPXTool, licensed under Apache 2.0.

---

**Author:** Ron Ledbury ([@LostRat](https://github.com/LostRat))  
**Last Updated:** December 2025
