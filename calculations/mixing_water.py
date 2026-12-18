"""Module 3 - mixing water (Sec. 5.3.3, Table 5.3.3, Table 5.3.3.1)."""
from calculations import units as U
from data import aci_tables as T
from models import DesignError


def slump_in_from_mm(slump_mm):
    """mm -> in., rounded to the nearest 1/4 in. (slump is reported to 1/4 in., Sec. 4.2)."""
    return round(U.mm_to_in(slump_mm) * 4) / 4


def lookup_by_slump(values, slump_in):
    bands = T.SLUMP_BANDS_IN
    if slump_in < bands[0][0] or slump_in > bands[-1][1]:
        raise DesignError([f"Slump {slump_in} in. is outside Table 5.3.3 (1 to 7 in.). "
                           "Slumps above 7 in. require a water-reducing admixture - follow the manufacturer."])
    for (lo, hi), v in zip(bands, values):
        if lo <= slump_in <= hi:
            return v, False
    for i in range(len(bands) - 1):
        hi, lo2 = bands[i][1], bands[i + 1][0]
        if hi < slump_in < lo2:
            return values[i] + (values[i + 1] - values[i]) * (slump_in - hi) / (lo2 - hi), True


def build_adjustments(ca_rounded, fa_manufactured, fly_ash_pct, slag_pct, silica_fume_pct, adm, temp_c, log):
    A, adj = T.WATER_ADJ, []
    if ca_rounded:
        adj.append(A["rounded_aggregate"])
    if fa_manufactured:
        adj.append(A["manufactured_sand"])
    if fly_ash_pct > 0:
        adj.append(A["fly_ash_per_10pct"] * fly_ash_pct / 10)
    if slag_pct > 0:
        adj.append(A["slag_per_10pct"] * slag_pct / 10)
        log.warn("Slag water reduction follows Table 5.3.3.1 (-5 % per 10 % slag, linear). Sec. 7.3.2 says "
                 "'up to 5 %' overall - a much smaller value. Confirm by trial batch.")
    if silica_fume_pct > 0:
        log.warn("Silica fume usually INCREASES water demand (Sec. 7.3.3) but the guide gives no numeric "
                 "adjustment; none applied. Use an HRWRA / trial batch.")
    if adm.water_basis == "table_wra":
        adj.append(A["wra"])
    elif adm.water_basis == "table_hrwra":
        adj.append(A["hrwra"])
    elif adm.water_basis == "user":
        adj.append(-adm.water_reduction_pct)
    if temp_c is not None:
        tf, (lo, hi) = temp_c * 9 / 5 + 32, T.TEMP_BASE_F
        if tf > hi:
            adj.append(A["temp_per_10F"] * (tf - hi) / 10)
        elif tf < lo:
            adj.append(-A["temp_per_10F"] * (lo - tf) / 10)
        log.note(f"Concrete temperature {tf:.0f} F: Table 5.3.3.1 gives +/-2 % per 10 F outside the 68-77 F "
                 "laboratory range (applied linearly from the range limits).")
    if fly_ash_pct > 0 or slag_pct > 0:
        log.note("Table 5.3.3.1 adjustments assume 3-4 in. slump, 20-25 C, natural sand FM 2.75.")
    return adj


def estimate_mixing_water(slump_mm, nmas_mm, air_entrained, adjustments, log):
    slump_in = slump_in_from_mm(slump_mm)
    key = "ae" if air_entrained else "non_ae"
    base_lb, interp = lookup_by_slump(T.WATER_LB_YD3[key][nmas_mm], slump_in)
    base = U.lbyd3_to_kgm3(base_lb)
    total_pct = sum(adjustments)
    if total_pct <= -50:
        raise DesignError(["Combined water reductions reach 50 % or more - outside the guide's intent."])
    water = base * (1 + total_pct / 100)
    log.add("Mixing water - Table 5.3.3 base value",
            "Table 5.3.3 lookup (" + ("air-entrained" if air_entrained else "non-air-entrained") + ")",
            f"slump {U.fmt('length', slump_mm)} = {slump_in:.2f} in., NMAS {T.SIZE_LABEL_IN[nmas_mm]} in. -> "
            f"{base_lb:.1f} lb/yd3" + (" (interpolated between slump bands)" if interp else ""),
            f"W0 = {U.fmt('conc', base)}", T.ref("T5.3.3"))
    sub = " ".join(f"{p:+.1f}%" for p in adjustments) or "no adjustments"
    log.add("Mixing water - adjustments", "W = W0 x (1 + sum of Table 5.3.3.1 percentages / 100)",
            f"{U.num('conc', base)} x (1 + ({total_pct:+.1f})/100)  [{sub}]",
            f"W = {U.fmt('conc', water)}", T.ref("T5.3.3.1"))
    if interp:
        log.warn("Slump fell between Table 5.3.3 bands (2-3 or 4-5 in.); the guide lists no value there, "
                 "water was linearly interpolated between band edges.")
    if nmas_mm >= 50:
        log.note("Slump values for 2 in. and 3 in. aggregate are for wet-screened samples (Table 5.3.3 note).")
    log.note("Sec. 5.3.3.1: withhold ~10 % of mixing water in the first trial batch and add to reach slump.")
    log.note("Water in liquid admixtures is NOT deducted; count it if it changes w/cm by >= 0.01 "
             "(Sec. 5.3.3.1, ASTM C94/C1602).")
    return slump_in, water
