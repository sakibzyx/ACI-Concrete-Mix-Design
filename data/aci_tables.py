"""ACI PRC-211.1-22 tables.

Page numbers are the PRINTED page numbers of the guide.
"""

REFERENCES = {
    "S4.7.1": ("Sec. 4.7.1 - w/cm selection (lowest of specified / exposure / strength)", "8"),
    "S4.7.4": ("Sec. 4.7.4 - w/cm from required strength", "10"),
    "T4.7.4.1": ("Table 4.7.4.1 - f'cr when no standard-deviation data", "10"),
    "T4.7.4.3": ("Table 4.7.4.3 - k-factor for fewer than 30 tests", "10"),
    "T4.7.4.4": ("Table 4.7.4.4 - f'cr when standard deviation is available", "10"),
    "T4.7.3a": ("Table 4.7.3a - Exposure Category S (sulfate)", "8"),
    "T4.7.3b": ("Table 4.7.3b - Exposure Category F (freezing and thawing)", "9"),
    "T4.7.3c": ("Table 4.7.3c - Exposure Category W (water contact)", "9"),
    "T4.7.3d": ("Table 4.7.3d - Exposure Category C (corrosion protection)", "9"),
    "T4.7.3.1": ("Table 4.7.3.1 - Total air content, freezing and thawing", "9"),
    "S4.7.7": ("Sec. 4.7.7 - Absolute volume method", "11-12"),
    "S4.7.8": ("Sec. 4.7.8 - Moisture adjustments (Eq. 4.7.8.1 - 4.7.8.8)", "12"),
    "T5.3.3": ("Table 5.3.3 - Approximate mixing water and air content", "15"),
    "T5.3.3.1": ("Table 5.3.3.1 - Adjustments to estimated water content", "15"),
    "T5.3.4": ("Table 5.3.4 - w/cm vs. compressive strength", "16"),
    "S5.3.5": ("Sec. 5.3.5 - Cementitious materials content", "16"),
    "T5.3.6": ("Table 5.3.6 - Bulk volume of coarse aggregate", "16"),
    "S5.3.7": ("Sec. 5.3.7 - Fine aggregate content", "16"),
    "S5.3.8": ("Sec. 5.3.8 / Table 5.3.8 - Design weight summary", "16"),
    "S5.3.9.1": ("Sec. 5.3.9.1 / Eq. 5.3.9.1 - Moisture adjustments", "17"),
    "S7.4": ("Sec. 7.4 - Mixture proportioning with SCMs", "20"),
    "S4.7.4.5": ("Sec. 4.7.4.5 - w/cm through water-cement ratio curves", "10"),
    "S5.3.10": ("Sec. 5.3.10 - Post-trial batch adjustments", "17"),
    "S4.7.9": ("Sec. 4.7.9 - Concrete yield, Eq. 4.7.9.2", "13"),
    "S9.5": ("Sec. 9.5 - Example 4, mixture proportioning using target paste volume", "27-28"),
    "SB3": ("Sec. B.3 - High-density concrete: adjustment in anticipation of drying", "33"),
    "S5.3.3.1": ("Sec. 5.3.3.1 - Water in liquid admixtures counted as mixing water", "14-15"),
    "S6.3": ("Sec. 6.3 - Water-reducing admixtures", "18"),
}


def ref(key):
    title, page = REFERENCES[key]
    return f"ACI PRC-211.1-22 {title}, p. {page}"


# ---------------------------------------------------------------- aggregate sizes
SIZE_KEYS = (9.5, 12.5, 19.0, 25.0, 37.5, 50.0, 75.0)           # mm
SIZE_LABEL_IN = {9.5: "3/8", 12.5: "1/2", 19.0: "3/4", 25.0: "1",
                 37.5: "1-1/2", 50.0: "2", 75.0: "3"}


def canonical_size(mm, tol=0.01):
    for k in SIZE_KEYS:
        if abs(mm - k) <= tol:
            return k
    return None


# ---------------------------------------------------------------- Table 5.3.1 / 5.3.3
# Slump bands in inches (Table 5.3.3 row headings). Columns of each tuple follow these bands.
SLUMP_BANDS_IN = ((1, 2), (3, 4), (5, 6), (6, 7))

# Mixing water, lb/yd3, per nominal maximum size: bands (1-2, 3-4, 5-6, 6-7 in.)
WATER_LB_YD3 = {
    "non_ae": {9.5: (350, 385, 400, 410), 12.5: (335, 365, 375, 385), 19.0: (315, 340, 350, 360),
               25.0: (300, 325, 330, 340), 37.5: (275, 300, 305, 315), 50.0: (260, 285, 290, 300),
               75.0: (220, 245, 255, 270)},
    "ae":     {9.5: (305, 340, 355, 365), 12.5: (295, 325, 335, 345), 19.0: (280, 305, 315, 325),
               25.0: (270, 295, 300, 310), 37.5: (250, 275, 280, 290), 50.0: (240, 265, 270, 280),
               75.0: (205, 225, 240, 260)},
}
# Approximate entrapped air in non-air-entrained concrete, % (Table 5.3.3)
ENTRAPPED_AIR_PCT = {9.5: 3.0, 12.5: 2.5, 19.0: 2.0, 25.0: 1.5, 37.5: 1.0, 50.0: 0.5, 75.0: 0.3}
# Required total air, % (Table 5.3.3 lower rows = Table 4.7.3.1)
AIR_F1 = {9.5: 6.0, 12.5: 5.5, 19.0: 5.0, 25.0: 4.5, 37.5: 4.5, 50.0: 4.0, 75.0: 3.5}
AIR_F2_F3 = {9.5: 7.5, 12.5: 7.0, 19.0: 6.0, 25.0: 6.0, 37.5: 5.5, 50.0: 5.0, 75.0: 4.5}
AIR_REDUCTION_HIGH_STRENGTH_PCT = 1.0     # Table 4.7.3.1 footnote (f'c >= 5000 psi)
AIR_REDUCTION_MIN_FC_PSI = 5000

# ---------------------------------------------------------------- Table 5.3.3.1 (percent change of water)
WATER_ADJ = {
    "rounded_aggregate": -8.0,
    "wra": -5.0,
    "hrwra": -12.0,
    "fly_ash_per_10pct": -3.0,
    "slag_per_10pct": -5.0,
    "manufactured_sand": +5.0,
    "temp_per_10F": 2.0,            # +2 % per 10 F increase, -2 % per 10 F decrease
}
TEMP_BASE_F = (68, 77)              # standard laboratory temperature range of Table 5.3.3.1
PAVEMENT_COARSE_FACTOR = 1.10       # Table 5.3.6 footnote: "increased by approximately 10 %" (less workable concrete)
# Sec. 5.3.10.1 / 5.3.10.2 trial-batch water corrections (lb/yd3)
SLUMP_WATER_LB_PER_IN = 10.0
AIR_WATER_LB_PER_PCT = 5.0
# Appendix B.3: fresh density is normally 8 to 10 lb/ft3 higher than oven-dry density
DENSITY_LOSS_LB_FT3 = (8.0, 10.0)
# Sec. 4.7.9.3: practical yield tolerance
YIELD_TOLERANCE = (0.98, 1.02)

# ---------------------------------------------------------------- Table 5.3.4  (psi, non-AE, AE)
WCM_TABLE = (
    (2000, 0.82, 0.74),
    (3000, 0.68, 0.59),
    (4000, 0.57, 0.48),
    (5000, 0.48, 0.40),
    (6000, 0.41, 0.33),
    (7000, 0.34, None),      # printed as "<0.33" for air-entrained: not a usable number
)

# ---------------------------------------------------------------- Table 5.3.6
BULK_FM_POINTS = (2.40, 2.60, 2.80, 3.00)
BULK_VOL_CA = {
    9.5: (0.50, 0.48, 0.46, 0.44), 12.5: (0.59, 0.57, 0.55, 0.53), 19.0: (0.66, 0.64, 0.62, 0.60),
    25.0: (0.71, 0.69, 0.67, 0.65), 37.5: (0.75, 0.73, 0.71, 0.69), 50.0: (0.78, 0.76, 0.74, 0.72),
    75.0: (0.82, 0.80, 0.78, 0.76),
}

# ---------------------------------------------------------------- Tables 4.7.4.1 / 4.7.4.3 / 4.7.4.4
K_FACTORS = ((15, 1.16), (20, 1.08), (25, 1.03), (30, 1.00))

# ---------------------------------------------------------------- Exposure tables (max w/cm, min f'c psi)
SULFATE = {   # Table 4.7.3a
    "S0":   (None, 2500), "S1": (0.50, 4000), "S2": (0.45, 4500),
    "S3-1": (0.45, 4500), "S3-2": (0.40, 5000),
}
FREEZE = {    # Table 4.7.3b
    "F0": (None, 2500), "F1": (0.55, 3500), "F2": (0.45, 4500),
    "F3": (0.40, 5000), "F3P": (0.45, 4500),   # F3P = F3 plain concrete
}
WATER_CLASS = {"W0": (None, 2500), "W1": (None, 2500), "W2": (0.50, 4000)}   # Table 4.7.3c
# Table 4.7.3d: (max w/cm, min f'c psi, Cl- % non-prestressed, Cl- % prestressed)
CORROSION = {"C0": (None, 2500, 1.00, 0.06), "C1": (None, 2500, 0.30, 0.06),
             "C2": (0.40, 5000, 0.15, 0.06)}

# Table 4.7.3.2: SCM limits, % of total cementitious material (Exposure Class F3)
F3_SCM_LIMITS = {"fly_ash": 25.0, "slag": 50.0, "silica_fume": 10.0,
                 "fly_ash+slag+silica_fume": 50.0, "fly_ash+silica_fume": 35.0}

# Sec. 4.7.6 (p. 11): typical SCM ranges, % of total cementitious material (structural concrete)
SCM_TYPICAL = {"fly_ash_F": (15, 25), "fly_ash_C": (15, 35), "slag": (25, 70), "silica_fume": (5, 10)}
