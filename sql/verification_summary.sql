SELECT
    s.station_name,
    COUNT(*) AS records,
    ROUND(AVG(vr.max_temp_absolute_error), 2) AS max_temp_mae,
    ROUND(AVG(vr.min_temp_absolute_error), 2) AS min_temp_mae,
    ROUND(AVG(vr.precipitation_absolute_error), 2) AS precipitation_mae,
    ROUND(AVG(vr.wind_speed_absolute_error), 2) AS wind_speed_mae,
    ROUND(AVG(vr.max_temp_error), 2) AS max_temp_bias,
    ROUND(AVG(vr.min_temp_error), 2) AS min_temp_bias,
    ROUND(AVG(vr.precipitation_error), 2) AS precipitation_bias,
    ROUND(AVG(vr.wind_speed_error), 2) AS wind_speed_bias
FROM verification_results vr
JOIN stations s ON s.station_id = vr.station_id
GROUP BY s.station_name
ORDER BY max_temp_mae + min_temp_mae + precipitation_mae + wind_speed_mae;

