import requests
import json

BASE_URL = 'http://127.0.0.1:5000/api'

def register_and_login():
    # Register
    unique_user = "analytics_tester_" + str(hash(json.dumps({'a':1})))[-4:] 
    user_data = {
        "username": f"user_{unique_user}",
        "email": f"user_{unique_user}@test.com",
        "password": "password123",
        "full_name": "Analytics Tester"
    }
    
    print(f"Registering user: {user_data['username']}")
    try:
        reg_resp = requests.post(f"{BASE_URL}/register", json=user_data)
        print(f"Registration Status: {reg_resp.status_code}")
    except Exception as e:
        print(f"Registration failed: {e}")

    # Login
    login_data = {
        "username": user_data['username'],
        "password": "password123"
    }
    
    print("Logging in...")
    resp = requests.post(f"{BASE_URL}/login", json=login_data)
    
    if resp.status_code == 200:
        return resp.json()['token']
    else:
        print(f"Login failed: {resp.text}")
        return None

def test_analytics(token):
    headers = {'Authorization': f'Bearer {token}'}
    
    # 1. Predictions Analytics
    print("\nTesting /api/analytics/predictions...")
    resp = requests.get(f"{BASE_URL}/analytics/predictions?days=30", headers=headers)
    print(f"Status: {resp.status_code}")
    if resp.status_code == 200:
        print("Response:", json.dumps(resp.json(), indent=2)[:200] + "...")
    else:
        print("Error:", resp.text)

    # 2. Demographics (Public)
    print("\nTesting /api/analytics/demographics...")
    resp = requests.get(f"{BASE_URL}/analytics/demographics")
    print(f"Status: {resp.status_code}")
    if resp.status_code == 200:
        print("Response:", json.dumps(resp.json(), indent=2)[:200] + "...")
    else:
        print("Error:", resp.text)

    # 3. Appointment Analytics
    print("\nTesting /api/analytics/appointments...")
    resp = requests.get(f"{BASE_URL}/analytics/appointments", headers=headers)
    print(f"Status: {resp.status_code}")
    if resp.status_code == 200:
        print("Response:", json.dumps(resp.json(), indent=2)[:200] + "...")
    else:
        print("Error:", resp.text)

if __name__ == "__main__":
    try:
        token = register_and_login()
        if token:
            test_analytics(token)
    except Exception as e:
        print(f"Test failed: {e}")
