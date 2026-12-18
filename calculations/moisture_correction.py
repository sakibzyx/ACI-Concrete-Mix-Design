"""Modules 10 & 11 - moisture correction and added water (Sec. 4.7.8, 5.3.9.1, Eq. 5.3.9.1)."""
from calculations import units as U
from data import aci_tables as T


def batched_weight(w_ssd, absorption_pct, moisture_pct):
    """Eq. 5.3.9.1: W_batched = (1 + MC%/100) / (1 + A%/100) x W_SSD."""
    return (1 + moisture_pct / 100) / (1 + absorption_pct / 100) * w_ssd


def moisture_correction(fa_ssd, fa, ca_ssd, ca, design_water, adm_water, log):
    fa_wet = batched_weight(fa_ssd, fa.absorption_pct, fa.moisture_pct)
    ca_wet = batched_weight(ca_ssd, ca.absorption_pct, ca.moisture_pct)
    fa_free, ca_free = fa_wet - fa_ssd, ca_wet - ca_ssd
    free = fa_free + ca_free
    water_add = design_water - free - adm_water
    log.add("Aggregate moisture correction",
            "W_batched = (1 + MC/100)/(1 + A/100) x W_SSD;  free water = W_batched - W_SSD",
            f"FA: (1+{fa.moisture_pct:g}/100)/(1+{fa.absorption_pct:g}/100) x {U.num('conc', fa_ssd)};  "
            f"CA: (1+{ca.moisture_pct:g}/100)/(1+{ca.absorption_pct:g}/100) x {U.num('conc', ca_ssd)}",
            f"FA wet {U.num('conc', fa_wet)}, CA wet {U.num('conc', ca_wet)} {U.label('conc')}; free water "
            f"FA {U.num('conc', fa_free)}, CA {U.num('conc', ca_free)}", T.ref("S5.3.9.1"))
    log.add("Water to be added at the mixer", "W_added = W_design - (free water on FA + CA) - (water in admixture)",
            f"{U.num('conc', design_water)} - ({U.num('conc', fa_free)} + {U.num('conc', ca_free)}) - "
            f"{U.num('conc', adm_water)}",
            f"W_added = {U.fmt('conc', water_add)}", T.ref("S4.7.8"))
    if water_add < 0:
        log.warn("Aggregate free water exceeds the design mixing water - check moisture contents.")
    log.note("Moisture adjustments are batching corrections, not design changes (Sec. 4.7.8); "
             "design totals are unchanged.")
    return dict(fa_ssd=fa_ssd, fa_wet=fa_wet, fa_free=fa_free, ca_ssd=ca_ssd, ca_wet=ca_wet,
                ca_free=ca_free, free_total=free, adm_water=adm_water, design_water=design_water,
                water_to_add=water_add)
