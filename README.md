# Forecast Accuracy Analytics Platform: Open-Meteo Weather Forecast Verification

This project is an end-to-end data science portfolio build that verifies weather forecasts against observed historical weather for eight South African cities. It uses free Open-Meteo APIs, stores results in SQLite, calculates professional forecast accuracy metrics, exports Power BI-ready datasets, and includes a Streamlit dashboard plus a Jupyter Notebook analysis.

## Problem Statement

Weather forecasts influence logistics, agriculture, insurance, tourism, and public operations. A forecast is only useful if decision-makers know how accurate it tends to be by location, month, and weather type. This project answers:

- Which South African stations have the most accurate forecasts?
- Are temperature, rainfall, or wind forecasts more reliable?
- How does performance change month to month?
- Where do rainfall misses and false alarms occur most often?

## Why Forecast Verification Matters

Forecast verification compares predicted weather against observed weather. It helps teams understand bias, error magnitude, rainfall event detection, and where local calibration may improve forecast quality.

## Tools Used

- Python
- Pandas and NumPy
- Requests
- SQLite and SQL
- Matplotlib and Plotly
- Jupyter Notebook
- Streamlit
- Power BI-ready CSV exports

## Data Source

The project uses Open-Meteo free APIs:

- Historical Weather API: `https://archive-api.open-meteo.com/v1/archive`
- Historical Forecast API: `https://historical-forecast-api.open-meteo.com/v1/forecast`

Forecast records are fetched from the Historical Forecast API. Observed or reanalysis records are fetched from the Historical Weather API. The two datasets are renamed separately before matching, so forecast values use `forecast_*` columns and observed values use `observed_*` columns. No private or restricted weather data is used.

If the historical forecast API or local network access is unavailable, the pipeline falls back to a reproducible synthetic forecast baseline. The fallback uses observed data plus controlled random error to mimic a realistic one-day forecast. This keeps the project runnable end to end for public GitHub review while clearly separating sample fallback data from API-sourced data.

Perfect forecast scores are not realistic in operational forecast verification. If MAE, RMSE, bias, and every row-level error are all zero, it usually means data leakage occurred: observed values may have been copied into forecast columns, observations may have been merged with themselves, or errors may have been calculated from observed-minus-observed values.

This project guards against that failure mode in `src/data_processing.py`. After forecast and observed records are matched on `station_id`, `station_name`, and `valid_date`, `validate_non_perfect_data()` checks that forecast and observed values are not identical across maximum temperature, minimum temperature, precipitation, and wind speed. If all checked variables are identical, the pipeline raises a `ValueError` and refuses to create invalid verification results.

## Locations

The station list is defined in `src/config.py` and includes:

- Johannesburg, Gauteng
- Bloemfontein, Free State
- Cape Town, Western Cape
- Durban, KwaZulu-Natal
- Polokwane, Limpopo
- Kimberley, Northern Cape
- East London, Eastern Cape
- Gqeberha, Eastern Cape

## Project Architecture

```text
forecast_accuracy_analytics/
|-- data/
|   |-- raw/
|   |-- processed/
|   `-- exports/
|-- notebooks/
|   `-- 01_forecast_verification_analysis.ipynb
|-- src/
|   |-- config.py
|   |-- api_client.py
|   |-- database.py
|   |-- data_processing.py
|   |-- verification_metrics.py
|   `-- export_powerbi.py
|-- dashboard/
|   `-- streamlit_app.py
|-- sql/
|   |-- create_tables.sql
|   |-- verification_summary.sql
|   `-- station_performance.sql
|-- outputs/
|-- weather_verification.db
|-- main.py
|-- requirements.txt
`-- README.md
```

## Database Schema

The SQLite database is named `weather_verification.db`.

Core tables:

- `stations`: station metadata, coordinates, and province
- `forecasts`: forecast date, valid date, temperature, rainfall, and wind forecast values
- `observations`: observed temperature, rainfall, and wind values
- `verification_results`: row-level errors, absolute errors, bias, rainfall event flags, category, month, and season

## Metrics Explained

- Mean Absolute Error: average absolute difference between forecast and observation
- Root Mean Squared Error: error metric that penalizes larger misses
- Bias: average forecast minus observed value
- Mean Error: average signed error across weather variables
- Hit: forecast rain and observed rain
- Miss: no forecast rain but observed rain
- False alarm: forecast rain but no observed rain
- Correct negative: no forecast rain and no observed rain
- Probability of Detection: hits divided by hits plus misses
- False Alarm Ratio: false alarms divided by hits plus false alarms
- Critical Success Index: hits divided by hits plus misses plus false alarms
- Accuracy percentage: hits plus correct negatives divided by all rainfall events

Rainfall events use the threshold `observed_precipitation >= 1.0 mm`.

## How to Run

From the project folder:

```bash
pip install -r requirements.txt
python main.py
```

The pipeline will:

1. Fetch Open-Meteo observations and historical forecasts
2. Use sample fallback data if API access fails
3. Save raw and processed data
4. Create the SQLite database
5. Calculate verification metrics
6. Export CSV datasets for Power BI and GitHub review

## How to Open the Notebook

```bash
jupyter notebook notebooks/01_forecast_verification_analysis.ipynb
```

Run the notebook cells from top to bottom. The notebook includes Markdown explanations, SQL queries, charts, tables, and interpretation.

## How to Launch the Dashboard

```bash
streamlit run dashboard/streamlit_app.py
```

Use the sidebar to move between Overview, Temperature verification, Rainfall verification, Wind verification, Station drilldown, and Executive summary.

## Power BI Connection

The main Power BI dataset is exported to:

```text
data/exports/powerbi_forecast_accuracy_dataset.csv
```

To connect Power BI:

1. Open Power BI Desktop
2. Select Get Data
3. Choose Text/CSV
4. Select `powerbi_forecast_accuracy_dataset.csv`
5. Build visuals using `station_name`, `province`, `month`, MAE columns, bias columns, and `rainfall_category`

Additional exports:

- `data/exports/station_verification_summary.csv`
- `data/exports/monthly_verification_summary.csv`
- `data/exports/rainfall_confusion_matrix.csv`

## Example Insights

Typical insights from the dashboard and notebook include:

- Best and worst station rankings by combined error score
- Stations with warm or cool temperature bias
- Monthly changes in temperature, rainfall, and wind forecast accuracy
- Rainfall event performance using hits, misses, false alarms, and correct negatives
- Practical recommendations for local forecast calibration

## Limitations

- Open-Meteo observations are gridded reanalysis or model-derived historical data, not physical station measurements.
- Historical forecast archive availability can vary by endpoint, variable, and date range.
- The fallback forecast baseline is synthetic and should be used for demonstration only.
- The project uses daily variables, so it does not verify hourly forecast performance.

## Future Improvements

- Add hourly forecast verification
- Compare multiple forecast models
- Add confidence intervals or bootstrap uncertainty
- Include more South African cities and rural locations
- Deploy the dashboard to Streamlit Community Cloud
- Add automated scheduled refreshes
