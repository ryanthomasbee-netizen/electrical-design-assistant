"""Engineering reference tables.

The current ratings and correction factors follow the typical values in
IEC 60364-5-52 for PVC-insulated (70 C) copper cables, installation
method C (clipped direct to a surface). They are good for learning and
early design. A real project must use the tables of the standard and
utility rules that apply (in Kuwait, the MEW regulations), checked by a
qualified engineer.
"""

# Resistivity at 20 C in ohm.mm2/m
RESISTIVITY = {
    "copper": 0.0175,
    "aluminium": 0.028,
}

CABLE_SIZES_MM2 = [1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240]

# Current rating (A) of copper PVC cable, method C, at 30 C, one circuit.
# Three-phase circuits have 3 loaded conductors, single-phase have 2.
COPPER_RATING_3PH = [17.5, 24, 32, 41, 57, 76, 96, 119, 144, 184, 223, 259, 299, 341, 403]
COPPER_RATING_1PH = [19.5, 27, 36, 46, 63, 85, 112, 138, 168, 213, 258, 299, 344, 392, 461]

# Aluminium carries roughly 78 % of the current of the same copper size.
# This is an approximation for the demo; real aluminium tables differ.
ALUMINIUM_RATING_RATIO = 0.78

# Ambient temperature correction for PVC cable in air (reference 30 C).
TEMPERATURE_FACTORS = {
    10: 1.22, 15: 1.17, 20: 1.12, 25: 1.06, 30: 1.00,
    35: 0.94, 40: 0.87, 45: 0.79, 50: 0.71, 55: 0.61, 60: 0.50,
}

# Correction for several circuits bunched together (in air, on a surface).
GROUPING_FACTORS = {
    1: 1.00, 2: 0.80, 3: 0.70, 4: 0.65, 5: 0.60, 6: 0.57,
    7: 0.54, 8: 0.52, 9: 0.50, 12: 0.45, 16: 0.41, 20: 0.38,
}

# Standard breaker ratings (A), MCB and MCCB ranges.
BREAKER_RATINGS_A = [6, 10, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160,
                     200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600]

# Standard distribution transformer sizes (kVA).
TRANSFORMER_KVA = [50, 100, 160, 200, 250, 315, 400, 500, 630, 800,
                   1000, 1250, 1600, 2000, 2500]
