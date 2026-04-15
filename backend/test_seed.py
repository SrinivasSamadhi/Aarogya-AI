import sqlite3
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))
from database import Database
from werkzeug.security import generate_password_hash

db = Database('medical_app.db')
conn = sqlite3.connect('medical_app.db')
cursor = conn.cursor()

cursor.execute('DELETE FROM users WHERE email = ?', ('patient@test.com',))
cursor.execute('DELETE FROM doctors WHERE email = ?', ('doctor@test.com',))

cursor.execute('INSERT INTO users (username, full_name, email, password, gender, date_of_birth) VALUES (?, ?, ?, ?, ?, ?)', ('testpatient', 'Test Patient', 'patient@test.com', generate_password_hash('password123'), 'Male', '2000-01-01'))
patient_id = cursor.lastrowid

cursor.execute('INSERT INTO doctors (username, email, password, full_name, specialization, experience_years) VALUES (?, ?, ?, ?, ?, ?)', ('testdoctor', 'doctor@test.com', generate_password_hash('password123'), 'Test Doctor', 'General', 10))
doctor_id = cursor.lastrowid

cursor.execute('INSERT INTO appointments (user_id, doctor_id, doctor_name, specialization, appointment_date, appointment_time, status, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)', (patient_id, doctor_id, 'Test Doctor', 'General', '2026-12-01', '10:00', 'approved', 'Test notes'))
apt_id = cursor.lastrowid

cursor.execute('INSERT INTO health_records (user_id, filename, original_filename, file_type, file_size, category, description) VALUES (?, ?, ?, ?, ?, ?, ?)', (patient_id, 'test_record.pdf', 'test_record.pdf', 'application/pdf', 1024, 'Lab Report', 'Test report for doctor visibility'))

conn.commit()
conn.close()

print(f"Seeding complete! Patient ID: {patient_id}, Doctor ID: {doctor_id}, Apt ID: {apt_id}")
