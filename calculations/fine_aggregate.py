"""Module 8 - fine aggregate by absolute volume (Sec. 5.3.7)."""
from calculations import units as U
from data import aci_tables as T
from models import DesignError


def fine_aggregate_mass(known_volume_sum, sg_fa, log):
    vfa = 1.0 - known_volume_sum
    if vfa <= 0:
        raise DesignError(["The other ingredients already fill the unit volume: no room for fine aggregate. "
                           "Check inputs (coarse aggregate, air, w/cm)."])
    mass = vfa * sg_fa * U.WATER_DENSITY
    log.add("Fine aggregate", "V_fa = 1 - sum(V_other);  m_SSD = V_fa x SG x density of water",
            f"V_fa = {U.fmt('absvol', 1, 2)} - {U.num('absvol', known_volume_sum)} = {U.fmt('absvol', vfa)};  "
            f"SG = {sg_fa:.3f}", f"m_SSD = {U.fmt('conc', mass)}", T.ref("S5.3.7"))
    if vfa < 0.15 or vfa > 0.45:
        log.warn(f"Fine aggregate volume ({U.fmt('absvol', vfa)}) is unusual; check the mix for workability.")
    return vfa, mass
