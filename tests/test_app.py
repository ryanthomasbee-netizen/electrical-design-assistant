"""Tests that run the Streamlit app itself (no browser needed)."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import eetoolkit.design

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def run_app():
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    return at


def metric_labels(at):
    return [m.label for m in at.metric]


def test_app_runs_with_sample_building_without_errors():
    at = run_app()
    assert not at.exception
    assert not at.error
    labels = metric_labels(at)
    assert "Maximum demand" in labels and "Main breaker" in labels


def test_changing_settings_reruns_cleanly():
    at = run_app()
    at.selectbox[0].set_value("aluminium").run()
    at.slider[0].set_value(30).run()
    assert not at.exception
    assert not at.error


def test_other_tabs_still_show_when_design_inputs_are_invalid(monkeypatch):
    # A bad value in the load schedule must only affect the design tab,
    # not hide the quick calculators and the explanation.
    def broken(*args, **kwargs):
        raise ValueError("Pump: power factor must be between 0 and 1")

    monkeypatch.setattr(eetoolkit.design, "design_building", broken)
    at = run_app()
    assert not at.exception
    assert any("power factor" in e.value for e in at.error)
    labels = metric_labels(at)
    assert "Current" in labels and "Capacitor bank needed" in labels
    assert any("Maximum demand" in m.value for m in at.markdown)
