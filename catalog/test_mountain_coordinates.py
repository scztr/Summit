import pytest

from catalog.models import Mountain
from catalog.serializers import MountainSerializer


@pytest.mark.parametrize(
    "coordinates",
    [
        {"latitude": 48.16, "longitude": 24.50},
        {"latitude": 0, "longitude": 0},
        {"latitude": -90, "longitude": -180},
        {"latitude": 90, "longitude": 180},
        {"latitude": None, "longitude": None},
        {},
    ],
)
def test_valid_coordinates(coordinates):
    serializer = MountainSerializer(data=coordinates, partial=True)

    assert serializer.is_valid(), serializer.errors


@pytest.mark.parametrize(
    ("coordinates", "error_field"),
    [
        ({"latitude": -91, "longitude": 24.50}, "latitude"),
        ({"latitude": 91, "longitude": 24.50}, "latitude"),
        ({"latitude": 48.16, "longitude": -181}, "longitude"),
        ({"latitude": 48.16, "longitude": 181}, "longitude"),
        ({"latitude": "invalid", "longitude": 24.50}, "latitude"),
    ],
)
def test_invalid_coordinates(coordinates, error_field):
    serializer = MountainSerializer(data=coordinates, partial=True)

    assert not serializer.is_valid()
    assert error_field in serializer.errors


@pytest.mark.parametrize(
    "coordinates",
    [
        {"latitude": 48.16},
        {"longitude": 24.50},
        {"latitude": None, "longitude": 24.50},
        {"latitude": 48.16, "longitude": None},
    ],
)
def test_coordinates_require_pair(coordinates):
    serializer = MountainSerializer(data=coordinates, partial=True)

    assert not serializer.is_valid()
    assert "non_field_errors" in serializer.errors


def test_partial_update_uses_existing_longitude():
    mountain = Mountain(latitude=48.16, longitude=24.50)
    serializer = MountainSerializer(
        instance=mountain,
        data={"latitude": 48.20},
        partial=True,
    )

    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data["latitude"] == 48.20
    assert "longitude" not in serializer.validated_data


def test_cannot_clear_only_one_coordinate():
    mountain = Mountain(latitude=48.16, longitude=24.50)
    serializer = MountainSerializer(
        instance=mountain,
        data={"latitude": None},
        partial=True,
    )

    assert not serializer.is_valid()
    assert "non_field_errors" in serializer.errors


def test_can_clear_both_coordinates():
    mountain = Mountain(latitude=48.16, longitude=24.50)
    serializer = MountainSerializer(
        instance=mountain,
        data={"latitude": None, "longitude": None},
        partial=True,
    )

    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data == {
        "latitude": None,
        "longitude": None,
    }