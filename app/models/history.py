from sqlalchemy import Column, String, Integer, DateTime, Text
from datetime import datetime
from app.db.session import Base

class History(Base):
    __tablename__ = "history"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String, index=True)
    filename = Column(String)
    docx_path = Column(String)
    text = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    size = Column(Integer, default=0)
