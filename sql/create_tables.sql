DROP TABLE IF EXISTS verification_results;
DROP TABLE IF EXISTS observations;
DROP TABLE IF EXISTS forecasts;
DROP TABLE IF EXISTS stations;

CREATE TABLE stations (
    station_id INTEGER PRIMARY KEY,
    station_name TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    province TEXT NOT NULL
);

CREATE TABLE forecasts (
    forecast_id INTEGER PRIMARY KEY AUTOINCREMENT,
    station_id INTEGER NOT NULL,
    forecast_date TEXT NOT NULL,
    valid_date TEXT NOT NULL,
    forecast_max_temp REAL NOT NULL,
    forecast_min_temp REAL NOT NULL,
    forecast_precipitation REAL NOT NULL,
    forecast_wind_speed REAL NOT NULL,
    data_source TEXT NOT NULL DEFAULT 'historical_forecast',
    is_synthetic_forecast INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (station_id) REFERENCES stations (station_id)
);

CREATE TABLE observations (
    observation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    station_id INTEGER NOT NULL,
    valid_date TEXT NOT NULL,
    observed_max_temp REAL NOT NULL,
    observed_min_temp REAL NOT NULL,
    observed_precipitation REAL NOT NULL,
    observed_wind_speed REAL NOT NULL,
    data_source TEXT NOT NULL DEFAULT 'historical_observation',
    FOREIGN KEY (station_id) REFERENCES stations (station_id)
);

CREATE TABLE verification_results (
    result_id INTEGER PRIMARY KEY AUTOINCREMENT,
    station_id INTEGER NOT NULL,
    valid_date TEXT NOT NULL,
    max_temp_error REAL NOT NULL,
    min_temp_error REAL NOT NULL,
    precipitation_error REAL NOT NULL,
    wind_speed_error REAL NOT NULL,
    max_temp_absolute_error REAL NOT NULL,
    min_temp_absolute_error REAL NOT NULL,
    precipitation_absolute_error REAL NOT NULL,
    wind_speed_absolute_error REAL NOT NULL,
    max_temp_bias REAL NOT NULL,
    min_temp_bias REAL NOT NULL,
    rainfall_event_forecast INTEGER NOT NULL,
    rainfall_event_observed INTEGER NOT NULL,
    rainfall_category TEXT NOT NULL,
    month TEXT NOT NULL,
    season TEXT NOT NULL,
    FOREIGN KEY (station_id) REFERENCES stations (station_id)
);

CREATE INDEX idx_forecasts_station_date ON forecasts (station_id, valid_date);
CREATE INDEX idx_observations_station_date ON observations (station_id, valid_date);
CREATE INDEX idx_verification_station_date ON verification_results (station_id, valid_date);
