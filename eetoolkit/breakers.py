"""Protective device (breaker) selection."""
from eetoolkit.data import BREAKER_RATINGS_A


def select_breaker(design_current_a: float) -> int:
    """Smallest standard breaker rating In with In >= Ib (design current)."""
    for rating in BREAKER_RATINGS_A:
        if rating >= design_current_a:
            return rating
    raise ValueError(
        f"{design_current_a:.0f} A is above the largest standard breaker "
        f"({BREAKER_RATINGS_A[-1]} A); split the load across circuits"
    )
