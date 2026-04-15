import sqlite3
from datetime import datetime
import bcrypt

class Database:
    def __init__(self, db_name='medical_app.db'):
        self.db_name = db_name
        self.init_database()
    
    def get_connection(self):
        return sqlite3.connect(self.db_name)
    
    def init_database(self):
        """Initialize all database tables"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Patients table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password BLOB NOT NULL,
                full_name TEXT NOT NULL,
                phone TEXT,
                date_of_birth DATE,
                gender TEXT,
                role TEXT DEFAULT 'patient',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Doctors table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS doctors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password BLOB NOT NULL,
                full_name TEXT NOT NULL,
                phone TEXT,
                specialization TEXT NOT NULL,
                qualification TEXT,
                experience_years INTEGER,
                role TEXT DEFAULT 'doctor',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Predictions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                disease_type TEXT NOT NULL,
                prediction_result TEXT NOT NULL,
                confidence REAL,
                input_data TEXT,
                prediction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Appointments table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                prediction_id INTEGER,
                doctor_id INTEGER,
                doctor_name TEXT NOT NULL,
                specialization TEXT NOT NULL,
                appointment_date DATE NOT NULL,
                appointment_time TIME NOT NULL,
                status TEXT DEFAULT 'pending',
                notes TEXT,
                doctor_notes TEXT,
                reason TEXT,
                approved_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (doctor_id) REFERENCES doctors (id)
            )
        ''')
        
        # Doctor Availability table (for slot-based booking)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS doctor_availability (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doctor_id INTEGER NOT NULL,
                day_of_week INTEGER NOT NULL,
                start_time TIME NOT NULL,
                end_time TIME NOT NULL,
                slot_duration INTEGER DEFAULT 30,
                max_appointments INTEGER DEFAULT 1,
                is_available INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (doctor_id) REFERENCES doctors (id),
                UNIQUE(doctor_id, day_of_week, start_time)
            )
        ''')

        # Notifications table
        # Vitals tracking table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS vitals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                systolic_bp INTEGER,
                diastolic_bp INTEGER,
                blood_sugar REAL,
                bmi REAL,
                heart_rate INTEGER,
                spo2 REAL,
                notes TEXT,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        # Notifications table

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                message TEXT NOT NULL,
                type TEXT DEFAULT 'info',
                recipient_type TEXT DEFAULT 'patient',
                is_read INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                appointment_id INTEGER NOT NULL,
                sender_id INTEGER NOT NULL,
                sender_role TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (appointment_id) REFERENCES appointments (id)
            )
        ''')

        # Health Records table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS health_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                original_filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                category TEXT DEFAULT 'general',
                description TEXT,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')


        # Prescriptions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS prescriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                appointment_id INTEGER NOT NULL,
                doctor_id INTEGER NOT NULL,
                patient_id INTEGER NOT NULL,
                diagnosis TEXT,
                medicines TEXT,
                instructions TEXT,
                follow_up_date DATE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (appointment_id) REFERENCES appointments (id),
                FOREIGN KEY (doctor_id) REFERENCES doctors (id),
                FOREIGN KEY (patient_id) REFERENCES users (id)
            )
        ''')

        conn.commit()
        conn.close()
        
         
        self.insert_sample_doctors()
    
    # ---------------- DOCTOR SETUP ----------------
    def insert_sample_doctors(self):
        """Insert sample doctors if DB is empty, and seed their availability"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM doctors')
        if cursor.fetchone()[0] == 0:
            password = bcrypt.hashpw("doctor123".encode('utf-8'), bcrypt.gensalt())
            
            doctors = [
                ('dr.sarah', 'dr.sarah@hospital.com', password, 'Dr. Sarah Johnson', 
                 '555-0101', 'Diabetologist', 'MD, Endocrinology', 10),
                ('dr.michael', 'dr.michael@hospital.com', password, 'Dr. Michael Chen', 
                 '555-0102', 'Cardiologist', 'MD, Cardiology', 15),
                ('dr.emily', 'dr.emily@hospital.com', password, 'Dr. Emily Davis', 
                 '555-0103', 'Hepatologist', 'MD, Gastroenterology', 12),
                ('dr.robert', 'dr.robert@hospital.com', password, 'Dr. Robert Williams', 
                 '555-0104', 'Nephrologist', 'MD, Nephrology', 8)
            ]
            
            cursor.executemany('''
                INSERT INTO doctors (username, email, password, full_name, phone, 
                                   specialization, qualification, experience_years)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', doctors)
            conn.commit()

        # Seed Mon-Sat availability (9am-5pm, 30-min slots) for any doctor missing it
        cursor.execute('SELECT id FROM doctors')
        all_doctor_ids = [r[0] for r in cursor.fetchall()]
        for doc_id in all_doctor_ids:
            for day in range(6):  # 0=Mon … 5=Sat
                try:
                    cursor.execute('''
                        INSERT INTO doctor_availability
                            (doctor_id, day_of_week, start_time, end_time,
                             slot_duration, max_appointments, is_available)
                        VALUES (?, ?, '09:00', '17:00', 30, 1, 1)
                    ''', (doc_id, day))
                except Exception:
                    pass  # Slot already exists — skip silently
        conn.commit()
        conn.close()
    
    # ---------------- PATIENT AUTH ----------------
    def create_user(self, username, email, password, full_name, phone=None, dob=None, gender=None):
        """Create a new patient"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        try:
            cursor.execute('''
                INSERT INTO users (username, email, password, full_name, phone, date_of_birth, gender, role)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'patient')
            ''', (username, email, hashed_password, full_name, phone, dob, gender))
            
            user_id = cursor.lastrowid
            conn.commit()
            return user_id
        except sqlite3.IntegrityError:
            return None
        finally:
            conn.close()

    def verify_user(self, username, password):
        """Verify a patient during login"""
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, username, email, password, full_name FROM users WHERE username=?", (username,))
        user = cur.fetchone()
        conn.close()

        if user:
            stored_hash = user[3]
            if isinstance(stored_hash, str):
                stored_hash = stored_hash.encode('utf-8')

            if bcrypt.checkpw(password.encode('utf-8'), stored_hash):
                return {
                    'id': user[0],
                    'username': user[1],
                    'email': user[2],
                    'full_name': user[4],
                    'role': 'patient'
                }
        return None

    def get_user_by_id(self, user_id):
        """Fetch patient details by ID (used for booking and emails)"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, username, email, full_name, phone, date_of_birth, gender
            FROM users WHERE id = ?
        ''', (user_id,))
        user = cursor.fetchone()
        conn.close()
        if user:
            return {
                'id': user[0],
                'username': user[1],
                'email': user[2],
                'full_name': user[3],
                'phone': user[4],
                'date_of_birth': user[5],
                'gender': user[6],
                'role': 'patient'
            }
        return None

    # ---------------- DOCTOR AUTH ----------------
    def verify_doctor(self, username, password):
        """Verify doctor login"""
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, username, email, password, full_name, phone, specialization
            FROM doctors WHERE username=?
        """, (username,))
        doctor = cur.fetchone()
        conn.close()

        print(f"🧠 Checking doctor {username}: {doctor}")   

        if doctor:
            stored_hash = doctor[3]
            print(f"Stored hash: {stored_hash}")   

            if isinstance(stored_hash, str):
                stored_hash = stored_hash.encode('utf-8')

            print(f"CheckPW: {bcrypt.checkpw(password.encode('utf-8'), stored_hash)}")   

            if bcrypt.checkpw(password.encode('utf-8'), stored_hash):
                return {
                    'id': doctor[0],
                    'username': doctor[1],
                    'email': doctor[2],
                    'full_name': doctor[4],
                    'phone': doctor[5],
                    'specialization': doctor[6],
                    'role': 'doctor'
                }
        return None


  
    def get_doctor_by_username(self, username):
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, username, email, full_name, phone, specialization, role
            FROM doctors WHERE username=?
        """, (username,))
        row = cur.fetchone()
        conn.close()
        if not row: return None
        return {
            'id': row[0], 'username': row[1], 'email': row[2],
            'full_name': row[3], 'phone': row[4],
            'specialization': row[5], 'role': row[6] or 'doctor'
        }


    def get_all_doctors(self):
        """List of all doctors"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, full_name, specialization, qualification, experience_years
            FROM doctors
            ORDER BY full_name
        ''')
        doctors = cursor.fetchall()
        conn.close()
        
        return [{
            'id': d[0],
            'full_name': d[1],
            'specialization': d[2],
            'qualification': d[3],
            'experience_years': d[4]
        } for d in doctors]

    # ---------------- PREDICTIONS ----------------
    def save_prediction(self, user_id, disease_type, prediction_result, confidence, input_data):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO predictions (user_id, disease_type, prediction_result, confidence, input_data)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, disease_type, prediction_result, confidence, str(input_data)))
        prediction_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return prediction_id
    
    def get_user_predictions(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, disease_type, prediction_result, confidence, prediction_date
            FROM predictions
            WHERE user_id = ?
            ORDER BY prediction_date DESC
        ''', (user_id,))
        predictions = cursor.fetchall()
        conn.close()
        return [{
            'id': p[0],
            'disease_type': p[1],
            'prediction_result': p[2],
            'confidence': p[3],
            'prediction_date': p[4]
        } for p in predictions]

    def get_prediction_by_id(self, prediction_id, user_id):
        """Fetch a single prediction with full input_data for report generation."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, disease_type, prediction_result, confidence, input_data, prediction_date
            FROM predictions
            WHERE id = ? AND user_id = ?
        ''', (prediction_id, user_id))
        row = cursor.fetchone()
        conn.close()
        if not row:
            return None
        return {
            'id': row[0],
            'disease_type': row[1],
            'prediction_result': row[2],
            'confidence': row[3],
            'input_data': row[4],
            'prediction_date': row[5],
        }


    # ---------------- APPOINTMENTS ----------------
    def save_appointment(self, user_id, prediction_id, doctor_name, specialization, appointment_date, appointment_time, notes=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM doctors WHERE full_name = ?', (doctor_name,))
        doctor = cursor.fetchone()
        doctor_id = doctor[0] if doctor else None
        
        cursor.execute('''
            INSERT INTO appointments (user_id, prediction_id, doctor_id, doctor_name, specialization, appointment_date, appointment_time, notes, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending')
        ''', (user_id, prediction_id, doctor_id, doctor_name, specialization, appointment_date, appointment_time, notes))
        appointment_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return appointment_id, doctor_id
    
    def get_user_appointments(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, doctor_name, specialization, appointment_date, appointment_time, status, notes, doctor_notes, created_at
            FROM appointments
            WHERE user_id = ?
            ORDER BY appointment_date DESC, appointment_time DESC
        ''', (user_id,))
        appointments = cursor.fetchall()
        conn.close()
        return [{
            'id': a[0],
            'doctor_name': a[1],
            'specialization': a[2],
            'appointment_date': a[3],
            'appointment_time': a[4],
            'status': a[5],
            'notes': a[6],
            'doctor_notes': a[7],
            'created_at': a[8]
        } for a in appointments]

    def get_doctor_appointments(self, doctor_id=None, status=None):
        """Return doctor's appointments list"""
        conn = self.get_connection()
        cursor = conn.cursor()
        query = '''
            SELECT a.id, u.full_name, u.email, u.phone, u.gender,
                   a.doctor_name, a.specialization, a.appointment_date, a.appointment_time,
                   a.status, a.notes, a.created_at,
                   p.disease_type, p.prediction_result, p.confidence, u.id AS patient_id
            FROM appointments a
            JOIN users u ON a.user_id = u.id
            LEFT JOIN predictions p ON a.prediction_id = p.id
        '''
        conditions = []
        params = []
        if doctor_id:
            conditions.append('a.doctor_id = ?')
            params.append(doctor_id)
        if status:
            conditions.append('a.status = ?')
            params.append(status)
        if conditions:
            query += ' WHERE ' + ' AND '.join(conditions)
        query += ' ORDER BY a.appointment_date DESC, a.appointment_time DESC'
        cursor.execute(query, params)
        appointments = cursor.fetchall()
        conn.close()
        return [{
            'id': apt[0],
            'patient_name': apt[1],
            'patient_email': apt[2],
            'patient_phone': apt[3],
            'patient_gender': apt[4],
            'doctor_name': apt[5],
            'specialization': apt[6],
            'appointment_date': apt[7],
            'appointment_time': apt[8],
            'status': apt[9],
            'notes': apt[10],
            'created_at': apt[11],
            'disease_type': apt[12],
            'prediction_result': apt[13],
            'confidence': apt[14],
            'patient_id': apt[15],
        } for apt in appointments]

    def get_doctor_appointments_by_username(self, username):
        """Return all appointments where this doctor’s username matches"""
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT a.*, d.username FROM appointments a
            JOIN doctors d ON a.doctor_id = d.id
            WHERE d.username = ?
        """, (username,))
        rows = cur.fetchall()
        columns = [desc[0] for desc in cur.description]
        conn.close()
        return [dict(zip(columns, row)) for row in rows]
    def check_slot(self, doctor_name, appointment_date, appointment_time):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id FROM appointments
            WHERE doctor_name = ?
            AND appointment_date = ?
            AND appointment_time = ?
            AND status IN ('pending', 'approved')
        """, (doctor_name, appointment_date, appointment_time))

        result = cursor.fetchone()
        conn.close()

        return result is not None


    def update_appointment_status(self, appointment_id, status, doctor_id=None, reason=None):
        conn = self.get_connection()
        cur = conn.cursor()

         
        cur.execute("""
            UPDATE appointments
            SET status = ?, reason = ?, doctor_id = ?
            WHERE id = ?
        """, (status, reason, doctor_id, appointment_id))
        conn.commit()

         
        cur.execute("""
            SELECT u.id, u.email AS patient_email,
                u.full_name AS patient_name,
                a.appointment_date,
                a.appointment_time,
                a.doctor_name,
                a.specialization
            FROM appointments a
            JOIN users u ON a.user_id = u.id
            WHERE a.id = ?
        """, (appointment_id,))
        
        details = cur.fetchone()
        conn.close()
        return details



    def get_appointment_statistics(self, doctor_id=None):
        """Return summary stats for a doctor"""
        conn = self.get_connection()
        cursor = conn.cursor()
        where_clause = 'WHERE doctor_id = ?' if doctor_id else ''
        params = [doctor_id] if doctor_id else []
        
        cursor.execute(f'SELECT COUNT(*) FROM appointments {where_clause}', params)
        total = cursor.fetchone()[0]
        cursor.execute(f'SELECT COUNT(*) FROM appointments {where_clause} {"AND" if doctor_id else "WHERE"} status = "pending"', params)
        pending = cursor.fetchone()[0]
        cursor.execute(f'SELECT COUNT(*) FROM appointments {where_clause} {"AND" if doctor_id else "WHERE"} status = "approved"', params)
        approved = cursor.fetchone()[0]
        cursor.execute(f'SELECT COUNT(*) FROM appointments {where_clause} {"AND" if doctor_id else "WHERE"} status = "rejected"', params)
        rejected = cursor.fetchone()[0]
        conn.close()
        
        return {
            'total': total,
            'pending': pending,
            'approved': approved,
            'rejected': rejected
        }
     
    # ---------------- DOCTOR AVAILABILITY MANAGEMENT ----------------
    def set_doctor_availability(self, doctor_id, day_of_week, start_time, end_time, 
                                slot_duration=30, max_appointments=1):
        """
        Set availability for a doctor on a specific day and time slot
        day_of_week: 0=Monday, 1=Tuesday, ..., 6=Sunday
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO doctor_availability 
                (doctor_id, day_of_week, start_time, end_time, slot_duration, max_appointments)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (doctor_id, day_of_week, start_time, end_time, slot_duration, max_appointments))
            
            availability_id = cursor.lastrowid
            conn.commit()
            return availability_id
        except sqlite3.IntegrityError:
            # Duplicate slot, update existing
            cursor.execute('''
                UPDATE doctor_availability
                SET end_time = ?, slot_duration = ?, max_appointments = ?, is_available = 1
                WHERE doctor_id = ? AND day_of_week = ? AND start_time = ?
            ''', (end_time, slot_duration, max_appointments, doctor_id, day_of_week, start_time))
            conn.commit()
            return None
        finally:
            conn.close()
    
    def get_doctor_availability(self, doctor_id, day_of_week=None):
        """
        Get availability slots for a doctor
        If day_of_week is None, return all availability
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if day_of_week is not None:
            cursor.execute('''
                SELECT id, day_of_week, start_time, end_time, slot_duration, 
                       max_appointments, is_available
                FROM doctor_availability
                WHERE doctor_id = ? AND day_of_week = ? AND is_available = 1
                ORDER BY start_time
            ''', (doctor_id, day_of_week))
        else:
            cursor.execute('''
                SELECT id, day_of_week, start_time, end_time, slot_duration, 
                       max_appointments, is_available
                FROM doctor_availability
                WHERE doctor_id = ? AND is_available = 1
                ORDER BY day_of_week, start_time
            ''', (doctor_id,))
        
        slots = cursor.fetchall()
        conn.close()
        
        return [{
            'id': slot[0],
            'day_of_week': slot[1],
            'start_time': slot[2],
            'end_time': slot[3],
            'slot_duration': slot[4],
            'max_appointments': slot[5],
            'is_available': slot[6]
        } for slot in slots]
    
    def delete_doctor_availability(self, availability_id, doctor_id):
        """Delete a specific availability slot"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            DELETE FROM doctor_availability 
            WHERE id = ? AND doctor_id = ?
        ''', (availability_id, doctor_id))
        
        deleted_count = cursor.rowcount
        conn.commit()
        conn.close()
        return deleted_count > 0
    
    def toggle_availability(self, availability_id, doctor_id, is_available):
        """Enable or disable a specific availability slot"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE doctor_availability
            SET is_available = ?
            WHERE id = ? AND doctor_id = ?
        ''', (is_available, availability_id, doctor_id))
        
        updated_count = cursor.rowcount
        conn.commit()
        conn.close()
        return updated_count > 0
    
    def get_available_slots_for_date(self, doctor_id, target_date):
        """
        Get available booking slots for a specific date.
        Returns time slots that are not fully booked.
        target_date: datetime.date object or string in YYYY-MM-DD format
        """
        import datetime

        if isinstance(target_date, str):
            target_date = datetime.datetime.strptime(target_date, '%Y-%m-%d').date()

        day_of_week = target_date.weekday()  # 0=Monday, 6=Sunday

        conn = self.get_connection()
        cursor = conn.cursor()

        # Get doctor's availability for this day (also fetch doctor_name for appointment lookup)
        cursor.execute('''
            SELECT da.id, da.start_time, da.end_time, da.slot_duration, da.max_appointments,
                   d.full_name
            FROM doctor_availability da
            JOIN doctors d ON da.doctor_id = d.id
            WHERE da.doctor_id = ? AND da.day_of_week = ? AND da.is_available = 1
        ''', (doctor_id, day_of_week))

        availability_slots = cursor.fetchall()

        if not availability_slots:
            conn.close()
            return []

        available_slots = []

        for avail_slot in availability_slots:
            slot_id, start_time, end_time, slot_duration, max_appointments, doctor_name = avail_slot

            # Parse start and end times
            start_h, start_m = map(int, start_time.split(':'))
            end_h,   end_m   = map(int, end_time.split(':'))

            # Use timedelta arithmetic so we can properly advance
            slot_delta   = datetime.timedelta(minutes=slot_duration)
            current_dt   = datetime.datetime(2000, 1, 1, start_h, start_m)
            end_dt       = datetime.datetime(2000, 1, 1, end_h, end_m)
            date_str     = target_date.strftime('%Y-%m-%d')

            while current_dt < end_dt:
                time_str = current_dt.strftime('%H:%M')

                # Count bookings by doctor_name (doctor_id is NULL for patient bookings)
                cursor.execute('''
                    SELECT COUNT(*) FROM appointments
                    WHERE (doctor_name = ? OR doctor_id = ?)
                      AND appointment_date = ?
                      AND appointment_time = ?
                      AND status != 'rejected'
                ''', (doctor_name, doctor_id, date_str, time_str))

                booked_count = cursor.fetchone()[0]

                if booked_count < max_appointments:
                    available_slots.append({
                        'time': time_str,
                        'available_spots': max_appointments - booked_count,
                        'max_appointments': max_appointments
                    })

                # ✅ Advance to next slot (this was the missing line causing the infinite loop)
                current_dt += slot_delta

        conn.close()
        return sorted(available_slots, key=lambda x: x['time'])


    # ---------------- ANALYTICS & REPORTING ----------------
    def get_prediction_trends(self, days=30, user_id=None):
        """
        Get prediction trends over time (for line chart)
        Returns daily count of predictions grouped by result
        """
        import datetime
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Calculate date range
        end_date = datetime.date.today()
        start_date = end_date - datetime.timedelta(days=days)
        
        where_clause = 'WHERE prediction_date >= ?'
        params = [start_date.strftime('%Y-%m-%d')]
        
        if user_id:
            where_clause += ' AND user_id = ?'
            params.append(user_id)
        
        cursor.execute(f'''
            SELECT 
                DATE(prediction_date) as date,
                prediction_result,
                COUNT(*) as count
            FROM predictions
            {where_clause}
            GROUP BY DATE(prediction_date), prediction_result
            ORDER BY date
        ''', params)
        
        results = cursor.fetchall()
        conn.close()
        
        # Format for Chart.js
        trends = {}
        for row in results:
            date_str, result, count = row
            if date_str not in trends:
                trends[date_str] = {'date': date_str, 'positive': 0, 'negative': 0}
            
            if result and result.lower() == 'positive':
                trends[date_str]['positive'] = count
            else:
                trends[date_str]['negative'] = count
        
        return list(trends.values())
    
    def get_disease_distribution(self, user_id=None):
        """
        Get disease type distribution (for pie chart)
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        where_clause = 'WHERE 1=1'
        params = []
        
        if user_id:
            where_clause += ' AND user_id = ?'
            params.append(user_id)
        
        cursor.execute(f'''
            SELECT disease_type, COUNT(*) as count
            FROM predictions
            {where_clause}
            GROUP BY disease_type
        ''', params)
        
        results = cursor.fetchall()
        conn.close()
        
        return [{'disease': row[0], 'count': row[1]} for row in results]
    
    def get_age_gender_analysis(self):
        """
        Get age and gender distribution for risk analysis
        Requires users table to have age/gender data
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Age group analysis
        cursor.execute('''
            SELECT 
                CASE 
                    WHEN CAST((julianday('now') - julianday(date_of_birth)) / 365.25 AS INTEGER) < 18 THEN 'Under 18'
                    WHEN CAST((julianday('now') - julianday(date_of_birth)) / 365.25 AS INTEGER) BETWEEN 18 AND 30 THEN '18-30'
                    WHEN CAST((julianday('now') - julianday(date_of_birth)) / 365.25 AS INTEGER) BETWEEN 31 AND 50 THEN '31-50'
                    WHEN CAST((julianday('now') - julianday(date_of_birth)) / 365.25 AS INTEGER) BETWEEN 51 AND 70 THEN '51-70'
                    ELSE '70+'
                END as age_group,
                p.prediction_result,
                COUNT(*) as count
            FROM users u
            JOIN predictions p ON u.id = p.user_id
            WHERE u.date_of_birth IS NOT NULL
            GROUP BY age_group, p.prediction_result
            ORDER BY age_group
        ''')
        
        age_results = cursor.fetchall()
        
        # Gender analysis
        cursor.execute('''
            SELECT 
                u.gender,
                p.prediction_result,
                COUNT(*) as count
            FROM users u
            JOIN predictions p ON u.id = p.user_id
            WHERE u.gender IS NOT NULL
            GROUP BY u.gender, p.prediction_result
        ''')
        
        gender_results = cursor.fetchall()
        conn.close()
        
        # Format results
        age_data = {}
        for row in age_results:
            age_group, result, count = row
            if age_group not in age_data:
                age_data[age_group] = {'age_group': age_group, 'positive': 0, 'negative': 0}
            
            if result and result.lower() == 'positive':
                age_data[age_group]['positive'] = count
            else:
                age_data[age_group]['negative'] = count
        
        gender_data = {}
        for row in gender_results:
            gender, result, count = row
            if gender not in gender_data:
                gender_data[gender] = {'gender': gender, 'positive': 0, 'negative': 0}
            
            if result and result.lower() == 'positive':
                gender_data[gender]['positive'] = count
            else:
                gender_data[gender]['negative'] = count
        
        return {
            'age_groups': list(age_data.values()),
            'gender': list(gender_data.values())
        }
    
    def get_appointment_analytics(self, doctor_id=None):
        """
        Get appointment analytics including status breakdown and trends
        """
        import datetime
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        where_clause = 'WHERE 1=1'
        params = []
        
        if doctor_id:
            where_clause += ' AND doctor_id = ?'
            params.append(doctor_id)
        
        # Status distribution
        cursor.execute(f'''
            SELECT status, COUNT(*) as count
            FROM appointments
            {where_clause}
            GROUP BY status
        ''', params)
        
        status_results = cursor.fetchall()
        
        # Monthly trends (last 6 months)
        cursor.execute(f'''
            SELECT 
                strftime('%Y-%m', appointment_date) as month,
                status,
                COUNT(*) as count
            FROM appointments
            {where_clause} AND appointment_date >= date('now', '-6 months')
            GROUP BY month, status
            ORDER BY month
        ''', params)
        
        monthly_results = cursor.fetchall()
        conn.close()
        
        # Format status distribution
        status_data = [{'status': row[0], 'count': row[1]} for row in status_results]
        
        # Format monthly trends
        monthly_data = {}
        for row in monthly_results:
            month, status, count = row
            if month not in monthly_data:
                monthly_data[month] = {'month': month, 'pending': 0, 'approved': 0, 'rejected': 0}
            monthly_data[month][status] = count
        
        return {
            'status_distribution': status_data,
            'monthly_trends': list(monthly_data.values())
        }

    # ---------------- NOTIFICATION SYSTEM ----------------
    def create_notification(self, user_id, message, type='info', recipient_type='patient'):
        """Create a new notification for a user (patient or doctor)"""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute('''
                INSERT INTO notifications (user_id, message, type, recipient_type)
                VALUES (?, ?, ?, ?)
            ''', (user_id, message, type, recipient_type))
            conn.commit()
            return cursor.lastrowid
        except Exception as e:
            print(f"Error creating notification: {e}")
            return None
        finally:
            conn.close()

    def get_notifications(self, user_id, limit=20, offset=0, recipient_type='patient'):
        """Get notifications for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, message, type, is_read, created_at, recipient_type
            FROM notifications
            WHERE user_id = ? AND recipient_type = ?
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        ''', (user_id, recipient_type, limit, offset))
        
        columns = [column[0] for column in cursor.description]
        results = [dict(zip(columns, row)) for row in cursor.fetchall()]
        conn.close()
        return results

    def get_unread_notification_count(self, user_id, recipient_type='patient'):
        """Get count of unread notifications"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT COUNT(*) FROM notifications
            WHERE user_id = ? AND recipient_type = ? AND is_read = 0
        ''', (user_id, recipient_type))
        
        count = cursor.fetchone()[0]
        conn.close()
        return count

    def mark_notification_read(self, notification_id, user_id, recipient_type='patient'):
        """Mark a single notification as read"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE notifications
            SET is_read = 1
            WHERE id = ? AND user_id = ? AND recipient_type = ?
        ''', (notification_id, user_id, recipient_type))
        
        conn.commit()
        updated = cursor.rowcount > 0
        conn.close()
        return updated

    def mark_all_notifications_read(self, user_id, recipient_type='patient'):
        """Mark all notifications as read for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE notifications
            SET is_read = 1
            WHERE user_id = ? AND recipient_type = ? AND is_read = 0
        ''', (user_id, recipient_type))
        
        conn.commit()
        conn.close()
        return True

    # ── HEALTH RECORDS ─────────────────────────────────────────────────────────

    def save_health_record(self, user_id, filename, original_filename, file_type, file_size, category='general', description=None):
        """Insert a new health record entry."""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute('''
                INSERT INTO health_records
                    (user_id, filename, original_filename, file_type, file_size, category, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, filename, original_filename, file_type, file_size, category, description))
            conn.commit()
            return cursor.lastrowid
        except Exception as e:
            print(f"Error saving health record: {e}")
            return None
        finally:
            conn.close()

    def get_health_records(self, user_id):
        """Return all health records for a user, newest first."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, filename, original_filename, file_type, file_size,
                   category, description, uploaded_at
            FROM health_records
            WHERE user_id = ?
            ORDER BY uploaded_at DESC
        ''', (user_id,))
        rows = cursor.fetchall()
        conn.close()
        return [{
            'id': r[0],
            'filename': r[1],
            'original_filename': r[2],
            'file_type': r[3],
            'file_size': r[4],
            'category': r[5],
            'description': r[6],
            'uploaded_at': r[7],
        } for r in rows]

    def get_health_record_by_id(self, record_id, user_id=None):
        """Fetch a single record (scoped to user for security if user_id provided)."""
        conn = self.get_connection()
        cursor = conn.cursor()
        if user_id is not None:
            cursor.execute('''
                SELECT id, filename, original_filename, file_type, file_size,
                       category, description, uploaded_at
                FROM health_records
                WHERE id = ? AND user_id = ?
            ''', (record_id, user_id))
        else:
            cursor.execute('''
                SELECT id, filename, original_filename, file_type, file_size,
                       category, description, uploaded_at
                FROM health_records
                WHERE id = ?
            ''', (record_id,))
        row = cursor.fetchone()
        conn.close()
        if not row:
            return None
        return {
            'id': row[0],
            'filename': row[1],
            'original_filename': row[2],
            'file_type': row[3],
            'file_size': row[4],
            'category': row[5],
            'description': row[6],
            'uploaded_at': row[7],
        }

    def delete_health_record(self, record_id, user_id):
        """Delete a health record (user-scoped)."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            DELETE FROM health_records WHERE id = ? AND user_id = ?
        ''', (record_id, user_id))
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()
        return deleted

    # ── VITALS TRACKER ────────────────────────────────────────────────────────

    def save_vital_reading(self, user_id, data):
        """Insert a new vitals reading for a patient."""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute('''
                INSERT INTO vitals
                    (user_id, systolic_bp, diastolic_bp, blood_sugar,
                     bmi, heart_rate, spo2, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                user_id,
                data.get('systolic_bp'),
                data.get('diastolic_bp'),
                data.get('blood_sugar'),
                data.get('bmi'),
                data.get('heart_rate'),
                data.get('spo2'),
                data.get('notes', '')
            ))
            conn.commit()
            return cursor.lastrowid
        except Exception:
            return None
        finally:
            conn.close()

    def get_vitals_history(self, user_id, days=30):
        """Return vitals readings for the last N days, oldest first."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, recorded_at, systolic_bp, diastolic_bp,
                   blood_sugar, bmi, heart_rate, spo2, notes
            FROM vitals
            WHERE user_id = ?
              AND recorded_at >= datetime('now', ?)
            ORDER BY recorded_at ASC
        ''', (user_id, f'-{days} days'))
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                'id': r[0],
                'recorded_at': r[1],
                'systolic_bp': r[2],
                'diastolic_bp': r[3],
                'blood_sugar': r[4],
                'bmi': r[5],
                'heart_rate': r[6],
                'spo2': r[7],
                'notes': r[8],
            }
            for r in rows
        ]

    def get_latest_vitals(self, user_id):
        """Return the single most recent vitals reading."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, recorded_at, systolic_bp, diastolic_bp,
                   blood_sugar, bmi, heart_rate, spo2, notes
            FROM vitals
            WHERE user_id = ?
            ORDER BY recorded_at DESC
            LIMIT 1
        ''', (user_id,))
        r = cursor.fetchone()
        conn.close()
        if not r:
            return None
        return {
            'id': r[0],
            'recorded_at': r[1],
            'systolic_bp': r[2],
            'diastolic_bp': r[3],
            'blood_sugar': r[4],
            'bmi': r[5],
            'heart_rate': r[6],
            'spo2': r[7],
            'notes': r[8],
        }

    # ── DOCTOR RECOMMENDATION ENGINE ──────────────────────────────────────────

    def get_recommended_doctors(self, specializations, limit=3):
        """
        Return doctors ranked by:
          1. Specialization match (primary)
          2. Experience years (secondary)
          3. Current week appointment load (lower = better)
        """
        conn = self.get_connection()
        cursor = conn.cursor()

        when_clauses = ' '.join(
            'WHEN LOWER(d.specialization) = LOWER(?) THEN ' + str(100 - i * 10)
            for i, _ in enumerate(specializations)
        )
        case_expr = 'CASE ' + when_clauses + ' ELSE 0 END'

        query = '''
            SELECT
                d.id,
                d.full_name,
                d.specialization,
                d.qualification,
                d.experience_years,
                ''' + case_expr + ''' AS match_score,
                COUNT(a.id) AS weekly_load
            FROM doctors d
            LEFT JOIN appointments a
                ON  a.doctor_name = d.full_name
                AND a.appointment_date >= date('now', '-7 days')
                AND a.status NOT IN ('rejected', 'cancelled')
            GROUP BY d.id
            HAVING match_score > 0
            ORDER BY match_score DESC,
                     d.experience_years DESC,
                     weekly_load ASC
            LIMIT ?
        '''
        params = list(specializations) + [limit]
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        return [
            {
                'id': r[0],
                'full_name': r[1],
                'specialization': r[2],
                'qualification': r[3],
                'experience_years': r[4],
                'match_score': r[5],
                'weekly_appointments': r[6],
            }
            for r in rows
        ]

    # ── PRESCRIPTION MANAGEMENT ───────────────────────────────────────────────

    def save_prescription(self, appointment_id, doctor_id, patient_id, data):
        """Create a new prescription."""
        import json
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            medicines_json = json.dumps(data.get('medicines', []))
            cursor.execute("""
                INSERT INTO prescriptions
                    (appointment_id, doctor_id, patient_id, diagnosis, medicines, instructions, follow_up_date)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                appointment_id,
                doctor_id,
                patient_id,
                data.get('diagnosis', ''),
                medicines_json,
                data.get('notes', data.get('instructions', '')),
                data.get('follow_up_date'),
            ))
            conn.commit()
            return cursor.lastrowid
        except Exception:
            return None
        finally:
            conn.close()

    def get_prescription_by_appointment(self, appointment_id):
        """Get prescription for a specific appointment."""
        import json
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.id, p.appointment_id, p.doctor_id, p.patient_id,
                   p.diagnosis, p.medicines, p.instructions, p.follow_up_date, p.created_at,
                   d.full_name AS doctor_name, d.specialization, d.qualification,
                   u.full_name AS patient_name, u.email AS patient_email
            FROM prescriptions p
            JOIN doctors d ON d.id = p.doctor_id
            JOIN users   u ON u.id = p.patient_id
            WHERE p.appointment_id = ?
        """, (appointment_id,))
        r = cursor.fetchone()
        conn.close()
        if not r:
            return None
        return {
            'id': r[0], 'appointment_id': r[1], 'doctor_id': r[2], 'patient_id': r[3],
            'diagnosis': r[4], 'medicines': json.loads(r[5] or '[]'),
            'instructions': r[6], 'follow_up_date': r[7], 'created_at': r[8],
            'doctor_name': r[9], 'specialization': r[10], 'qualification': r[11],
            'patient_name': r[12], 'patient_email': r[13],
        }

    def get_patient_prescriptions(self, patient_id):
        """Get all prescriptions for a patient, newest first."""
        import json
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.id, p.appointment_id, p.diagnosis, p.medicines,
                   p.instructions, p.follow_up_date, p.created_at,
                   d.full_name AS doctor_name, d.specialization
            FROM prescriptions p
            JOIN doctors d ON d.id = p.doctor_id
            WHERE p.patient_id = ?
            ORDER BY p.created_at DESC
        """, (patient_id,))
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                'id': r[0], 'appointment_id': r[1], 'diagnosis': r[2],
                'medicines': json.loads(r[3] or '[]'),
                'instructions': r[4], 'follow_up_date': r[5], 'created_at': r[6],
                'doctor_name': r[7], 'specialization': r[8],
            }
            for r in rows
        ]

    def get_doctor_prescriptions(self, doctor_id):
        """Get all prescriptions written by a doctor."""
        import json
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.id, p.appointment_id, p.diagnosis, p.medicines,
                   p.instructions, p.follow_up_date, p.created_at,
                   u.full_name AS patient_name, u.email AS patient_email
            FROM prescriptions p
            JOIN users u ON u.id = p.patient_id
            WHERE p.doctor_id = ?
            ORDER BY p.created_at DESC
        """, (doctor_id,))
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                'id': r[0], 'appointment_id': r[1], 'diagnosis': r[2],
                'medicines': json.loads(r[3] or '[]'),
                'instructions': r[4], 'follow_up_date': r[5], 'created_at': r[6],
                'patient_name': r[7], 'patient_email': r[8],
            }
            for r in rows
        ]

    # ── REAL-TIME CHAT ───────────────────────────────────────────────

    def save_message(self, appointment_id, sender_id, sender_role, message):
        """Save a chat message associated with an appointment."""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO messages (appointment_id, sender_id, sender_role, message)
                VALUES (?, ?, ?, ?)
            """, (appointment_id, sender_id, sender_role, message))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_messages(self, appointment_id):
        """Get all messages for an appointment."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, sender_role, sender_id, message, created_at
            FROM messages
            WHERE appointment_id = ?
            ORDER BY created_at ASC
        """, (appointment_id,))
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                'id': r[0],
                'sender_role': r[1],
                'sender_id': r[2],
                'message': r[3],
                'sent_at': r[4],
            }
            for r in rows
        ]
