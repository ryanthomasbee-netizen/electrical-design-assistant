"""Cable resistance, voltage drop, derating and circuit sizing.

Sizing rule used here (the standard approach):
    1. Ib  = design current of the load
    2. In  = breaker rating, the next standard size with In >= Ib
    3. Iz  = cable rating after derating = table rating x Ca x Cg
       The cable must satisfy Iz >= In, so the breaker protects it.
    4. Voltage drop at Ib must stay within the limit (e.g. 3 %).
The smallest standard size that passes both checks is chosen.
"""
from dataclasses import dataclass
from typing import Optional

from eetoolkit.breakers import select_breaker
from eetoolkit.data import (
    ALUMINIUM_RATING_RATIO,
    CABLE_SIZES_MM2,
    COPPER_RATING_1PH,
    COPPER_RATING_3PH,
    GROUPING_FACTORS,
    RESISTIVITY,
    TEMPERATURE_FACTORS,
)
from eetoolkit.power import SQRT3


def cable_resistance(length_m: float, size_mm2: float, material: str) -> float:
    """Resistance of ONE conductor: R = rho x L / A (ohms)."""
    if material not in RESISTIVITY:
        raise ValueError(f"material must be one of {list(RESISTIVITY)}")
    return RESISTIVITY[material] * length_m / size_mm2


def voltage_drop(current_a: float, length_m: float, size_mm2: float,
                 material: str, phases: int = 3) -> float:
    """Voltage drop in volts (resistance only).

    Three-phase: sqrt(3) x I x R   (balanced, no return current)
    Single-phase: 2 x I x R        (current goes out and comes back)
    """
    r = cable_resistance(length_m, size_mm2, material)
    if phases == 3:
        return SQRT3 * current_a * r
    if phases == 1:
        return 2 * current_a * r
    raise ValueError(f"phases must be 1 or 3, got {phases}")


def _lookup_next(table: dict, key: float, what: str) -> float:
    """Table value for key, rounding UP to the next row (the safe side)."""
    for k in sorted(table):
        if key <= k:
            return table[k]
    raise ValueError(f"{what} {key} is beyond the table (max {max(table)})")


def temperature_factor(ambient_c: float) -> float:
    """Ambient temperature correction factor Ca."""
    return _lookup_next(TEMPERATURE_FACTORS, ambient_c, "Ambient temperature")


def grouping_factor(circuits: int) -> float:
    """Grouping correction factor Cg for bunched circuits."""
    return _lookup_next(GROUPING_FACTORS, circuits, "Number of grouped circuits")


def table_rating(index: int, material: str, phases: int) -> float:
    """Current rating of a cable size at 30 C, before derating."""
    base = (COPPER_RATING_3PH if phases == 3 else COPPER_RATING_1PH)[index]
    return base * ALUMINIUM_RATING_RATIO if material == "aluminium" else base


@dataclass
class CircuitResult:
    design_current_a: float          # Ib
    breaker_a: int                   # In
    cable_mm2: Optional[float]       # chosen size, None if nothing fits
    cable_rating_a: Optional[float]  # Iz after derating
    voltage_drop_v: Optional[float]
    voltage_drop_pct: Optional[float]
    limited_by: Optional[str]        # "current" or "voltage drop"
    name: str = ""                   # which load this circuit feeds

    @property
    def ok(self) -> bool:
        return self.cable_mm2 is not None


def size_circuit(design_current_a: float, length_m: float, *, phases: int,
                 voltage: float, material: str, ambient_c: float,
                 grouped_circuits: int, max_drop_pct: float) -> CircuitResult:
    """Choose breaker and smallest cable that passes current and drop checks."""
    breaker = select_breaker(design_current_a)
    derate = temperature_factor(ambient_c) * grouping_factor(grouped_circuits)

    smallest_for_current = None
    for i, size in enumerate(CABLE_SIZES_MM2):
        iz = table_rating(i, material, phases) * derate
        if iz < breaker:
            continue
        if smallest_for_current is None:
            smallest_for_current = size
        vd = voltage_drop(design_current_a, length_m, size, material, phases)
        pct = vd / voltage * 100
        if pct <= max_drop_pct:
            limited = "current" if size == smallest_for_current else "voltage drop"
            return CircuitResult(design_current_a, breaker, size, round(iz, 1),
                                 vd, pct, limited)

    return CircuitResult(design_current_a, breaker, None, None, None, None, None)
