"""Module 9 - absolute volume balance (Sec. 4.7.7, 5.3.7). 1 m3 (per unit volume) of concrete."""
from calculations import units as U
from data import aci_tables as T


def volume_of(mass_kg, sg):
    return mass_kg / (sg * U.WATER_DENSITY)


def known_volumes(water, scm_masses, sgs, adm_volume, air_pct, ca_ssd=None, ca_sg=None, log=None):
    v = {"Water": water / U.WATER_DENSITY}
    for k, m in scm_masses.items():
        v[k] = volume_of(m, sgs[k]) if m > 0 else 0.0
    v["Admixture"] = adm_volume
    v["Air"] = air_pct / 100.0
    if ca_ssd is not None:
        v["Coarse Aggregate"] = volume_of(ca_ssd, ca_sg)
    if log:
        _log_known(v, log)
    return v


def _log_known(v, log):
    log.add("Absolute volumes of known ingredients", "V = mass / (SG x density of water);  V_air = air% / 100",
            "; ".join(f"{k} {U.num('absvol', x)}" for k, x in v.items() if x > 0),
            f"sum = {U.fmt('absvol', sum(v.values()))}", T.ref("S4.7.7"))


def check_balance(volumes, log):
    total = sum(volumes.values())
    log.add("Volume balance check", "sum of absolute volumes (incl. air) = unit volume",
            " + ".join(U.num("absvol", x) for x in volumes.values() if x > 0),
            f"total = {U.fmt('absvol', total, 4)}", T.ref("S4.7.7"))
    return abs(total - 1.0) <= 1e-6
