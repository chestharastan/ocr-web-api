import os
import sys
from pathlib import Path
from datetime import datetime
from sqlalchemy.orm import Session

# Add current dir to path to import app
sys.path.append(os.getcwd())

from app.db.session import SessionLocal, Base, engine
from app.models.history import History

def migrate():
    # Make sure tables exist
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    doc_dir = Path("doc")
    
    if not doc_dir.exists():
        print("No doc directory found.")
        return

    print(f"Migrating files from {doc_dir.absolute()}...")
    
    count = 0
    for p in doc_dir.glob("*.docx"):
        # Check if already in DB
        exists = db.query(History).filter(History.docx_path == str(p)).first()
        if exists:
            # print(f"Skipping {p.name}, already in DB.")
            continue
            
        stats = p.stat()
        history_item = History(
            job_id="migrated",
            filename=p.name,
            docx_path=str(p),
            text="Migrated from existing file",
            size=stats.st_size,
            created_at=datetime.fromtimestamp(stats.st_mtime)
        )
        db.add(history_item)
        count += 1
    
    db.commit()
    db.close()
    print(f"Successfully migrated {count} items to the database.")

if __name__ == "__main__":
    migrate()
