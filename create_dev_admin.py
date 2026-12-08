
from getpass import getpass
from datetime import date

from sqlalchemy import text
from app.database.db import engine, SessionLocal
from app.models.employee import Employee
from app.security import hash_password

# Verify development database
with engine.connect() as conn:
    db_name = conn.execute(
        text("SELECT current_database()")
    ).scalar()

if db_name != "sia_dev":
    raise RuntimeError("STOP: Wrong database!")

print("Connected database:", db_name)

username = input("Enter username [devadmin]: ").strip() or "devadmin"

password = getpass("Enter new password: ")
confirm = getpass("Confirm password: ")

if len(password) < 10:
    raise ValueError("Password must have at least 10 characters.")

if password != confirm:
    raise ValueError("Passwords do not match.")

db = SessionLocal()

try:
    existing = db.query(Employee).filter(
        Employee.username == username
    ).first()

    if existing:
        raise ValueError("Username already exists.")

    admin = Employee(
        full_name="Development Administrator",
        username=username,
        password=hash_password(password),
        email="devadmin@local.test",
        role="admin",
        department="Management",
        designation="Development Administrator",
        joining_date=date.today(),
        status="active"
    )

    db.add(admin)
    db.commit()

    print("\nSUCCESS: Development administrator created!")
    print("Username:", username)
    print("Database:", db_name)

except Exception:
    db.rollback()
    raise

finally:
    db.close()
