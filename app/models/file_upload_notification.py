

from sqlalchemy import Column, Integer, String, DateTime, Boolean
from datetime import datetime
from app.database.db import Base


class FileUploadNotification(Base):
    __tablename__ = "file_upload_notifications"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    uploaded_by = Column(String(100), nullable=False)
    recipient_username = Column(String(50), nullable=False, index=True)

    # Link notification to the uploaded file
    uploaded_file_id = Column(Integer, nullable=True, index=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False)

    is_seen = Column(Boolean, default=False, nullable=False)
    is_downloaded = Column(Boolean, default=False, nullable=False)

