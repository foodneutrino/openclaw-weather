"""Tests for the geocode() function."""

import pytest
import requests

import skill
from skill import Coordinates, WeatherError, geocode


GEO_RESPONSE = {
    "results": [
        {
            "name": "New York",
            "country": "United States",
            "latitude": 40.7128,
            "longitude": -74.0060,
        }
    ]
}


def test_geocode_returns_coordinates(mocker):
    mock_get = mocker.patch("skill.requests.get")
    mock_get.return_value.json.return_value = GEO_RESPONSE
    mock_get.return_value.raise_for_status.return_value = None

    result = geocode("New York")

    assert isinstance(result, Coordinates)
    assert result.name == "New York"
    assert result.country == "United States"
    assert result.latitude == 40.7128
    assert result.longitude == -74.0060


def test_geocode_passes_correct_params(mocker):
    mock_get = mocker.patch("skill.requests.get")
    mock_get.return_value.json.return_value = GEO_RESPONSE
    mock_get.return_value.raise_for_status.return_value = None

    geocode("New York")

    mock_get.assert_called_once_with(
        skill.GEOCODING_URL,
        params={"name": "New York", "count": 1},
        timeout=10,
    )


def test_geocode_missing_country_defaults_to_empty_string(mocker):
    mocker.patch("skill.requests.get").return_value.json.return_value = {
        "results": [{"name": "Nowhere", "latitude": 0.0, "longitude": 0.0}]
    }

    result = geocode("Nowhere")

    assert result.country == ""


def test_geocode_raises_on_empty_results(mocker):
    mocker.patch("skill.requests.get").return_value.json.return_value = {"results": []}

    with pytest.raises(WeatherError, match="No location found for"):
        geocode("Atlantis")


def test_geocode_raises_on_missing_results_key(mocker):
    mocker.patch("skill.requests.get").return_value.json.return_value = {}

    with pytest.raises(WeatherError, match="No location found for"):
        geocode("Atlantis")


def test_geocode_raises_on_request_exception(mocker):
    mock_get = mocker.patch("skill.requests.get")
    mock_get.side_effect = requests.ConnectionError("timeout")

    with pytest.raises(WeatherError, match="Geocoding request failed"):
        geocode("New York")


def test_geocode_raises_on_http_error(mocker):
    mock_get = mocker.patch("skill.requests.get")
    mock_get.return_value.raise_for_status.side_effect = requests.HTTPError("429")

    with pytest.raises(WeatherError, match="Geocoding request failed"):
        geocode("New York")
