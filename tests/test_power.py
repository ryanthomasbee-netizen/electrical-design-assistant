"""Tests for basic power calculations.

Expected values are worked by hand (see README "Theory") so a wrong
formula in the code shows up as a failing test.
"""
import pytest

from eetoolkit.power import (
    line_current,
    apparent_power_kva,
    reactive_power_kvar,
    capacitor_kvar,
)


def test_three_phase_current_matches_hand_calculation():
    # I = 50,000 / (sqrt(3) x 415 x 0.85) = 81.8 A
    assert line_current(50, 415, 0.85, phases=3) == pytest.approx(81.84, abs=0.01)


def test_single_phase_current_matches_hand_calculation():
    # I = 10,000 / (240 x 1.0) = 41.67 A
    assert line_current(10, 240, 1.0, phases=1) == pytest.approx(41.67, abs=0.01)


def test_apparent_power_is_real_power_over_pf():
    assert apparent_power_kva(100, 0.75) == pytest.approx(133.33, abs=0.01)


def test_reactive_power_completes_the_power_triangle():
    # S = 100/0.8 = 125 kVA, Q = sqrt(125^2 - 100^2) = 75 kVAR
    assert reactive_power_kvar(100, 0.8) == pytest.approx(75.0, abs=0.01)


def test_capacitor_kvar_for_pf_correction():
    # 100 kW from PF 0.75 to 0.95: 100 x (0.8819 - 0.3287) = 55.3 kVAR
    assert capacitor_kvar(100, 0.75, 0.95) == pytest.approx(55.3, abs=0.1)


def test_no_capacitor_needed_when_already_above_target():
    assert capacitor_kvar(100, 0.98, 0.95) == 0


@pytest.mark.parametrize("bad_pf", [0, -0.5, 1.2])
def test_invalid_power_factor_is_rejected(bad_pf):
    with pytest.raises(ValueError):
        line_current(10, 415, bad_pf, phases=3)


def test_invalid_phase_count_is_rejected():
    with pytest.raises(ValueError):
        line_current(10, 415, 0.9, phases=2)
