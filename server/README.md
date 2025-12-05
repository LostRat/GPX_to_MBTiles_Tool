# GPXTool Render Service

FastAPI service for pre-rendering map tiles on an Ubuntu tile server running renderd (following the Switch2OSM guide).

## Prerequisites

- Ubuntu server with OSM tile stack installed (renderd, mod_tile, PostgreSQL/PostGIS)
- Python 3.8+
- `render_list` command available (part of mod_tile package)

## Installation

### Manual Installation

1. Copy files to server:
```bash
scp -r server/ user@tileserver:/opt/gpxtool-server/
```

2. Install dependencies:
```bash
ssh user@tileserver
cd /opt/gpxtool-server
pip3 install -r requirements.txt
```

3. Configure the service (edit `render_service.py` if needed):
```python
RENDER_COMMAND = "/usr/bin/render_list"
DEFAULT_SOCKET_PATH = "/var/run/renderd/renderd.sock"
DEFAULT_TILE_DIR = "/var/cache/renderd/tiles"
DEFAULT_MAP_NAME = "s2o"  # Your map name from renderd.conf
```

4. Install systemd service:
```bash
sudo cp systemd/gpxtool-render.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable gpxtool-render
sudo systemctl start gpxtool-render
```

### Automated Deployment

Use the deployment script:
```bash
chmod +x deploy.sh
./deploy.sh user@192.168.1.100
```

## Usage

### Start Service Manually
```bash
uvicorn render_service:app --host 0.0.0.0 --port 8000
```

### Check Service Status
```bash
sudo systemctl status gpxtool-render
```

### View Logs
```bash
sudo journalctl -u gpxtool-render -f
```

### Restart Service
```bash
sudo systemctl restart gpxtool-render
```

## API Endpoints

### POST /render
Upload a YAML tile specification to start rendering.

**Request:**
```bash
curl -X POST http://tileserver:8000/render \
  -F "file=@tiles.yaml"
```

**Response:**
```json
{
  "job_id": "uuid-here",
  "status": "started",
  "message": "Rendering process has been started in the background."
}
```

### GET /status/{job_id}
Check the status of a rendering job.

**Request:**
```bash
curl http://tileserver:8000/status/uuid-here
```

**Response:**
```json
{
  "job_id": "uuid-here",
  "status": "processing",
  "details": {
    "filename": "tiles.yaml",
    "progress": "150/500",
    "total_metatiles": 500
  }
}
```

### POST /cancel/{job_id}
Cancel a running rendering job.

**Request:**
```bash
curl -X POST http://tileserver:8000/cancel/uuid-here
```

## Configuration

Edit `render_service.py` to customize:

- `RENDER_COMMAND`: Path to render_list binary
- `DEFAULT_NUM_THREADS`: Number of rendering threads
- `DEFAULT_SOCKET_PATH`: Path to renderd socket
- `DEFAULT_TILE_DIR`: Tile cache directory
- `DEFAULT_MAP_NAME`: Map name from renderd.conf

## Troubleshooting

### Service won't start
```bash
# Check logs
sudo journalctl -u gpxtool-render -n 50

# Check if port 8000 is available
sudo netstat -tlnp | grep 8000

# Test manually
cd /opt/gpxtool-server
uvicorn render_service:app --host 0.0.0.0 --port 8000
```

### Permission errors
```bash
# Ensure www-data can access renderd socket
sudo usermod -a -G render www-data

# Check socket permissions
ls -l /var/run/renderd/renderd.sock
```

### render_list not found
```bash
# Find render_list
which render_list

# Update RENDER_COMMAND in render_service.py
```

## Security Notes

- The service runs as `www-data` user
- Consider using a firewall to restrict access to port 8000
- For production, use nginx as a reverse proxy with HTTPS
- Monitor disk space in tile cache directory

## Integration with GPXTool

In the GPXTool GUI, configure the render server URL in `config/settings.json`:
```json
{
  "render_server_url": "http://192.168.1.100:8000/render"
}
```

Then use the "Render on Server" button to pre-render tiles before downloading.
