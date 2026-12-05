"""Whole-building design: from a load schedule to supply, breakers and cables.

This is the one function the app calls. Keeping the workflow here (not in
the user interface) means it can be tested like every other calculation.
"""
from dataclasses import dataclass, field, replace

from eetoolkit.cables import CircuitResult, size_circuit
from eetoolkit.loads import (
    Demand,
    Load,
    SupplyRecommendation,
    connected_load_kw,
    maximum_demand,
    recommend_supply,
)
from eetoolkit.power import line_current


@dataclass
class DesignSettings:
    line_voltage: float = 415      # three-phase, line to line
    phase_voltage: float = 240     # single-phase, line to neutral
    ambient_c: float = 50          # Kuwait summer design temperature
    material: str = "copper"
    max_drop_pct: float = 3.0
    spare: float = 0.2             # 20 % spare capacity on the main supply


@dataclass
class BuildingDesign:
    connected_kw: float
    demand: Demand
    supply: SupplyRecommendation
    circuits: list[CircuitResult] = field(default_factory=list)

    @property
    def problems(self) -> list[str]:
        """Names of loads for which no standard cable works."""
        return [c.name for c in self.circuits if not c.ok]


def design_building(loads: list[Load], settings: DesignSettings) -> BuildingDesign:
    demand = maximum_demand(loads, settings.line_voltage)
    supply = recommend_supply(demand, settings.spare)

    circuits = []
    for load in loads:
        voltage = settings.line_voltage if load.phases == 3 else settings.phase_voltage
        # Circuit cables carry their own load at full power (no demand factor).
        ib = line_current(load.total_kw, voltage, load.pf, load.phases)
        result = size_circuit(
            ib, load.length_m,
            phases=load.phases, voltage=voltage, material=settings.material,
            ambient_c=settings.ambient_c, grouped_circuits=load.grouped_circuits,
            max_drop_pct=settings.max_drop_pct,
        )
        circuits.append(replace(result, name=load.name))

    return BuildingDesign(connected_load_kw(loads), demand, supply, circuits)
