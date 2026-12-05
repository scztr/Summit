from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

import pytest
from django.db import connections
from rest_framework.test import APIClient

@pytest.mark.django_db(transaction=True)
def test_booking_sends_confirmation(api_client, regular_usr, trip):
    api_client.force_authenticate(user=regular_usr)

    with patch("catalog.views.send_mail") as mail:
        response = api_client.post(f"/api/v1/trips/{trip.id}/book")

    assert response.status_code == 201
    assert response.data["trip_status"] == "closed"
    assert api_client.get(f"/api/v1/trips/{trip.id}").data["status"] == "closed"
    booking = trip.booking.get(id=response.data["id"])
    assert booking.user_id == regular_usr.id

    mail.assert_called_once()
    letter = mail.call_args.kwargs
    assert letter["recipient_list"] == [regular_usr.email]
    assert trip.title in letter["message"]
    assert "12.06.2027" in letter["message"]

@pytest.mark.django_db(transaction=True)
def test_only_last_booking_closes_trip(api_client, regular_usr, admin_usr, trip):
    trip.capacity = 2
    trip.save(update_fields=["capacity"])
    url = f"/api/v1/trips/{trip.id}/book"

    with patch("catalog.views.send_mail") as mail:
        api_client.force_authenticate(user=regular_usr)
        first = api_client.post(url)
        assert first.status_code == 201
        assert first.data["trip_status"] == "open"
        trip.refresh_from_db()
        assert trip.status == "open"

        api_client.force_authenticate(user=admin_usr)
        second = api_client.post(url)

    assert second.status_code == 201
    assert second.data["trip_status"] == "closed"
    offers = api_client.get("/api/v1/trips").data
    assert next(offer["status"] for offer in offers if offer["id"] == trip.id) == "closed"
    assert trip.booking.count() == 2
    assert mail.call_count == 2


@pytest.mark.django_db(transaction=True)
def test_does_not_send_second_email(api_client, regular_usr, trip):
    api_client.force_authenticate(user=regular_usr)
    url = f"/api/v1/trips/{trip.id}/book"

    with patch("catalog.views.send_mail") as mail:
        first = api_client.post(url)
        second = api_client.post(url)

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.data == "Ви вже записані"
    assert trip.booking.count() == 1
    mail.assert_called_once()

@pytest.mark.django_db(transaction=True)
def test_cannot_book_full_trip(api_client, regular_usr, admin_usr, trip):
    trip.booking.create(user=admin_usr)
    api_client.force_authenticate(user=regular_usr)

    with patch("catalog.views.send_mail") as mail:
        response = api_client.post(f"/api/v1/trips/{trip.id}/book")

    assert response.status_code == 409
    assert response.data["errors"] == "Місць немає"
    assert trip.booking.get().user_id == admin_usr.id
    mail.assert_not_called()

@pytest.mark.django_db(transaction=True)
def test_two_users_book_last_place(trip, regular_usr, django_user_model):
    second = django_user_model.objects.create_user(
        username="second",
        email="second@example.com",
    )
    url = f"/api/v1/trips/{trip.id}/book"
    start = Barrier(2)

    def book(user):
        try:
            client = APIClient()
            client.force_authenticate(user=user)
            start.wait(timeout=10)
            return client.post(url).status_code
        finally:
            connections.close_all()

    with patch("catalog.views.send_mail") as mail, ThreadPoolExecutor(2) as pool:
        statuses = list(pool.map(book, [regular_usr, second]))

    assert sorted(statuses) == [201, 409]
    trip.refresh_from_db()
    assert trip.status == "closed"
    assert trip.booking.count() == 1
    mail.assert_called_once()