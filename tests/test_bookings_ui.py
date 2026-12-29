import random
from datetime import date, timedelta
from uuid import uuid4

from playwright.sync_api import Page, expect
from pymongo import MongoClient

from api import get_token, find_bookings, delete_booking
from config import USER, MONGO_URL, MONGO_DB, ADMIN
from pages.booking_form import BookingForm
from pages.bookings_page import BookingsPage
from tests.conftest import user_page


def find_free_standard_room(page: Page, check_in, check_out):
    """Находит через «Номера» свободный standard на эти даты и возвращает его номер (строкой)."""
    page.get_by_role("button", name="Номера").click()
    page.get_by_label("Заезд", exact=True).fill(check_in.isoformat())
    page.get_by_label("Выезд", exact=True).fill(check_out.isoformat())
    page.get_by_label("Категория").select_option("standard")
    page.get_by_role("button", name="Найти свободные").click()

    expect(page.get_by_test_id("rooms-summary")).to_contain_text("2 ноч.")
    first_card = page.get_by_test_id("room-card").first
    expect(first_card).to_be_visible()
    room = first_card.get_by_test_id("room-book").get_attribute("data-book-room")
    assert room, "У карточки свободного номера нет атрибута data-book-room"
    page.get_by_role("button", name="Бронирования").click()
    return room


def test_existing_is_found_by_guest_name(user_page: Page):
    bookings = BookingsPage(user_page)
    bookings.find_guest("Sara Katz")
    row = bookings.row_of("Sara Katz")
    expect(row).to_have_count(1)
    expect(row.get_by_test_id("booking-room")).to_have_text("15")


def test_new_booking_form_opens(user_page: Page):
    bookings = BookingsPage(user_page)
    bookings.open_new_booking()

    form = BookingForm(user_page)
    expect(form.dialog).to_be_visible()
    expect(form.name).to_be_visible()
    expect(form.email).to_be_visible()
    expect(form.room).to_be_visible()
    expect(form.guests).to_be_visible()
    expect(form.check_in).to_be_visible()
    expect(form.check_out).to_be_visible()
    expect(form.submit).to_be_visible()


def test_booking_price_is_calculated(user_page: Page):
    check_in = date.today() + timedelta(days=30)
    check_out = check_in + timedelta(days=3)
    bookings = BookingsPage(user_page)
    bookings.open_new_booking()

    form = BookingForm(user_page)
    form.choose_room(5)
    form.set_guests(2)
    form.set_dates(check_in.isoformat(), check_out.isoformat())
    expect(form.price).to_have_text("$240")


def test_user_creates_booking(user_page: Page, booking_cleanup):
    run_id = uuid4().hex[:8]
    name = f"Autotest{run_id}"
    email = f"autotest.{run_id}@gmail.com"
    check_in = date.today() + timedelta(days=random.randint(100, 2000))
    check_out = check_in + timedelta(days=2)
    room = find_free_standard_room(user_page, check_in, check_out)
    # print(name,room,check_in,check_out)
    bookings = BookingsPage(user_page)
    bookings.open_new_booking()

    form = BookingForm(user_page)
    form.fill_guest(name, email)
    form.choose_room(room)
    form.set_guests(2)
    form.set_dates(check_in.isoformat(), check_out.isoformat())

    expect(form.name).to_have_value(name)
    expect(form.email).to_have_value(email)
    expect(form.room).to_have_value(room)
    expect(form.guests).to_have_value("2")
    expect(form.check_in).to_have_value(check_in.isoformat())
    expect(form.check_out).to_have_value(check_out.isoformat())
    expect(form.price).to_have_text("$160")

    booking_cleanup["name"] = name
    booking_cleanup["email"] = email
    form.submit_booking()
    expect(form.dialog).to_be_hidden()

    bookings.find_guest(name)
    row = bookings.row_of(name)
    expect(row).to_have_count(1)

    expect(row.get_by_test_id("booking-room")).to_have_text(room)
    expect(row.get_by_test_id("booking-total")).to_contain_text("$160")
    expect(row.get_by_test_id("booking-status")).to_have_text("pending")

    user_page.reload()
    bookings.find_guest(name)
    expect(bookings.row_of(name)).to_have_count(1)

#API
    token = get_token(USER["email"], USER["password"])
    found = find_bookings(token, name)
    assert len(found) == 1
    booking = found[0]

    assert booking["name"] == name
    assert booking["email"] == email
    booking_cleanup["id"] = booking["id"]
    assert booking["roomNumber"] == int(room)
    assert booking["totalPrice"] == 160
    assert booking["status"] == "pending"
    assert booking["guests"] == 2
    assert booking["checkIn"] == check_in.isoformat()
    assert booking["checkOut"] == check_out.isoformat()
    assert booking["nights"] == 2

#Mongo
    client = MongoClient(MONGO_URL)
    try:
        document = client[MONGO_DB]["bookings"].find_one({"name": name})
        assert document is not None, f"В MongoDB нет брони с именем {name}"
        assert str(document["_id"]) == booking["id"]

        assert document["name"] == name
        assert document["email"] == email
        assert document["roomNumber"] == int(room)
        assert document["totalPrice"] == 160
        assert document["status"] == "pending"
        assert document["guests"] == 2
        assert document["checkIn"] == check_in.isoformat()
        assert document["checkOut"] == check_out.isoformat()
        assert document["nights"] == 2
    finally:
        client.close()

#DELETE
    # admin_token = get_token(ADMIN["email"], ADMIN["password"])
    # response = delete_booking(admin_token,booking["id"])
    # assert response.status_code ==204
