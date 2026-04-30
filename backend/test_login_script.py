import requests

try:
    resp = requests.post(
        "http://127.0.0.1:8000/api/v1/auth/login", 
        json={"email": "admin@example.com", "password": "admin"}
    )
    print("Status:", resp.status_code)
    print("Body:", resp.text)
except Exception as e:
    print("Error:", e)
