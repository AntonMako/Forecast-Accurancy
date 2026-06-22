"""Data cleaning and forecast-observation matching."""

from __future__ import annotations

import pandas as pd
import numpy as np


FORECAST_OBSERVED_PAIRS = [
    ("forecast_max_temp", "observed_max_temp"),
    ("forecast_min_temp", "observed_min_temp"),
    ("forecast_precipitation", "observed_precipitation"),
    ("forecast_wind_speed", "observed_wind_speed"),
]


def clean_observations(observations: pd.DataFrame) -> pd.DataFrame:
    """Standardize observed weather fields for database loading."""
    frame = observations.copy()
    frame["valid_date"] = pd.to_datetime(frame["valid_date"]).dt.date
    numeric_cols = [
        "observed_max_temp",
        "observed_min_temp",
        "observed_precipitation",
        "observed_wind_speed",
    ]
    frame[numeric_cols] = frame[numeric_cols].apply(pd.to_numeric, errors="coerce")
    frame = frame.dropna(subset=["station_id", "valid_date", *numeric_cols])
    frame["observed_precipitation"] = frame["observed_precipitation"].clip(lower=0)
    frame["observed_wind_speed"] = frame["observed_wind_speed"].clip(lower=0)
    return frame


def clean_forecasts(forecasts: pd.DataFrame) -> pd.DataFrame:
    """Standardize forecast weather fields for database loading."""
    frame = forecasts.copy()
    frame["valid_date"] = pd.to_datetime(frame["valid_date"]).dt.date
    frame["forecast_date"] = pd.to_datetime(frame["forecast_date"]).dt.date
    numeric_cols = [
        "forecast_max_temp",
        "forecast_min_temp",
        "forecast_precipitation",
        "forecast_wind_speed",
    ]
    frame[numeric_cols] = frame[numeric_cols].apply(pd.to_numeric, errors="coerce")
    frame = frame.dropna(subset=["station_id", "valid_date", "forecast_date", *numeric_cols])
    frame["forecast_precipitation"] = frame["forecast_precipitation"].clip(lower=0)
    frame["forecast_wind_speed"] = frame["forecast_wind_speed"].clip(lower=0)
    if "is_synthetic_forecast" not in frame.columns:
        frame["is_synthetic_forecast"] = False
    return frame


def validate_non_perfect_data(df: pd.DataFrame) -> None:
    """Raise if forecast and observed values are identical across all variables."""
    if df.empty:
        raise ValueError("No matched forecast-observation rows were produced.")

    identical_pairs = []
    for forecast_col, observed_col in FORECAST_OBSERVED_PAIRS:
        if forecast_col not in df.columns or observed_col not in df.columns:
            raise ValueError(f"Missing validation columns: {forecast_col}, {observed_col}")
        forecast_values = pd.to_numeric(df[forecast_col], errors="coerce")
        observed_values = pd.to_numeric(df[observed_col], errors="coerce")
        if np.allclose(forecast_values, observed_values, equal_nan=True):
            identical_pairs.append(f"{forecast_col} == {observed_col}")

    if len(identical_pairs) == len(FORECAST_OBSERVED_PAIRS):
        raise ValueError(
            "Forecast and observed data are identical for every checked weather variable. "
            "Forecast verification is invalid because this indicates data leakage, an "
            "observed-minus-observed calculation, or a self-merge. Identical pairs: "
            + "; ".join(identical_pairs)
        )


def match_forecasts_observations(forecasts: pd.DataFrame, observations: pd.DataFrame) -> pd.DataFrame:
    """Join forecast and observation records by station and valid date."""
    matched = forecasts.merge(
        observations,
        on=["station_id", "station_name", "valid_date"],
        how="inner",
        suffixes=("_forecast", "_observed"),
    )
    matched = matched.sort_values(["station_name", "valid_date"]).reset_index(drop=True)
    validate_non_perfect_data(matched)
    return matched
