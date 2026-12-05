"""Building load schedule: connected load, maximum demand, supply sizing.

Connected load = everything added up as if it all ran at full power.
Maximum demand = what realistically runs at the same time. Each load's
kW is multiplied by a demand factor (0-1). Real and reactive power are
added separately, then combined, because loads have different PFs.
"""
import math
from dataclasses import dataclass

from eetoolkit.breakers import select_breaker
from eetoolkit.data import TRANSFORMER_KVA
from eetoolkit.power import SQRT3, reactive_power_kvar


@dataclass
class Load:
    name: str
    kw: float                     # rating of ONE unit
    quantity: int = 1
    pf: float = 0.9
    demand_factor: float = 1.0
    phases: int = 3
    length_m: float = 20          # cable run to this load
    grouped_circuits: int = 1     # circuits bunched with this cable

    def __post_init__(self):
        if self.kw <= 0:
            raise ValueError(f"{self.name}: kW must be positive")
        if self.quantity < 1:
            raise ValueError(f"{self.name}: quantity must be at least 1")
        if not 0 < self.pf <= 1:
            raise ValueError(f"{self.name}: power factor must be between 0 and 1")
        if not 0 < self.demand_factor <= 1:
            raise ValueError(f"{self.name}: demand factor must be between 0 and 1")
        if self.phases not in (1, 3):
            raise ValueError(f"{self.name}: phases must be 1 or 3")
        if self.length_m <= 0:
            raise ValueError(f"{self.name}: cable length must be positive")
        if self.grouped_circuits < 1:
            raise ValueError(f"{self.name}: grouped circuits must be at least 1")

    @property
    def total_kw(self) -> float:
        return self.kw * self.quantity


@dataclass
class Demand:
    kw: float
    kvar: float
    kva: float
    pf: float
    current_a: float


@dataclass
class SupplyRecommendation:
    main_breaker_a: int
    transformer_kva: int


def connected_load_kw(loads: list[Load]) -> float:
    return sum(load.total_kw for load in loads)


def maximum_demand(loads: list[Load], voltage: float) -> Demand:
    """Diversified demand of the whole building on a three-phase supply."""
    p = sum(l.total_kw * l.demand_factor for l in loads)
    q = sum(reactive_power_kvar(l.total_kw * l.demand_factor, l.pf) for l in loads)
    s = math.hypot(p, q)
    pf = p / s if s else 1.0
    current = s * 1000 / (SQRT3 * voltage)
    return Demand(p, q, s, pf, current)


def recommend_supply(demand: Demand, spare: float = 0.2) -> SupplyRecommendation:
    """Main breaker and transformer with spare capacity for future loads."""
    breaker = select_breaker(demand.current_a * (1 + spare))
    needed_kva = demand.kva * (1 + spare)
    for kva in TRANSFORMER_KVA:
        if kva >= needed_kva:
            return SupplyRecommendation(breaker, kva)
    raise ValueError(f"{needed_kva:.0f} kVA is above {TRANSFORMER_KVA[-1]} kVA")


# Column names used by the app's load schedule table.
COLUMNS = ["Load", "kW per unit", "Qty", "PF", "Demand factor", "Phases",
           "Cable length (m)", "Grouped circuits"]


def _blank(value) -> bool:
    # Empty table cells arrive as None or NaN (NaN is the only value != itself).
    return value is None or value != value or value == ""


def loads_from_rows(rows: list[dict]) -> list[Load]:
    """Turn the app's table rows into Load objects, skipping empty rows.

    Raises ValueError with the load's name if a value is missing or invalid.
    """
    loads = []
    for row in rows:
        if _blank(row.get("Load")) and _blank(row.get("kW per unit")):
            continue  # a fully empty row: ignore it
        name = "New load" if _blank(row.get("Load")) else str(row["Load"])
        for column in COLUMNS[1:]:
            if _blank(row.get(column)):
                raise ValueError(f"{name}: fill in {column}")
        try:
            loads.append(Load(
                name=name,
                kw=float(row["kW per unit"]),
                quantity=int(row["Qty"]),
                pf=float(row["PF"]),
                demand_factor=float(row["Demand factor"]),
                phases=int(row["Phases"]),
                length_m=float(row["Cable length (m)"]),
                grouped_circuits=int(row["Grouped circuits"]),
            ))
        except (TypeError, ValueError) as err:
            msg = str(err)
            raise ValueError(msg if msg.startswith(name) else f"{name}: {msg}") from None
    return loads
