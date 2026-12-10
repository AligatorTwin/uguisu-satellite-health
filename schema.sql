CREATE TABLE IF NOT EXISTS measurement_sessions (
    session_date TEXT PRIMARY KEY
) STRICT;

CREATE TABLE IF NOT EXISTS panel_readings (
    session_date TEXT NOT NULL REFERENCES measurement_sessions(session_date),
    panel_id TEXT NOT NULL CHECK (panel_id IN ('+X', '+Y', '+Z', '-X', '-Z')),
    elapsed_seconds INTEGER NOT NULL CHECK (elapsed_seconds >= 0),
    voltage_mv REAL,
    current_ma REAL,
    temperature_c REAL,
    PRIMARY KEY (session_date, panel_id, elapsed_seconds)
) STRICT;
