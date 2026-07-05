# OpenClaw Skills

A collection of local AI skills that fetch structured data from external services and return JSON for downstream processing.

---

## openclaw-weather

Fetches current conditions and multi-day forecasts via [Open-Meteo](https://open-meteo.com/) (no API key required).

## Execution
Run this skill using the pre-built environment:
```bash
uv run --project /app/openclaw-weather/src skill.py <global flags> <subcommand>
```

### Gloabl Options

| Flag | Default | Description |
|------|---------|-------------|
| `--units` | `fahrenheit` | `fahrenheit` or `celsius` |

### Subcommands

| Subcommand | Description |
|------------|-------------|
| `current`  | Current temperature, conditions, wind, and precipitation |
| `forecast` | Daily high/low and conditions for up to 16 days |

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `--location / -l` | *(required)* | City or place name |
| `--days / -d` | `3` | Forecast days (forecast only, max 16) |

### Examples

```bash
uv run src/skill.py current --location "New York"
uv run src/skill.py forecast --location "Chicago" --days 5 --units celsius
```

