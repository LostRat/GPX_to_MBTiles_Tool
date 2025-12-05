# GPX to Offline Map Tool

Offline map generation tailored to GPX routes. Builds compact `.mbtiles` packages by selecting tiles within a zoom-scaled buffer around your track. Optionally pre-render tiles on a tile server via a FastAPI service.

**Author:** Ron Ledbury ([@LostRat](https://github.com/LostRat))  
**Contact:** Ron.Ledbury@gmail.com  
**License:** Apache 2.0

## Project Structure

This project provides three ways to use GPXTool:

1. **Python Library** (`src/`) - For developers and advanced users who want to script and automate
2. **Windows Binary** (`binary/`) - Simple drag-and-drop GUI for novice users
3. **Tile Server** (`server/`) - FastAPI service for Ubuntu tile servers to pre-render tiles

## Features
- Route-focused coverage with dynamic buffer per zoom
- Metatile alignment for efficient server rendering
- Multiple interfaces: Python library, CLI, GUI, and server API
- Portable binary packaging with embedded configuration
- Pause/resume/cancel support for long downloads

---

## For Python Developers

### Installation
```bash
pip install -r requirements.txt
```

### Quick Start (Python Library)
```python
from src.core import gpx_processor

# Parse GPX and calculate tiles
points = gpx_processor.parse_gpx("route.gpx")
tile_data = gpx_processor.calculate_tile_coverage(points, buffer_meters=150)

# Download tiles
source = {
    "name": "OpenStreetMap",
    "url": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    "minZoom": 1, "maxZoom": 19,
    "attribution": "© OpenStreetMap contributors",
}

gpx_processor.download_tiles_to_mbtiles(
    tile_spec_file="tiles.yaml",
    mbtiles_file="output.mbtiles",
    source_info=source
)
```

### Quick Start (CLI)
```bash
# Process GPX and download tiles
python src/cli/gpx_cli.py route.gpx --source-id openstreetmap --output route.mbtiles

# List available tile sources
python src/cli/gpx_cli.py --list-sources

# Custom buffer and zoom levels
python src/cli/gpx_cli.py route.gpx --source-id usgs-topo --buffer 500 --min-zoom 12 --max-zoom 16
```

See `examples/` for more usage patterns.

---

## For End Users (Binary)

### Download
Download the latest release from the [Releases page](../../releases).

### Quick Start
1. Extract the ZIP file
2. Run `GPXTool.exe`
3. Drag a `.gpx` file into the window
4. Set buffer distance (default: 150m)
5. Click "Generate MBTiles"
6. Choose a tile source
7. Wait for download to complete

### Features
- Simple drag-and-drop interface
- Pause/resume downloads
- Import existing YAML specifications
- Multiple tile sources (OpenStreetMap, USGS Topo, Esri, etc.)
- Embedded help documentation

---

## For Server Administrators

### Tile Server Setup

Deploy the FastAPI render service on your Ubuntu tile server (following Switch2OSM guide).

```bash
cd server/
./deploy.sh user@tileserver
```

The service will:
- Pre-render tiles on your tile server
- Warm the tile cache before downloading
- Run as a systemd service
- Start automatically on boot

See `server/README.md` for detailed setup instructions.

## Configuration

### API Keys for Premium Tile Sources

Some tile sources (CalTopo, Thunderforest) require API keys. You can configure them in `settings.json`:

```json
{
  "render_server_url": "http://127.0.0.1:8000/render",
  "api_keys": {
    "caltopo": "your-caltopo-api-key-here",
    "thunderforest": "your-thunderforest-api-key-here"
  }
}
```

**Location:**
- **Binary users**: `settings.json` next to `GPXTool.exe`
- **Python users**: `src/gui/settings.json`

The app will automatically use saved keys. If no key is found, you'll be prompted to enter it.

### Tile Sources

Edit `tile_sources.json` to add or modify tile sources:

```json
{
  "id": "my-tiles",
  "name": "My Tile Server",
  "url": "https://tiles.example.com/{z}/{x}/{y}.png",
  "attribution": "© My Tiles",
  "minZoom": 1,
  "maxZoom": 19,
  "requires_key": false
}
```

**For sources requiring API keys:**
- Set `"requires_key": true`
- Use `{API_KEY}` placeholder in URL: `https://example.com/tiles/{z}/{x}/{y}.png?key={API_KEY}`
- Add corresponding key name to `settings.json`

**Included sources:**
- OpenStreetMap (free)
- USGS Topo (free)
- OpenTopoMap (free)
- Esri World Imagery (free)
- Esri World Topo (free)
- CartoDB Voyager (free)
- CalTopo (requires API key)
- Thunderforest Outdoors (requires API key)
- Home OSM Server (example for local servers)

## Render Service (Optional)
- Start the service on your tile server:
  - Install: `pip install fastapi "uvicorn[standard]" PyYAML`
  - Run: `uvicorn render_service:app --host 0.0.0.0 --port 8000`
- In the GUI, use “Render on Server” to send the YAML spec to `POST /render`.

## Build Executables
- Windows: `pyinstaller GPXTool.spec`
  - Bundles `GPXTool_dev/settings.json` and `GPXTool_dev/tile_sources.json`.
- macOS/Linux (basic):
  - `pyinstaller --name GPXTool --windowed --onefile GPXTool_dev/gpx_app.py`
  - Copy `settings.json` and `tile_sources.json` next to the binary.

## Portable Zip
- Create a folder with:
  - `GPXTool.exe` (or platform binary)
  - `settings.json`, `tile_sources.json`
- Zip the folder and distribute. Users can run without installation.

## Python Usage (Scripted)
```python
import gpx_processor

points = gpx_processor.parse_gpx("route.gpx")
spec = gpx_processor.calculate_tile_coverage(points, min_zoom=10, max_zoom=18, buffer_meters=150)
yaml_text = gpx_processor.format_tile_spec_as_yaml(spec)

with open("tiles.yaml", "w", encoding="utf-8") as f:
    f.write(yaml_text)

source = {
    "name": "OpenStreetMap",
    "url": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    "minZoom": 1, "maxZoom": 19,
    "attribution": "© OpenStreetMap contributors",
}

gpx_processor.download_tiles_to_mbtiles(
    tile_spec_file="tiles.yaml",
    mbtiles_file="output.mbtiles",
    source_info=source,
)
```

## Notes
- MBTiles uses TMS Y coordinates; the tool flips Y internally when inserting.
- Ensure attribution and usage comply with your source’s terms.

## AI Documentation
- See `docs/AI_WORKFLOW.md` for how AI-generated docs are included and maintained.

## License
- Code: `Apache-2.0` (see `LICENSE`)
- Documentation: `CC BY 4.0` (see `docs/LICENSE.md`)
- Rationale: see `docs/WHY_APACHE.md`



---

## Configuration

### Tile Sources

Edit `binary/config/tile_sources.json` to add or modify tile sources:

```json
{
  "id": "my-tiles",
  "name": "My Tile Server",
  "url": "https://tiles.example.com/{z}/{x}/{y}.png",
  "attribution": "© My Tiles",
  "minZoom": 1,
  "maxZoom": 19,
  "requires_key": false
}
```

**API Keys:** If the URL contains `{API_KEY}`, the application will prompt for your key.

### Server URL

Edit `binary/config/settings.json` to configure your tile server:

```json
{
  "render_server_url": "http://192.168.1.100:8000/render"
}
```

---

## Building from Source

### Build Windows Binary

```bash
cd binary/
pyinstaller GPXTool.spec
```

Output will be in `binary/dist/GPXTool/`

### Create Portable ZIP

```bash
cd binary/dist/
zip -r GPXTool-portable.zip GPXTool/
```

---

## Documentation

- **Python API**: See `examples/` for usage patterns
- **CLI Reference**: Run `python src/cli/gpx_cli.py --help`
- **Binary Guide**: Built-in help dialog in the application
- **Server Setup**: See `server/README.md`

---

## Technical Notes

- MBTiles uses TMS Y coordinates; the tool flips Y internally
- Tiles are downloaded with pause/resume/cancel support
- Metatile alignment optimizes server rendering
- Buffer scales by zoom level to minimize file size

---

## License

- **Code**: Apache-2.0 (see `LICENSE`)
- **Documentation**: CC BY 4.0

---

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Submit a pull request

---

## Support

- **Issues**: GitHub Issues
- **Discussions**: GitHub Discussions
