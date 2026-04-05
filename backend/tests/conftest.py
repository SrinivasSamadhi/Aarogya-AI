"""
Test configuration and fixtures for AarogyaAI tests
"""
import pytest
import sys
import os
import unittest.mock

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app as flask_app, limiter
from database import Database

@pytest.fixture
def app(test_db):
    """Create and configure a test Flask application"""
    flask_app.config.update({
        'TESTING': True,
        'DEBUG': False,
        'RATELIMIT_ENABLED': False
    })
    
    # Explicitly disable limiter
    limiter.enabled = False
    
    # Mock EmailService globally
    mock_email_service = unittest.mock.Mock()
    
    # Patch the database and email_service
    # Note: We need to patch the global variables in 'app' module
    with unittest.mock.patch('app.db', test_db), \
         unittest.mock.patch('app.email_service', mock_email_service):
        yield flask_app


@pytest.fixture
def client(app):
    """Create a test client for the app"""
    return app.test_client()

@pytest.fixture
def runner(app):
    """Create a test CLI runner"""
    return app.test_cli_runner()

@pytest.fixture
def test_db():
    """Create a test database"""
    db = Database('test_medical_app.db')
    yield db
    # Cleanup
    try:
        os.remove('test_medical_app.db')
    except:
        pass

@pytest.fixture
def auth_headers(client):
    """Get authentication headers for a test patient"""
    # Register a test patient
    reg_response = client.post('/api/register', json={
        'username': 'testpatient',
        'email': 'test@example.com',
        'password': 'testpass123',
        'full_name': 'Test Patient',
        'phone': '9876543210',
        'gender': 'Male'
    })
    
    # Login
    response = client.post('/api/login/patient', json={
        'username': 'testpatient',
        'password': 'testpass123'
    })
    
    if response.status_code != 200:
        print(f"Login failed: {response.json}")
        pytest.fail(f"Login failed with status {response.status_code}")
    
    token = response.json.get('token')
    if not token:
        pytest.fail("No token in login response")
        
    return {'Authorization': f'Bearer {token}'}

@pytest.fixture
def doctor_auth_headers(client):
    """Get authentication headers for a test doctor"""
    # Login as pre-configured doctor
    response = client.post('/api/login/doctor', json={
        'username': 'dr.sarah',
        'password': 'doctor123'
    })
    
    token = response.json.get('token')
    return {'Authorization': f'Bearer {token}'}
