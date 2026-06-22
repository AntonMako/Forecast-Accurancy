"""Project configuration for the forecast verification pipeline."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
EXPORT_DATA_DIR = DATA_DIR / "exports"
OUTPUTS_DIR = BASE_DIR / "outputs"
SQL_DIR = BASE_DIR / "sql"
DATABASE_PATH = BASE_DIR / "weather_verification.db"

OBSERVATION_API_URL = "https://archive-api.open-meteo.com/v1/archive"
PREVIOUS_RUNS_API_URL = "https://previous-runs-api.open-meteo.com/v1/forecast"

DAILY_VARIABLES = [
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "wind_speed_10m_max",
]

HOURLY_FORECAST_SOURCES = [
    "temperature_2m",
    "precipitation",
    "wind_speed_10m",
]

RAINFALL_THRESHOLD_MM = 1.0
FORECAST_LEAD_DAYS = 1
RANDOM_SEED = 42

# Open-Meteo historical observations can lag current time. The default test
# window avoids the current week so observations and archived forecasts are more
# likely to be complete.
END_DATE = date.today() - timedelta(days=7)
START_DATE = date.today() - timedelta(days=60)

STATIONS = [
    {
        "station_id": 1,
        "station_name": "Johannesburg",
        "latitude": -26.2041,
        "longitude": 28.0473,
        "province": "Gauteng",
    },
    {
        "station_id": 2,
        "station_name": "Bloemfontein",
        "latitude": -29.0852,
        "longitude": 26.1596,
        "province": "Free State",
    },
    {
        "station_id": 3,
        "station_name": "Cape Town",
        "latitude": -33.9249,
        "longitude": 18.4241,
        "province": "Western Cape",
    },
    {
        "station_id": 4,
        "station_name": "Durban",
        "latitude": -29.8587,
        "longitude": 31.0218,
        "province": "KwaZulu-Natal",
    },
    {
        "station_id": 5,
        "station_name": "Polokwane",
        "latitude": -23.9045,
        "longitude": 29.4689,
        "province": "Limpopo",
    },
    {
        "station_id": 6,
        "station_name": "Kimberley",
        "latitude": -28.7282,
        "longitude": 24.7499,
        "province": "Northern Cape",
    },
    {
        "station_id": 7,
        "station_name": "East London",
        "latitude": -33.0292,
        "longitude": 27.8546,
        "province": "Eastern Cape",
    },
    {
        "station_id": 8,
        "station_name": "Gqeberha",
        "latitude": -33.9608,
        "longitude": 25.6022,
        "province": "Eastern Cape",
    },
]


def ensure_directories() -> None:
    """Create required data directories."""
    for path in [RAW_DATA_DIR, PROCESSED_DATA_DIR, EXPORT_DATA_DIR, OUTPUTS_DIR]:
        path.mkdir(parents=True, exist_ok=True)
