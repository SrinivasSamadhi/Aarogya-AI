"""
Tests for real-time Doctor-Patient Chat and Notifications.
Routes:
  POST /api/chat/<apt_id>/send
  GET  /api/chat/<apt_id>/history
  GET  /api/notifications
  POST /api/notifications/read-all          (mark all read)
  GET  /api/notifications/unread-count
"""
import pytest


class TestSendChatMessage:
    """POST /api/chat/<apt_id>/send"""

    def test_send_empty_message_rejected(self, client, auth_headers):
        response = client.post('/api/chat/1/send',
                               json={'message': ''},
                               headers=auth_headers)
        assert response.status_code == 400

    def test_send_missing_message_rejected(self, client, auth_headers):
        response = client.post('/api/chat/1/send',
                               json={},
                               headers=auth_headers)
        assert response.status_code == 400

    def test_send_requires_auth(self, client):
        response = client.post('/api/chat/1/send',
                               json={'message': 'hi'})
        assert response.status_code == 401

    def test_send_returns_success_or_404(self, client, auth_headers):
        """Message to nonexistent appointment returns 404 or 200."""
        response = client.post('/api/chat/99999/send',
                               json={'message': 'hello'},
                               headers=auth_headers)
        assert response.status_code in (200, 404)


class TestChatHistory:
    """GET /api/chat/<apt_id>/history"""

    def test_get_history_requires_auth(self, client):
        response = client.get('/api/chat/1/history')
        assert response.status_code == 401

    def test_get_history_nonexistent_apt(self, client, auth_headers):
        response = client.get('/api/chat/99999/history', headers=auth_headers)
        assert response.status_code in (200, 404)
        if response.status_code == 200:
            data = response.get_json()
            assert data['success'] is True
            assert isinstance(data['messages'], list)


class TestNotifications:
    """Notification endpoints."""

    def test_get_notifications(self, client, auth_headers):
        response = client.get('/api/notifications', headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 200
        assert data['success'] is True
        assert isinstance(data['notifications'], list)

    def test_get_notifications_requires_auth(self, client):
        response = client.get('/api/notifications')
        assert response.status_code == 401

    def test_get_unread_count(self, client, auth_headers):
        response = client.get('/api/notifications/unread-count',
                              headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 200
        assert 'count' in data

    def test_mark_all_read(self, client, auth_headers):
        """POST /api/notifications/read-all"""
        response = client.post('/api/notifications/read-all',
                               headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 200
        assert data['success'] is True

    def test_mark_all_read_requires_auth(self, client):
        response = client.post('/api/notifications/read-all')
        assert response.status_code == 401
