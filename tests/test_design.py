"""Tests for the whole-building design workflow."""
import pytest

from eetoolkit.design import DesignSettings, design_building
from eetoolkit.loads import Load


def test_each_circuit_is_sized_on_full_load_not_demand():
    # Demand factors are for the main supply only. A circuit cable must
    # carry its own load at full power: 6 x 5 kW at PF 0.85 = 30 kW -> 49.1 A.
    loads = [Load("AC units", kw=5, quantity=6, pf=0.85, demand_factor=0.5,
                  length_m=40)]
    result = design_building(loads, DesignSettings())
    circuit = result.circuits[0]
    assert circuit.design_current_a == pytest.approx(49.1, abs=0.1)
    assert circuit.breaker_a == 50


def test_single_phase_load_uses_phase_voltage():
    loads = [Load("Water heater", kw=3, pf=1.0, phases=1, length_m=15)]
    result = design_building(loads, DesignSettings())
    # 3000 / 240 = 12.5 A -> 16 A breaker
    assert result.circuits[0].design_current_a == pytest.approx(12.5)
    assert result.circuits[0].breaker_a == 16


def test_design_includes_supply_and_flags_failed_circuits():
    loads = [
        Load("Lighting", kw=4, pf=0.95, length_m=30),
        Load("Far pump", kw=150, pf=0.85, length_m=2000),  # nothing fits
    ]
    result = design_building(loads, DesignSettings())
    assert result.supply.main_breaker_a > 0
    assert [c.ok for c in result.circuits] == [True, False]
    assert result.problems == ["Far pump"]
