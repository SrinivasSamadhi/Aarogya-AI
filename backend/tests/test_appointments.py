"""
Tests for Appointment Endpoints
"""
import pytest
from datetime import datetime, timedelta

@pytest.mark.appointment
def test_book_appointment(client, auth_headers):
    """Test booking an appointment"""
    # Success case
    future_date = (datetime.now() + timedelta(days=5)).strftime('%Y-%m-%d')
    response = client.post('/api/appointments', 
                         json={
                             'doctor_name': 'Dr. Sarah Johnson',
                             'specialization': 'Diabetologist',
                             'appointment_date': future_date,
                             'appointment_time': '10:00',
                             'notes': 'Regular checkup'
                         },
                         headers=auth_headers)
    assert response.status_code == 200
    assert response.json['success'] is True
    assert 'appointment_id' in response.json

    # Missing fields
    response = client.post('/api/appointments', 
                         json={
                             'doctor_name': 'Dr. Sarah Johnson'
                         },
                         headers=auth_headers)
    assert response.status_code == 400
    assert 'Missing' in response.json['error']

@pytest.mark.appointment
def test_get_appointments(client, auth_headers):
    """Test retrieving appointments"""
    response = client.get('/api/appointments', headers=auth_headers)
    assert response.status_code == 200
    assert response.json['success'] is True
    assert isinstance(response.json['appointments'], list)

@pytest.mark.appointment
def test_doctor_appointment_actions(client, doctor_auth_headers, auth_headers):
    """Test doctor approving/rejecting appointments"""
    # First create an appointment as patient
    future_date = (datetime.now() + timedelta(days=6)).strftime('%Y-%m-%d')
    book_response = client.post('/api/appointments', 
                         json={
                             'doctor_name': 'Dr. Sarah Johnson', # Matches the doctor login
                             'specialization': 'Diabetologist',
                             'appointment_date': future_date,
                             'appointment_time': '11:00'
                         },
                         headers=auth_headers)
    appointment_id = book_response.json['appointment_id']

    # Login as doctor and approve
    response = client.post(f'/api/doctor/appointments/{appointment_id}/approve',
                         json={'reason': 'Looks good'},
                         headers=doctor_auth_headers)
    
    assert response.status_code == 200
    assert response.json['success'] is True
    assert 'approved successfully' in response.json['message']

    # Test rejection on a new appointment
    book_response_2 = client.post('/api/appointments', 
                         json={
                             'doctor_name': 'Dr. Sarah Johnson',
                             'specialization': 'Diabetologist',
                             'appointment_date': future_date,
                             'appointment_time': '12:00'
                         },
                         headers=auth_headers)
    appointment_id_2 = book_response_2.json['appointment_id']

    response = client.post(f'/api/doctor/appointments/{appointment_id_2}/reject',
                         json={'reason': 'Busy schedule'},
                         headers=doctor_auth_headers)
    
    assert response.status_code == 200
    assert response.json['success'] is True
    assert 'rejected successfully' in response.json['message']
