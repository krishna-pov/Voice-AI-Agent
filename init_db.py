from pathlib import Path
from database import get_connection

schema_path = Path(__file__).parent / "schema.sql"

schema = schema_path.read_text(encoding="utf-8")

with get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute(schema)

print("Database tables created successfully")