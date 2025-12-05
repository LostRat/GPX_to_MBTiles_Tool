# Testing Guide

This guide helps you verify that everything works correctly after moving the project.

## Quick Test

Run the import test:
```bash
python test_imports.py
```

You should see:
```
All tests passed! ✓
```

## Component Tests

### 1. Test Python Library

```bash
# From project root
cd GPX_to_MBTiles_Tool

# Test imports
python test_imports.py

# Test with example (requires a GPX file)
# python examples/basic_usage.py
```

### 2. Test CLI

```bash
# List available sources
python src/cli/gpx_cli.py --list-sources

# Process a GPX file (requires a GPX file)
# python src/cli/gpx_cli.py route.gpx --source-id openstreetmap --output test.mbtiles
```

### 3. Test GUI (Full Version)

```bash
python src/gui/gpx_app_full.py
```

**Expected:** GUI window opens with drag-and-drop zone

### 4. Test GUI (Binary Version)

```bash
python binary/gpx_app_simple.py
```

**Expected:** GUI window opens (same as full version)

### 5. Test Server

```bash
cd server/
python render_service.py
```

**Expected:** FastAPI server starts on port 8000

Test the API:
```bash
curl http://localhost:8000/docs
```

## Build Tests

### Test Binary Build

```bash
cd binary/
pyinstaller GPXTool.spec
```

**Expected:** 
- Build completes without errors
- `dist/GPXTool/` folder created
- `GPXTool.exe` exists

### Test Binary Execution

```bash
cd binary/dist/GPXTool/
./GPXTool.exe
```

**Expected:** GUI opens and works

## Integration Tests

### Test Full Workflow

1. **Create test GPX file** (or use an existing one)

2. **Process with CLI:**
```bash
python src/cli/gpx_cli.py test.gpx --source-id openstreetmap --output test.mbtiles --min-zoom 10 --max-zoom 14
```

3. **Verify output:**
```bash
# Check file exists
ls -lh test.mbtiles

# Check file size (should be > 0)
```

### Test Server Integration

1. **Start server:**
```bash
cd server/
python render_service.py
```

2. **In another terminal, test API:**
```bash
# Create a test YAML file first
python src/cli/gpx_cli.py test.gpx --source-id openstreetmap --save-yaml test.yaml

# Send to server
curl -X POST http://localhost:8000/render -F "file=@test.yaml"
```

3. **Check status:**
```bash
# Use the job_id from previous response
curl http://localhost:8000/status/YOUR-JOB-ID
```

## Troubleshooting

### Import Errors

**Problem:** `ModuleNotFoundError: No module named 'gpx_processor'`

**Solution:**
```bash
# Make sure you're in the project root
cd GPX_to_MBTiles_Tool

# Run test
python test_imports.py
```

### Missing Dependencies

**Problem:** `ModuleNotFoundError: No module named 'customtkinter'`

**Solution:**
```bash
pip install -r requirements.txt
```

### Binary Build Fails

**Problem:** PyInstaller errors

**Solution:**
```bash
# Install/upgrade PyInstaller
pip install --upgrade pyinstaller

# Clean previous builds
cd binary/
rm -rf build/ dist/

# Try again
pyinstaller GPXTool.spec
```

### GUI Won't Start

**Problem:** GUI opens then immediately closes

**Solution:**
```bash
# Run from command line to see errors
python src/gui/gpx_app_full.py

# Check dependencies
pip install customtkinter tkinterdnd2
```

### Server Won't Start

**Problem:** Port 8000 already in use

**Solution:**
```bash
# Find what's using port 8000
netstat -ano | findstr :8000

# Kill the process or use different port
python render_service.py --port 8001
```

## Test Checklist

Before pushing to GitHub, verify:

- [ ] `python test_imports.py` passes
- [ ] CLI lists sources: `python src/cli/gpx_cli.py --list-sources`
- [ ] GUI opens: `python src/gui/gpx_app_full.py`
- [ ] Binary GUI opens: `python binary/gpx_app_simple.py`
- [ ] Server starts: `cd server && python render_service.py`
- [ ] Binary builds: `cd binary && pyinstaller GPXTool.spec`
- [ ] Built binary runs: `binary/dist/GPXTool/GPXTool.exe`
- [ ] All files in `.gitignore` are ignored
- [ ] README.md is accurate
- [ ] No sensitive data in config files

## Performance Tests

### Test Large GPX File

```bash
# Process a large GPX file (1000+ points)
python src/cli/gpx_cli.py large-route.gpx --source-id openstreetmap --buffer 200
```

**Expected:** Completes without memory errors

### Test Many Tiles

```bash
# High zoom levels = many tiles
python src/cli/gpx_cli.py route.gpx --source-id openstreetmap --min-zoom 10 --max-zoom 18
```

**Expected:** Progress updates, pause/cancel works

## Automated Testing (Future)

To add automated tests:

1. Create `tests/unit/test_gpx_processor.py`
2. Create `tests/integration/test_cli.py`
3. Run with: `pytest tests/`

Example test:
```python
def test_parse_gpx():
    from src.core import gpx_processor
    points = gpx_processor.parse_gpx("test.gpx")
    assert len(points) > 0
    assert all(isinstance(p, tuple) for p in points)
```
