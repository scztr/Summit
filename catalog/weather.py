import math
from datetime import date

import requests


OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

DAILY_FIELDS = (
    "temperature_2m_min",
    "temperature_2m_max",
    "wind_speed_10m_max",
    "precipitation_sum",
)


class WeatherUnavailable(Exception):
    """Не вдалося отримати коректний прогноз погоди."""


def get_mountain_weather(mountain):
    params = {
        "latitude": mountain.latitude,
        "longitude": mountain.longitude,
        "elevation": mountain.height,
        "daily": ",".join(DAILY_FIELDS),
        "forecast_days": 7,
        "timezone": "auto",
        "temperature_unit": "celsius",
        "wind_speed_unit": "ms",
        "precipitation_unit": "mm",
    }

    try:
        response = requests.get(
            OPEN_METEO_URL,
            params=params,
            timeout=5,
        )
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise WeatherUnavailable(
            "Сервіс погоди тимчасово недоступний."
        ) from exc

    try:
        daily = payload["daily"]
        dates = daily["time"]
        timezone = payload["timezone"]

        if not isinstance(timezone, str) or not timezone:
            raise ValueError("Missing timezone")

        if not isinstance(dates, list) or len(dates) != 7:
            raise ValueError("Expected seven forecast days")

        for field in DAILY_FIELDS:
            values = daily[field]

            if not isinstance(values, list) or len(values) != len(dates):
                raise ValueError("Invalid daily values")

            for value in values:
                if value is not None and (
                    type(value) not in (int, float)
                    or not math.isfinite(value)
                ):
                    raise ValueError("Invalid weather value")

        forecast = []

        for index, day in enumerate(dates):
            date.fromisoformat(day)

            forecast.append({
                "date": day,
                "temperature_min": daily["temperature_2m_min"][index],
                "temperature_max": daily["temperature_2m_max"][index],
                "wind_speed_max": daily["wind_speed_10m_max"][index],
                "precipitation_sum": daily["precipitation_sum"][index],
            })

    except (KeyError, TypeError, ValueError) as exc:
        raise WeatherUnavailable(
            "Сервіс погоди повернув некоректні дані."
        ) from exc

    return {
        "mountain_id": mountain.id,
        "timezone": timezone,
        "units": {
            "temperature": "°C",
            "wind_speed": "m/s",
            "precipitation": "mm",
        },
        "daily": forecast,
    }