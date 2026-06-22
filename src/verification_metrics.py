"""Forecast verification calculations."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import RAINFALL_THRESHOLD_MM


def add_time_features(frame: pd.DataFrame) -> pd.DataFrame:
    dated = frame.copy()
    date_values = pd.to_datetime(dated["valid_date"])
    dated["month"] = date_values.dt.to_period("M").astype(str)
    dated["season"] = date_values.dt.month.map(_month_to_southern_hemisphere_season)
    return dated


def _month_to_southern_hemisphere_season(month: int) -> str:
    if month in [12, 1, 2]:
        return "Summer"
    if month in [3, 4, 5]:
        return "Autumn"
    if month in [6, 7, 8]:
        return "Winter"
    return "Spring"


def calculate_verification_results(
    matched: pd.DataFrame,
    rainfall_threshold: float = RAINFALL_THRESHOLD_MM,
) -> pd.DataFrame:
    """Calculate row-level forecast errors and rainfall event categories."""
    frame = add_time_features(matched)
    frame["max_temp_error"] = frame["forecast_max_temp"] - frame["observed_max_temp"]
    frame["min_temp_error"] = frame["forecast_min_temp"] - frame["observed_min_temp"]
    frame["precipitation_error"] = frame["forecast_precipitation"] - frame["observed_precipitation"]
    frame["wind_speed_error"] = frame["forecast_wind_speed"] - frame["observed_wind_speed"]

    frame["max_temp_absolute_error"] = frame["max_temp_error"].abs()
    frame["min_temp_absolute_error"] = frame["min_temp_error"].abs()
    frame["precipitation_absolute_error"] = frame["precipitation_error"].abs()
    frame["wind_speed_absolute_error"] = frame["wind_speed_error"].abs()

    frame["max_temp_bias"] = frame["max_temp_error"]
    frame["min_temp_bias"] = frame["min_temp_error"]
    frame["rainfall_event_forecast"] = frame["forecast_precipitation"] >= rainfall_threshold
    frame["rainfall_event_observed"] = frame["observed_precipitation"] >= rainfall_threshold
    frame["rainfall_category"] = np.select(
        [
            frame["rainfall_event_forecast"] & frame["rainfall_event_observed"],
            ~frame["rainfall_event_forecast"] & frame["rainfall_event_observed"],
            frame["rainfall_event_forecast"] & ~frame["rainfall_event_observed"],
            ~frame["rainfall_event_forecast"] & ~frame["rainfall_event_observed"],
        ],
        ["Hit", "Miss", "False Alarm", "Correct Negative"],
        default="Unknown",
    )

    columns = [
        "station_id",
        "station_name",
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
    return frame[columns].copy()


def _safe_ratio(numerator: float, denominator: float) -> float:
    return float(numerator / denominator) if denominator else 0.0


def summarize_metrics(frame: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    """Aggregate continuous and categorical verification metrics."""
    rows = []
    for keys, group in frame.groupby(group_cols, dropna=False):
        if not isinstance(keys, tuple):
            keys = (keys,)
        row = dict(zip(group_cols, keys))
        hits = int((group["rainfall_category"] == "Hit").sum())
        misses = int((group["rainfall_category"] == "Miss").sum())
        false_alarms = int((group["rainfall_category"] == "False Alarm").sum())
        correct_negatives = int((group["rainfall_category"] == "Correct Negative").sum())
        total = hits + misses + false_alarms + correct_negatives

        row.update(
            {
                "records": int(len(group)),
                "max_temp_mae": group["max_temp_absolute_error"].mean(),
                "min_temp_mae": group["min_temp_absolute_error"].mean(),
                "precipitation_mae": group["precipitation_absolute_error"].mean(),
                "wind_speed_mae": group["wind_speed_absolute_error"].mean(),
                "max_temp_rmse": np.sqrt(np.mean(np.square(group["max_temp_error"]))),
                "min_temp_rmse": np.sqrt(np.mean(np.square(group["min_temp_error"]))),
                "precipitation_rmse": np.sqrt(np.mean(np.square(group["precipitation_error"]))),
                "wind_speed_rmse": np.sqrt(np.mean(np.square(group["wind_speed_error"]))),
                "max_temp_bias": group["max_temp_error"].mean(),
                "min_temp_bias": group["min_temp_error"].mean(),
                "precipitation_bias": group["precipitation_error"].mean(),
                "wind_speed_bias": group["wind_speed_error"].mean(),
                "mean_error": group[
                    ["max_temp_error", "min_temp_error", "precipitation_error", "wind_speed_error"]
                ].mean(axis=1).mean(),
                "rainfall_hits": hits,
                "rainfall_misses": misses,
                "rainfall_false_alarms": false_alarms,
                "rainfall_correct_negatives": correct_negatives,
                "probability_of_detection": _safe_ratio(hits, hits + misses),
                "false_alarm_ratio": _safe_ratio(false_alarms, hits + false_alarms),
                "critical_success_index": _safe_ratio(hits, hits + misses + false_alarms),
                "rainfall_accuracy_percentage": _safe_ratio(hits + correct_negatives, total) * 100,
            }
        )
        rows.append(row)

    summary = pd.DataFrame(rows)
    numeric_cols = summary.select_dtypes(include="number").columns
    summary[numeric_cols] = summary[numeric_cols].round(3)
    if "station_name" in group_cols:
        summary["overall_error_score"] = (
            summary["max_temp_mae"]
            + summary["min_temp_mae"]
            + summary["precipitation_mae"]
            + summary["wind_speed_mae"]
        ).round(3)
        summary["station_rank"] = summary["overall_error_score"].rank(method="dense", ascending=True).astype(int)
        summary = summary.sort_values("station_rank")
    return summary.reset_index(drop=True)


def rainfall_confusion_matrix(frame: pd.DataFrame) -> pd.DataFrame:
    """Return rainfall event verification counts by station."""
    summary = summarize_metrics(frame, ["station_id", "station_name"])
    return summary[
        [
            "station_id",
            "station_name",
            "rainfall_hits",
            "rainfall_misses",
            "rainfall_false_alarms",
            "rainfall_correct_negatives",
            "probability_of_detection",
            "false_alarm_ratio",
            "critical_success_index",
            "rainfall_accuracy_percentage",
        ]
    ]

