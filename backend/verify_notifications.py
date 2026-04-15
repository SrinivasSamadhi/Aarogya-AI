import requests
import json
from datetime import datetime, timedelta

BASE_URL = "http://localhost:5000/api"

def login(username, password, role='patient'):
    url = f"{BASE_URL}/login"
    if role == 'doctor':
        url = f"{BASE_URL}/login/doctor"
        
    try:
        resp = requests.post(url, json={'username': username, 'password': password})
        if resp.status_code == 200:
            return resp.json().get('token')
        # print(f"Login failed for {username}: {resp.status_code} {resp.text}")
    except Exception as e:
        print(f"Login exception: {e}")
    return None

def register_patient(username, email, password):
    url = f"{BASE_URL}/register"
    payload = {
        "username": username,
        "email": email,
        "password": password,
        "full_name": "Test Patient",
        "phone": "1234567890",
        "gender": "Male"
    }
    try:
        requests.post(url, json=payload)
    except:
        pass

def run_test():
    print("--- Notification System Verification ---")
    
    patient_user = "john_doe_test_notif"
    patient_pass = "password123"
    
    # 1. Register/Login as Patient
    print(f"\n1. Logging in as Patient ({patient_user})...")
    register_patient(patient_user, "john_test@example.com", patient_pass)
    patient_token = login(patient_user, patient_pass, 'patient')
    
    if not patient_token:
        print("Skipping booking due to patient login failure")
        return

    # 2. Book Appointment
    print("2. Booking appointment...")
    tmr = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
    booking_payload = {
        'doctor_name': 'Dr. Michael Chen', 
        'specialization': 'Cardiologist',
        'appointment_date': tmr,
        'appointment_time': '12:00',
        'notes': 'Test notification'
    }
    
    resp = requests.post(
        f"{BASE_URL}/appointments", 
        json=booking_payload, 
        headers={'Authorization': f'Bearer {patient_token}'}
    )
    print(f"Booking Status: {resp.status_code}")
    if resp.status_code != 200:
         print(f"Booking Response: {resp.text}")

    # 3. Login as Doctor
    print("\n3. Logging in as Doctor (dr.michael)...")
    doctor_token = login('dr.michael', 'doctor123', 'doctor')
    
    if not doctor_token:
        print("Failed to login as doctor")
        return

    # 4. Check Notifications
    print("4. Checking Doctor Notifications...")
    resp = requests.get(
        f"{BASE_URL}/notifications", 
        headers={'Authorization': f'Bearer {doctor_token}'}
    )
    
    if resp.status_code == 200:
        data = resp.json()
        notifications = data.get('notifications', [])
        print(f"Total Notifications: {len(notifications)}")
        
        found = False
        for n in notifications:
            print(f"- {n['message']} ({n['type']})")
            if 'Test Patient' in n['message']:
                found = True
        
        if found:
            print("\n✅ SUCCESS: Doctor received booking notification")
        else:
            print("\n❌ FAILURE: Notification not found")
    else:
        print(f"Failed to fetch notifications: {resp.status_code}")

if __name__ == "__main__":
    run_test()
