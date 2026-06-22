"""SQLite helpers for forecast verification data."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from .config import DATABASE_PATH, SQL_DIR


def get_connection(db_path: Path = DATABASE_PATH) -> sqlite3.Connection:
    return sqlite3.connect(db_path)


def create_database(db_path: Path = DATABASE_PATH) -> None:
    """Create a fresh database schema."""
    schema_path = SQL_DIR / "create_tables.sql"
    with get_connection(db_path) as conn:
        conn.executescript(schema_path.read_text(encoding="utf-8"))


def insert_stations(stations: list[dict], db_path: Path = DATABASE_PATH) -> None:
    frame = pd.DataFrame(stations)
    with get_connection(db_path) as conn:
        frame.to_sql("stations", conn, if_exists="append", index=False)


def insert_forecasts(forecasts: pd.DataFrame, db_path: Path = DATABASE_PATH) -> None:
    columns = [
        "station_id",
        "forecast_date",
        "valid_date",
        "forecast_max_temp",
        "forecast_min_temp",
        "forecast_precipitation",
        "forecast_wind_speed",
    ]
    frame = forecasts[columns].copy()
    if "data_source" in forecasts.columns:
        frame["data_source"] = forecasts["data_source"].values
    else:
        frame["data_source"] = "historical_forecast"
    if "is_synthetic_forecast" in forecasts.columns:
        frame["is_synthetic_forecast"] = forecasts["is_synthetic_forecast"].astype(int).values
    else:
        frame["is_synthetic_forecast"] = 0
    frame["forecast_date"] = pd.to_datetime(frame["forecast_date"]).dt.strftime("%Y-%m-%d")
    frame["valid_date"] = pd.to_datetime(frame["valid_date"]).dt.strftime("%Y-%m-%d")
    with get_connection(db_path) as conn:
        frame.to_sql("forecasts", conn, if_exists="append", index=False)


def insert_observations(observations: pd.DataFrame, db_path: Path = DATABASE_PATH) -> None:
    columns = [
        "station_id",
        "valid_date",
        "observed_max_temp",
        "observed_min_temp",
        "observed_precipitation",
        "observed_wind_speed",
    ]
    frame = observations[columns].copy()
    if "data_source" in observations.columns:
        frame["data_source"] = observations["data_source"].values
    else:
        frame["data_source"] = "historical_observation"
    frame["valid_date"] = pd.to_datetime(frame["valid_date"]).dt.strftime("%Y-%m-%d")
    with get_connection(db_path) as conn:
        frame.to_sql("observations", conn, if_exists="append", index=False)


def insert_verification_results(results: pd.DataFrame, db_path: Path = DATABASE_PATH) -> None:
    columns = [
        "station_id",
        "valid_date",
        "max_temp_error",
        "min_temp_error",
        "precipitation_error",
        "wind_speed_error",
        "max_temp_absolute_error",
        "min_temp_absolute_error",
        "precipitation_absolute_error",
        "wind_speed_absolute_error",
        "max_temp_bias",
        "min_temp_bias",
        "rainfall_event_forecast",
        "rainfall_event_observed",
        "rainfall_category",
        "month",
        "season",
    ]
    frame = results[columns].copy()
    frame["valid_date"] = pd.to_datetime(frame["valid_date"]).dt.strftime("%Y-%m-%d")
    frame["rainfall_event_forecast"] = frame["rainfall_event_forecast"].astype(int)
    frame["rainfall_event_observed"] = frame["rainfall_event_observed"].astype(int)
    with get_connection(db_path) as conn:
        frame.to_sql("verification_results", conn, if_exists="append", index=False)


def run_query(sql: str, db_path: Path = DATABASE_PATH) -> pd.DataFrame:
    with get_connection(db_path) as conn:
        return pd.read_sql_query(sql, conn)


def run_sql_file(sql_file: Path, db_path: Path = DATABASE_PATH) -> pd.DataFrame:
    return run_query(sql_file.read_text(encoding="utf-8"), db_path)
