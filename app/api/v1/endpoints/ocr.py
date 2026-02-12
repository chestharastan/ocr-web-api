from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from fastapi.responses import FileResponse
from pathlib import Path
from datetime import datetime
from starlette.concurrency import run_in_threadpool
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.services.ocr_service import run_ocr_job, make_docx
from app.core.config import settings
from app.db.session import get_db
from app.repositories.history_repo import HistoryRepo

router = APIRouter(prefix="/ocr", tags=["OCR"])

BASE_JOBS = Path("storage/jobs")
BASE_JOBS.mkdir(parents=True, exist_ok=True)

class HistoryUpdate(BaseModel):
    text: str

@router.post("")
async def ocr(file: UploadFile = File(...), db: Session = Depends(get_db)):
    try:
        file_bytes = await file.read()

        # IMPORTANT: run blocking subprocess in threadpool
        result = await run_in_threadpool(
            run_ocr_job,
            file_bytes,
            file.filename,
            BASE_JOBS,
            settings.OCR_PYTHON_PATH,
            settings.OCR_PREDICT_SCRIPT,
            settings.OCR_DET_MODEL_DIR,
            settings.OCR_REC_MODEL_DIR,
            settings.OCR_DICT_PATH,
            settings.OCR_VIS_FONT_PATH,
            settings.OCR_USE_GPU,
        )
        
        # Save to DB history
        repo = HistoryRepo(db)
        # result['local_doc_path'] is where the file is copied in the 'doc' folder
        local_path = Path(result['local_doc_path'])
        db_item = repo.create(
            job_id=result['job_id'],
            filename=Path(file.filename).with_suffix('.docx').name,
            docx_path=str(local_path),
            text=result['text'],
            size=local_path.stat().st_size if local_path.exists() else 0
        )
        
        # Add the DB ID to the result so frontend can save changes later
        result['id'] = db_item.id
        
        return result

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {e}")


@router.get("/result/{job_id}/image")
def get_image(job_id: str, type: str = "original"):
    job_dir = BASE_JOBS / job_id
    if not job_dir.exists():
        raise HTTPException(status_code=404, detail="Job not found")

    if type == "processed":
        out_dir = job_dir / "inference_results"
        pngs = [p for p in out_dir.glob("*.png")]
        if not pngs:
            raise HTTPException(status_code=404, detail="No processed image result")
        pngs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return FileResponse(pngs[0])
    else:
        # Default to original input
        input_path = job_dir / "input" / "input.png"
        if not input_path.exists():
            raise HTTPException(status_code=404, detail="Original image not found")
        return FileResponse(input_path)


@router.get("/result/{job_id}/docx")
def get_docx(job_id: str):
    path = BASE_JOBS / job_id / "output.docx"
    if not path.exists():
        raise HTTPException(status_code=404, detail="DOCX not found")
    return FileResponse(path, filename="output.docx")


@router.get("/history")
def get_history(db: Session = Depends(get_db)):
    repo = HistoryRepo(db)
    items = repo.get_all()
    
    return [
        {
            "id": item.id,
            "job_id": item.job_id,
            "name": item.filename,
            "date": item.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "size": item.size,
            "path": Path(item.docx_path).name,
            "text": item.text
        }
        for item in items
    ]

@router.get("/history/by-job/{job_id}")
def get_history_by_job_id(job_id: str, db: Session = Depends(get_db)):
    repo = HistoryRepo(db)
    item = repo.get_by_job_id(job_id)
    if not item:
        raise HTTPException(status_code=404, detail="Record not found")
    
    return {
        "id": item.id,
        "job_id": item.job_id,
        "name": item.filename,
        "date": item.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "size": item.size,
        "path": Path(item.docx_path).name,
        "text": item.text
    }

@router.put("/history/{id_or_job_id}")
async def update_history(id_or_job_id: str, update: HistoryUpdate, db: Session = Depends(get_db)):
    repo = HistoryRepo(db)
    
    # Try finding by integer ID first if it's numeric
    item = None
    if id_or_job_id.isdigit():
        item = repo.get_by_id(int(id_or_job_id))
    
    # If not found or not numeric, try finding by job_id
    if not item:
        item = repo.get_by_job_id(id_or_job_id)
        
    if not item:
        raise HTTPException(status_code=404, detail="Record not found")
    
    history_id = item.id
    
    # Update text in DB
    repo.update_text(history_id, update.text)
    
    # Regenerate the physical .docx file
    try:
        docx_path = Path(item.docx_path)
        # Split text by newlines for paragraph creation
        # Remove simple HTML tags that Quill might insert if we want a clean docx
        # But for now, let's just use the raw text split by newlines
        import re
        clean_text = re.sub('<[^<]+?>', '', update.text)
        lines = clean_text.split('\n')
        
        await run_in_threadpool(make_docx, lines, docx_path)
        
        # Update size in DB after regeneration
        if docx_path.exists():
            item.size = docx_path.stat().st_size
            db.commit()
            
    except Exception as e:
        print(f"Failed to regenerate DOCX: {e}")
        # We still return success since the DB text was updated

    return {"status": "updated", "size": item.size}

@router.get("/doc/{filename}")
def download_doc(filename: str):
    path = Path("doc") / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Document not found")
    return FileResponse(path, filename=filename)

@router.delete("/history/{history_id}")
def delete_history(history_id: int, db: Session = Depends(get_db)):
    repo = HistoryRepo(db)
    item = repo.get_by_id(history_id)
    if not item:
        raise HTTPException(status_code=404, detail="Record not found")
    
    # Optional: Delete the physical file too
    try:
        p = Path(item.docx_path)
        if p.exists():
            p.unlink()
    except Exception as e:
        print(f"Failed to delete file: {e}")

    repo.delete(history_id)
    return {"status": "deleted"}

@router.delete("/history/by-job/{job_id}")
def delete_history_by_job(job_id: str, db: Session = Depends(get_db)):
    repo = HistoryRepo(db)
    item = repo.get_by_job_id(job_id)
    if not item:
        raise HTTPException(status_code=404, detail="Record not found")
    
    # Optional: Delete the physical file too
    try:
        p = Path(item.docx_path)
        if p.exists():
            p.unlink()
    except Exception as e:
        print(f"Failed to delete file: {e}")

    repo.delete_by_job_id(job_id)
    return {"status": "deleted"}
