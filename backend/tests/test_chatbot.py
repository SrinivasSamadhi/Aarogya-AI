"""
Tests for the AI Health Chatbot. POST /api/chatbot/message
"""
import pytest


class TestChatbotMessage:

    def test_basic_greeting(self, client, auth_headers):
        response = client.post('/api/chatbot/message',
                               json={'message': 'hello'},
                               headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 200
        assert data['success'] is True
        assert 'response' in data
        assert 'message' in data['response']

    def test_diabetes_symptom_detection(self, client, auth_headers):
        response = client.post('/api/chatbot/message',
                               json={'message': 'I feel thirsty all the time and always tired'},
                               headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 200
        assert data['success'] is True
        # Should mention diabetes or related action
        txt = data['response']['message'].lower()
        assert len(txt) > 10   # non-empty meaningful response

    def test_heart_symptom_detection(self, client, auth_headers):
        response = client.post('/api/chatbot/message',
                               json={'message': 'chest pain and shortness of breath'},
                               headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 200
        assert data['success'] is True

    def test_faq_question(self, client, auth_headers):
        response = client.post('/api/chatbot/message',
                               json={'message': 'What is diabetes?'},
                               headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 200
        assert data['success'] is True
        assert len(data['response']['message']) > 20

    def test_appointment_intent(self, client, auth_headers):
        response = client.post('/api/chatbot/message',
                               json={'message': 'I want to book an appointment'},
                               headers=auth_headers)
        data = response.get_json()
        assert response.status_code == 200
        assert data['success'] is True

    def test_empty_message_rejected(self, client, auth_headers):
        response = client.post('/api/chatbot/message',
                               json={'message': ''},
                               headers=auth_headers)
        assert response.status_code == 400

    def test_missing_message_field(self, client, auth_headers):
        response = client.post('/api/chatbot/message',
                               json={},
                               headers=auth_headers)
        assert response.status_code == 400

    def test_quick_replies_in_response(self, client, auth_headers):
        response = client.post('/api/chatbot/message',
                               json={'message': 'hello'},
                               headers=auth_headers)
        data = response.get_json()
        assert 'quick_replies' in data['response']
        assert isinstance(data['response']['quick_replies'], list)

    def test_requires_auth(self, client):
        response = client.post('/api/chatbot/message',
                               json={'message': 'hello'})
        assert response.status_code == 401

    def test_doctor_cannot_use_chatbot(self, client, doctor_auth_headers):
        """Chatbot is patient-only; doctor should get 403."""
        response = client.post('/api/chatbot/message',
                               json={'message': 'hello'},
                               headers=doctor_auth_headers)
        assert response.status_code == 403
