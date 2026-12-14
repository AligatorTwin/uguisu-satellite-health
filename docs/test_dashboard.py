"""Regression test for the dashboard user story."""

import os
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
os.environ["UGUISU_DB"] = str(ROOT / "uguisu.db")


def metric(app, label):
    for item in app.metric:
        if item.label == label:
            return item.value
    raise AssertionError(f"metric not found: {label}")


def check(app, flagged, groups, incidents):
    assert not app.exception, app.exception
    assert metric(app, "Type 2 flagged") == str(flagged)
    assert metric(app, "Flagged groups") == str(groups)
    assert metric(app, "Open incidents") == str(incidents)


def main():
    app = AppTest.from_file(str(ROOT / "dashboard_app.py"), default_timeout=60).run()
    assert app.title[0].value == "UGUISU satellite health"
    check(app, 553, 4, 4)

    app.selectbox[0].select("2021-04-10")
    app.selectbox[1].select("+Y")
    app.run()
    check(app, 598, 6, 6)

    print("PASS: dashboard user story")


if __name__ == "__main__":
    main()
