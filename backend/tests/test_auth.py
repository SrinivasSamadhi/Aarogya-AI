"""
Tests for Authentication Endpoints
"""
import pytest
from flask import json

@pytest.mark.auth
def test_register_patient(client):
    """Test patient registration"""
    # Success case
    response = client.post('/api/register', json={
        'username': 'newpatient',
        'email': 'new@example.com',
        'password': 'password123',
        'full_name': 'New Patient',
        'phone': '9876543210',
        'gender': 'Female'
    })
    assert response.status_code == 200
    assert response.json['success'] is True
    
    # Duplicate user case
    response = client.post('/api/register', json={
        'username': 'newpatient',
        'email': 'another@example.com',
        'password': 'password123',
        'full_name': 'Duplicate User'
    })
    assert response.status_code == 400
    assert 'already exists' in response.json['error']  # 'Username or email already exists'

    # Missing fields case
    response = client.post('/api/register', json={
        'username': 'incomplete'
    })
    assert response.status_code == 400
    assert 'Missing or empty field' in response.json['error']

@pytest.mark.auth
def test_login_patient(client):
    """Test patient login"""
    # Create user first
    client.post('/api/register', json={
        'username': 'loginuser',
        'email': 'login@example.com',
        'password': 'loginpass',
        'full_name': 'Login User'
    })
    
    # Success case
    response = client.post('/api/login/patient', json={
        'username': 'loginuser',
        'password': 'loginpass'
    })
    assert response.status_code == 200
    assert 'token' in response.json
    assert response.json['user']['username'] == 'loginuser'
    
    # Invalid credentials
    response = client.post('/api/login/patient', json={
        'username': 'loginuser',
        'password': 'wrongpassword'
    })
    assert response.status_code == 401
    assert 'Invalid credentials' in response.json['error']

@pytest.mark.auth
def test_doctor_login(client):
    """Test doctor login (using pre-seeded doctor)"""
    response = client.post('/api/login/doctor', json={
        'username': 'dr.sarah',
        'password': 'doctor123'
    })
    assert response.status_code == 200
    assert 'token' in response.json
    assert response.json['doctor']['username'] == 'dr.sarah'
    assert response.json['doctor']['role'] == 'doctor'

@pytest.mark.auth
def test_protected_route_access(client, auth_headers):
    """Test access to protected routes"""
    # Without token
    response = client.get('/api/profile')
    assert response.status_code == 401
    
    # With valid token
    response = client.get('/api/profile', headers=auth_headers)
    assert response.status_code == 200
    assert response.json['success'] is True
