import requests

from config import BASE_URL

TIMEOUT = 10  # секунд: дольше ответ сервера не ждём


def get_token(email, password):
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": email, "password": password},
        timeout=TIMEOUT,
    )
    assert response.status_code == 200, response.text
    return response.json()["accessToken"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def find_bookings(token, name):
    response = requests.get(
        f"{BASE_URL}/api/bookings",
    headers = auth_headers(token),
    params = {"name" : name},
    timeout = TIMEOUT
    )

    assert response.status_code ==200, response.text
    return response.json()["items"]

def delete_booking(token, booking_id):
    return requests.delete(
        f"{BASE_URL}/api/bookings/{booking_id}",
        headers=auth_headers(token),
        timeout=TIMEOUT,
    )
