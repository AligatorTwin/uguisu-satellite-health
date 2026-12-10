-- Type 2 measurements for the selected session and panel.
WITH neighbours AS (
    SELECT
        session_date,
        panel_id,
        elapsed_seconds,
        voltage_mv,
        current_ma,
        LAG(elapsed_seconds) OVER sample_order AS previous_second,
        LEAD(elapsed_seconds) OVER sample_order AS next_second,
        LAG(voltage_mv) OVER sample_order AS previous_voltage_mv,
        LEAD(voltage_mv) OVER sample_order AS next_voltage_mv
    FROM panel_readings
    WHERE session_date = :session_date AND panel_id = :panel_id
    WINDOW sample_order AS (ORDER BY elapsed_seconds)
)
SELECT session_date, panel_id, elapsed_seconds, voltage_mv, current_ma
FROM neighbours
WHERE elapsed_seconds - previous_second = 5
    AND next_second - elapsed_seconds = 5
    AND previous_voltage_mv BETWEEN 2000 AND 3000
    AND voltage_mv BETWEEN 2000 AND 3000
    AND next_voltage_mv BETWEEN 2000 AND 3000
    AND current_ma < 50
ORDER BY elapsed_seconds;
