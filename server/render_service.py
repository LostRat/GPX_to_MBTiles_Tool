"""
GPX to Offline Map Tool - FastAPI Tile Rendering Service

Author: Ron Ledbury (https://github.com/LostRat)
Email: Ron.Ledbury@gmail.com
License: Apache 2.0

This service pre-renders tiles on a tile server before downloading,
warming the cache for efficient offline map generation.
"""

import asyncio
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
import yaml
import uuid
import threading
import subprocess
from typing import Dict, Any

# --- Configuration ---
# Adjust these paths and parameters for your OSM tile server environment
RENDER_COMMAND = "/usr/bin/render_list"
# If render_list requires sudo, you might need to configure passwordless sudo
# for the user running this service, and add "sudo" to the command list.
# For example: RENDER_COMMAND_PREFIX = ["sudo"]
RENDER_COMMAND_PREFIX = []
DEFAULT_NUM_THREADS = 4
DEFAULT_SOCKET_PATH = "/var/run/renderd/renderd.sock"
DEFAULT_TILE_DIR = "/var/cache/renderd/tiles"
DEFAULT_MAP_NAME = "s2o"
# ---------------------

app = FastAPI()

# In-memory dictionary to store job statuses.
# For a more robust solution, consider using a database like Redis or SQLite.
jobs: Dict[str, Dict[str, Any]] = {}

class RenderResponse(BaseModel):
    job_id: str
    status: str
    message: str

class StatusResponse(BaseModel):
    job_id: str
    status: str
    details: Dict[str, Any]


def run_rendering_process(job_id: str, yaml_content: bytes):
    """
    This function runs in a background thread to perform the tile rendering.
    """
    jobs[job_id]["status"] = "processing"
    
    try:
        data = yaml.safe_load(yaml_content)
        
        total_metatiles = 0
        processed_metatiles = 0
        
        # First, count total metatiles for progress tracking
        for zoom_key in data.get("zoom_levels", {}):
            total_metatiles += len(data["zoom_levels"][zoom_key].get("metatiles", []))
        
        jobs[job_id]["details"]["total_metatiles"] = total_metatiles

        # Iterate over zoom levels and render
        for zoom_key in sorted(data.get("zoom_levels", {}).keys(), key=lambda x: int(x[1:])):
            zoom_data = data["zoom_levels"][zoom_key]
            zoom = zoom_data["zoom"]
            metatiles = zoom_data.get("metatiles", [])

            if not metatiles:
                continue

            for x, y in metatiles:
                if jobs[job_id].get("status") == "cancelled":
                    return

                cmd_args = [
                    RENDER_COMMAND,
                    "--all",
                    "-x", str(x), "-X", str(x),
                    "-y", str(y), "-Y", str(y),
                    "-z", str(zoom), "-Z", str(zoom),
                    "-n", str(DEFAULT_NUM_THREADS),
                    f"--socket={DEFAULT_SOCKET_PATH}",
                    "-t", DEFAULT_TILE_DIR,
                    "-m", DEFAULT_MAP_NAME,
                ]
                
                # Add sudo if configured
                if RENDER_COMMAND_PREFIX:
                    cmd_args = RENDER_COMMAND_PREFIX + cmd_args

                try:
                    # Using subprocess.run to wait for each command to complete
                    result = subprocess.run(
                        cmd_args,
                        capture_output=True,
                        text=True,
                        check=True  # Raises CalledProcessError on non-zero exit codes
                    )
                    processed_metatiles += 1
                    jobs[job_id]["details"]["progress"] = f"{processed_metatiles}/{total_metatiles}"
                    jobs[job_id]["details"]["last_output"] = result.stdout.strip()

                except subprocess.CalledProcessError as e:
                    jobs[job_id]["status"] = "failed"
                    jobs[job_id]["details"]["error"] = f"Command '{' '.join(e.cmd)}' failed with exit code {e.returncode}."
                    jobs[job_id]["details"]["stderr"] = e.stderr.strip()
                    return
                except FileNotFoundError:
                    jobs[job_id]["status"] = "failed"
                    jobs[job_id]["details"]["error"] = f"The command '{RENDER_COMMAND}' was not found. Please check the configuration."
                    return

        jobs[job_id]["status"] = "completed"

    except Exception as e:
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["details"]["error"] = f"An unexpected error occurred: {str(e)}"


@app.post("/render", response_model=RenderResponse)
async def start_rendering(file: UploadFile = File(...)):
    """
    Accepts a tiles.yaml file, starts the rendering process, and returns a job ID.
    """
    if not file.filename.endswith((".yaml", ".yml")):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload a YAML file.")

    job_id = str(uuid.uuid4())
    yaml_content = await file.read()

    jobs[job_id] = {
        "status": "queued",
        "details": {
            "filename": file.filename,
            "progress": "0/0",
            "total_metatiles": 0,
            "last_output": None,
            "error": None,
        }
    }

    # Run the rendering process in a background thread
    thread = threading.Thread(target=run_rendering_process, args=(job_id, yaml_content))
    thread.start()

    return RenderResponse(
        job_id=job_id,
        status="started",
        message="Rendering process has been started in the background."
    )


@app.get("/status/{job_id}", response_model=StatusResponse)
async def get_render_status(job_id: str):
    """
    Retrieves the status of a rendering job.
    """

    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    return StatusResponse(job_id=job_id, status=job["status"], details=job["details"])

@app.post("/cancel/{job_id}", response_model=RenderResponse)
async def cancel_rendering(job_id: str):
    """
    Attempts to cancel a running job.
    """
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    if job["status"] in ["processing", "queued"]:
        jobs[job_id]["status"] = "cancelled"
        return RenderResponse(job_id=job_id, status="cancelled", message="Job cancellation requested.")
    else:
        return RenderResponse(job_id=job_id, status=job["status"], message="Job is not in a cancellable state.")

if __name__ == "__main__":
    import uvicorn
    print("Starting FastAPI render service...")
    print("To run: uvicorn render_service:app --host 0.0.0.0 --port 8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)

