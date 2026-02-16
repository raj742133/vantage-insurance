"""Test script to debug Documents Hub endpoint issue"""
import requests
import json

BASE_URL = "http://localhost:8000"

print("="*60)
print("Testing Documents Hub Endpoint")
print("="*60)

# Step 1: Login
print("\n1. Attempting login...")
login_data = {"username": "admin@vantage.ai", "password": "password123"}
try:
    response = requests.post(f"{BASE_URL}/auth/login", data=login_data)
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        token = response.json().get("access_token")
        print(f"   ✓ Login successful, token received")
    else:
        print(f"   ✗ Login failed: {response.text}")
        exit(1)
except Exception as e:
    print(f"   ✗ Error: {e}")
    exit(1)

# Step 2: Test /documents endpoint
print("\n2. Testing /documents endpoint...")
headers = {"Authorization": f"Bearer {token}"}
try:
    response = requests.get(f"{BASE_URL}/documents", headers=headers)
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        docs = response.json()
        print(f"   ✓ Success: Retrieved {len(docs)} documents")
        if docs:
            print(f"   First document: {docs[0].get('name', 'N/A')}")
    else:
        print(f"   ✗ Failed: {response.text}")
        print(f"\n   Response headers: {dict(response.headers)}")
except Exception as e:
    print(f"   ✗ Error: {e}")
    import traceback
    traceback.print_exc()

# Step 3: Test /claims endpoint for comparison
print("\n3. Testing /claims endpoint (for comparison)...")
try:
    response = requests.get(f"{BASE_URL}/claims", headers=headers)
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        claims = response.json()
        print(f"   ✓ Success: Retrieved {len(claims)} claims")
    else:
        print(f"   ✗ Failed: {response.text}")
except Exception as e:
    print(f"   ✗ Error: {e}")

print("\n" + "="*60)
