"""Run the end-to-end Open-Meteo forecast verification pipeline."""

from __future__ import annotations

import pandas as pd

from src.api_client import fetch_all_forecasts, fetch_all_observations
from src.config import (
    DATABASE_PATH,
    END_DATE,
    PROCESSED_DATA_DIR,
    RAW_DATA_DIR,
    START_DATE,
    STATIONS,
    ensure_directories,
)
from src.data_processing import clean_forecasts, clean_observations, match_forecasts_observations, validate_non_perfect_data
from src.database import (
    create_database,
    insert_forecasts,
    insert_observations,
    insert_stations,
    insert_verification_results,
)
from src.export_powerbi import export_all
from src.verification_metrics import calculate_verification_results


def run_pipeline() -> dict:
    """Execute ingestion, matching, verification, database loading, and exports."""
    ensure_directories()

    observations, observation_fallback = fetch_all_observations(STATIONS, START_DATE, END_DATE)
    forecasts, forecast_fallback = fetch_all_forecasts(STATIONS, START_DATE, END_DATE, observations)

    observations.to_csv(RAW_DATA_DIR / "observations_raw.csv", index=False)
    forecasts.to_csv(RAW_DATA_DIR / "forecasts_raw.csv", index=False)

    clean_obs = clean_observations(observations)
    clean_fcst = clean_forecasts(forecasts)

    create_database(DATABASE_PATH)
    insert_stations(STATIONS)
    insert_forecasts(clean_fcst)
    insert_observations(clean_obs)

    matched = match_forecasts_observations(clean_fcst, clean_obs)
    validate_non_perfect_data(matched)
    verification_results = calculate_verification_results(matched)

    matched.to_csv(PROCESSED_DATA_DIR / "forecast_observation_matched.csv", index=False)
    verification_results.to_csv(PROCESSED_DATA_DIR / "verification_results.csv", index=False)

    insert_verification_results(verification_results)
    exports = export_all(DATABASE_PATH, matched, verification_results)

    rainfall_counts = verification_results["rainfall_category"].value_counts()
    max_temp_mae = verification_results["max_temp_absolute_error"].mean()
    min_temp_mae = verification_results["min_temp_absolute_error"].mean()
    wind_mae = verification_results["wind_speed_absolute_error"].mean()
    max_temp_rmse = (verification_results["max_temp_error"].pow(2).mean()) ** 0.5
    min_temp_rmse = (verification_results["min_temp_error"].pow(2).mean()) ** 0.5
    wind_rmse = (verification_results["wind_speed_error"].pow(2).mean()) ** 0.5

    return {
        "forecast_rows": len(clean_fcst),
        "observed_rows": len(clean_obs),
        "matched_rows": len(matched),
        "stations": len(STATIONS),
        "start_date": START_DATE.isoformat(),
        "end_date": END_DATE.isoformat(),
        "observation_fallback": observation_fallback,
        "forecast_fallback": forecast_fallback,
        "average_max_temp_mae": round(float(max_temp_mae), 3),
        "average_min_temp_mae": round(float(min_temp_mae), 3),
        "average_wind_mae": round(float(wind_mae), 3),
        "average_max_temp_rmse": round(float(max_temp_rmse), 3),
        "average_min_temp_rmse": round(float(min_temp_rmse), 3),
        "average_wind_rmse": round(float(wind_rmse), 3),
        "rainfall_hits": int(rainfall_counts.get("Hit", 0)),
        "rainfall_misses": int(rainfall_counts.get("Miss", 0)),
        "rainfall_false_alarms": int(rainfall_counts.get("False Alarm", 0)),
        "rainfall_correct_negatives": int(rainfall_counts.get("Correct Negative", 0)),
        "database": str(DATABASE_PATH),
        "exports": {name: str(path) for name, path in exports.items()},
    }


if __name__ == "__main__":
    summary = run_pipeline()
    print(pd.Series(summary).to_string())
