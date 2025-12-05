# Project Organization Guide

This document explains the new project structure and how to use it.

## Directory Structure

```
GPX_to_MBTiles_Tool/
├── src/                          # Python library (for developers)
│   ├── core/                     # Core processing logic
│   │   ├── __init__.py
│   │   └── gpx_processor.py     # Main processing module
│   ├── cli/                      # Command-line interface
│   │   ├── __init__.py
│   │   └── gpx_cli.py           # Full-featured CLI
│   └── gui/                      # Full-featured GUI (future)
│       ├── __init__.py
│       └── gpx_app_full.py
│
├── binary/                       # Simplified Windows binary
│   ├── gpx_app_simple.py        # Simplified GUI
│   ├── GPXTool.spec             # PyInstaller build spec
│   ├── config/
│   │   ├── settings.json        # Server URL configuration
│   │   └── tile_sources.json   # Tile source definitions
│   └── docs/                    # Embedded documentation (future)
│
├── server/                       # FastAPI tile server
│   ├── render_service.py        # FastAPI application
│   ├── requirements.txt         # Server dependencies
│   ├── deploy.sh                # Deployment script
│   ├── README.md                # Server setup guide
│   ├── config/                  # Server configuration (future)
│   └── systemd/
│       └── gpxtool-render.service  # systemd unit file
│
├── examples/                     # Python usage examples
│   ├── basic_usage.py
│   └── batch_processing.py
│
├── tests/                        # Test files (future)
│   ├── unit/
│   ├── property/
│   └── integration/
│
├── docs/                         # Documentation (future)
│
├── requirements.txt              # Python library dependencies
├── requirements_binary.txt       # Binary dependencies
├── README.md                     # Main documentation
├── LICENSE                       # Apache 2.0 license
└── .gitignore                    # Git ignore rules
```

## What Was Copied

### From Current Project → New Project

1. **Core Logic**
   - `GPXTool_dev/gpx_processor.py` → `src/core/gpx_processor.py`
   - Complete with pause/cancel support

2. **GUI Application**
   - `GPXTool_dev/gpx_app.py` → `binary/gpx_app_simple.py`
   - Full-featured with pause/resume/cancel

3. **Configuration**
   - `GPXTool_dev/settings.json` → `binary/config/settings.json`
   - `GPXTool_dev/tile_sources.json` → `binary/config/tile_sources.json`

4. **Server**
   - `render_service.py` → `server/render_service.py`
   - Added systemd service file
   - Added deployment script

5. **CLI**
   - `gpx_downloader_cli.py` → Enhanced to `src/cli/gpx_cli.py`
   - Now imports from `src/core` correctly

## What Was Created

1. **Build Configuration**
   - `binary/GPXTool.spec` - PyInstaller spec for building binary

2. **Server Deployment**
   - `server/deploy.sh` - Automated deployment script
   - `server/systemd/gpxtool-render.service` - systemd service
   - `server/README.md` - Complete setup guide

3. **Examples**
   - `examples/basic_usage.py` - Simple Python usage
   - `examples/batch_processing.py` - Batch processing multiple GPX files

4. **Documentation**
   - Updated `README.md` - Three-audience structure
   - `server/README.md` - Server-specific docs
   - `.gitignore` - Proper ignore rules

## How to Use

### For Python Development

```bash
# Install dependencies
pip install -r requirements.txt

# Use the library
python examples/basic_usage.py

# Use the CLI
python src/cli/gpx_cli.py route.gpx --source-id openstreetmap
```

### For Binary Distribution

```bash
# Build the binary
cd binary/
pyinstaller GPXTool.spec

# Test the binary
cd dist/GPXTool/
./GPXTool.exe
```

### For Server Deployment

```bash
# Deploy to Ubuntu tile server
cd server/
chmod +x deploy.sh
./deploy.sh user@192.168.1.100
```

## Next Steps

1. **Move the folder** to its own location outside this project
2. **Initialize Git** in the new location:
   ```bash
   cd /path/to/GPX_to_MBTiles_Tool
   git init
   git add .
   git commit -m "Initial commit - organized project structure"
   ```

3. **Test each component**:
   - Python library: Run examples
   - CLI: Test with sample GPX
   - Binary: Build and test
   - Server: Deploy to test server

4. **Create GitHub repository**:
   ```bash
   git remote add origin https://github.com/yourusername/GPX_to_MBTiles_Tool.git
   git push -u origin main
   ```

## Import Paths

### In Python Library/CLI
```python
from src.core import gpx_processor
```

### In Binary (when built)
```python
import gpx_processor  # Works because core is bundled
```

### In Examples
```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from core import gpx_processor
```

## Key Differences from Old Structure

| Old | New | Purpose |
|-----|-----|---------|
| `GPXTool_dev/` | `src/core/` | Single source of truth |
| Root `gpx_*.py` | Removed | No more duplicates |
| `gpx_downloader_cli.py` | `src/cli/gpx_cli.py` | Enhanced CLI |
| `render_service.py` | `server/` | Organized server component |
| No examples | `examples/` | Usage documentation |
| Confusing structure | Clear separation | Three audiences |

## Benefits

1. **No Duplicates** - Single source of truth in `src/core/`
2. **Clear Audiences** - Developers, users, admins each have their section
3. **Professional** - Standard Python project layout
4. **Maintainable** - Easy to find and update code
5. **Deployable** - Ready for GitHub release
6. **Documented** - Each component has its own README

## Troubleshooting

### Import Errors in Binary
- Make sure `GPXTool.spec` includes the core module
- Check that `gpx_processor` is in `hiddenimports`

### Server Won't Start
- Check `server/README.md` for prerequisites
- Verify renderd is running
- Check systemd logs: `sudo journalctl -u gpxtool-render -f`

### CLI Can't Find Modules
- Run from project root or add to PYTHONPATH
- Or install as package: `pip install -e .` (requires setup.py)
