# Quick Start Guide

Get up and running with GPXTool in 5 minutes.

## Choose Your Path

### 🐍 Python Developer

**Install:**
```bash
pip install -r requirements.txt
```

**Run:**
```bash
python src/cli/gpx_cli.py your-route.gpx --source-id openstreetmap --output map.mbtiles
```

**Done!** Your offline map is in `map.mbtiles`

---

### 🖱️ Windows User (Binary)

**Build:**
```bash
cd binary/
pyinstaller GPXTool.spec
```

**Run:**
```bash
cd dist/GPXTool/
GPXTool.exe
```

**Use:**
1. Drag your `.gpx` file into the window
2. Click "Generate MBTiles"
3. Choose a tile source
4. Wait for download

**Done!** Your map is ready to use offline.

---

### 🖥️ Server Administrator

**Deploy:**
```bash
cd server/
chmod +x deploy.sh
./deploy.sh user@your-tile-server
```

**Verify:**
```bash
ssh user@your-tile-server
sudo systemctl status gpxtool-render
```

**Done!** Your render service is running at `http://your-tile-server:8000`

---

## Common Tasks

### List Available Tile Sources
```bash
python src/cli/gpx_cli.py --list-sources
```

### Use Custom Buffer
```bash
python src/cli/gpx_cli.py route.gpx --source-id usgs-topo --buffer 500
```

### Batch Process Multiple Files
```bash
python examples/batch_processing.py
```

### Add Custom Tile Source

Edit `binary/config/tile_sources.json`:
```json
{
  "id": "my-server",
  "name": "My Tile Server",
  "url": "http://192.168.1.100/tiles/{z}/{x}/{y}.png",
  "attribution": "© My Server",
  "minZoom": 1,
  "maxZoom": 19
}
```

---

## Troubleshooting

### "Module not found" error
```bash
# Make sure you're in the project root
cd /path/to/GPX_to_MBTiles_Tool

# Install dependencies
pip install -r requirements.txt
```

### Binary won't build
```bash
# Install PyInstaller
pip install pyinstaller

# Make sure you're in binary folder
cd binary/
```

### Server deployment fails
```bash
# Check SSH access
ssh user@your-server

# Check if renderd is running
ssh user@your-server "sudo systemctl status renderd"
```

---

## Next Steps

- Read the full [README.md](README.md)
- Check [examples/](examples/) for more usage patterns
- See [server/README.md](server/README.md) for server setup details
- Review [ORGANIZATION.md](ORGANIZATION.md) to understand the structure

---

## Getting Help

- Check existing issues on GitHub
- Read the documentation in `docs/`
- Ask in GitHub Discussions
