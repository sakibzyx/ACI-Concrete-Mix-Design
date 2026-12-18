"""Modules 5 & 6 - cementitious content and individual quantities (Sec. 5.3.5, 7.4)."""
from calculations import units as U
from data import aci_tables as T


def cementitious_content(water, wcm, min_cm, log):
    cm_wcm = water / wcm
    cm = max(cm_wcm, min_cm)
    actual = water / cm
    log.add("Cementitious content", "cm = W / (w/cm); larger of this and any specified minimum",
            f"{U.num('conc', water)} / {wcm:.2f} = {U.fmt('conc', cm_wcm)}; minimum specified = {U.fmt('conc', min_cm)}",
            f"cm = {U.fmt('conc', cm)}, actual w/cm = {actual:.3f}", T.ref("S5.3.5"))
    if min_cm > cm_wcm:
        log.warn("Minimum cementitious content governs, so actual w/cm is below the selected value.")
    return cm, actual


def split_cementitious(cm, fa_pct, slag_pct, sf_pct, fly_ash_class, log):
    fa, sl, sf = cm * fa_pct / 100, cm * slag_pct / 100, cm * sf_pct / 100
    cement = cm - fa - sl - sf
    log.add("Cement and SCM quantities", "SCM = cm x (% / 100) by mass of total cementitious; cement = cm - SCM",
            f"fly ash {fa_pct:g} %, slag {slag_pct:g} %, silica fume {sf_pct:g} %",
            f"cement {U.num('conc', cement)}, fly ash {U.num('conc', fa)}, GGBS {U.num('conc', sl)}, "
            f"silica fume {U.num('conc', sf)} {U.label('conc')}", T.ref("S7.4"))
    k = "fly_ash_" + (fly_ash_class or "F")
    for name, pct, key in (("Fly ash", fa_pct, k), ("Slag", slag_pct, "slag"), ("Silica fume", sf_pct, "silica_fume")):
        lo, hi = T.SCM_TYPICAL[key]
        if pct > 0 and not (lo <= pct <= hi):
            log.warn(f"{name} {pct:g} % is outside the typical {lo}-{hi} % range (Sec. 4.7.6); "
                     "higher/lower values may be used if justified.")
    return {"Cement": cement, "Fly Ash": fa, "GGBS": sl, "Silica Fume": sf}
