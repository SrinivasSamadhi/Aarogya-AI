"""
Tests for Health Records API endpoints.
Routes: POST /api/health-records/upload
        GET  /api/health-records
        GET  /api/health-records/<id>/download
        DELETE /api/health-records/<id>
"""
import io
import pytest


def _pdf_file(filename='report.pdf'):
    return (io.BytesIO(b'%PDF-1.4 test'), filename)


class TestUploadHealthRecord:
    """POST /api/health-records/upload"""

    def test_upload_pdf_success(self, client, auth_headers):
        data = {
            'file': _pdf_file(),
            'category': 'lab_report',
            'description': 'Blood test results'
        }
        response = client.post(
            '/api/health-records/upload',
            data=data,
            content_type='multipart/form-data',
            headers=auth_headers
        )
        result = response.get_json()
        assert response.status_code in (200, 201)
        assert result['success'] is True

    def test_upload_no_file(self, client, auth_headers):
        response = client.post(
            '/api/health-records/upload',
            data={'category': 'general'},
            content_type='multipart/form-data',
            headers=auth_headers
        )
        assert response.status_code == 400

    def test_upload_disallowed_extension(self, client, auth_headers):
        data = {'file': (io.BytesIO(b'<script>bad</script>'), 'hack.exe')}
        response = client.post(
            '/api/health-records/upload',
            data=data,
            content_type='multipart/form-data',
            headers=auth_headers
        )
        assert response.status_code == 400

    def test_upload_requires_auth(self, client):
        data = {'file': _pdf_file()}
        response = client.post(
            '/api/health-records/upload',
            data=data,
            content_type='multipart/form-data'
        )
        assert response.status_code == 401

    def test_upload_doctor_forbidden(self, client, doctor_auth_headers):
        data = {'file': _pdf_file()}
        response = client.post(
            '/api/health-records/upload',
            data=data,
            content_type='multipart/form-data',
            headers=doctor_auth_headers
        )
        assert response.status_code == 403


class TestListHealthRecords:
    """GET /api/health-records"""

    def test_list_returns_list(self, client, auth_headers):
        response = client.get('/api/health-records', headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 200
        assert data['success'] is True
        assert isinstance(data['records'], list)

    def test_list_after_upload(self, client, auth_headers):
        client.post(
            '/api/health-records/upload',
            data={'file': _pdf_file()},
            content_type='multipart/form-data',
            headers=auth_headers
        )
        response = client.get('/api/health-records', headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 200
        assert len(data['records']) >= 1

    def test_list_requires_auth(self, client):
        response = client.get('/api/health-records')
        assert response.status_code == 401


class TestDeleteHealthRecord:
    """DELETE /api/health-records/<id>"""

    def test_delete_nonexistent(self, client, auth_headers):
        response = client.delete('/api/health-records/99999', headers=auth_headers)
        assert response.status_code == 404

    def test_delete_requires_auth(self, client):
        response = client.delete('/api/health-records/1')
        assert response.status_code == 401
