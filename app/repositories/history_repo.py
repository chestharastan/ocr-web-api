from sqlalchemy.orm import Session
from app.models.history import History

class HistoryRepo:
    def __init__(self, db: Session):
        self.db = db

    def create(self, job_id: str, filename: str, docx_path: str, text: str, size: int):
        db_history = History(
            job_id=job_id,
            filename=filename,
            docx_path=docx_path,
            text=text,
            size=size
        )
        self.db.add(db_history)
        self.db.commit()
        self.db.refresh(db_history)
        return db_history

    def get_all(self):
        return self.db.query(History).order_by(History.created_at.desc()).all()

    def delete(self, history_id: int):
        db_history = self.db.query(History).filter(History.id == history_id).first()
        if db_history:
            self.db.delete(db_history)
            self.db.commit()
            return True
        return False

    def get_by_id(self, history_id: int):
        return self.db.query(History).filter(History.id == history_id).first()

    def get_by_job_id(self, job_id: str):
        return self.db.query(History).filter(History.job_id == job_id).first()

    def update_text(self, history_id: int, text: str):
        db_history = self.get_by_id(history_id)
        if db_history:
            db_history.text = text
            self.db.commit()
            self.db.refresh(db_history)
            return db_history
        return None

    def delete_by_job_id(self, job_id: str):
        db_history = self.get_by_job_id(job_id)
        if db_history:
            self.db.delete(db_history)
            self.db.commit()
            return True
        return False
