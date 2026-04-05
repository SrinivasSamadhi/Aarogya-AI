"""
Tests for the Vitals Tracker API endpoints.
Routes: POST /api/vitals  |  GET /api/vitals/history  |  GET /api/vitals/latest
"""
import pytest


class TestSaveVitals:
    """POST /api/vitals"""

    def test_save_full_vitals(self, client, auth_headers):
        response = client.post('/api/vitals', json={
            'systolic_bp': 120,
            'diastolic_bp': 80,
            'blood_sugar': 95,
            'bmi': 22.5,
            'heart_rate': 72,
            'spo2': 98
        }, headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 201
        assert data['success'] is True

    def test_save_partial_vitals(self, client, auth_headers):
        """Single vital field should be accepted."""
        response = client.post('/api/vitals', json={
            'heart_rate': 80
        }, headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 201
        assert data['success'] is True

    def test_save_vitals_no_fields(self, client, auth_headers):
        """Empty body should be rejected."""
        response = client.post('/api/vitals', json={}, headers=auth_headers)
        assert response.status_code == 400

    def test_save_vitals_requires_auth(self, client):
        response = client.post('/api/vitals', json={'heart_rate': 70})
        assert response.status_code == 401

    def test_save_vitals_doctor_forbidden(self, client, doctor_auth_headers):
        response = client.post('/api/vitals', json={'heart_rate': 70},
                               headers=doctor_auth_headers)
        assert response.status_code == 403


class TestGetVitalsHistory:
    """GET /api/vitals/history"""

    def test_get_history_default(self, client, auth_headers):
        response = client.get('/api/vitals/history', headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 200
        assert data['success'] is True
        assert 'readings' in data
        assert isinstance(data['readings'], list)

    def test_get_history_custom_days(self, client, auth_headers):
        response = client.get('/api/vitals/history?days=7', headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 200
        assert data['success'] is True

    def test_get_history_requires_auth(self, client):
        response = client.get('/api/vitals/history')
        assert response.status_code == 401

    def test_get_history_doctor_forbidden(self, client, doctor_auth_headers):
        response = client.get('/api/vitals/history', headers=doctor_auth_headers)
        assert response.status_code == 403


class TestGetLatestVitals:
    """GET /api/vitals/latest"""

    def test_get_latest_empty(self, client, auth_headers):
        response = client.get('/api/vitals/latest', headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 200
        assert data['success'] is True
        # 'reading' key may be None if no vitals yet
        assert 'reading' in data

    def test_get_latest_after_save(self, client, auth_headers):
        client.post('/api/vitals', json={'heart_rate': 88}, headers=auth_headers)
        response = client.get('/api/vitals/latest', headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 200
        assert data['success'] is True

    def test_get_latest_requires_auth(self, client):
        response = client.get('/api/vitals/latest')
        assert response.status_code == 401
