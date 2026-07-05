"""Tests for the CLI parser and main() entry point."""

import json
import sys

import pytest

from skill import WeatherError, build_parser, main


# --- build_parser ---

def test_parser_current_subcommand():
    parser = build_parser()
    args = parser.parse_args(["current", "--location", "Boston"])
    assert args.command == "current"
    assert args.location == "Boston"
    assert args.units == "fahrenheit"


def test_parser_forecast_subcommand_defaults():
    parser = build_parser()
    args = parser.parse_args(["forecast", "--location", "Chicago"])
    assert args.command == "forecast"
    assert args.days == 3


def test_parser_forecast_days_override():
    parser = build_parser()
    args = parser.parse_args(["forecast", "--location", "Chicago", "--days", "7"])
    assert args.days == 7


def test_parser_celsius_flag():
    parser = build_parser()
    args = parser.parse_args(["--units", "celsius", "current", "--location", "Paris"])
    assert args.units == "celsius"


def test_parser_short_location_flag():
    parser = build_parser()
    args = parser.parse_args(["current", "-l", "Denver"])
    assert args.location == "Denver"


def test_parser_requires_subcommand():
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args([])


def test_parser_requires_location_for_current():
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["current"])


# --- main ---

def test_main_current_prints_json(mocker, capsys):
    mocker.patch("sys.argv", ["skill.py", "current", "--location", "Boston"])
    mocker.patch("skill.cmd_current", return_value={"action": "current", "temperature": "72°F"})

    main()

    out = json.loads(capsys.readouterr().out)
    assert out["action"] == "current"


def test_main_forecast_prints_json(mocker, capsys):
    mocker.patch("sys.argv", ["skill.py", "forecast", "--location", "Boston"])
    mocker.patch("skill.cmd_forecast", return_value={"action": "forecast", "days": []})

    main()

    out = json.loads(capsys.readouterr().out)
    assert out["action"] == "forecast"


def test_main_weather_error_exits_1(mocker, capsys):
    mocker.patch("sys.argv", ["skill.py", "current", "--location", "Boston"])
    mocker.patch("skill.cmd_current", side_effect=WeatherError("api down"))

    with pytest.raises(SystemExit) as exc_info:
        main()

    assert exc_info.value.code == 1
    err = json.loads(capsys.readouterr().err)
    assert err["error"] == "weather_error"
    assert "api down" in err["message"]


def test_main_unexpected_error_exits_2(mocker, capsys):
    mocker.patch("sys.argv", ["skill.py", "current", "--location", "Boston"])
    mocker.patch("skill.cmd_current", side_effect=RuntimeError("boom"))

    with pytest.raises(SystemExit) as exc_info:
        main()

    assert exc_info.value.code == 2
    err = json.loads(capsys.readouterr().err)
    assert err["error"] == "unexpected_error"
