CREATE TABLE IF NOT EXISTS operators (
    operator_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    role TEXT NOT NULL CHECK (role IN ('mission_operator', 'systems_engineer', 'mission_manager'))
) STRICT;

CREATE TABLE IF NOT EXISTS type2_group_register (
    session_date TEXT NOT NULL,
    panel_id TEXT NOT NULL CHECK (panel_id IN ('+X', '+Y', '+Z', '-X', '-Z')),
    group_start_second INTEGER NOT NULL CHECK (group_start_second >= 0),
    group_end_second INTEGER NOT NULL CHECK (group_end_second >= group_start_second),
    reading_count INTEGER NOT NULL CHECK (reading_count > 0),
    elapsed_span_seconds INTEGER NOT NULL CHECK (elapsed_span_seconds >= 0),
    PRIMARY KEY (session_date, panel_id, group_start_second),
    FOREIGN KEY (session_date) REFERENCES measurement_sessions(session_date)
) STRICT;

CREATE TABLE IF NOT EXISTS incidents (
    incident_id INTEGER PRIMARY KEY,
    session_date TEXT NOT NULL,
    panel_id TEXT NOT NULL CHECK (panel_id IN ('+X', '+Y', '+Z', '-X', '-Z')),
    group_start_second INTEGER NOT NULL CHECK (group_start_second >= 0),
    severity TEXT NOT NULL CHECK (severity IN ('critical', 'warning')),
    status TEXT NOT NULL DEFAULT 'detected' CHECK (status IN ('detected', 'assigned', 'investigating', 'resolved')),
    assigned_to INTEGER REFERENCES operators(operator_id),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    resolution TEXT,
    UNIQUE (session_date, panel_id, group_start_second),
    FOREIGN KEY (session_date, panel_id, group_start_second)
        REFERENCES type2_group_register(session_date, panel_id, group_start_second),
    CHECK ((status = 'detected') = (assigned_to IS NULL)),
    CHECK ((status = 'resolved') = (resolution IS NOT NULL)),
    CHECK (status <> 'resolved' OR length(trim(resolution)) > 0)
) STRICT;

CREATE TABLE IF NOT EXISTS incident_events (
    event_id INTEGER PRIMARY KEY,
    incident_id INTEGER NOT NULL REFERENCES incidents(incident_id),
    event_type TEXT NOT NULL CHECK (event_type IN ('detected', 'assigned', 'investigating', 'resolved')),
    operator_id INTEGER REFERENCES operators(operator_id),
    note TEXT,
    event_time TEXT NOT NULL DEFAULT (datetime('now'))
) STRICT;

CREATE TRIGGER IF NOT EXISTS incidents_status_transition
BEFORE UPDATE OF status ON incidents
FOR EACH ROW
WHEN NOT (
    NEW.status = OLD.status
    OR (OLD.status = 'detected' AND NEW.status = 'assigned')
    OR (OLD.status = 'assigned' AND NEW.status = 'investigating')
    OR (OLD.status = 'investigating' AND NEW.status = 'resolved')
)
BEGIN
    SELECT RAISE(ABORT, 'invalid incident status transition');
END;

CREATE VIEW IF NOT EXISTS incident_worklist AS
SELECT
    i.incident_id,
    i.session_date,
    i.panel_id,
    i.group_start_second,
    g.group_end_second,
    g.reading_count,
    g.elapsed_span_seconds,
    i.severity,
    i.status,
    i.assigned_to,
    o.name AS assigned_to_name,
    i.created_at,
    i.updated_at,
    i.resolution
FROM incidents AS i
JOIN type2_group_register AS g
    ON g.session_date = i.session_date
   AND g.panel_id = i.panel_id
   AND g.group_start_second = i.group_start_second
LEFT JOIN operators AS o ON o.operator_id = i.assigned_to;

CREATE VIEW IF NOT EXISTS unresolved_incidents AS
SELECT *
FROM incident_worklist
WHERE status <> 'resolved';

CREATE VIEW IF NOT EXISTS shimo_worklist AS
SELECT
    incident_id,
    session_date,
    panel_id,
    group_start_second,
    reading_count,
    severity,
    status,
    COALESCE(assigned_to_name, 'unassigned') AS owner
FROM incident_worklist
WHERE severity = 'critical' AND status <> 'resolved'
ORDER BY
    CASE status
        WHEN 'detected' THEN 1
        WHEN 'assigned' THEN 2
        ELSE 3
    END,
    session_date,
    panel_id,
    group_start_second;

CREATE VIEW IF NOT EXISTS incident_summary AS
SELECT session_date, status, severity, COUNT(*) AS incident_count
FROM incidents
GROUP BY session_date, status, severity;

INSERT INTO operators (name, role) VALUES
    ('Shimo', 'mission_operator'),
    ('Elena Park', 'systems_engineer'),
    ('Marcus Reed', 'mission_manager')
ON CONFLICT (name) DO NOTHING;
