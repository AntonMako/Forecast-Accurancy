"""Interactive Streamlit dashboard for forecast verification results."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_DIR))

from main import run_pipeline  # noqa: E402
from src.config import DATABASE_PATH, EXPORT_DATA_DIR  # noqa: E402
from src.export_powerbi import POWERBI_QUERY  # noqa: E402


st.set_page_config(page_title="Forecast Accuracy Analytics", layout="wide")


@st.cache_data
def load_powerbi_dataset() -> pd.DataFrame:
    csv_path = EXPORT_DATA_DIR / "powerbi_forecast_accuracy_dataset.csv"
    if csv_path.exists():
        return pd.read_csv(csv_path, parse_dates=["forecast_date", "valid_date"])
    if not DATABASE_PATH.exists():
        raise FileNotFoundError("Run the pipeline to create weather_verification.db and CSV exports.")
    with sqlite3.connect(DATABASE_PATH) as conn:
        return pd.read_sql_query(POWERBI_QUERY, conn, parse_dates=["forecast_date", "valid_date"])


@st.cache_data
def load_csv(name: str) -> pd.DataFrame:
    path = EXPORT_DATA_DIR / name
    if not path.exists():
        raise FileNotFoundError(f"Missing export: {path}")
    return pd.read_csv(path)


def refresh_pipeline() -> None:
    run_pipeline()
    st.cache_data.clear()


st.title("Forecast Accuracy Analytics Platform")
st.caption("Open-Meteo weather forecast verification for South African cities")

with st.sidebar:
    st.header("Controls")
    if st.button("Run pipeline"):
        refresh_pipeline()
        st.success("Pipeline completed.")
    page = st.radio(
        "Dashboard section",
        [
            "Overview",
            "Temperature verification",
            "Rainfall verification",
            "Wind verification",
            "Station drilldown",
            "Executive summary",
        ],
    )

try:
    data = load_powerbi_dataset()
    station_summary = load_csv("station_verification_summary.csv")
    monthly_summary = load_csv("monthly_verification_summary.csv")
    rainfall_matrix = load_csv("rainfall_confusion_matrix.csv")
except FileNotFoundError as exc:
    st.warning(str(exc))
    st.stop()

data["month"] = data["month"].astype(str)
station_names = sorted(data["station_name"].unique())
error_columns = [
    "max_temp_absolute_error",
    "min_temp_absolute_error",
    "precipitation_absolute_error",
    "wind_speed_absolute_error",
]
if data[error_columns].fillna(0).abs().sum().sum() == 0:
    st.error(
        "All forecast error metrics are zero. This usually indicates data leakage, "
        "a self-merge, or observed values copied into forecast columns."
    )

if page == "Overview":
    col1, col2, col3, col4 = st.columns(4)
    rainfall_accuracy = (data["rainfall_category"].isin(["Hit", "Correct Negative"]).mean()) * 100
    col1.metric("Max Temp MAE", f"{data['max_temp_absolute_error'].mean():.2f} C")
    col2.metric("Min Temp MAE", f"{data['min_temp_absolute_error'].mean():.2f} C")
    col3.metric("Wind Speed MAE", f"{data['wind_speed_absolute_error'].mean():.2f} km/h")
    col4.metric("Rainfall Accuracy", f"{rainfall_accuracy:.1f}%")
    info1, info2 = st.columns(2)
    info1.metric("Stations", data["station_name"].nunique())
    info2.metric("Date range", f"{data['valid_date'].min().date()} to {data['valid_date'].max().date()}")
    st.plotly_chart(
        px.bar(
            station_summary.sort_values("station_rank"),
            x="station_name",
            y="overall_error_score",
            color="province" if "province" in station_summary.columns else None,
            title="Station ranking by combined error score",
        ),
        use_container_width=True,
    )

elif page == "Temperature verification":
    temp_station = station_summary.copy()
    temp_station["avg_temp_mae"] = temp_station[["max_temp_mae", "min_temp_mae"]].mean(axis=1)
    st.plotly_chart(
        px.bar(temp_station, x="station_name", y="avg_temp_mae", title="Temperature MAE by station"),
        use_container_width=True,
    )
    bias_frame = station_summary.melt(
        id_vars=["station_name"],
        value_vars=["max_temp_bias", "min_temp_bias"],
        var_name="metric",
        value_name="bias",
    )
    st.plotly_chart(px.bar(bias_frame, x="station_name", y="bias", color="metric", title="Temperature bias by station"), use_container_width=True)
    monthly_temp = monthly_summary.copy()
    monthly_temp["avg_temp_mae"] = monthly_temp[["max_temp_mae", "min_temp_mae"]].mean(axis=1)
    st.plotly_chart(px.line(monthly_temp, x="month", y="avg_temp_mae", markers=True, title="Monthly temperature MAE"), use_container_width=True)

elif page == "Rainfall verification":
    totals = rainfall_matrix[
        ["rainfall_hits", "rainfall_misses", "rainfall_false_alarms", "rainfall_correct_negatives"]
    ].sum()
    cols = st.columns(4)
    for col, (metric, value) in zip(cols, totals.items()):
        col.metric(metric.replace("rainfall_", "").replace("_", " ").title(), int(value))
    st.plotly_chart(
        px.bar(
            rainfall_matrix,
            x="station_name",
            y=["probability_of_detection", "false_alarm_ratio", "critical_success_index"],
            barmode="group",
            title="Rainfall event skill metrics by station",
        ),
        use_container_width=True,
    )
    st.dataframe(rainfall_matrix, use_container_width=True)

elif page == "Wind verification":
    st.plotly_chart(px.bar(station_summary, x="station_name", y="wind_speed_mae", title="Wind speed MAE by station"), use_container_width=True)
    st.plotly_chart(px.line(monthly_summary, x="month", y="wind_speed_mae", markers=True, title="Monthly wind speed MAE"), use_container_width=True)

elif page == "Station drilldown":
    selected_station = st.selectbox("Station", station_names)
    station_data = data[data["station_name"] == selected_station].sort_values("valid_date")
    station_metrics = station_summary[station_summary["station_name"] == selected_station]
    col1, col2, col3 = st.columns(3)
    col1.metric("Max temp MAE", f"{station_metrics['max_temp_mae'].iloc[0]:.2f} C")
    col2.metric("Rainfall accuracy", f"{station_metrics['rainfall_accuracy_percentage'].iloc[0]:.1f}%")
    col3.metric("Station rank", int(station_metrics["station_rank"].iloc[0]))
    temp_long = station_data.melt(
        id_vars=["valid_date"],
        value_vars=["forecast_max_temp", "observed_max_temp", "forecast_min_temp", "observed_min_temp"],
        var_name="series",
        value_name="temperature",
    )
    st.plotly_chart(px.line(temp_long, x="valid_date", y="temperature", color="series", title=f"{selected_station}: forecast vs observed temperature"), use_container_width=True)
    rain_long = station_data.melt(
        id_vars=["valid_date"],
        value_vars=["forecast_precipitation", "observed_precipitation"],
        var_name="series",
        value_name="precipitation",
    )
    st.plotly_chart(px.line(rain_long, x="valid_date", y="precipitation", color="series", title=f"{selected_station}: rainfall forecast vs observed"), use_container_width=True)

elif page == "Executive summary":
    ranked = station_summary.sort_values("station_rank")
    best = ranked.iloc[0]
    worst = ranked.iloc[-1]
    col1, col2 = st.columns(2)
    col1.metric("Best performing station", best["station_name"], f"Rank {int(best['station_rank'])}")
    col2.metric("Worst performing station", worst["station_name"], f"Rank {int(worst['station_rank'])}")
    st.subheader("Key recommendations")
    st.write(
        "- Review rainfall false alarms for stations with high false alarm ratios.\n"
        "- Track monthly error drift because model performance can shift by season.\n"
        "- Prioritize local calibration for stations with persistent temperature bias.\n"
        "- Use the Power BI export for stakeholder reporting and map-based visuals."
    )
    st.dataframe(ranked, use_container_width=True)
