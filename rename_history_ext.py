import os
import sys
from pathlib import Path

# Add current dir to path to import app
sys.path.append(os.getcwd())

from app.db.session import SessionLocal
from app.models.history import History

def rename_existing():
    db = SessionLocal()
    items = db.query(History).all()
    count = 0
    for item in items:
        if item.filename.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
            old_name = item.filename
            new_name = Path(old_name).with_suffix('.docx').name
            item.filename = new_name
            count += 1
            print(f"Renamed: {old_name} -> {new_name}")
    
    db.commit()
    db.close()
    print(f"Successfully updated {count} history records.")

if __name__ == "__main__":
    rename_existing()
