from datetime import date
from django.conf import settings
import pytest
from rest_framework.test import APIClient
from django.contrib.auth.models import User
from catalog.models import Country, Mountain, Org, Route, Trip

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def regular_usr(db):
    return User.objects.create_user(
        username="climber",
        email="climber@example.com",
        password="TestPassword123!",
    )

@pytest.fixture
def admin_usr(db):
    return User.objects.create_user(username="admin", password="TestPassword123!", is_staff=True)

@pytest.fixture
def country(db):
    return Country.objects.create(name="Ukraine", description="test")


@pytest.fixture
def trip(country):
    mountain = Mountain.objects.create(
        country=country,
        name="Говерла",
        height=2061,
        description="Навчальна гора",
    )
    route = Route.objects.create(
        mountain=mountain,
        name="Навчальний маршрут",
        description="Одноденне сходження",
        difficult="easy",
        duration=1,
    )
    organizer = Org.objects.create(
        name="Клуб Вершина",
        description="Навчальний організатор",
        email="club@example.com",
        phone="+380000000000",
    )
    start_date = date(2027, 6, 12)
    return Trip.objects.create(
        route=route,
        organizer=organizer,
        title="Тестове сходження на Говерлу",
        start_date=start_date,
        end_date=start_date,
        price=1200,
        capacity=1,
    )

@pytest.fixture(scope="session")
def django_db_modify_db_settings(tmp_path_factory):
    db_file = tmp_path_factory.mktemp("db") / "test.sqlite3"
    settings.DATABASES["default"]["TEST"]["NAME"] = str(db_file)
