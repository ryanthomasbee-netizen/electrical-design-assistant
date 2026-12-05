"""Tests for the building load schedule and maximum demand."""
import pytest

from eetoolkit.loads import Load, connected_load_kw, maximum_demand, recommend_supply


@pytest.fixture
def small_building():
    return [
        Load("Split AC units", kw=5, quantity=10, pf=0.85, demand_factor=1.0),
        Load("Lighting", kw=8, quantity=1, pf=0.95, demand_factor=0.9),
    ]


def test_connected_load_is_everything_switched_on(small_building):
    assert connected_load_kw(small_building) == 58


def test_maximum_demand_applies_demand_factors(small_building):
    md = maximum_demand(small_building, voltage=415)
    # P = 50 + 7.2 = 57.2 kW
    assert md.kw == pytest.approx(57.2)
    # Q = 50 tan(acos .85) + 7.2 tan(acos .95) = 30.99 + 2.37 = 33.35 kVAR
    assert md.kvar == pytest.approx(33.35, abs=0.01)
    # S = sqrt(57.2^2 + 33.35^2) = 66.21 kVA
    assert md.kva == pytest.approx(66.21, abs=0.01)
    assert md.pf == pytest.approx(0.864, abs=0.001)
    # I = 66,210 / (sqrt(3) x 415) = 92.1 A
    assert md.current_a == pytest.approx(92.1, abs=0.1)


def test_supply_recommendation_includes_spare_capacity(small_building):
    md = maximum_demand(small_building, voltage=415)
    rec = recommend_supply(md, spare=0.2)
    # 92.1 A x 1.2 = 110.5 A -> 125 A main breaker
    assert rec.main_breaker_a == 125
    # 66.2 kVA x 1.2 = 79.5 kVA -> 100 kVA standard transformer
    assert rec.transformer_kva == 100


def test_demand_factor_must_be_between_0_and_1():
    with pytest.raises(ValueError):
        Load("Bad", kw=1, quantity=1, pf=0.9, demand_factor=1.5)


def test_table_rows_become_loads():
    from eetoolkit.loads import loads_from_rows
    rows = [{"Load": "Pump", "kW per unit": 7.5, "Qty": 2, "PF": 0.85,
             "Demand factor": 0.8, "Phases": 3, "Cable length (m)": 40,
             "Grouped circuits": 2}]
    [load] = loads_from_rows(rows)
    assert load.name == "Pump" and load.total_kw == 15
    assert load.grouped_circuits == 2 and load.phases == 3


def test_blank_table_rows_are_skipped():
    from eetoolkit.loads import loads_from_rows
    rows = [{"Load": None, "kW per unit": None, "Qty": None, "PF": None,
             "Demand factor": None, "Phases": None, "Cable length (m)": None,
             "Grouped circuits": None}]
    assert loads_from_rows(rows) == []


def _row(**changes):
    row = {"Load": "Pump", "kW per unit": 7.5, "Qty": 2, "PF": 0.85,
           "Demand factor": 0.8, "Phases": 3, "Cable length (m)": 40,
           "Grouped circuits": 2}
    row.update(changes)
    return row


@pytest.mark.parametrize("blank", [None, float("nan")])
def test_half_filled_row_gives_a_clear_message_not_a_crash(blank):
    # A new row in the app table has a name and kW but empty other cells.
    from eetoolkit.loads import loads_from_rows
    with pytest.raises(ValueError, match="Pump: fill in Qty"):
        loads_from_rows([_row(Qty=blank)])


@pytest.mark.parametrize("field, value", [
    ("length_m", 0), ("length_m", -5), ("grouped_circuits", 0),
])
def test_cable_length_and_grouping_must_be_positive(field, value):
    with pytest.raises(ValueError):
        Load("Bad", kw=1, **{field: value})
