"""Open-Meteo API client for separate forecast and observation datasets."""

from __future__ import annotations

from datetime import timedelta
from typing import Iterable
from urllib.parse import urlencode

import numpy as np
import pandas as pd
import requests

from .config import (
    DAILY_VARIABLES,
    FORECAST_LEAD_DAYS,
    HOURLY_FORECAST_SOURCES,
    OBSERVATION_API_URL,
    PREVIOUS_RUNS_API_URL,
    RANDOM_SEED,
)


def _request_open_meteo(url: str, station: dict, start_date, end_date) -> dict:
    params = {
        "latitude": station["latitude"],
        "longitude": station["longitude"],
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "daily": ",".join(DAILY_VARIABLES),
        "timezone": "auto",
    }
    print(f"Calling Open-Meteo API: {url}?{urlencode(params)}")
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    payload = response.json()
    if "daily" not in payload:
        raise ValueError(f"Open-Meteo response did not include daily data for {station['station_name']}")
    return payload


def _previous_day_suffix(lead_days: int = FORECAST_LEAD_DAYS) -> str:
    return f"_previous_day{lead_days}"


def _hourly_forecast_payload_to_frame(payload: dict, station: dict) -> pd.DataFrame:
    """Aggregate previous-run hourly forecasts into daily verification fields."""
    hourly = payload["hourly"]
    suffix = _previous_day_suffix()
    frame = pd.DataFrame(
        {
            "time": pd.to_datetime(hourly["time"]),
            "forecast_max_temp": hourly[f"temperature_2m{suffix}"],
            "forecast_min_temp": hourly[f"temperature_2m{suffix}"],
            "forecast_precipitation": hourly[f"precipitation{suffix}"],
            "forecast_wind_speed": hourly[f"wind_speed_10m{suffix}"],
        }
    )
    frame["valid_date"] = frame["time"].dt.date
    daily = frame.groupby("valid_date", as_index=False).agg(
        forecast_max_temp=("forecast_max_temp", "max"),
        forecast_min_temp=("forecast_min_temp", "min"),
        forecast_precipitation=("forecast_precipitation", "sum"),
        forecast_wind_speed=("forecast_wind_speed", "max"),
    )
    daily["station_id"] = station["station_id"]
    daily["station_name"] = station["station_name"]
    daily["forecast_date"] = pd.to_datetime(daily["valid_date"]) - pd.to_timedelta(FORECAST_LEAD_DAYS, unit="D")
    daily["forecast_date"] = daily["forecast_date"].dt.date
    daily["data_source"] = "previous_runs_forecast"
    daily["is_synthetic_forecast"] = False
    return daily


def _daily_payload_to_frame(payload: dict, station: dict, kind: str) -> pd.DataFrame:
    daily = payload["daily"]
    rename_map = {
        "temperature_2m_max": f"{kind}_max_temp",
        "temperature_2m_min": f"{kind}_min_temp",
        "precipitation_sum": f"{kind}_precipitation",
        "wind_speed_10m_max": f"{kind}_wind_speed",
    }
    frame = pd.DataFrame(
        {
            "station_id": station["station_id"],
            "station_name": station["station_name"],
            "valid_date": pd.to_datetime(daily["time"]).date,
            **{target: daily.get(source) for source, target in rename_map.items()},
        }
    )
    if kind == "forecast":
        frame["forecast_date"] = pd.to_datetime(frame["valid_date"]) - pd.to_timedelta(FORECAST_LEAD_DAYS, unit="D")
        frame["forecast_date"] = frame["forecast_date"].dt.date
        frame["data_source"] = "historical_forecast"
        frame["is_synthetic_forecast"] = False
    else:
        frame["data_source"] = "historical_observation"
    return frame


def fetch_observations(station: dict, start_date, end_date) -> pd.DataFrame:
    """Fetch historical observed or reanalysis weather from Open-Meteo archive."""
    try:
        payload = _request_open_meteo(OBSERVATION_API_URL, station, start_date, end_date)
        return _daily_payload_to_frame(payload, station, "observed")
    except requests.RequestException as exc:
        raise RuntimeError(f"Observed weather API request failed for {station['station_name']}: {exc}") from exc
    except Exception as exc:
        raise RuntimeError(f"Observed weather API parsing failed for {station['station_name']}: {exc}") from exc


def fetch_historical_forecasts(station: dict, start_date, end_date) -> pd.DataFrame:
    """Fetch fixed-lead-time forecasts from the Open-Meteo Previous Runs API."""
    suffix = _previous_day_suffix()
    hourly_variables = [f"{source}{suffix}" for source in HOURLY_FORECAST_SOURCES]
    try:
        params = {
            "latitude": station["latitude"],
            "longitude": station["longitude"],
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "hourly": ",".join(hourly_variables),
            "timezone": "auto",
        }
        print(f"Calling Open-Meteo API: {PREVIOUS_RUNS_API_URL}?{urlencode(params)}")
        response = requests.get(PREVIOUS_RUNS_API_URL, params=params, timeout=30)
        response.raise_for_status()
        payload = response.json()
        if "hourly" not in payload:
            raise ValueError(f"Previous Runs API response did not include hourly data for {station['station_name']}")
        return _hourly_forecast_payload_to_frame(payload, station)
    except requests.RequestException as exc:
        raise RuntimeError(f"Previous Runs forecast API request failed for {station['station_name']}: {exc}") from exc
    except Exception as exc:
        raise RuntimeError(f"Previous Runs forecast API parsing failed for {station['station_name']}: {exc}") from exc


def fetch_all_observations(stations: Iterable[dict], start_date, end_date) -> tuple[pd.DataFrame, bool]:
    """Fetch observations for all stations. Returns the frame and whether fallback was used."""
    frames = []
    try:
        for station in stations:
            frames.append(fetch_observations(station, start_date, end_date))
        return pd.concat(frames, ignore_index=True), False
    except Exception as exc:
        print(f"WARNING: Observation API unavailable, using synthetic observation sample. Reason: {exc}")
        return generate_sample_observations(stations, start_date, end_date), True


def fetch_all_forecasts(
    stations: Iterable[dict],
    start_date,
    end_date,
    observations: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, bool]:
    """Fetch forecasts for all stations. Falls back to realistic forecast baseline."""
    frames = []
    try:
        for station in stations:
            frames.append(fetch_historical_forecasts(station, start_date, end_date))
        return pd.concat(frames, ignore_index=True), False
    except Exception as exc:
        print(f"WARNING: Historical Forecast API unavailable. Using realistic synthetic forecast fallback. Reason: {exc}")
        if observations is None or observations.empty:
            observations = generate_sample_observations(stations, start_date, end_date)
        return generate_forecast_baseline(observations), True


def generate_sample_observations(stations: Iterable[dict], start_date, end_date) -> pd.DataFrame:
    """Generate public, reproducible sample observations if the API is unavailable."""
    rng = np.random.default_rng(RANDOM_SEED)
    dates = pd.date_range(start_date, end_date, freq="D")
    rows = []
    coastal = {"Cape Town", "Durban", "East London", "Gqeberha"}
    winter_rainfall = {"Cape Town"}

    for station in stations:
        name = station["station_name"]
        base_max = 23 if name in coastal else 20
        base_min = 14 if name in coastal else 8
        if name in {"Durban", "Polokwane"}:
            base_max += 3
            base_min += 2
        if name in {"Kimberley", "Bloemfontein"}:
            base_max += 1
            base_min -= 2

        for index, valid_date in enumerate(dates):
            seasonal = 4 * np.sin((index / 90) * 2 * np.pi)
            max_temp = base_max + seasonal + rng.normal(0, 2.3)
            min_temp = base_min + seasonal * 0.6 + rng.normal(0, 1.8)
            rain_chance = 0.28 if name in coastal else 0.18
            if name in winter_rainfall:
                rain_chance += 0.16
            precipitation = 0.0
            if rng.random() < rain_chance:
                precipitation = float(rng.gamma(shape=1.6, scale=4.0))
            wind_speed = max(3.0, rng.normal(18 if name in coastal else 13, 5))
            rows.append(
                {
                    "station_id": station["station_id"],
                    "station_name": name,
                    "valid_date": valid_date.date(),
                    "observed_max_temp": round(max_temp, 2),
                    "observed_min_temp": round(min_temp, 2),
                    "observed_precipitation": round(precipitation, 2),
                    "observed_wind_speed": round(wind_speed, 2),
                    "data_source": "synthetic_observation",
                }
            )
    return pd.DataFrame(rows)


def generate_forecast_baseline(observations: pd.DataFrame) -> pd.DataFrame:
    """Create a realistic one-day forecast baseline from observations plus controlled error."""
    rng = np.random.default_rng(RANDOM_SEED + 7)
    frame = observations.copy()
    rain_error = rng.normal(0, 2.5, len(frame))
    forecast_precip = np.maximum(0, frame["observed_precipitation"].to_numpy() + rain_error)

    forecast = pd.DataFrame(
        {
            "station_id": frame["station_id"],
            "station_name": frame["station_name"],
            "valid_date": pd.to_datetime(frame["valid_date"]).dt.date,
            "forecast_date": (pd.to_datetime(frame["valid_date"]) - timedelta(days=FORECAST_LEAD_DAYS)).dt.date,
            "forecast_max_temp": frame["observed_max_temp"] + rng.normal(0, 2.0, len(frame)),
            "forecast_min_temp": frame["observed_min_temp"] + rng.normal(0, 1.5, len(frame)),
            "forecast_precipitation": forecast_precip,
            "forecast_wind_speed": np.maximum(0, frame["observed_wind_speed"] + rng.normal(0, 4.0, len(frame))),
            "data_source": "synthetic_forecast",
            "is_synthetic_forecast": True,
        }
    )
    numeric_cols = [
        "forecast_max_temp",
        "forecast_min_temp",
        "forecast_precipitation",
        "forecast_wind_speed",
    ]
    forecast[numeric_cols] = forecast[numeric_cols].round(2)
    return forecast
