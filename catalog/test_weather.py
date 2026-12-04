from unittest.mock import Mock, patch

import pytest
import requests
from django.urls import reverse

from catalog.models import Mountain


@pytest.fixture
def mountain(country):
    return Mountain.objects.create(
        country=country,
        name="Тестова гора",
        height=2061,
        description="Гора для тестів",
        latitude=48.16,
        longitude=24.50,
    )


@pytest.fixture
def weather_payload():
    return {
        "timezone": "Europe/Kyiv",
        "daily": {
            "time": [
                "2026-12-03",
                "2026-12-04",
                "2026-12-05",
                "2026-12-06",
                "2026-12-07",
                "2026-12-08",
                "2026-12-09",
            ],
            "temperature_2m_min": [-5.0] * 7,
            "temperature_2m_max": [2.0] * 7,
            "wind_speed_10m_max": [8.0] * 7,
            "precipitation_sum": [1.5] * 7,
        },
    }


@pytest.fixture
def open_meteo(weather_payload):
    with patch("catalog.weather.requests.get") as mocked_get:
        response = Mock()
        response.json.return_value = weather_payload
        mocked_get.return_value = response
        yield mocked_get


def weather_url(mountain_id):
    return reverse("mountain-weather", kwargs={"id": mountain_id})


@pytest.mark.django_db
def test_guest_gets_weather(api_client, mountain, open_meteo):
    response = api_client.get(weather_url(mountain.id))

    assert response.status_code == 200
    assert response.data["mountain_id"] == mountain.id
    assert response.data["timezone"] == "Europe/Kyiv"
    assert response.data["units"] == {
        "temperature": "°C",
        "wind_speed": "m/s",
        "precipitation": "mm",
    }
    assert len(response.data["daily"]) == 7
    assert response.data["daily"][0] == {
        "date": "2026-12-03",
        "temperature_min": -5.0,
        "temperature_max": 2.0,
        "wind_speed_max": 8.0,
        "precipitation_sum": 1.5,
    }
    assert response.data["daily"][-1]["date"] == "2026-12-09"

    open_meteo.assert_called_once_with(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": mountain.latitude,
            "longitude": mountain.longitude,
            "elevation": mountain.height,
            "daily": (
                "temperature_2m_min,temperature_2m_max,"
                "wind_speed_10m_max,precipitation_sum"
            ),
            "forecast_days": 7,
            "timezone": "auto",
            "temperature_unit": "celsius",
            "wind_speed_unit": "ms",
            "precipitation_unit": "mm",
        },
        timeout=5,
    )
    open_meteo.return_value.raise_for_status.assert_called_once()


@pytest.mark.django_db
def test_missing_mountain(api_client, mountain, open_meteo):
    mountain_id = mountain.id
    mountain.delete()

    response = api_client.get(weather_url(mountain_id))

    assert response.status_code == 404
    assert "errors" in response.data
    open_meteo.assert_not_called()


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("latitude", "longitude"),
    [
        (None, None),
        (None, 24.50),
        (48.16, None),
    ],
)
def test_missing_coordinates(
    api_client, mountain, open_meteo, latitude, longitude
):
    mountain.latitude = latitude
    mountain.longitude = longitude
    mountain.save(update_fields=["latitude", "longitude"])

    response = api_client.get(weather_url(mountain.id))

    assert response.status_code == 409
    assert "errors" in response.data
    open_meteo.assert_not_called()


@pytest.mark.django_db
def test_zero_coordinates_are_valid(api_client, mountain, open_meteo):
    mountain.latitude = 0
    mountain.longitude = 0
    mountain.save(update_fields=["latitude", "longitude"])

    response = api_client.get(weather_url(mountain.id))

    assert response.status_code == 200
    params = open_meteo.call_args.kwargs["params"]
    assert params["latitude"] == 0
    assert params["longitude"] == 0


@pytest.mark.django_db
@pytest.mark.parametrize(
    "error",
    [
        requests.Timeout("Request timed out"),
        requests.ConnectionError("Connection failed"),
    ],
)
def test_network_failure(api_client, mountain, open_meteo, error):
    open_meteo.side_effect = error

    response = api_client.get(weather_url(mountain.id))

    assert response.status_code == 503
    assert "errors" in response.data


@pytest.mark.django_db
def test_provider_http_error(api_client, mountain, open_meteo):
    open_meteo.return_value.raise_for_status.side_effect = (
        requests.HTTPError("503 Server Error")
    )

    response = api_client.get(weather_url(mountain.id))

    assert response.status_code == 503
    assert "errors" in response.data
    open_meteo.return_value.json.assert_not_called()


@pytest.mark.django_db
def test_invalid_json(api_client, mountain, open_meteo):
    open_meteo.return_value.json.side_effect = ValueError("Invalid JSON")

    response = api_client.get(weather_url(mountain.id))

    assert response.status_code == 503
    assert "errors" in response.data


@pytest.mark.django_db
@pytest.mark.parametrize(
    "problem",
    [
        "missing_daily",
        "short_array",
        "invalid_date",
        "invalid_number",
        "missing_timezone",
    ],
)
def test_invalid_provider_data(
    api_client, mountain, open_meteo, weather_payload, problem
):
    if problem == "missing_daily":
        del weather_payload["daily"]
    elif problem == "short_array":
        weather_payload["daily"]["temperature_2m_min"] = []
    elif problem == "invalid_date":
        weather_payload["daily"]["time"][0] = "not-a-date"
    elif problem == "invalid_number":
        weather_payload["daily"]["wind_speed_10m_max"][0] = "strong"
    elif problem == "missing_timezone":
        del weather_payload["timezone"]

    response = api_client.get(weather_url(mountain.id))

    assert response.status_code == 503
    assert "errors" in response.data


@pytest.mark.django_db
def test_missing_measurement_remains_null(
    api_client, mountain, open_meteo, weather_payload
):
    weather_payload["daily"]["temperature_2m_min"][0] = None

    response = api_client.get(weather_url(mountain.id))

    assert response.status_code == 200
    assert response.data["daily"][0]["temperature_min"] is None


@pytest.mark.django_db
def test_weather_failure_does_not_break_mountain_detail(
    api_client, mountain, open_meteo
):
    open_meteo.side_effect = requests.Timeout()

    weather_response = api_client.get(weather_url(mountain.id))
    detail_response = api_client.get(f"/api/v1/mountains/{mountain.id}")

    assert weather_response.status_code == 503
    assert detail_response.status_code == 200
    assert detail_response.data["id"] == mountain.id
    open_meteo.assert_called_once()