import os
import shutil
from fastapi import FastAPI, UploadFile, File, Header, HTTPException, Depends, Form
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from typing import Optional

# Pick a secret password!
VIBE_PASSWORD = "1964Chanicetitt89#"

# Helper to check password
def verify_key(x_vibe_key: str = Header(None)):
    if x_vibe_key != VIBE_PASSWORD:
        raise HTTPException(status_code=403, detail="Invalid Vibe Key")
    return x_vibe_key

app = FastAPI(title="My Vibe Cloud")

# Folder to store files
UPLOAD_DIR = Path("my_cloud_storage")
UPLOAD_DIR.mkdir(exist_ok=True)

# Important: This allows the browser to actually "see" and download the files
app.mount("/upload", StaticFiles(directory=UPLOAD_DIR), name="storage")

@app.get("/", response_class=HTMLResponse)
async def root():
    with open("index.html", "r") as f:
        return f.read()

# CHANGED: We moved this to /api/upload to avoid conflict with the folder!
@app.post("/api/upload")
async def upload_file(
    file: UploadFile = File(...),
    folder_name: Optional[str] = Form(None),
    x_vibe_key: str = Depends(verify_key)
):
    target_dir = UPLOAD_DIR
    if folder_name:
        # Create subfolder if the app or web dashboard sends one
        target_dir = UPLOAD_DIR / os.path.basename(folder_name)
        target_dir.mkdir(parents=True, exist_ok=True)

    file_path = target_dir / file.filename

    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return {"status": "success", "filename": file.filename}

@app.get("/api/browse/")
async def browse_directory(folder: str = "", x_vibe_key: str = Depends(verify_key)):
    target_path = (UPLOAD_DIR / folder).resolve()

    # Security: Ensure we don't browse outside UPLOAD_DIR
    if not str(target_path).startswith(str(UPLOAD_DIR.resolve())):
        raise HTTPException(status_code=403, detail="Access Denied")

    folders = [f.name for f in target_path.iterdir() if f.is_dir()]
    files = [f.name for f in target_path.iterdir() if f.is_file()]

    return {
        "current_folder": folder,
        "folders": sorted(folders),
        "files": sorted(files)
    }

@app.get("/storage-info/")
async def get_storage_info(x_vibe_key: str = Depends(verify_key)):
    total, used, free = shutil.disk_usage(UPLOAD_DIR)
    return {
        "free_gb": round(free / (1024**3), 2),
        "total_gb": round(total / (1024**3), 2),
        "used_percent": round((used / total) * 100, 1)
    }

@app.delete("/api/delete/")
async def delete_file(path: str, x_vibe_key: str = Depends(verify_key)):
    target_path = (UPLOAD_DIR / path).resolve()

    if not str(target_path).startswith(str(UPLOAD_DIR.resolve())):
        raise HTTPException(status_code=403, detail="Access Denied")

    if target_path.exists() and target_path.is_file():
        os.remove(target_path)
        return {"status": "success"}

    raise HTTPException(status_code=404, detail="File not found")