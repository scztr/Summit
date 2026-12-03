from unittest.mock import patch

import pytest


@pytest.mark.django_db(transaction=True)
def test_booking_sends_confirmation(api_client, regular_usr, trip):
    api_client.force_authenticate(user=regular_usr)

    with patch("catalog.views.send_mail") as mail:
        response = api_client.post(f"/api/v1/trips/{trip.id}/book")

    assert response.status_code == 201
    booking = trip.booking.get(id=response.data["id"])
    assert booking.user_id == regular_usr.id

    mail.assert_called_once()
    letter = mail.call_args.kwargs
    assert letter["recipient_list"] == [regular_usr.email]
    assert trip.title in letter["message"]
    assert "12.06.2027" in letter["message"]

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