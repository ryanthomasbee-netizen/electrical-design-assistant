"""Basic AC power calculations: current, the power triangle, PF correction.

Power triangle:
    P (kW)   real power      - does useful work
    Q (kVAR) reactive power  - builds magnetic fields in motors/transformers
    S (kVA)  apparent power  - what the supply must deliver, S = sqrt(P^2 + Q^2)
    PF = P / S = cos(phi)
"""
import math

SQRT3 = math.sqrt(3)


def _check_pf(pf: float) -> None:
    if not 0 < pf <= 1:
        raise ValueError(f"Power factor must be between 0 and 1, got {pf}")


def line_current(p_kw: float, voltage: float, pf: float, phases: int = 3) -> float:
    """Current drawn by a load, in amps.

    Three-phase: I = P / (sqrt(3) x V_line x PF)
    Single-phase: I = P / (V x PF)
    """
    _check_pf(pf)
    if phases == 3:
        return p_kw * 1000 / (SQRT3 * voltage * pf)
    if phases == 1:
        return p_kw * 1000 / (voltage * pf)
    raise ValueError(f"phases must be 1 or 3, got {phases}")


def apparent_power_kva(p_kw: float, pf: float) -> float:
    """S = P / PF"""
    _check_pf(pf)
    return p_kw / pf


def reactive_power_kvar(p_kw: float, pf: float) -> float:
    """Q = P x tan(phi), where phi = arccos(PF)"""
    _check_pf(pf)
    return p_kw * math.tan(math.acos(pf))


def capacitor_kvar(p_kw: float, pf_now: float, pf_target: float) -> float:
    """Capacitor size to raise PF: Qc = P x (tan(phi1) - tan(phi2)).

    Returns 0 if the power factor is already at or above the target.
    """
    _check_pf(pf_now)
    _check_pf(pf_target)
    if pf_now >= pf_target:
        return 0
    return p_kw * (math.tan(math.acos(pf_now)) - math.tan(math.acos(pf_target)))
