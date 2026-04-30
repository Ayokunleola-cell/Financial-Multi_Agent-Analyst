import requests
import json
import uuid

# First we need a valid JWT token
# Create test user if needed or get token
API_URL = "http://localhost:8000/api/v1"

def get_token():
    print("Getting token...")
    # Register a user
    email = f"test_{uuid.uuid4().hex[:6]}@example.com"
    password = "password123"
    
    register_data = {
        "email": email,
        "password": password,
        "full_name": "Test User",
        "company": "Test Org"
    }
    
    reg_response = requests.post(f"{API_URL}/auth/register", json=register_data)
    if reg_response.status_code not in (200, 201):
        print("Registration failed:", reg_response.text)
        
    login_data = {
        "email": email,
        "password": password
    }
    
    login_response = requests.post(f"{API_URL}/auth/login", json=login_data)
    if login_response.status_code == 200:
        return login_response.json()["access_token"]
    print("Login failed:", login_response.text)
    return None

def upload_invoice(token):
    print("Uploading invoice...")
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    # Create a dummy image file
    with open("test_invoice.jpg", "wb") as f:
        f.write(b"this is a fake image file content")
        
    files = {
        "file": ("test_invoice.jpg", open("test_invoice.jpg", "rb"), "image/jpeg")
    }
    data = {
        "organization_id": 1
    }
    
    response = requests.post(f"{API_URL}/invoices/process", headers=headers, files=files, data=data)
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
if __name__ == "__main__":
    token = get_token()
    if token:
        upload_invoice(token)
