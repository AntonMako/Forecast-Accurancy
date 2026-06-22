WITH station_metrics AS (
    SELECT
        s.station_name,
        s.province,
        AVG(vr.max_temp_absolute_error) AS max_temp_mae,
        AVG(vr.min_temp_absolute_error) AS min_temp_mae,
        AVG(vr.precipitation_absolute_error) AS precipitation_mae,
        AVG(vr.wind_speed_absolute_error) AS wind_speed_mae,
        SUM(CASE WHEN vr.rainfall_category = 'Hit' THEN 1 ELSE 0 END) AS hits,
        SUM(CASE WHEN vr.rainfall_category = 'Miss' THEN 1 ELSE 0 END) AS misses,
        SUM(CASE WHEN vr.rainfall_category = 'False Alarm' THEN 1 ELSE 0 END) AS false_alarms,
        SUM(CASE WHEN vr.rainfall_category = 'Correct Negative' THEN 1 ELSE 0 END) AS correct_negatives
    FROM verification_results vr
    JOIN stations s ON s.station_id = vr.station_id
    GROUP BY s.station_name, s.province
)
SELECT
    station_name,
    province,
    ROUND(max_temp_mae, 2) AS max_temp_mae,
    ROUND(min_temp_mae, 2) AS min_temp_mae,
    ROUND(precipitation_mae, 2) AS precipitation_mae,
    ROUND(wind_speed_mae, 2) AS wind_speed_mae,
    hits,
    misses,
    false_alarms,
    correct_negatives,
    ROUND(100.0 * (hits + correct_negatives) / NULLIF(hits + misses + false_alarms + correct_negatives, 0), 2) AS rainfall_accuracy_percentage,
    RANK() OVER (ORDER BY max_temp_mae + min_temp_mae + precipitation_mae + wind_speed_mae) AS station_rank
FROM station_metrics
ORDER BY station_rank;

