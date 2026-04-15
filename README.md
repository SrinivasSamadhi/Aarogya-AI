# AarogyaAI – Intelligent Medical Diagnosis & Care Platform

[![Python](https://img.shields.io/badge/Python-3.11-blue)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0.3-green)](https://flask.palletsprojects.com)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

## 📘 Overview

**AarogyaAI** is a full-stack intelligent healthcare platform that combines ML-powered disease prediction, real-time doctor–patient communication, health tracking, and appointment management — all in one place.

Built with **Flask**, **SQLite**, **Bootstrap 5**, and **Scikit-learn**, it supports two roles:

| Role | Capabilities |
|------|-------------|
| 🧑‍⚕️ **Patient** | Predictions, Vitals, Records, Prescriptions, Chat, Chatbot |
| 👨‍⚕️ **Doctor** | Appointments, Prescribe, Chat, Availability Management |

---

## 🚀 Features

### 🧑‍⚕️ Patient
- JWT-secured registration & login
- AI disease risk predictions (Diabetes, Heart, Liver, Kidney)
- Downloadable **PDF health reports** per prediction
- **Vitals Tracker** — log and chart BP, blood sugar, BMI, heart rate, SpO₂
- **Health Records** — upload/download/delete lab reports, X-rays, prescriptions (PDF, JPG, PNG)
- **Prescriptions viewer** — see medications prescribed by doctors
- **AI Health Chatbot** — symptom checking, FAQs, booking suggestions
- **Real-time chat** with assigned doctor (Server-Sent Events)
- Appointment booking with doctor recommendations
- Notification bell for status changes

### 👨‍⚕️ Doctor
- JWT-secured login
- Appointment dashboard (approve / reject with reason)
- **Write prescriptions** — multi-medicine form with dosage, frequency, duration
- **Real-time chat** with patients
- **Availability Management** — set weekly time slots
- Dashboard statistics (total / pending / approved / rejected)

### 🧠 Machine Learning
- 4 trained Scikit-learn models: Diabetes, Heart, Liver, Kidney
- StandardScaler preprocessing (`.pkl` scalers bundled)
- Returns result (`Positive/Negative`), confidence score, and personalized recommendations

### 📊 Analytics
- Prediction trend charts (30/60/90-day views)
- Disease distribution pie chart
- Age group demographics
- Appointment status overview
- All powered by **Chart.js**

### 📬 Communication
- Email notifications via Flask-Mail (appointment confirmations)
- In-app notification bell (polling-based)
- AI chatbot with quick-reply chips
- Live SSE chat with auto-reconnect

---

## 🗂️ Project Structure

```
AarogyaAI/
├── backend/
│   ├── app.py                  # Main Flask app — all API routes
│   ├── database.py             # Database class (SQLite + SQLAlchemy)
│   ├── email_service.py        # Flask-Mail notification service
│   ├── report_generator.py     # PDF health report builder (ReportLab)
│   ├── models/
│   │   ├── diabetes_model.pkl
│   │   ├── heart_model.pkl
│   │   ├── liver_model.pkl
│   │   └── kidney_model.pkl
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_auth.py
│   │   ├── test_predictions.py
│   │   ├── test_appointments.py
│   │   ├── test_vitals.py
│   │   ├── test_health_records.py
│   │   ├── test_prescriptions.py
│   │   ├── test_chatbot.py
│   │   └── test_chat.py
│   └── medical_app.db
│
├── frontend/
│   ├── index.html
│   ├── patient-login.html
│   ├── patient-register.html
│   ├── doctor-login.html
│   ├── patient-dashboard.html
│   ├── doctor-dashboard.html
│   ├── diabetes.html / heart.html / liver.html / kidney.html
│   ├── vitals.html
│   ├── health-records.html
│   ├── prescriptions.html      # NEW – patient prescription viewer
│   ├── chatbot.html           # NEW – AI health chatbot
│   ├── chat.html              # NEW – real-time doctor-patient chat
│   ├── analytics.html
│   └── js/
│       ├── auth-guard.js       # JWT guard & redirect helpers
│       ├── auth.js             # NEW – login/register form logic
│       ├── predictions.js      # NEW – shared prediction/booking logic
│       ├── notifications.js    # Notification bell polling
│       ├── booking-utils.js    # Appointment booking helpers
│       └── doctor-recommendations.js
│
├── .env.example               # Environment variables template
├── Dockerfile
├── docker-compose.yml
├── Procfile                   # Render/Heroku deployment
└── requirements.txt
```

---

## ⚙️ Setup & Installation

### Prerequisites

- Python 3.8+ and pip
- SQLite3 (bundled with Python)

### 1 — Clone & Install

```bash
git clone https://github.com/Rameshsiravati/AarogyaAI.git
cd AarogyaAI
pip install -r requirements.txt
```

### 2 — Configure Environment

```bash
cp .env.example .env
# Edit .env — at minimum set SECRET_KEY and JWT_SECRET_KEY
```

### 3 — Run the Server

```bash
cd backend
python app.py
```

Open your browser at **http://127.0.0.1:5000**

### 4 — Run with Docker

```bash
docker-compose up --build
```

---

## 🧪 Running Tests

```bash
cd backend
pytest tests/ -v
```

Test coverage includes: auth, predictions, appointments, vitals, health records, prescriptions, chatbot, and real-time chat.

---

## 🔌 API Reference

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/register` | Register new patient |
| POST | `/api/login/patient` | Patient login → JWT token |
| POST | `/api/login/doctor` | Doctor login → JWT token |

### Predictions
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/predict/<disease>` | Run ML prediction (`diabetes`, `heart`, `liver`, `kidney`) |
| GET | `/api/predictions/<id>/report` | Download PDF health report |
| GET | `/api/recent-predictions` | Last 5 predictions |

### Appointments
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/appointments` | Book an appointment |
| GET | `/api/appointments` | Patient: list own appointments |
| GET | `/api/appointments/doctor` | Doctor: list all appointments |
| POST | `/api/doctor/appointments/<id>/approve` | Approve appointment |
| POST | `/api/doctor/appointments/<id>/reject` | Reject with reason |

### Prescriptions
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/prescriptions` | Doctor: create prescription |
| GET | `/api/prescriptions/my` | Patient: view own prescriptions |
| GET | `/api/prescriptions/doctor` | Doctor: view issued prescriptions |
| GET | `/api/prescriptions/appointment/<id>` | Get prescription for appointment |

### Vitals
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/vitals` | Log a vitals reading |
| GET | `/api/vitals/history?days=30` | Get vitals history |
| GET | `/api/vitals/latest` | Get latest reading |

### Health Records
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/health-records/upload` | Upload a file (PDF, PNG, JPG, ≤10MB) |
| GET | `/api/health-records` | List patient's records |
| GET | `/api/health-records/<id>/download` | Download a file |
| DELETE | `/api/health-records/<id>` | Delete a record |

### Chatbot & Chat
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/chatbot/message` | Send message to AI chatbot |
| POST | `/api/chat/<apt_id>/send` | Send real-time chat message |
| GET | `/api/chat/<apt_id>/history` | Load chat history |
| GET | `/api/chat/<apt_id>/stream?token=` | SSE stream for live messages |

### Analytics & Other
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/analytics/dashboard` | Full analytics data |
| GET | `/api/recommend-doctors?disease=` | AI-ranked doctor list |
| GET | `/api/doctor/availability` | Get availability slots |
| POST | `/api/doctor/availability` | Add availability slot |
| DELETE | `/api/doctor/availability/<id>` | Remove slot |
| GET | `/api/notifications` | Get notifications |
| POST | `/api/notifications/mark-read` | Mark all as read |
| GET | `/api/stats` | Patient dashboard stats |

---

## 🗄️ Database Schema (Key Tables)

| Table | Purpose |
|-------|---------|
| `users` | Patient accounts |
| `doctors` | Doctor accounts |
| `appointments` | Booking records with status |
| `predictions` | ML prediction results |
| `prescriptions` | Doctor-issued prescriptions |
| `vitals` | Patient vitals history |
| `health_records` | Uploaded file metadata |
| `notifications` | In-app notification log |
| `messages` | Doctor-patient chat messages |
| `doctor_availability` | Weekly schedule slots |

---

## 🔐 Security

- **JWT** authentication for all protected routes
- **Bcrypt** password hashing
- **Role-based access control** (patient vs. doctor endpoints)
- **Rate limiting** on login/register to prevent brute-force
- **File type validation** for health record uploads
- Environment secrets via `.env` (never committed)

---

## 🧰 Technology Stack

| Layer | Stack |
|-------|-------|
| Frontend | HTML5, CSS3, Vanilla JS, Bootstrap 5.3, Chart.js 4 |
| Backend | Flask 3.0.3, SQLAlchemy 2.0 |
| Auth | PyJWT 2.8, Flask-Bcrypt |
| ML | Scikit-learn 1.3.2, Joblib |
| Reports | ReportLab 4.2 |
| Email | Flask-Mail |
| Rate Limiting | Flask-Limiter |
| Deployment | Docker, Render, Heroku (Procfile) |

---

## 👨‍💻 Authors

**Ramesh Siravati** — B.Tech Student  
📧 rameshsiravati2004@gmail.com  
🔗 [linkedin.com/in/rameshsiravati](https://linkedin.com/in/rameshsiravati)

**Srinivasulu Samadhi** — B.Tech CSE Student  
📧 srinivassamadhi1@gmail.com  
🔗 [www.linkedin.com/in/samadhi-srinivasulu-162390257](https://www.linkedin.com/in/samadhi-srinivasulu-162390257)
