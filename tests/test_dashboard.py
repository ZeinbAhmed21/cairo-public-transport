from pathlib import Path

from streamlit.testing.v1 import AppTest


APP = str(Path(__file__).resolve().parents[1] / "dashboard" / "app.py")


def assert_healthy(at):
    assert not at.exception
    assert not at.error


def test_dashboard_pages_and_filters():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert_healthy(at)
    pages = at.sidebar.radio[0].options
    assert len(pages) == 8
    for page in pages:
        at.sidebar.radio[0].set_value(page).run()
        assert_healthy(at)
        assert at.get("download_button") or at.get("plotly_chart")

    at.sidebar.radio[0].set_value("Figures").run()
    assert_healthy(at)
    assert len(at.get("image")) == 6
    assert len(at.get("download_button")) == 6

    at.sidebar.radio[0].set_value("Validation").run()
    assert_healthy(at)
    flagged = [frame.value for frame in at.dataframe if "check" in getattr(frame.value, "columns", [])]
    assert any((frame["status"] != "PASS").any() for frame in flagged)

    at.sidebar.radio[0].set_value("Network map").run()
    full_count = len(at.dataframe[0].value)
    at.multiselect(key="map-modes").set_value(["Bus"]).run()
    assert_healthy(at)
    assert 0 < len(at.dataframe[0].value) < full_count
    assert set(at.dataframe[0].value.transport_mode) == {"Bus"}
    at.text_input(key="map-query").set_value("nonexistentkey987").run()
    assert_healthy(at)
    assert "No stations match" in at.info[0].value
    at.button[0].click().run()
    assert_healthy(at)
    assert len(at.dataframe[0].value) == full_count
    assert at.text_input(key="map-query").value == ""

    at.sidebar.radio[0].set_value("Data explorer").run()
    at.text_input(key="explorer-query").set_value("norecord987").run()
    assert_healthy(at)
    assert "No records match these filters." in at.info[0].value

    at.button[0].click().run()
    assert_healthy(at)
    assert at.text_input(key="explorer-query").value == ""
    assert len(at.dataframe[0].value) == full_count
