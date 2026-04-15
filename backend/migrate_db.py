import sqlite3
import os

db_path = r'd:\AarogyaAI\backend\medical_app.db'
if not os.path.exists(db_path):
    print(f"DB not found at {db_path}")
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    # Check if column exists by trying to add it
    print("Attempting to add recipient_type column...")
    cursor.execute("ALTER TABLE notifications ADD COLUMN recipient_type TEXT DEFAULT 'patient'")
    conn.commit()
    print("SUCCESS: Added recipient_type column")
except Exception as e:
    if "duplicate column name" in str(e).lower():
        print("Column recipient_type already exists")
    else:
        print(f"Error adding column: {e}")

conn.close()
