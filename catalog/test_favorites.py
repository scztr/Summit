from datetime import date
from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.urls import reverse

from catalog.models import Favorite, Mountain, Org, Route, Trip


pytestmark = pytest.mark.django_db


@pytest.fixture
def trip(country):
    mountain = Mountain.objects.create(
        country=country,
        name="Тестова гора",
        height=2061,
        description="Гора для тестів",
    )
    route = Route.objects.create(
        mountain=mountain,
        name="Тестовий маршрут",
        description="Маршрут для тестів",
        difficult="easy",
        duration=1,
    )
    organizer = Org.objects.create(
        name="Тестовий організатор",
        description="Організатор для тестів",
        email="organizer@example.com",
        phone="+380000000000",
    )
    return Trip.objects.create(
        route=route,
        organizer=organizer,
        title="Тестове сходження",
        start_date=date(2027, 6, 10),
        end_date=date(2027, 6, 11),
        price=Decimal("1500.00"),
        capacity=10,
    )


@pytest.fixture
def other_user(django_user_model):
    return django_user_model.objects.create_user(
        username="other_climber",
        password="TestPassword123!",
    )


@pytest.fixture
def authorized_client(api_client, regular_usr):
    response = api_client.post(
        "/api/v1/token/",
        {
            "username": regular_usr.username,
            "password": "TestPassword123!",
        },
        format="json",
    )
    assert response.status_code == 200
    api_client.credentials(
        HTTP_AUTHORIZATION=f"Bearer {response.data['access']}"
    )
    return api_client


def test_guest_cannot_list_favorites(api_client):
    response = api_client.get(reverse("favorite-list"))

    assert response.status_code == 401


def test_guest_cannot_add_favorite(api_client, trip):
    response = api_client.post(
        reverse("favorite-list"),
        {"trip_id": trip.id},
        format="json",
    )

    assert response.status_code == 401
    assert not Favorite.objects.exists()


def test_guest_cannot_delete_favorite(api_client, regular_usr, trip):
    favorite = Favorite.objects.create(user=regular_usr, trip=trip)

    response = api_client.delete(
        reverse("favorite-detail", kwargs={"id": favorite.id})
    )

    assert response.status_code == 401
    assert Favorite.objects.filter(id=favorite.id).exists()


def test_user_adds_favorite(authorized_client, regular_usr, trip):
    response = authorized_client.post(
        reverse("favorite-list"),
        {"trip_id": trip.id},
        format="json",
    )

    assert response.status_code == 201
    favorite = Favorite.objects.get(user=regular_usr, trip=trip)
    assert response.data["id"] == favorite.id
    assert response.data["trip"]["id"] == trip.id
    assert response.data["trip"]["title"] == trip.title
    assert "created_at" in response.data

    trip.refresh_from_db()
    assert trip.capacity == 10
    assert not trip.booking.exists()


def test_repeated_add_returns_existing_favorite(
    authorized_client, regular_usr, trip
):
    url = reverse("favorite-list")
    data = {"trip_id": trip.id}

    first = authorized_client.post(url, data, format="json")
    second = authorized_client.post(url, data, format="json")

    assert first.status_code == 201
    assert second.status_code == 200
    assert first.data["id"] == second.data["id"]
    assert Favorite.objects.filter(user=regular_usr, trip=trip).count() == 1


def test_empty_list(authorized_client):
    response = authorized_client.get(reverse("favorite-list"))

    assert response.status_code == 200
    assert response.data == []


def test_user_sees_only_own_favorites(
    authorized_client, regular_usr, other_user, trip
):
    own = Favorite.objects.create(user=regular_usr, trip=trip)
    Favorite.objects.create(user=other_user, trip=trip)

    response = authorized_client.get(reverse("favorite-list"))

    assert response.status_code == 200
    assert [item["id"] for item in response.data] == [own.id]


def test_user_deletes_own_favorite(
    authorized_client, regular_usr, trip
):
    favorite = Favorite.objects.create(user=regular_usr, trip=trip)

    response = authorized_client.delete(
        reverse("favorite-detail", kwargs={"id": favorite.id})
    )

    assert response.status_code == 204
    assert not Favorite.objects.filter(id=favorite.id).exists()
    assert Trip.objects.filter(id=trip.id).exists()


def test_user_cannot_delete_another_users_favorite(
    authorized_client, other_user, trip
):
    favorite = Favorite.objects.create(user=other_user, trip=trip)

    response = authorized_client.delete(
        reverse("favorite-detail", kwargs={"id": favorite.id})
    )

    assert response.status_code == 404
    assert Favorite.objects.filter(id=favorite.id).exists()


def test_delete_missing_favorite(
    authorized_client, regular_usr, trip
):
    favorite = Favorite.objects.create(user=regular_usr, trip=trip)
    favorite_id = favorite.id
    favorite.delete()

    response = authorized_client.delete(
        reverse("favorite-detail", kwargs={"id": favorite_id})
    )

    assert response.status_code == 404


def test_add_missing_trip(authorized_client, trip):
    trip_id = trip.id
    trip.delete()

    response = authorized_client.post(
        reverse("favorite-list"),
        {"trip_id": trip_id},
        format="json",
    )

    assert response.status_code == 400
    assert "trip_id" in response.data["errors"]
    assert not Favorite.objects.exists()


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"trip_id": None},
        {"trip_id": "not-an-id"},
    ],
)
def test_invalid_input(authorized_client, data):
    response = authorized_client.post(
        reverse("favorite-list"),
        data,
        format="json",
    )

    assert response.status_code == 400
    assert "trip_id" in response.data["errors"]
    assert not Favorite.objects.exists()


def test_cannot_choose_another_owner(
    authorized_client, regular_usr, other_user, trip
):
    response = authorized_client.post(
        reverse("favorite-list"),
        {
            "trip_id": trip.id,
            "user": other_user.id,
            "user_id": other_user.id,
        },
        format="json",
    )

    assert response.status_code == 201
    favorite = Favorite.objects.get(id=response.data["id"])
    assert favorite.user_id == regular_usr.id


def test_database_rejects_duplicate(regular_usr, trip):
    Favorite.objects.create(user=regular_usr, trip=trip)

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            Favorite.objects.create(user=regular_usr, trip=trip)

    assert Favorite.objects.filter(user=regular_usr, trip=trip).count() == 1