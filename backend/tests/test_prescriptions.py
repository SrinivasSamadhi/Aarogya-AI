"""
Tests for the Prescription Management API.
Routes:
  POST /api/prescriptions                         (doctor)
  GET  /api/prescriptions/my                      (patient)
  GET  /api/prescriptions/doctor                  (doctor)
  GET  /api/prescriptions/appointment/<id>        (both)
"""
import json
import pytest


SAMPLE_MEDICINES = json.dumps([
    {'name': 'Metformin', 'dosage': '500 mg', 'frequency': 'Twice daily',
     'duration': '30 days', 'instructions': 'After food'},
])


class TestCreatePrescription:
    """POST /api/prescriptions  (doctor only)"""

    def test_create_requires_doctor(self, client, auth_headers):
        """Patients cannot create prescriptions — expect 403."""
        response = client.post('/api/prescriptions', json={
            'appointment_id': 1,
            'medicines': SAMPLE_MEDICINES,
        }, headers=auth_headers)
        assert response.status_code == 403

    def test_create_requires_auth(self, client):
        response = client.post('/api/prescriptions', json={
            'appointment_id': 1,
            'medicines': SAMPLE_MEDICINES,
        })
        assert response.status_code == 401

    def test_create_missing_appointment_id(self, client, doctor_auth_headers):
        response = client.post('/api/prescriptions', json={
            'medicines': SAMPLE_MEDICINES,
        }, headers=doctor_auth_headers)
        assert response.status_code == 400

    def test_create_missing_medicines(self, client, doctor_auth_headers):
        response = client.post('/api/prescriptions', json={
            'appointment_id': 1,
        }, headers=doctor_auth_headers)
        assert response.status_code == 400

    def test_create_empty_medicines(self, client, doctor_auth_headers):
        response = client.post('/api/prescriptions', json={
            'appointment_id': 1,
            'medicines': json.dumps([]),
        }, headers=doctor_auth_headers)
        assert response.status_code == 400


class TestGetPatientPrescriptions:
    """GET /api/prescriptions/my  (patient only)"""

    def test_get_returns_list(self, client, auth_headers):
        response = client.get('/api/prescriptions/my', headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 200
        assert data['success'] is True
        assert isinstance(data['prescriptions'], list)

    def test_get_doctor_forbidden(self, client, doctor_auth_headers):
        response = client.get('/api/prescriptions/my', headers=doctor_auth_headers)
        assert response.status_code == 403

    def test_get_requires_auth(self, client):
        response = client.get('/api/prescriptions/my')
        assert response.status_code == 401


class TestGetDoctorPrescriptions:
    """GET /api/prescriptions/doctor  (doctor only)"""

    def test_get_returns_list(self, client, doctor_auth_headers):
        response = client.get('/api/prescriptions/doctor',
                              headers=doctor_auth_headers)
        data = response.get_json()
        assert response.status_code == 200
        assert data['success'] is True
        assert isinstance(data['prescriptions'], list)

    def test_patient_forbidden(self, client, auth_headers):
        response = client.get('/api/prescriptions/doctor', headers=auth_headers)
        assert response.status_code == 403

    def test_requires_auth(self, client):
        response = client.get('/api/prescriptions/doctor')
        assert response.status_code == 401


class TestGetPrescriptionByAppointment:
    """GET /api/prescriptions/appointment/<id>"""

    def test_nonexistent_returns_404(self, client, auth_headers):
        response = client.get('/api/prescriptions/appointment/99999',
                              headers=auth_headers)
        assert response.status_code == 404

    def test_requires_auth(self, client):
        response = client.get('/api/prescriptions/appointment/1')
        assert response.status_code == 401
