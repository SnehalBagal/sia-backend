
from app.database.db import engine, Base
from sqlalchemy import text

# 1. Verify database before doing anything
with engine.connect() as conn:
    database_name = conn.execute(
        text("SELECT current_database()")
    ).scalar()

    print("Connected database:", database_name)

    if database_name != "sia_dev":
        raise RuntimeError(
            "STOP: Not connected to sia_dev!"
        )

# 2. Import main to register all SIA models
import main

# 3. Create missing tables in development database
Base.metadata.create_all(bind=engine)

# 4. Display registered tables
print("\nSIA DEVELOPMENT TABLES:")

for table_name in sorted(Base.metadata.tables):
    print("-", table_name)

print("\nSIA development setup completed!")
