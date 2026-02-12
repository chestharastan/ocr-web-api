from fastapi import APIRouter, UploadFile, File
from fastapi.responses import FileResponse
from pathlib import Path
import uuid

router = APIRouter(prefix="/files", tags=["Files"])

UPLOAD_DIR = Path("storage/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    file_id = str(uuid.uuid4())
    ext = Path(file.filename).suffix.lower() or ".bin"
    save_path = UPLOAD_DIR / f"{file_id}{ext}"

    content = await file.read()
    save_path.write_bytes(content)

    return {
        "file_id": file_id,
        "filename": file.filename,
        "preview_url": f"/api/v1/files/preview/{save_path.name}"
    }

@router.get("/preview/{filename}")
def preview_file(filename: str):
    path = UPLOAD_DIR / filename
    if not path.exists():
        return {"error": "file not found"}
    return FileResponse(path)
