"""Tests for cmd_current() and cmd_forecast()."""

import argparse

import pytest
import requests

from skill import Coordinates, WeatherError, cmd_current, cmd_forecast


COORDS_NYC = Coordinates(name="New York", country="United States", latitude=40.71, longitude=-74.01)

CURRENT_API_RESPONSE = {
    "current": {
        "time": "2024-01-15T14:00",
        "temperature_2m": 32.5,
        "apparent_temperature": 28.0,
        "weathercode": 3,
        "wind_speed_10m": 12.4,
        "precipitation": 0.0,
    }
}

FORECAST_API_RESPONSE = {
    "daily": {
        "time": ["2024-01-15", "2024-01-16", "2024-01-17"],
        "weathercode": [0, 61, 3],
        "temperature_2m_max": [35.0, 40.0, 38.0],
        "temperature_2m_min": [25.0, 30.0, 28.0],
        "precipitation_sum": [0.0, 5.2, 0.0],
    }
}


def _args(**kwargs) -> argparse.Namespace:
    defaults = {"location": "New York", "units": "fahrenheit", "days": 3}
    return argparse.Namespace(**{**defaults, **kwargs})


# --- cmd_current ---

def test_cmd_current_returns_expected_shape(mocker):
    mocker.patch("skill.geocode", return_value=COORDS_NYC)
    mocker.patch("skill.requests.get").return_value.json.return_value = CURRENT_API_RESPONSE

    result = cmd_current(_args())

    assert result["action"] == "current"
    assert result["location"] == {"name": "New York", "country": "United States"}
    assert result["time"] == "2024-01-15T14:00"
    assert result["conditions"] == "Overcast"


def test_cmd_current_fahrenheit_units(mocker):
    mocker.patch("skill.geocode", return_value=COORDS_NYC)
    mocker.patch("skill.requests.get").return_value.json.return_value = CURRENT_API_RESPONSE

    result = cmd_current(_args(units="fahrenheit"))

    assert result["temperature"].endswith("°F")
    assert result["feels_like"].endswith("°F")
    assert result["wind_speed"].endswith("mph")


def test_cmd_current_celsius_units(mocker):
    mocker.patch("skill.geocode", return_value=COORDS_NYC)
    mocker.patch("skill.requests.get").return_value.json.return_value = CURRENT_API_RESPONSE

    result = cmd_current(_args(units="celsius"))

    assert result["temperature"].endswith("°C")
    assert result["feels_like"].endswith("°C")
    assert result["wind_speed"].endswith("km/h")


def test_cmd_current_unknown_wmo_code(mocker):
    mocker.patch("skill.geocode", return_value=COORDS_NYC)
    resp = {**CURRENT_API_RESPONSE, "current": {**CURRENT_API_RESPONSE["current"], "weathercode": 999}}
    mocker.patch("skill.requests.get").return_value.json.return_value = resp

    result = cmd_current(_args())

    assert result["conditions"] == "Unknown (code 999)"


def test_cmd_current_raises_on_api_failure(mocker):
    mocker.patch("skill.geocode", return_value=COORDS_NYC)
    mock_get = mocker.patch("skill.requests.get")
    mock_get.side_effect = requests.ConnectionError("refused")

    with pytest.raises(WeatherError, match="Weather request failed"):
        cmd_current(_args())


def test_cmd_current_raises_on_http_error(mocker):
    mocker.patch("skill.geocode", return_value=COORDS_NYC)
    mock_get = mocker.patch("skill.requests.get")
    mock_get.return_value.raise_for_status.side_effect = requests.HTTPError("500")

    with pytest.raises(WeatherError, match="Weather request failed"):
        cmd_current(_args())


# --- cmd_forecast ---

def test_cmd_forecast_returns_expected_shape(mocker):
    mocker.patch("skill.geocode", return_value=COORDS_NYC)
    mocker.patch("skill.requests.get").return_value.json.return_value = FORECAST_API_RESPONSE

    result = cmd_forecast(_args())

    assert result["action"] == "forecast"
    assert result["location"] == {"name": "New York", "country": "United States"}
    assert len(result["days"]) == 3


def test_cmd_forecast_day_fields(mocker):
    mocker.patch("skill.geocode", return_value=COORDS_NYC)
    mocker.patch("skill.requests.get").return_value.json.return_value = FORECAST_API_RESPONSE

    result = cmd_forecast(_args())
    day = result["days"][0]

    assert day["date"] == "2024-01-15"
    assert day["conditions"] == "Clear sky"
    assert day["high"].endswith("°F")
    assert day["low"].endswith("°F")
    assert day["precipitation"] == "0.0 mm"


def test_cmd_forecast_celsius_units(mocker):
    mocker.patch("skill.geocode", return_value=COORDS_NYC)
    mocker.patch("skill.requests.get").return_value.json.return_value = FORECAST_API_RESPONSE

    result = cmd_forecast(_args(units="celsius"))

    assert all(d["high"].endswith("°C") for d in result["days"])
    assert all(d["low"].endswith("°C") for d in result["days"])


def test_cmd_forecast_passes_days_param(mocker):
    mocker.patch("skill.geocode", return_value=COORDS_NYC)
    mock_get = mocker.patch("skill.requests.get")
    mock_get.return_value.json.return_value = FORECAST_API_RESPONSE

    cmd_forecast(_args(days=7))

    _, kwargs = mock_get.call_args
    assert kwargs["params"]["forecast_days"] == 7


def test_cmd_forecast_raises_on_api_failure(mocker):
    mocker.patch("skill.geocode", return_value=COORDS_NYC)
    mocker.patch("skill.requests.get").side_effect = requests.ConnectionError("timeout")

    with pytest.raises(WeatherError, match="Weather request failed"):
        cmd_forecast(_args())
