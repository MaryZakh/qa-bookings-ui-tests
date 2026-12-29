import pytest
from playwright.sync_api import Page, expect

from api import get_token, find_bookings, delete_booking
from config import BASE_URL, USER, ADMIN
from pages.login_page import LoginPage


@pytest.fixture(scope="session")
def base_url():
    """pytest-playwright берёт отсюда адрес: page.goto("/") открывает приложение."""
    return BASE_URL

@pytest.fixture
def user_page(page:Page):
    login = LoginPage(page)
    login.open()

    login.login(USER["email"], USER["password"])
    expect(page.get_by_test_id("user-name")).to_be_visible()
    return page

@pytest.fixture
def booking_cleanup():
    """Тест кладёт сюда имя и email своей брони, а потом её id. После теста удаляется ровно эта бронь."""
    created = {}
    yield created
    name = created.get("name")
    if name is None:
        return
    assert name.startswith("Autotest"), f"Фикстура удаляет только брони тестов, а не {name}"

    booking_id = created.get("id")
    if booking_id is None:
        email = created.get("email")
        user_token = get_token(USER["email"], USER["password"])
        found = [b for b in find_bookings(user_token, name) if b["name"] == name and b["email"] == email]
        assert len(found) <= 1, f"Найдено броней {name}: {len(found)}. Ничего не удаляю"
        if not found:
            return
        booking_id = found[0]["id"]
        admin_token = get_token(ADMIN["email"], ADMIN["password"])
        response = delete_booking(admin_token, booking_id)
        assert response.status_code == 204




