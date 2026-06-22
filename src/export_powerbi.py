"""CSV exports for Power BI and portfolio outputs."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import EXPORT_DATA_DIR, OUTPUTS_DIR
from .database import get_connection
from .verification_metrics import rainfall_confusion_matrix, summarize_metrics


POWERBI_QUERY = """
SELECT
    s.station_name,
    s.province,
    s.latitude,
    s.longitude,
    f.forecast_date,
    f.valid_date,
    f.data_source AS forecast_data_source,
    f.is_synthetic_forecast,
    o.data_source AS observation_data_source,
    o.observed_max_temp,
    f.forecast_max_temp,
    vr.max_temp_error,
    vr.max_temp_absolute_error,
    o.observed_min_temp,
    f.forecast_min_temp,
    vr.min_temp_error,
    vr.min_temp_absolute_error,
    o.observed_precipitation,
    f.forecast_precipitation,
    vr.precipitation_error,
    vr.precipitation_absolute_error,
    o.observed_wind_speed,
    f.forecast_wind_speed,
    vr.wind_speed_error,
    vr.wind_speed_absolute_error,
    vr.rainfall_category,
    vr.month,
    vr.season
FROM verification_results vr
JOIN stations s ON s.station_id = vr.station_id
JOIN forecasts f ON f.station_id = vr.station_id AND f.valid_date = vr.valid_date
JOIN observations o ON o.station_id = vr.station_id AND o.valid_date = vr.valid_date
ORDER BY s.station_name, vr.valid_date;
"""


def _write_to_export_locations(frame: pd.DataFrame, filename: str) -> None:
    for directory in [EXPORT_DATA_DIR, OUTPUTS_DIR]:
        directory.mkdir(parents=True, exist_ok=True)
        frame.to_csv(directory / filename, index=False)


def export_all(db_path: Path, matched: pd.DataFrame, verification_results: pd.DataFrame) -> dict[str, Path]:
    """Export all CSV outputs required by the project brief."""
    with get_connection(db_path) as conn:
        powerbi = pd.read_sql_query(POWERBI_QUERY, conn)

    station_summary = summarize_metrics(verification_results, ["station_id", "station_name"])
    monthly_summary = summarize_metrics(verification_results, ["month"])
    rainfall_matrix = rainfall_confusion_matrix(verification_results)

    exports = {
        "forecast_observation_matched.csv": matched,
        "powerbi_forecast_accuracy_dataset.csv": powerbi,
        "station_verification_summary.csv": station_summary,
        "monthly_verification_summary.csv": monthly_summary,
        "rainfall_confusion_matrix.csv": rainfall_matrix,
    }
    for filename, frame in exports.items():
        _write_to_export_locations(frame, filename)

    return {filename: EXPORT_DATA_DIR / filename for filename in exports}
