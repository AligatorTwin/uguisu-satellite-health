"""Regression test for the dashboard user story."""

import os
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
os.environ["UGUISU_DB"] = str(ROOT / "uguisu.db")


def assert_clean(app, label):
    assert not app.exception, f"{label}: {[item.value for item in app.exception]}"
    assert not app.error, f"{label}: {[item.value for item in app.error]}"


def markdown_has(app, text):
    return any(text in item.value for item in app.markdown)


def main():
    app = AppTest.from_file(str(ROOT / "dashboard_app.py"), default_timeout=120).run()
    assert_clean(app, "initial")
    assert markdown_has(app, "UGUISU Dashboard")
    assert app.segmented_control[0].value == "Overview"

    app.segmented_control[0].set_value("Over time")
    app.run()
    assert_clean(app, "Over time")
    assert markdown_has(app, "Voltage, current and temperature over time")
    assert app.segmented_control[2].value == "+Y"

    app.segmented_control[2].set_value("All")
    app.run()
    assert_clean(app, "Over time / All panels")
    assert markdown_has(app, "Voltage of all panels")
    assert len(app.segmented_control) >= 4
    app.segmented_control[3].set_value("Current")
    app.run()
    assert_clean(app, "Over time / All panels / Current")
    assert markdown_has(app, "Current of all panels")

    app.segmented_control[0].set_value("Anomalies")
    app.run()
    assert_clean(app, "Anomalies")
    assert markdown_has(app, "Readings with an anomaly average")
    assert markdown_has(app, "How the readings are spread")

    app.segmented_control[0].set_value("Sessions")
    app.run()
    assert_clean(app, "Sessions")
    assert markdown_has(app, "All three sessions show the same problem")
    assert markdown_has(app, "Panel +Y in numbers")

    app.segmented_control[0].set_value("Incidents")
    app.run()
    assert_clean(app, "Incidents")
    assert markdown_has(app, "Incident worklist")

    print("PASS: dashboard user story")


if __name__ == "__main__":
    main()
