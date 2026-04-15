# backend/app.py
import os
import sys

# Crucial fixes for scikit-learn/scipy crashes in Flask multi-threading
os.environ['OMP_NUM_THREADS'] = '1'
os.environ['MKL_NUM_THREADS'] = '1'
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['FOR_DISABLE_CONSOLE_CTRL_HANDLER'] = '1'

import joblib
import traceback
from datetime import datetime, timedelta
from functools import wraps
import bcrypt
from flask import Flask, request, jsonify, send_from_directory, make_response
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import jwt

from database import Database
from email_service import EmailService
from report_generator import generate_health_report


# =====================================================
# CONFIGURATION
# =====================================================
JWT_SECRET = os.environ.get('JWT_SECRET', 'replace-this-secret-with-env-var')
JWT_ALGORITHM = 'HS256'
JWT_EXP_DELTA_HOURS = int(os.environ.get('JWT_EXP_DELTA_HOURS', 24))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, '../frontend')
MODELS_DIR = os.path.join(BASE_DIR, 'models')

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path='')
CORS(app)

# Initialize Swagger
from flasgger import Swagger
swagger = Swagger(app)

# =====================================================
# RATE LIMITING
# =====================================================
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://",
    strategy="fixed-window"
)

# =====================================================
# LOGGING CONFIGURATION
# =====================================================
import logging
from logging.handlers import RotatingFileHandler
import uuid

# Create logs directory if it doesn't exist
LOGS_DIR = os.path.join(BASE_DIR, 'logs')
os.makedirs(LOGS_DIR, exist_ok=True)

# Configure logging
if not app.debug:
    file_handler = RotatingFileHandler(
        os.path.join(LOGS_DIR, 'app.log'),
        maxBytes=10485760,  # 10MB
        backupCount=10
    )
    file_handler.setFormatter(logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s: %(message)s'
    ))
    file_handler.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.INFO)
    app.logger.info('AarogyaAI startup')

# Request logging middleware
@app.before_request
def log_request_info():
    request.request_id = str(uuid.uuid4())[:8]
    app.logger.info(f'[{request.request_id}] {request.method} {request.path} - IP: {request.remote_addr}')

@app.after_request
def log_response_info(response):
    app.logger.info(f'[{getattr(request, "request_id", "N/A")}] Response: {response.status_code}')
    return response

 
db = Database()
email_service = EmailService()

# =====================================================
# LOAD MACHINE LEARNING MODELS
# =====================================================
models = {}
def load_models():
    global models
    for disease in ['diabetes', 'heart', 'liver', 'kidney']:
        path = os.path.join(MODELS_DIR, f'{disease}_model.pkl')
        if os.path.exists(path):
            obj = joblib.load(path)
            
            if hasattr(obj, 'predict'):
                models[disease] = {'model': obj, 'scaler': None, 'feature_columns': None}
            elif isinstance(obj, dict):
                 
                models[disease] = {
                    'model': obj.get('model') or obj.get('estimator') or obj.get('clf'),
                    'scaler': obj.get('scaler'),
                    'feature_columns': obj.get('feature_columns') or obj.get('features') or obj.get('columns')
                }
            else:
                app.logger.warning(f"Unsupported model file format for {disease}")
                continue
            app.logger.info(f"[SUCCESS] Loaded model: {disease}")
        else:
            app.logger.warning(f"[WARNING] Model not found for: {disease}")

load_models()

# =====================================================
# JWT HELPERS
# =====================================================
def generate_token(user_id, username, role='patient', expires_hours=JWT_EXP_DELTA_HOURS):
    payload = {
        'user_id': user_id,
        'username': username,
        'role': role,
        'exp': datetime.utcnow() + timedelta(hours=expires_hours),
        'iat': datetime.utcnow()
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return token   

def verify_token(token):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return {'error': 'Token expired'}
    except jwt.InvalidTokenError:
        return {'error': 'Invalid token'}

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.headers.get('Authorization', '')
        if not auth:
            return jsonify({'error': 'Authorization header missing'}), 401

        parts = auth.split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            return jsonify({'error': 'Invalid token format'}), 401

        token = parts[1]
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token'}), 401

         
        request.user_id = payload.get('user_id')
        request.username = payload.get('username')
        request.role = payload.get('role', 'patient')
        request.doctor_id = payload.get('doctor_id')

         
        return f(*args, **kwargs)
    return decorated

def doctor_required(f):
    """Decorator for endpoints that require doctor authentication"""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.headers.get('Authorization', '')
        if not auth:
            return jsonify({'error': 'Authorization header missing'}), 401

        parts = auth.split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            return jsonify({'error': 'Invalid token format'}), 401


        token = parts[1]
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token'}), 401

        # Check if user is a doctor
        role = payload.get('role', '')
        if role != 'doctor':
            return jsonify({'error': 'Unauthorized. Doctor access required'}), 403

        # Attach user info to request
        request.user_id = payload.get('user_id')
        request.username = payload.get('username')
        request.role = role
        request.doctor_id = payload.get('doctor_id') or payload.get('user_id')

        return f(*args, **kwargs)
    return decorated



# =====================================================
# AUTHENTICATION ROUTES
# =====================================================
@app.route('/api/register', methods=['POST'])
@limiter.limit("5 per minute")
def register_patient():
    import re
    try:
        data = request.json or {}

        # Required field presence
        for field in ['username', 'email', 'password', 'full_name']:
            if not data.get(field, '').strip():
                return jsonify({'error': f'Missing or empty field: {field}'}), 400

        username  = data['username'].strip()
        email     = data['email'].strip().lower()
        password  = data['password']
        full_name = data['full_name'].strip()

        # Username: 3-30 chars, alphanumeric + underscores only
        if not re.match(r'^[a-zA-Z0-9_]{3,30}$', username):
            return jsonify({'error': 'Username must be 3-30 characters (letters, numbers, underscores only)'}), 400

        # Email format
        if not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email):
            return jsonify({'error': 'Invalid email address'}), 400

        # Password strength: min 8 chars
        if len(password) < 8:
            return jsonify({'error': 'Password must be at least 8 characters'}), 400

        # Full name: at least 2 chars
        if len(full_name) < 2:
            return jsonify({'error': 'Please provide your full name'}), 400

        # Phone: optional but validate if provided
        phone = data.get('phone', '').strip() or None
        if phone and not re.match(r'^[6-9]\d{9}$', phone):
            return jsonify({'error': 'Phone must be a valid 10-digit Indian mobile number'}), 400

        user_id = db.create_user(
            username=username,
            email=email,
            password=password,
            full_name=full_name,
            phone=phone,
            gender=data.get('gender', '').strip() or None
        )
        if not user_id:
            return jsonify({'error': 'Username or email already exists'}), 400

        return jsonify({'success': True, 'message': 'Registration successful'})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

 
@app.route('/api/login', methods=['POST'])
@app.route('/api/login/patient', methods=['POST'])
@limiter.limit("5 per minute")
def login_patient():
    try:
        data = request.json or {}
        user = db.verify_user(data.get('username'), data.get('password'))
        if not user:
            return jsonify({'error': 'Invalid credentials'}), 401
        token = generate_token(user['id'], user['username'], 'patient')
        return jsonify({'success': True, 'token': token, 'user': user})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/login/doctor', methods=['POST'])
@limiter.limit("5 per minute")
def doctor_login():
    data = request.get_json(silent=True) or {}
    username = data.get('username', '').strip()
    password = data.get('password', '')

    if not username or not password:
        return jsonify({'success': False, 'error': 'Username and password are required'}), 400

    doctor = db.verify_doctor(username, password)
    if not doctor:
        return jsonify({'success': False, 'error': 'Invalid credentials'}), 401

    payload = {
        'doctor_id': doctor['id'],
        'username': doctor['username'],
        'role': 'doctor',
        'exp': datetime.utcnow() + timedelta(hours=12)
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return jsonify({'success': True, 'token': token, 'doctor': doctor})


# =====================================================
# PROFILE & HISTORY ROUTES
# =====================================================
@app.route('/api/profile', methods=['GET'])
@token_required
def get_profile():
    try:
        if request.role == 'doctor':
            doctor = db.get_doctor_by_username(request.username)
            return jsonify({'success': True, 'profile': doctor})
        else:
            patient = db.get_user_by_id(request.user_id)
            return jsonify({'success': True, 'profile': patient})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/history', methods=['GET'])
@token_required
def get_history():
    try:
        if request.role == 'patient':
            preds = db.get_user_predictions(request.user_id)
            return jsonify({'success': True, 'predictions': preds})

        elif request.role == 'doctor':
            appointments = db.get_doctor_appointments(doctor_id=request.user_id)
            return jsonify({'success': True, 'appointments': appointments})

        return jsonify({'error': 'Invalid role'}), 403
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

 
# =====================================================
# DASHBOARD STATS + RECENT PREDICTIONS
# =====================================================
@app.route('/api/stats', methods=['GET'],endpoint='stats')
@token_required
def get_stats():
    try:
        if request.role == 'patient':
             
            predictions = db.get_user_predictions(request.user_id)

            total_predictions = len(predictions)
            healthy_results = sum(1 for p in predictions if p['prediction_result'] == 'Negative')
            risk_detected = sum(1 for p in predictions if p['prediction_result'] == 'Positive')

             
            user_appointments = db.get_user_appointments(request.user_id)
            total_appointments = len(user_appointments)

            return jsonify({
                'success': True,
                'total_predictions': total_predictions,
                'healthy_results': healthy_results,
                'risk_detected': risk_detected,
                'total_appointments': total_appointments
            })

        elif request.role == 'doctor':
            stats = db.get_appointment_statistics(doctor_id=request.user_id)
            return jsonify({'success': True, 'stats': stats})

        else:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 403

    except Exception as e:
        print("🔥 Error in /api/stats:", e)
        import traceback; traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/recent-predictions', methods=['GET'], endpoint='recent_predictions')
@token_required
def get_recent_predictions():
    try:
        if request.role != 'patient':
            return jsonify({'success': False, 'error': 'Unauthorized'}), 403

        preds = db.get_user_predictions(request.user_id) or []
         
        preds = sorted(preds, key=lambda x: x['prediction_date'], reverse=True)[:5]

        return jsonify({'success': True, 'predictions': preds})

    except Exception as e:
        print("🔥 Error in /api/recent-predictions:", e)
        import traceback; traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500




 
@app.route('/api/appointments/<int:appointment_id>', methods=['PUT'])
@token_required
def update_appointment_status_legacy(appointment_id):
    """Legacy PUT endpoint — now uses request context instead of broken current_user arg."""
    try:
        if request.role != 'doctor':
            return jsonify({'success': False, 'error': 'Unauthorized'}), 403

        data = request.get_json(silent=True) or {}
        status = data.get('status', '').strip()
        if status not in ('approved', 'rejected', 'pending'):
            return jsonify({'success': False, 'error': 'Invalid status value'}), 400
        reason = data.get('reason', '')

        apt_details = db.update_appointment_status(
            appointment_id, status, request.doctor_id, reason
        )
        if not apt_details:
            return jsonify({'success': False, 'error': 'Appointment not found or access denied'}), 404

        patient_user_id, patient_email, patient_name, date, time, doctor_name, specialization = apt_details
        msg_map = {
            'approved': f'Your appointment with Dr. {doctor_name} on {date} at {time} has been approved.',
            'rejected': f'Your appointment with Dr. {doctor_name} on {date} at {time} has been rejected. Reason: {reason}',
        }
        if status in msg_map:
            db.create_notification(patient_user_id, msg_map[status],
                                   'success' if status == 'approved' else 'error',
                                   recipient_type='patient')

        return jsonify({'success': True, 'message': f'Appointment {status} successfully'})

    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500

# =====================================================
# PREDICTION ROUTES 
# =====================================================
ALLOWED_DISEASES = {'diabetes', 'heart', 'liver', 'kidney'}

@app.route('/api/predict/<disease>', methods=['POST'])
@token_required
@limiter.limit("10 per minute")
def predict_disease(disease):
    try:
        disease = disease.lower()
        if disease not in ALLOWED_DISEASES:
            return jsonify({'error': f'Unknown disease type. Allowed: {sorted(ALLOWED_DISEASES)}'}), 400
        if disease not in models:
            return jsonify({'error': f'{disease} model not available'}), 400

        model_info = models[disease]
        model = model_info.get('model')
        scaler = model_info.get('scaler')
        features = model_info.get('feature_columns')
        data = request.json or {}

         
        normalized = {}
        for key, val in data.items():
            if isinstance(val, str):
                v = val.strip().lower()
                if v in ['male', 'm']: normalized[key] = 1
                elif v in ['female', 'f']: normalized[key] = 0
                elif v in ['yes', 'y', 'true', 'positive']: normalized[key] = 1
                elif v in ['no', 'n', 'false', 'negative']: normalized[key] = 0
                else:
                    try: normalized[key] = float(v)
                    except: normalized[key] = v
            else:
                normalized[key] = val

        if not features:
            features = sorted(normalized.keys())

        missing = [f for f in features if f not in normalized]
        if missing:
            return jsonify({'error': f'Missing input fields: {", ".join(missing)}'}), 400

         
        try:
            X = [[float(normalized[f]) for f in features]]
        except Exception as ve:
            return jsonify({'error': f'Invalid numeric input: {ve}'}), 400

        if scaler:
            try:
                X = scaler.transform(X)
            except Exception as e:
                app.logger.warning(f"Scaler transform failed for {disease}: {e}")

        prediction = int(model.predict(X)[0])
        confidence = float(max(model.predict_proba(X)[0])) if hasattr(model, 'predict_proba') else 1.0
        result = 'Positive' if prediction == 1 else 'Negative'
        msg = f"High risk of {disease} detected. Please consult a doctor." if prediction == 1 else f"Low risk of {disease} detected. Keep maintaining a healthy lifestyle."

        prediction_id = db.save_prediction(
            user_id=request.user_id,
            disease_type=disease.capitalize(),
            prediction_result=result,
            confidence=confidence,
            input_data=data
        )

        return jsonify({
            'success': True,
            'prediction_id': prediction_id,
            'result': result,
            'message': msg,
            'confidence': round(confidence, 3),
            'recommendations': get_recommendations(disease, prediction)
        })
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': f'Server error: {str(e)}'}), 500

# =====================================================
# PDF REPORT ENDPOINT
# =====================================================
@app.route('/api/predictions/<int:prediction_id>/report', methods=['GET'])
@token_required
def download_prediction_report(prediction_id):
    """
    Download a PDF health report for a specific prediction.
    ---
    tags:
      - Reports
    security:
      - Bearer: []
    parameters:
      - in: path
        name: prediction_id
        type: integer
        required: true
    responses:
      200:
        description: PDF report file
      404:
        description: Prediction not found
    """
    try:
        if request.role != 'patient':
            return jsonify({'error': 'Only patients can download reports'}), 403

        # Fetch prediction (scoped to this user for security)
        prediction = db.get_prediction_by_id(prediction_id, request.user_id)
        if not prediction:
            return jsonify({'error': 'Prediction not found'}), 404

        # Fetch user profile
        user = db.get_user_by_id(request.user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404

        # Fetch related appointments
        all_appointments = db.get_user_appointments(request.user_id)
        # Filter appointments linked to this prediction (or show all if none linked)
        related = [a for a in all_appointments if a.get('prediction_id') == prediction_id]
        if not related:
            related = all_appointments  # fallback: show all appointments

        # Generate PDF
        pdf_bytes = generate_health_report(user, prediction, related)

        disease = prediction.get('disease_type', 'health').replace(' ', '_')
        filename = f"AarogyaAI_{disease}_report_{prediction_id}.pdf"

        response = make_response(pdf_bytes)
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename="{filename}"'
        response.headers['Content-Length'] = len(pdf_bytes)
        return response

    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': f'Failed to generate report: {str(e)}'}), 500

# =====================================================
# RECOMMENDATION LOGIC
# =====================================================
def get_recommendations(disease, prediction):
    if disease == 'diabetes':
        return ['Consult an endocrinologist or diabetologist immediately',
            'Get HbA1c and fasting blood sugar tests done',
            'Monitor blood glucose levels regularly',
            'Follow a balanced diet with controlled carbohydrates',
            'Regular physical activity (30 minutes daily)',
            'Maintain healthy body weight',
            'Stay hydrated and avoid sugary drinks'] if prediction else ['Maintain a healthy lifestyle to prevent diabetes',
            'Regular health checkups annually',
            'Balanced diet with plenty of vegetables and fruits',
            'Regular exercise (at least 150 minutes per week)',
            'Maintain healthy body weight',
            'Limit sugar and processed food intake']
    if disease == 'heart':
        return ['Consult a cardiologist urgently',
            'Get ECG, Echo, and cardiac enzyme tests',
            'Monitor blood pressure daily',
            'Take prescribed medications regularly',
            'Reduce salt and fatty food intake',
            'Quit smoking and limit alcohol',
            'Manage stress through relaxation techniques',
            'Regular moderate exercise as advised by doctor'] if prediction else ['Maintain heart-healthy lifestyle',
            'Regular cardiovascular checkups',
            'Balanced diet rich in omega-3 fatty acids',
            'Regular aerobic exercise',
            'Maintain healthy blood pressure and cholesterol',
            'Avoid smoking and excessive alcohol',
            'Manage stress effectively']
    if disease == 'liver':
        return ['Consult a hepatologist or gastroenterologist',
            'Get liver function tests (LFT) done',
            'Ultrasound or CT scan of liver may be required',
            'Avoid alcohol completely',
            'Maintain healthy diet with limited fats',
            'Stay hydrated',
            'Avoid unnecessary medications',
            'Get vaccinated for Hepatitis A and B'] if prediction else ['Maintain liver health through healthy lifestyle',
            'Limit alcohol consumption',
            'Balanced diet with adequate protein',
            'Regular exercise',
            'Avoid unnecessary medications',
            'Stay hydrated',
            'Get vaccinated for Hepatitis if not done']
    if disease == 'kidney':
        return ['Consult a nephrologist immediately',
            'Get kidney function tests (creatinine, BUN, GFR)',
            'Ultrasound of kidneys may be required',
            'Monitor blood pressure regularly',
            'Control diabetes if present',
            'Limit salt and protein intake as advised',
            'Stay well hydrated',
            'Avoid NSAIDs and nephrotoxic drugs'] if prediction else ['Maintain kidney health through healthy habits',
            'Drink adequate water daily (8-10 glasses)',
            'Regular exercise',
            'Maintain healthy blood pressure',
            'Control blood sugar if diabetic',
            'Limit salt intake',
            'Avoid excessive protein supplements']
    return []

# =====================================================
# APPOINTMENT ROUTES
# =====================================================
@app.route('/api/appointments', methods=['POST'])
@token_required
def book_appointment():
    if request.role != 'patient':
        return jsonify({'error': 'Only patients can book appointments'}), 403

    try:
        import re as _re
        data = request.json or {}
        required = ['doctor_name', 'specialization', 'appointment_date', 'appointment_time']
        for f in required:
            if not data.get(f, '').strip():
                return jsonify({'error': f'Missing or empty field: {f}'}), 400

        # Validate date format
        try:
            appt_date = datetime.strptime(data['appointment_date'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': 'appointment_date must be in YYYY-MM-DD format'}), 400

        if appt_date < datetime.utcnow().date():
            return jsonify({'error': 'Appointment date cannot be in the past'}), 400

        # Validate time format HH:MM
        if not _re.match(r'^([01]\d|2[0-3]):[0-5]\d$', data['appointment_time']):
            return jsonify({'error': 'appointment_time must be in HH:MM format'}), 400
        existing = db.check_slot(
            doctor_name=data['doctor_name'],
            appointment_date=data['appointment_date'],
            appointment_time=data['appointment_time']
            )

        if existing:
            return jsonify({
                'success': False,
                'error': 'This time slot is already booked. Please choose another time.'
                }), 400
 

        apt_id, doctor_id = db.save_appointment(
            user_id=request.user_id,
            prediction_id=data.get('prediction_id'),
            doctor_name=data['doctor_name'],
            specialization=data['specialization'],
            appointment_date=data['appointment_date'],
            appointment_time=data['appointment_time'],
            notes=data.get('notes')
        )
        
        # Notify Doctor
        if doctor_id:
            patient = db.get_user_by_id(request.user_id)
            patient_name = patient['full_name']
            msg = f"New appointment request from {patient_name} for {data['appointment_date']} at {data['appointment_time']}"
            db.create_notification(doctor_id, msg, 'info', recipient_type='doctor')

         
        if hasattr(email_service, 'send_appointment_booking_notification'):
            patient = db.get_user_by_id(request.user_id)
            email_service.send_appointment_booking_notification(
                patient_email=patient['email'],
                patient_name=patient['full_name'],
                doctor_name=data['doctor_name'],
                appointment_date=data['appointment_date'],
                appointment_time=data['appointment_time']
            )

        return jsonify({'success': True, 'message': 'Appointment booked successfully', 'appointment_id': apt_id})

    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

@app.route('/api/appointments', methods=['GET'])
@token_required
def get_appointments():
    try:
        if request.role == 'patient':
            appointments = db.get_user_appointments(request.user_id)
        elif request.role == 'doctor':
            appointments = db.get_doctor_appointments(request.doctor_id)
        else:
            return jsonify({'error': 'Invalid role'}), 403

        return jsonify({'success': True, 'appointments': appointments})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


 
@app.route('/api/appointments/doctor', methods=['GET'])
@token_required
def get_doctor_appointments():
    if request.role != 'doctor':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    appointments = db.get_doctor_appointments(request.doctor_id)
    return jsonify({'success': True, 'appointments': appointments})


# =====================================================
# DOCTOR APPROVAL SYSTEM (Final Fixed Version)
# =====================================================

@app.route('/api/doctor/appointments/<int:appointment_id>/approve', methods=['POST'])
@token_required
def approve_appointment(appointment_id):
    try:
        if request.role != 'doctor':
            return jsonify({'success': False, 'error': 'Unauthorized'}), 403

        data = request.get_json() or {}
        reason = data.get('reason', '')
        doctor_id = request.doctor_id   

         
        details = db.update_appointment_status(appointment_id, 'approved', doctor_id, reason)
        if not details:
            return jsonify({'success': False, 'error': 'Appointment not found'}), 404

         
        if hasattr(email_service, 'send_appointment_confirmation'):
            patient_user_id, patient_email, patient_name, date, time, doctor_name, specialization = details
            
            # Notify Patient
            msg = f"Your appointment with Dr. {doctor_name} on {date} at {time} has been approved."
            db.create_notification(patient_user_id, msg, 'success', recipient_type='patient')
            
            email_service.send_appointment_confirmation(
                patient_email, patient_name, doctor_name, date, time, specialization
            )

        return jsonify({'success': True, 'message': 'Appointment approved successfully'})

    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/doctor/appointments/<int:appointment_id>/reject', methods=['POST'])
@token_required
def reject_appointment(appointment_id):
    try:
        if request.role != 'doctor':
            return jsonify({'success': False, 'error': 'Unauthorized'}), 403

        data = request.get_json() or {}
        reason = data.get('reason', 'Not specified')
        doctor_id = request.doctor_id

         
        details = db.update_appointment_status(appointment_id, 'rejected', doctor_id, reason)
        if not details:
            return jsonify({'success': False, 'error': 'Appointment not found'}), 404

         
        if hasattr(email_service, 'send_appointment_rejection'):
            patient_user_id, patient_email, patient_name, date, time, doctor_name, specialization = details
            
            # Notify Patient
            msg = f"Your appointment with Dr. {doctor_name} on {date} at {time} has been rejected. Reason: {reason}"
            db.create_notification(patient_user_id, msg, 'error', recipient_type='patient')
            
            email_service.send_appointment_rejection(
                patient_email, patient_name, doctor_name, date, time, reason
            )

        return jsonify({'success': True, 'message': 'Appointment rejected successfully'})

    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500

# =====================================================
# DOCTOR AVAILABILITY MANAGEMENT
# =====================================================
@app.route('/api/doctor/availability', methods=['POST'])
@doctor_required
@limiter.limit("30 per hour")
def set_availability():
    """
    Set doctor availability for a specific day and time
    ---
    tags:
      - Doctor Availability
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        schema:
          type: object
          required:
            - day_of_week
            - start_time
            - end_time
          properties:
            day_of_week:
              type: integer
              description: 0=Monday, 1=Tuesday, ..., 6=Sunday
            start_time:
              type: string
              description: Start time in HH:MM format
            end_time:
              type: string
              description: End time in HH:MM format
            slot_duration:
              type: integer
              description: Duration of each slot in minutes (default 30)
            max_appointments:
              type: integer
              description: Max appointments per slot (default 1)
    responses:
      201:
        description: Availability set successfully
      400:
        description: Invalid input data
    """
    try:
        data = request.get_json()
        doctor_id = request.doctor_id
        
        required_fields = ['day_of_week', 'start_time', 'end_time']
        for field in required_fields:
            if field not in data:
                return jsonify({'success': False, 'error': f'{field} is required'}), 400
        
        day_of_week = data['day_of_week']
        start_time = data['start_time']
        end_time = data['end_time']
        slot_duration = data.get('slot_duration', 30)
        max_appointments = data.get('max_appointments', 1)
        
        # Validate day_of_week
        if not (0 <= day_of_week <= 6):
            return jsonify({'success': False, 'error': 'day_of_week must be between 0 and 6'}), 400
        
        availability_id = db.set_doctor_availability(
            doctor_id, day_of_week, start_time, end_time, slot_duration, max_appointments
        )
        
        return jsonify({
            'success': True, 
            'message': 'Availability set successfully',
            'availability_id': availability_id
        }), 201
        
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/doctor/availability', methods=['GET'])
@doctor_required
def get_availability():
    """
    Get doctor's availability schedule
    ---
    tags:
      - Doctor Availability
    security:
      - Bearer: []
    parameters:
      - in: query
        name: day_of_week
        type: integer
        description: Optional - filter by specific day (0=Monday, 6=Sunday)
    responses:
      200:
        description: Availability schedule retrieved successfully
    """
    try:
        doctor_id = request.doctor_id
        day_of_week = request.args.get('day_of_week', type=int)
        
        slots = db.get_doctor_availability(doctor_id, day_of_week)
        
        return jsonify({
            'success': True,
            'availability': slots
        })
        
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/doctor/availability/<int:availability_id>', methods=['DELETE'])
@doctor_required
def delete_availability(availability_id):
    """
    Delete a specific availability slot
    ---
    tags:
      - Doctor Availability
    security:
      - Bearer: []
    parameters:
      - in: path
        name: availability_id
        type: integer
        required: true
    responses:
      200:
        description: Availability deleted successfully
      404:
        description: Availability slot not found
    """
    try:
        doctor_id = request.doctor_id
        
        deleted = db.delete_doctor_availability(availability_id, doctor_id)
        
        if not deleted:
            return jsonify({'success': False, 'error': 'Availability slot not found'}), 404
        
        return jsonify({
            'success': True,
            'message': 'Availability slot deleted successfully'
        })
        
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/doctor/<int:doctor_id>/available-slots', methods=['GET'])
@limiter.limit("50 per hour")
def get_available_slots(doctor_id):
    """
    Get available time slots for a doctor on a specific date (public)
    ---
    tags:
      - Appointments
    parameters:
      - in: path
        name: doctor_id
        type: integer
        required: true
      - in: query
        name: date
        type: string
        required: true
        description: Date in YYYY-MM-DD format
    responses:
      200:
        description: Available slots retrieved successfully
      400:
        description: Invalid date format
    """
    try:
        target_date = request.args.get('date')
        
        if not target_date:
            return jsonify({'success': False, 'error': 'Date parameter is required'}), 400
        
        # Validate date format
        try:
            from datetime import datetime
            datetime.strptime(target_date, '%Y-%m-%d')
        except ValueError:
            return jsonify({'success': False, 'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
        
        slots = db.get_available_slots_for_date(doctor_id, target_date)
        
        return jsonify({
            'success': True,
            'date': target_date,
            'doctor_id': doctor_id,
            'available_slots': slots
        })
        
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500


# =====================================================
# NOTIFICATION SYSTEM
# =====================================================
@app.route('/api/notifications', methods=['GET'])
@token_required
@limiter.limit("30 per minute")
def get_notifications():
    try:
        if request.role == 'doctor':
             user_id = request.doctor_id
             recipient_type = 'doctor'
        else:
             user_id = request.user_id
             recipient_type = 'patient'

        notifications = db.get_notifications(user_id=user_id, recipient_type=recipient_type)
        return jsonify({'success': True, 'notifications': notifications})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/notifications/unread-count', methods=['GET'])
@token_required
def get_unread_notification_count():
    try:
        if request.role == 'doctor':
             user_id = request.doctor_id
             recipient_type = 'doctor'
        else:
             user_id = request.user_id
             recipient_type = 'patient'
             
        count = db.get_unread_notification_count(user_id=user_id, recipient_type=recipient_type)
        return jsonify({'success': True, 'count': count})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/notifications/<int:id>/read', methods=['POST'])
@token_required
def mark_notification_read(id):
    try:
        if request.role == 'doctor':
             user_id = request.doctor_id
             recipient_type = 'doctor'
        else:
             user_id = request.user_id
             recipient_type = 'patient'
             
        success = db.mark_notification_read(id, user_id=user_id, recipient_type=recipient_type)
        if success:
            return jsonify({'success': True})
        return jsonify({'success': False, 'error': 'Notification not found'}), 404
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/notifications/read-all', methods=['POST'])
@token_required
def mark_all_notifications_read():
    try:
        if request.role == 'doctor':
             user_id = request.doctor_id
             recipient_type = 'doctor'
        else:
             user_id = request.user_id
             recipient_type = 'patient'
             
        db.mark_all_notifications_read(user_id=user_id, recipient_type=recipient_type)
        return jsonify({'success': True})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500

# =====================================================
# ANALYTICS ENDPOINTS
# =====================================================
@app.route('/api/analytics/predictions', methods=['GET'])
@token_required
@limiter.limit("30 per minute")
def get_prediction_analytics():
    """
    Get prediction analytics and trends
    ---
    tags:
      - Analytics
    security:
      - Bearer: []
    parameters:
      - in: query
        name: days
        type: integer
        description: Number of days to analyze (default 30)
      - in: query
        name: user_id
        type: integer
        description: Optional - filter by specific user
    responses:
      200:
        description: Analytics data retrieved successfully
    """
    try:
        days = request.args.get('days', default=30, type=int)
        user_id = request.args.get('user_id', type=int) if request.role == 'doctor' else request.user_id
        
        # Get various analytics
        trends = db.get_prediction_trends(days=days, user_id=user_id)
        distribution = db.get_disease_distribution(user_id=user_id)
        
        return jsonify({
            'success': True,
            'trends': trends,
            'distribution': distribution
        })
        
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/analytics/demographics', methods=['GET'])
@limiter.limit("20 per minute")
def get_demographic_analytics():
    """
    Get age and gender-based health analytics (public aggregate data)
    ---
    tags:
      - Analytics
    responses:
      200:
        description: Demographic analytics retrieved successfully
    """
    try:
        demographics = db.get_age_gender_analysis()
        
        return jsonify({
            'success': True,
            'demographics': demographics
        })
        
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/analytics/appointments', methods=['GET'])
@token_required
@limiter.limit("30 per minute")
def get_appointment_analytics():
    """
    Get appointment analytics and metrics
    ---
    tags:
      - Analytics
    security:
      - Bearer: []
    parameters:
      - in: query
        name: doctor_id
        type: integer
        description: Optional - filter by specific doctor (doctors only see their own)
    responses:
      200:
        description: Appointment analytics retrieved successfully
    """
    try:
        # Doctors can only see their own analytics
        doctor_id = None
        if request.role == 'doctor':
            doctor_id = request.doctor_id
        elif 'doctor_id' in request.args:
            doctor_id = request.args.get('doctor_id', type=int)
        
        analytics = db.get_appointment_analytics(doctor_id=doctor_id)
        
        return jsonify({
            'success': True,
            'analytics': analytics
        })
        
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500

# =====================================================
# PUBLIC ROUTES
# =====================================================
@app.route('/api/doctors', methods=['GET'])
def get_doctors():
    doctors = db.get_all_doctors()
    return jsonify({'success': True, 'doctors': doctors})


# Disease → recommended specializations mapping
DISEASE_SPECIALIZATION_MAP = {
    'diabetes': ['Diabetologist', 'Endocrinologist', 'Internal Medicine'],
    'heart':    ['Cardiologist', 'Internal Medicine'],
    'liver':    ['Hepatologist', 'Gastroenterologist', 'Internal Medicine'],
    'kidney':   ['Nephrologist', 'Urologist', 'Internal Medicine'],
}

@app.route('/api/recommend-doctors', methods=['GET'])
def recommend_doctors():
    """Return ranked doctor recommendations for a given disease."""
    disease = request.args.get('disease', '').lower().strip()
    if disease not in DISEASE_SPECIALIZATION_MAP:
        return jsonify({'error': 'Invalid disease. Choose: diabetes, heart, liver, kidney'}), 400
    specializations = DISEASE_SPECIALIZATION_MAP[disease]
    limit = min(int(request.args.get('limit', 3)), 6)
    try:
        doctors = db.get_recommended_doctors(specializations, limit)
        return jsonify({'success': True, 'disease': disease, 'doctors': doctors, 'specializations': specializations})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy', 'models_loaded': list(models.keys()), 'time': datetime.utcnow().isoformat()})




# =====================================================
# HEALTH RECORDS ROUTES
# =====================================================

import uuid
from werkzeug.utils import secure_filename

UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads', 'health_records')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {'pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx', 'txt', 'csv', 'xlsx'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/api/health-records', methods=['GET'])
@token_required
def get_health_records():
    """List all health records for the logged-in patient."""
    try:
        if request.role == 'doctor':
            patient_id = request.args.get('patient_id')
            if not patient_id:
                return jsonify({'error': 'patient_id required for doctors'}), 400
            records = db.get_health_records(patient_id)
        elif request.role == 'patient':
            records = db.get_health_records(request.user_id)
        else:
            return jsonify({'error': 'Unauthorized'}), 403
            
        return jsonify({'success': True, 'records': records})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@app.route('/api/health-records/upload', methods=['POST'])
@token_required
@limiter.limit("20 per minute")
def upload_health_record():
    """Upload a health record file."""
    try:
        if request.role != 'patient':
            return jsonify({'error': 'Only patients can upload health records'}), 403

        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        if not allowed_file(file.filename):
            return jsonify({'error': f'File type not allowed. Allowed: {", ".join(ALLOWED_EXTENSIONS)}'}), 400

        # Check file size
        file.seek(0, 2)
        file_size = file.tell()
        file.seek(0)
        if file_size > MAX_FILE_SIZE:
            return jsonify({'error': 'File too large. Maximum size is 10 MB'}), 400

        category = request.form.get('category', 'general')
        description = request.form.get('description', '')

        original_filename = secure_filename(file.filename)
        ext = original_filename.rsplit('.', 1)[1].lower()
        unique_filename = f"{request.user_id}_{uuid.uuid4().hex}.{ext}"
        file_type = ext.upper()

        save_path = os.path.join(UPLOAD_FOLDER, unique_filename)
        file.save(save_path)

        record_id = db.save_health_record(
            user_id=request.user_id,
            filename=unique_filename,
            original_filename=original_filename,
            file_type=file_type,
            file_size=file_size,
            category=category,
            description=description,
        )

        if not record_id:
            os.remove(save_path)
            return jsonify({'error': 'Failed to save record to database'}), 500

        return jsonify({'success': True, 'record_id': record_id, 'message': 'File uploaded successfully'}), 201

    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@app.route('/api/health-records/<int:record_id>/download', methods=['GET'])
@token_required
def download_health_record(record_id):
    """Download a specific health record file."""
    try:
        if request.role == 'patient':
            record = db.get_health_record_by_id(record_id, request.user_id)
        elif request.role == 'doctor':
            record = db.get_health_record_by_id(record_id)
        else:
            return jsonify({'error': 'Unauthorized'}), 403
        if not record:
            return jsonify({'error': 'Record not found'}), 404

        file_path = os.path.join(UPLOAD_FOLDER, record['filename'])
        if not os.path.exists(file_path):
            return jsonify({'error': 'File not found on server'}), 404

        from flask import send_file
        return send_file(
            file_path,
            as_attachment=True,
            download_name=record['original_filename'],
        )
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@app.route('/api/health-records/<int:record_id>', methods=['DELETE'])
@token_required
def delete_health_record(record_id):
    """Delete a health record (file + DB row)."""
    try:
        if request.role != 'patient':
            return jsonify({'error': 'Only patients can delete health records'}), 403

        record = db.get_health_record_by_id(record_id, request.user_id)
        if not record:
            return jsonify({'error': 'Record not found'}), 404

        # Remove physical file
        file_path = os.path.join(UPLOAD_FOLDER, record['filename'])
        if os.path.exists(file_path):
            os.remove(file_path)

        db.delete_health_record(record_id, request.user_id)
        return jsonify({'success': True, 'message': 'Record deleted successfully'})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500



# =====================================================
# VITALS TRACKER ROUTES
# =====================================================

@app.route('/api/vitals', methods=['POST'])
@token_required
def save_vitals():
    """Save a new vitals reading for the logged-in patient."""
    if request.role != 'patient':
        return jsonify({'error': 'Only patients can log vitals'}), 403
    try:
        data = request.json or {}

        # At least one vital must be provided
        vital_fields = ['systolic_bp', 'diastolic_bp', 'blood_sugar', 'bmi', 'heart_rate', 'spo2']
        if not any(data.get(f) is not None for f in vital_fields):
            return jsonify({'error': 'Provide at least one vital reading'}), 400

        # Basic range validation
        validations = [
            ('systolic_bp',  data.get('systolic_bp'),  60,  250, 'Systolic BP'),
            ('diastolic_bp', data.get('diastolic_bp'), 40,  150, 'Diastolic BP'),
            ('blood_sugar',  data.get('blood_sugar'),   40,  600, 'Blood sugar'),
            ('bmi',          data.get('bmi'),            10,   70, 'BMI'),
            ('heart_rate',   data.get('heart_rate'),     30,  220, 'Heart rate'),
            ('spo2',         data.get('spo2'),           70,  100, 'SpO₂'),
        ]
        for field, value, lo, hi, label in validations:
            if value is not None:
                try:
                    v = float(value)
                    if not (lo <= v <= hi):
                        return jsonify({'error': f'{label} value {v} is out of valid range ({lo}–{hi})'}), 400
                except (TypeError, ValueError):
                    return jsonify({'error': f'{label} must be a number'}), 400

        record_id = db.save_vital_reading(request.user_id, data)
        if not record_id:
            return jsonify({'error': 'Failed to save reading'}), 500

        return jsonify({'success': True, 'id': record_id, 'message': 'Vitals saved successfully'}), 201
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@app.route('/api/vitals/history', methods=['GET'])
@token_required
def get_vitals_history():
    """Return vitals history for charting."""
    if request.role != 'patient':
        return jsonify({'error': 'Unauthorized'}), 403
    try:
        days = int(request.args.get('days', 30))
        days = max(7, min(365, days))   # clamp between 7 and 365
        readings = db.get_vitals_history(request.user_id, days)
        return jsonify({'success': True, 'readings': readings, 'days': days})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@app.route('/api/vitals/latest', methods=['GET'])
@token_required
def get_latest_vitals():
    """Return the most recent vitals reading for the dashboard card."""
    if request.role != 'patient':
        return jsonify({'error': 'Unauthorized'}), 403
    try:
        reading = db.get_latest_vitals(request.user_id)
        return jsonify({'success': True, 'reading': reading})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500



# =====================================================
# PRESCRIPTION MANAGEMENT ROUTES
# =====================================================

@app.route('/api/prescriptions', methods=['POST'])
@token_required
def create_prescription():
    """Doctor writes a prescription for an appointment."""
    if request.role != 'doctor':
        return jsonify({'error': 'Only doctors can write prescriptions'}), 403
    try:
        data = request.json or {}
        apt_id = data.get('appointment_id')
        if not apt_id:
            return jsonify({'error': 'appointment_id required'}), 400
            
        medicines = data.get('medicines')
        if isinstance(medicines, str):
            import json
            try:
                medicines = json.loads(medicines)
                data['medicines'] = medicines
            except Exception:
                pass
                
        if not medicines or len(medicines) == 0:
            return jsonify({'error': 'At least one medicine is required'}), 400

        # For doctors, use doctor_id (user_id is None in doctor JWT)
        doctor_id = request.doctor_id or request.user_id

        rx_id = db.save_prescription(
            appointment_id=apt_id,
            doctor_id=doctor_id,
            patient_id=data.get('patient_id'),
            data=data
        )
        if not rx_id:
            return jsonify({'error': 'Failed to save prescription'}), 500
        return jsonify({'success': True, 'prescription_id': rx_id})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@app.route('/api/prescriptions/my', methods=['GET'])
@token_required
def get_my_prescriptions():
    """Patient gets all their prescriptions."""
    if request.role != 'patient':
        return jsonify({'error': 'Patients only'}), 403
    try:
        rxs = db.get_patient_prescriptions(request.user_id)
        return jsonify({'success': True, 'prescriptions': rxs})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@app.route('/api/prescriptions/doctor', methods=['GET'])
@token_required
def get_doctor_prescriptions():
    """Doctor gets all prescriptions they wrote."""
    if request.role != 'doctor':
        return jsonify({'error': 'Doctors only'}), 403
    try:
        doctor_id = request.doctor_id or request.user_id
        rxs = db.get_doctor_prescriptions(doctor_id)
        return jsonify({'success': True, 'prescriptions': rxs})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@app.route('/api/prescriptions/appointment/<int:apt_id>', methods=['GET'])
@token_required
def get_prescription_by_apt(apt_id):
    """Get prescription for a specific appointment (doctor or patient)."""
    try:
        rx = db.get_prescription_by_appointment(apt_id)
        if not rx:
            return jsonify({'error': 'Prescription not found'}), 404
        # Access control: only the patient or the doctor may view
        if request.role == 'patient' and rx['patient_id'] != request.user_id:
            return jsonify({'error': 'Unauthorized'}), 403
        if request.role == 'doctor':
            doctor_id = request.doctor_id or request.user_id
            if rx['doctor_id'] != doctor_id:
                return jsonify({'error': 'Unauthorized'}), 403
        return jsonify({'success': True, 'prescription': rx})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


# =====================================================
# AI HEALTH CHATBOT ROUTES
# =====================================================

# Symptom → disease + specialist mapping
SYMPTOM_MAP = {
    'diabetes':    ['frequent urination', 'excessive thirst', 'fatigue', 'blurred vision',
                    'slow healing', 'weight loss', 'high sugar', 'glucose'],
    'heart':       ['chest pain', 'shortness of breath', 'palpitations', 'dizziness',
                    'irregular heartbeat', 'heart attack', 'angina', 'breathless'],
    'liver':       ['jaundice', 'yellow eyes', 'abdominal pain', 'nausea', 'dark urine',
                    'swollen abdomen', 'liver', 'hepatitis', 'fatigue'],
    'kidney':      ['back pain', 'swelling', 'blood in urine', 'frequent urination',
                    'foamy urine', 'kidney', 'nephritis', 'creatinine'],
}

DISEASE_INFO = {
    'diabetes':  {'name': 'Diabetes',        'url': 'diabetes.html',  'color': '#f59e0b',
                  'specialist': 'Diabetologist/Endocrinologist',
                  'tips': ['Maintain a low-carb diet', 'Exercise 30 min/day', 'Monitor blood sugar regularly']},
    'heart':     {'name': 'Heart Disease',   'url': 'heart.html',     'color': '#ef4444',
                  'specialist': 'Cardiologist',
                  'tips': ['Reduce sodium intake', 'Avoid smoking', 'Stay physically active']},
    'liver':     {'name': 'Liver Disease',   'url': 'liver.html',     'color': '#a3e635',
                  'specialist': 'Hepatologist',
                  'tips': ['Avoid alcohol', 'Maintain a healthy weight', 'Get vaccinated for hepatitis']},
    'kidney':    {'name': 'Kidney Disease',  'url': 'kidney.html',    'color': '#38bdf8',
                  'specialist': 'Nephrologist',
                  'tips': ['Drink 2-3 litres of water daily', 'Control blood pressure', 'Limit salt and protein']},
}

FAQ_MAP = {
    'what is diabetes':       'Diabetes is a chronic disease where the body cannot properly regulate blood sugar levels due to insufficient or ineffective insulin.',
    'what is heart disease':  'Heart disease refers to conditions affecting the heart including coronary artery disease, arrhythmias, and heart failure.',
    'what is liver disease':  'Liver disease includes hepatitis, fatty liver, cirrhosis, and liver cancer — conditions that impair liver function.',
    'what is kidney disease': 'Kidney disease means the kidneys are damaged and cannot filter blood properly, leading to waste buildup.',
    'how to book appointment':'You can book an appointment by first running a disease prediction, then clicking "Book Appointment" in the results section.',
    'how do i login':         'Click "Patient Login" on the homepage and enter your username and password.',
    'forgot password':        'Currently, contact your clinic admin for a password reset.',
}

def detect_disease_from_msg(msg):
    """Return best-match disease key from user message, or None."""
    msg_lower = msg.lower()
    scores = {}
    for disease, keywords in SYMPTOM_MAP.items():
        score = sum(1 for kw in keywords if kw in msg_lower)
        if score > 0:
            scores[disease] = score
    return max(scores, key=scores.get) if scores else None

def detect_faq(msg):
    """Return FAQ answer if message matches a known question."""
    msg_lower = msg.lower()
    for question, answer in FAQ_MAP.items():
        if all(w in msg_lower for w in question.split()):
            return answer
    return None

def build_bot_response(user_msg, context=None):
    """Build a chatbot response dict."""
    msg = user_msg.strip()

    # Greeting
    if any(w in msg.lower() for w in ['hello', 'hi ', 'hey', 'namaste', 'good morning', 'good evening']):
        return {
            'message': "Hello! 👋 I'm AarogyaAI's health assistant. I can help you:\n• Check disease risk (diabetes, heart, liver, kidney)\n• Book appointments with specialists\n• Answer health questions\n\nWhat health concern brings you here today?",
            'type': 'greeting',
            'quick_replies': ['Check Diabetes Risk', 'Check Heart Risk', 'Check Liver Risk', 'Check Kidney Risk', 'Book Appointment']
        }

    # FAQ check
    faq_ans = detect_faq(msg)
    if faq_ans:
        return {'message': faq_ans, 'type': 'faq',
                'quick_replies': ['Check my symptoms', 'Book an appointment', 'Other question']}

    # Booking intent
    if any(w in msg.lower() for w in ['book', 'appointment', 'schedule', 'consult', 'doctor', 'visit']):
        return {
            'message': "To book an appointment:\n1. Run a disease prediction from your dashboard\n2. After seeing your results, click **Book Appointment**\n3. Choose a doctor, date, and time slot\n\nWould you like me to take you to a risk assessment first?",
            'type': 'booking_guide',
            'quick_replies': ['Yes, check diabetes', 'Yes, check heart', 'Yes, check liver', 'Yes, check kidney']
        }

    # Symptom check → disease detection
    disease = detect_disease_from_msg(msg)
    if disease:
        info = DISEASE_INFO[disease]
        tips_html = '\n'.join(f'• {t}' for t in info['tips'])
        return {
            'message': f"Your symptoms suggest possible **{info['name']}** risk. 🔍\n\n**Recommended specialist:** {info['specialist']}\n\n**Health tips:**\n{tips_html}\n\nI recommend taking our AI risk assessment for a more accurate evaluation.",
            'type': 'symptom_match',
            'disease': disease,
            'disease_url': info['url'],
            'quick_replies': [f"Run {info['name']} Risk Check", 'Book a specialist', 'Tell me more']
        }

    # Vitals / health metrics
    if any(w in msg.lower() for w in ['blood pressure', 'bp', 'sugar', 'bmi', 'heart rate', 'spo2', 'vitals']):
        return {
            'message': "You can track all your health vitals (BP, blood sugar, BMI, heart rate, SpO₂) in our **Vitals Tracker**. It creates trend charts so you can monitor changes over time.",
            'type': 'feature_tip',
            'quick_replies': ['Open Vitals Tracker', 'Check my symptoms', 'Book appointment']
        }

    # Fallback
    return {
        'message': "I'm not sure I understood that. Could you describe your symptoms, or choose one of the options below?",
        'type': 'fallback',
        'quick_replies': ['I have chest pain', 'I feel fatigued', 'Book an appointment', 'What is diabetes?']
    }


@app.route('/api/chatbot/message', methods=['POST'])
@token_required
def chatbot_message():
    """Process a chat message and return bot response."""
    if request.role != 'patient':
        return jsonify({'error': 'Patients only'}), 403
    try:
        data     = request.json or {}
        user_msg = (data.get('message') or '').strip()
        if not user_msg:
            return jsonify({'error': 'Empty message'}), 400
        if len(user_msg) > 500:
            return jsonify({'error': 'Message too long (max 500 chars)'}), 400

        response = build_bot_response(user_msg)
        return jsonify({'success': True, 'response': response})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


# =====================================================
# REAL-TIME DOCTOR-PATIENT CHAT (SSE)
# =====================================================

import queue, threading
_chat_queues = {}   # appointment_id -> list of Queue()
_chat_lock   = threading.Lock()

def _get_queues(apt_id):
    with _chat_lock:
        if apt_id not in _chat_queues:
            _chat_queues[apt_id] = []
        return _chat_queues[apt_id]

def _broadcast(apt_id, payload):
    with _chat_lock:
        qs = _chat_queues.get(apt_id, [])
        for q in qs:
            try:
                q.put_nowait(payload)
            except queue.Full:
                pass


@app.route('/api/chat/<int:apt_id>/send', methods=['POST'])
@token_required
def send_chat_message(apt_id):
    """Send a message in the real-time chat for an appointment."""
    try:
        data    = request.json or {}
        message = (data.get('message') or '').strip()
        if not message:
            return jsonify({'error': 'Empty message'}), 400
        if len(message) > 1000:
            return jsonify({'error': 'Message too long'}), 400

        # For doctors, user_id is None in JWT — use doctor_id instead
        sender_id = request.user_id if request.role == 'patient' else (request.doctor_id or request.user_id)
        msg_id = db.save_message(apt_id, sender_id, request.role, message)
        payload = {
            'id': msg_id,
            'sender_role': request.role,
            'sender_id': sender_id,
            'message': message,
            'sent_at': datetime.utcnow().isoformat(),
        }
        _broadcast(apt_id, payload)
        return jsonify({'success': True, 'message': payload})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@app.route('/api/chat/<int:apt_id>/history', methods=['GET'])
@token_required
def get_chat_history(apt_id):
    """Return full message history for an appointment."""
    try:
        messages = db.get_messages(apt_id)
        return jsonify({'success': True, 'messages': messages})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@app.route('/api/chat/<int:apt_id>/stream')
def chat_stream(apt_id):
    """SSE stream – pushes new messages to the client in real time.
    EventSource cannot set custom headers, so we accept token via ?token= query param.
    """
    from flask import Response, stream_with_context
    import json as _json

    # Authenticate via query param (EventSource cannot send Authorization header)
    token_val = request.args.get('token', '')
    if not token_val:
        # Fallback: try Authorization header
        auth = request.headers.get('Authorization', '')
        parts = auth.split()
        token_val = parts[1] if len(parts) == 2 else ''
    if not token_val:
        return jsonify({'error': 'Unauthorized'}), 401
    try:
        jwt.decode(token_val, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.InvalidTokenError:
        return jsonify({'error': 'Invalid or expired token'}), 401

    def event_stream():
        q = queue.Queue(maxsize=50)
        qs = _get_queues(apt_id)
        with _chat_lock:
            qs.append(q)
        try:
            yield "data: {\"connected\": true}\n\n"
            while True:
                try:
                    payload = q.get(timeout=25)
                    yield f"data: {_json.dumps(payload)}\n\n"
                except queue.Empty:
                    yield ": heartbeat\n\n"   # keep connection alive
        finally:
            with _chat_lock:
                try:
                    qs.remove(q)
                except ValueError:
                    pass

    return Response(stream_with_context(event_stream()),
                    mimetype='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


@app.route('/')
def serve_index():
    return send_from_directory(FRONTEND_DIR, 'index.html')




@app.route('/dashboard.html')
def redirect_dashboard():
    return send_from_directory(FRONTEND_DIR, 'patient-dashboard.html')


# MAIN
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
