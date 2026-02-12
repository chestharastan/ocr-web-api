import os
import sys
import json
from pathlib import Path
from datetime import datetime
from sqlalchemy.orm import Session

# Add current dir to path to import app
sys.path.append(os.getcwd())

from app.db.session import SessionLocal, Base, engine
from app.models.history import History

def parse_system_results(txt_path: Path):
    if not txt_path.exists():
        return []
    
    all_lines = []
    with txt_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line: continue
            if "\t" not in line: continue
            _, js = line.split("\t", 1)
            items = json.loads(js)
            for item in items:
                t = (item.get("transcription") or "").strip()
                if t: all_lines.append(t)
    return all_lines

def migrate_jobs():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    
    jobs_dir = Path("storage/jobs")
    doc_dir = Path("doc")
    
    if not jobs_dir.exists():
        print("No jobs directory found.")
        return

    print("Migrating full job data to database...")
    count = 0
    
    # Iterate through all job folders
    for job_folder in jobs_dir.iterdir():
        if not job_folder.is_dir(): continue
        
        job_id = job_folder.name
        docx_path = job_folder / "output.docx"
        results_txt = job_folder / "inference_results" / "system_results.txt"
        
        if not docx_path.exists(): continue
        
        # Check if already in DB
        exists = db.query(History).filter(History.job_id == job_id).first()
        if exists: continue
        
        # Extract text from results.txt for better fidelity
        text_lines = parse_system_results(results_txt)
        full_text = "\n".join(text_lines)
        
        # Find the matching file in the 'doc' folder if possible, or use the one in job folder
        # The 'doc' folder usually has the final cleaned name
        stats = docx_path.stat()
        created_at = datetime.fromtimestamp(stats.st_mtime)
        
        history_item = History(
            job_id=job_id,
            filename=f"OCR_{job_id[:8]}.docx",
            docx_path=str(docx_path),
            text=full_text,
            size=stats.st_size,
            created_at=created_at
        )
        db.add(history_item)
        count += 1
        
    db.commit()
    db.close()
    print(f"Successfully migrated {count} full jobs to the database.")

if __name__ == "__main__":
    migrate_jobs()
