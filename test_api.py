import requests
import time
import os

BASE_URL = "http://127.0.0.1:8000"

def test_root():
    try:
        response = requests.get(BASE_URL + "/")
        print(f"GET /: {response.status_code}")
        assert response.status_code == 200
        print("Root endpoint accessible.")
    except Exception as e:
        print(f"FAILED to connect to {BASE_URL}: {e}")
        return False
    return True

def test_create_participant():
    data = {
        "first_name": "Jan",
        "last_name": "Kowalski",
        "birth_date": "1990-01-01",
        "birth_place": "Warszawa",
        "citizenship": "Polskie",
        "pesel": "90010112345",
        "id_document_number": "ABC123456",
        "address_street": "Marszałkowska 1",
        "postal_code": "00-001",
        "city": "Warszawa",
        "voivodeship": "Mazowieckie",
        "phone_number": "500600700",
        "email": "jan.kowalski@example.com",
        "education": "wyższe magisterskie",
        "profession": "Programista",
        "occupational_status": "pracujący",
        "experience": "Brak",
        "motivation": "Chęć nauki"
    }
    
    # 1. Create
    print("\n--- Testing Create Participant ---")
    response = requests.post(f"{BASE_URL}/api/participants", json=data)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
    
    if response.status_code == 200:
        print("SUCCESS: Participant created.")
    else:
        # It might fail if run multiple times without DB reset.
        if "już istnieje" in response.text:
            print("INFO: Participant already exists (expected if running multiple times).")
        else:
            print("FAILURE: Could not create participant.")

    # 2. Duplicate Attempt
    print("\n--- Testing Duplicate Prevention ---")
    response = requests.post(f"{BASE_URL}/api/participants", json=data)
    print(f"Status: {response.status_code}")
    if response.status_code == 400:
        print("SUCCESS: Duplicate prevented.")
    else:
        print(f"FAILURE: Expected 400, got {response.status_code}")

    # 3. Search
    print("\n--- Testing Search ---")
    response = requests.get(f"{BASE_URL}/api/participants/search?query=Kowal")
    print(f"Status: {response.status_code}")
    results = response.json()
    print(f"Results: {len(results)}")
    if len(results) > 0 and results[0]['last_name'] == 'Kowalski':
        print("SUCCESS: Search found the participant.")
        print(results[0])
    else:
        print("FAILURE: Search failed or returned empty.")

if __name__ == "__main__":
    print("Waiting for server to ensure it is up...")
    time.sleep(2) 
    if test_root():
        test_create_participant()
