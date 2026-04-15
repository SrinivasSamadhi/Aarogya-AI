"""
seed_availability.py
Creates the doctor_availability table (if missing) and seeds
Mon-Sat 9am-5pm working hours for every doctor in the DB.
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'medical_app.db')

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

# 1. Create table if it doesn't exist
c.execute('''
    CREATE TABLE IF NOT EXISTS doctor_availability (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        doctor_id        INTEGER NOT NULL,
        day_of_week      INTEGER NOT NULL,  -- 0=Mon, 6=Sun
        start_time       TEXT    NOT NULL,  -- HH:MM
        end_time         TEXT    NOT NULL,  -- HH:MM
        slot_duration    INTEGER NOT NULL DEFAULT 30,
        max_appointments INTEGER NOT NULL DEFAULT 1,
        is_available     INTEGER NOT NULL DEFAULT 1,
        FOREIGN KEY (doctor_id) REFERENCES doctors(id),
        UNIQUE (doctor_id, day_of_week, start_time)
    )
''')
conn.commit()
print("✅ Table doctor_availability ensured.")

# 2. Get all doctors
c.execute('SELECT id, full_name FROM doctors')
doctors = c.fetchall()
print(f"Found {len(doctors)} doctor(s): {[d[1] for d in doctors]}")

# 3. Seed Mon(0) through Sat(5) with 9:00–17:00 slots, 30-min, max 1 appointment
days = list(range(6))  # 0=Mon … 5=Sat
inserted = 0
for doc_id, doc_name in doctors:
    for day in days:
        try:
            c.execute('''
                INSERT INTO doctor_availability
                    (doctor_id, day_of_week, start_time, end_time, slot_duration, max_appointments, is_available)
                VALUES (?, ?, ?, ?, ?, ?, 1)
            ''', (doc_id, day, '09:00', '17:00', 30, 1))
            inserted += 1
        except sqlite3.IntegrityError:
            pass  # Already seeded

conn.commit()
conn.close()
print(f"✅ Inserted {inserted} availability rows (Mon-Sat 09:00-17:00, 30-min slots).")
print("   Doctors now have slots available for all weekdays.")
