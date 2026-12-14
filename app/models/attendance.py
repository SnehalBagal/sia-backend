from sqlalchemy import Column, Integer, String, DateTime, Date, Text
from datetime import datetime, date
from app.database.db import Base


class Attendance(Base):
    __tablename__ = "attendance"

    id = Column(Integer, primary_key=True, index=True)

    username = Column(String(100))

    login_time = Column(DateTime(timezone=True), nullable=True)

    logout_time = Column(DateTime(timezone=True), nullable=True)

    work_date = Column(Date, nullable=True)

    total_hours = Column(String(50), nullable=True)

    work_report = Column(Text, nullable=True)