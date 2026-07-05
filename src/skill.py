#!/usr/bin/env python3
"""
openclaw weather skill — fetch current conditions and forecasts via Open-Meteo.

Subcommands
-----------
current   Get current weather conditions for a location.
forecast  Get a multi-day forecast for a location.

All output is JSON on stdout. Errors go to stderr with a non-zero exit code.

Examples
--------
  python src/skill.py current --location "New York"
  python src/skill.py forecast --location "Chicago" --days 3
"""

import argparse
import json
import sys
from dataclasses import dataclass

import requests

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

WMO_DESCRIPTIONS: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Rime fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
    80: "Slight showers", 81: "Moderate showers", 82: "Violent showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Thunderstorm with heavy hail",
}


class WeatherError(Exception):
    pass


@dataclass
class Coordinates:
    name: str
    country: str
    latitude: float
    longitude: float


def geocode(location: str) -> Coordinates:
    """Resolve a free-text location string to coordinates via Open-Meteo geocoding.

    Args:
        location: City name or place string (e.g. "New York", "Paris, France").

    Returns:
        Coordinates for the best-matching result.

    Raises:
        WeatherError: If no match is found or the API call fails.
    """
    try:
        resp = requests.get(GEOCODING_URL, params={"name": location, "count": 1}, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as exc:
        raise WeatherError(f"Geocoding request failed: {exc}") from exc

    data = resp.json()
    results = data.get("results")
    if not results:
        raise WeatherError(f"No location found for: {location!r}")

    r = results[0]
    return Coordinates(
        name=r["name"],
        country=r.get("country", ""),
        latitude=r["latitude"],
        longitude=r["longitude"],
    )


def cmd_current(args: argparse.Namespace) -> dict:
    """Fetch current weather conditions for a location.

    Args:
        args: Parsed CLI arguments with ``location`` field.

    Returns:
        Dict with location metadata and current conditions.
    """
    coords = geocode(args.location)
    params = {
        "latitude": coords.latitude,
        "longitude": coords.longitude,
        "current": "temperature_2m,apparent_temperature,weathercode,wind_speed_10m,precipitation",
        "temperature_unit": args.units,
        "wind_speed_unit": "mph" if args.units == "fahrenheit" else "kmh",
    }
    try:
        resp = requests.get(FORECAST_URL, params=params, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as exc:
        raise WeatherError(f"Weather request failed: {exc}") from exc

    data = resp.json()
    current = data["current"]
    code = current["weathercode"]
    temp_unit = "°F" if args.units == "fahrenheit" else "°C"
    speed_unit = "mph" if args.units == "fahrenheit" else "km/h"

    return {
        "action": "current",
        "location": {"name": coords.name, "country": coords.country},
        "time": current["time"],
        "conditions": WMO_DESCRIPTIONS.get(code, f"Unknown (code {code})"),
        "temperature": f"{current['temperature_2m']}{temp_unit}",
        "feels_like": f"{current['apparent_temperature']}{temp_unit}",
        "wind_speed": f"{current['wind_speed_10m']} {speed_unit}",
        "precipitation": f"{current['precipitation']} mm",
    }


def cmd_forecast(args: argparse.Namespace) -> dict:
    """Fetch a multi-day daily forecast for a location.

    Args:
        args: Parsed CLI arguments with ``location`` and ``days`` fields.

    Returns:
        Dict with location metadata and a list of daily forecast entries.
    """
    coords = geocode(args.location)
    params = {
        "latitude": coords.latitude,
        "longitude": coords.longitude,
        "daily": "weathercode,temperature_2m_max,temperature_2m_min,precipitation_sum",
        "temperature_unit": args.units,
        "forecast_days": args.days,
        "timezone": "auto",
    }
    try:
        resp = requests.get(FORECAST_URL, params=params, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as exc:
        raise WeatherError(f"Weather request failed: {exc}") from exc

    data = resp.json()
    daily = data["daily"]
    temp_unit = "°F" if args.units == "fahrenheit" else "°C"

    days = []
    for i, date in enumerate(daily["time"]):
        code = daily["weathercode"][i]
        days.append({
            "date": date,
            "conditions": WMO_DESCRIPTIONS.get(code, f"Unknown (code {code})"),
            "high": f"{daily['temperature_2m_max'][i]}{temp_unit}",
            "low": f"{daily['temperature_2m_min'][i]}{temp_unit}",
            "precipitation": f"{daily['precipitation_sum'][i]} mm",
        })

    return {
        "action": "forecast",
        "location": {"name": coords.name, "country": coords.country},
        "days": days,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="openclaw weather skill",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--units",
        choices=["celsius", "fahrenheit"],
        default="fahrenheit",
        help="Temperature unit",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    cp = sub.add_parser("current", help="Get current weather for a location")
    cp.add_argument("--location", "-l", required=True, help="City or place name")

    fp = sub.add_parser("forecast", help="Get a multi-day forecast")
    fp.add_argument("--location", "-l", required=True, help="City or place name")
    fp.add_argument("--days", "-d", type=int, default=3, help="Number of forecast days (1-16)")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    try:
        if args.command == "current":
            result = cmd_current(args)
        else:
            result = cmd_forecast(args)
        print(json.dumps(result, indent=2))
    except WeatherError as exc:
        print(json.dumps({"error": "weather_error", "message": str(exc)}), file=sys.stderr)
        sys.exit(1)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"error": "unexpected_error", "message": str(exc)}), file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
