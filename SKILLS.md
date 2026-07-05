# OpenClaw Skills

A collection of local AI skills that fetch structured data from external services and return JSON for downstream processing.

---

## openclaw-weather

Fetches current conditions and multi-day forecasts via [Open-Meteo](https://open-meteo.com/) (no API key required).

**Location:** `openclaw-weather/`
**Run:** `uv run src/skill.py <subcommand>`

### Subcommands

| Subcommand | Description |
|------------|-------------|
| `current`  | Current temperature, conditions, wind, and precipitation |
| `forecast` | Daily high/low and conditions for up to 16 days |

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `--location / -l` | *(required)* | City or place name |
| `--units` | `fahrenheit` | `fahrenheit` or `celsius` |
| `--days / -d` | `3` | Forecast days (forecast only, max 16) |

### Examples

```bash
uv run src/skill.py current --location "New York"
uv run src/skill.py forecast --location "Chicago" --days 5 --units celsius
```

