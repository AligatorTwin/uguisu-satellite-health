CREATE VIEW IF NOT EXISTS type2_evaluation AS
WITH neighbours AS (
    SELECT *,
        LAG(elapsed_seconds) OVER samples AS previous_second,
        LEAD(elapsed_seconds) OVER samples AS next_second,
        LAG(voltage_mv) OVER samples AS previous_voltage_mv,
        LEAD(voltage_mv) OVER samples AS next_voltage_mv
    FROM panel_readings
    WINDOW samples AS (PARTITION BY session_date, panel_id ORDER BY elapsed_seconds)
)
SELECT *,
    CASE
        WHEN previous_second IS NULL OR next_second IS NULL
          OR previous_voltage_mv IS NULL OR voltage_mv IS NULL
          OR next_voltage_mv IS NULL OR current_ma IS NULL THEN 'not_evaluable'
        WHEN elapsed_seconds - previous_second = 5
         AND next_second - elapsed_seconds = 5
         AND previous_voltage_mv BETWEEN 2000 AND 3000
         AND voltage_mv BETWEEN 2000 AND 3000
         AND next_voltage_mv BETWEEN 2000 AND 3000
         AND current_ma < 50 THEN 'flagged'
        ELSE 'conditions_not_met'
    END AS type2_status
FROM neighbours;

CREATE VIEW IF NOT EXISTS type2_readings AS
WITH flagged AS (
    SELECT *, LAG(elapsed_seconds) OVER (
        PARTITION BY session_date, panel_id ORDER BY elapsed_seconds
    ) AS previous_flagged_second
    FROM type2_evaluation
    WHERE type2_status = 'flagged'
), grouped AS (
    SELECT *, MAX(
        CASE WHEN elapsed_seconds - previous_flagged_second = 5 THEN NULL
             ELSE elapsed_seconds END
    ) OVER (
        PARTITION BY session_date, panel_id ORDER BY elapsed_seconds
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS group_start
    FROM flagged
)
SELECT session_date, panel_id, elapsed_seconds,
    session_date || '/' || panel_id || '/' || group_start AS group_id,
    previous_second, next_second,
    previous_voltage_mv, voltage_mv, next_voltage_mv, current_ma,
    'Type 2: adjacent ±5 s, three voltages 2000–3000 mV, central current <50 mA' AS rule
FROM grouped;

CREATE VIEW IF NOT EXISTS type2_groups AS
SELECT session_date, panel_id, group_id,
    MIN(elapsed_seconds) AS start_second,
    MAX(elapsed_seconds) AS end_second,
    COUNT(*) AS reading_count,
    MAX(elapsed_seconds) - MIN(elapsed_seconds) AS elapsed_span_seconds
FROM type2_readings
GROUP BY session_date, panel_id, group_id;
