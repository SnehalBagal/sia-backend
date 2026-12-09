from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from app.database.db import Base


class UploadedFile(Base):
    __tablename__ = "uploaded_files"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    # Existing column stores the Google Drive file ID; no DB migration needed.
    file_path = Column(String(255), nullable=False)
    uploaded_by = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
