
import os
from dotenv import load_dotenv

load_dotenv()

from sqlalchemy import create_engine, text


from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv("DATABASE_URL")

if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgres://",
        "postgresql+psycopg://",
        1
    )

elif DATABASE_URL and DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgresql://",
        "postgresql+psycopg://",
        1
    )
if not DATABASE_URL:
    MYSQLHOST = os.getenv("MYSQLHOST")
    MYSQLPORT = os.getenv("MYSQLPORT")
    MYSQLUSER = os.getenv("MYSQLUSER")
    MYSQLPASSWORD = os.getenv("MYSQLPASSWORD")
    MYSQLDATABASE = os.getenv("MYSQLDATABASE")

    DATABASE_URL = (
        f"mysql+pymysql://{MYSQLUSER}:{MYSQLPASSWORD}"
        f"@{MYSQLHOST}:{MYSQLPORT}/{MYSQLDATABASE}"
    )


if DATABASE_URL.startswith("postgresql"):
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_recycle=280,
        connect_args={
            "options": "-csearch_path=defaultdb,public"
        }
    )
else:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_recycle=280,
    )

# Safety protection for local development
if os.getenv("SIA_ENV") == "development":
    with engine.connect() as conn:
        db_name = conn.execute(
            text("SELECT current_database()")
        ).scalar()

        if db_name != "sia_dev":
            raise RuntimeError(
                f"SAFETY ERROR: Expected sia_dev, connected to {db_name}"
            )

    print("DEVELOPMENT DATABASE VERIFIED:", db_name)


SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()
