"""Tests for cable resistance, voltage drop, derating and circuit sizing."""
import pytest

from eetoolkit.cables import (
    cable_resistance,
    voltage_drop,
    temperature_factor,
    grouping_factor,
    size_circuit,
)
from eetoolkit.breakers import select_breaker


# ---- resistance and voltage drop -------------------------------------------

def test_copper_resistance_from_rho_l_over_a():
    # R = 0.0175 x 100 / 25 = 0.07 ohm
    assert cable_resistance(100, 25, "copper") == pytest.approx(0.07)


def test_aluminium_has_higher_resistance_than_copper():
    assert cable_resistance(100, 25, "aluminium") > cable_resistance(100, 25, "copper")


def test_three_phase_voltage_drop_uses_root3():
    # sqrt(3) x 81.8 x 0.07 = 9.92 V
    assert voltage_drop(81.8, 100, 25, "copper", phases=3) == pytest.approx(9.92, abs=0.01)


def test_single_phase_voltage_drop_counts_out_and_back():
    # 2 x 20 x (0.0175 x 30 / 2.5) = 8.4 V
    assert voltage_drop(20, 30, 2.5, "copper", phases=1) == pytest.approx(8.4, abs=0.01)


# ---- derating ----------------------------------------------------------------

@pytest.mark.parametrize("ambient, factor", [(30, 1.00), (40, 0.87), (50, 0.71)])
def test_temperature_factor_table_values(ambient, factor):
    assert temperature_factor(ambient) == factor


def test_temperature_between_table_rows_uses_hotter_row():
    # 42 C is not in the table; use 45 C (0.79) to stay on the safe side
    assert temperature_factor(42) == 0.79


def test_temperature_above_table_is_rejected():
    with pytest.raises(ValueError):
        temperature_factor(65)


@pytest.mark.parametrize("circuits, factor", [(1, 1.00), (3, 0.70), (6, 0.57)])
def test_grouping_factor_table_values(circuits, factor):
    assert grouping_factor(circuits) == factor


def test_grouping_between_table_rows_uses_larger_group():
    # 10 circuits is not in the table; use 12 (0.45)
    assert grouping_factor(10) == 0.45


# ---- breakers ----------------------------------------------------------------

@pytest.mark.parametrize("current, breaker", [(81.8, 100), (41.7, 50), (16, 16), (5, 6)])
def test_breaker_is_next_standard_size_up(current, breaker):
    assert select_breaker(current) == breaker


def test_current_beyond_largest_breaker_is_rejected():
    with pytest.raises(ValueError):
        select_breaker(5000)


# ---- full circuit sizing -----------------------------------------------------

def test_breaker_rule_can_push_cable_up_a_size():
    # Ib = 81.8 A -> 100 A breaker. 25 mm2 is rated 96 A < 100 A, so the
    # cable must go up to 35 mm2 even though voltage drop would allow 25.
    r = size_circuit(81.8, 100, phases=3, voltage=415, material="copper",
                     ambient_c=30, grouped_circuits=1, max_drop_pct=3)
    assert r.breaker_a == 100
    assert r.cable_mm2 == 35
    assert r.limited_by == "current"
    assert r.voltage_drop_pct == pytest.approx(1.71, abs=0.01)


def test_hot_ambient_and_grouping_need_a_much_bigger_cable():
    # 50 C and 3 grouped circuits: 0.71 x 0.70 = 0.497 of the table rating.
    # Need 100 A after derating -> table rating >= 201 A -> 95 mm2 (223 A).
    r = size_circuit(81.8, 100, phases=3, voltage=415, material="copper",
                     ambient_c=50, grouped_circuits=3, max_drop_pct=3)
    assert r.cable_mm2 == 95
    assert r.cable_rating_a == pytest.approx(110.8, abs=0.1)


def test_long_run_is_sized_by_voltage_drop():
    # 20 A over 300 m: current alone allows 2.5 mm2, but the drop limit
    # forces 16 mm2 (2.74 %).
    r = size_circuit(20, 300, phases=3, voltage=415, material="copper",
                     ambient_c=30, grouped_circuits=1, max_drop_pct=3)
    assert r.cable_mm2 == 16
    assert r.limited_by == "voltage drop"
    assert r.voltage_drop_pct == pytest.approx(2.74, abs=0.01)


def test_no_standard_cable_fits_is_reported_not_crashed():
    r = size_circuit(350, 2000, phases=3, voltage=415, material="copper",
                     ambient_c=30, grouped_circuits=1, max_drop_pct=3)
    assert r.cable_mm2 is None
    assert not r.ok
