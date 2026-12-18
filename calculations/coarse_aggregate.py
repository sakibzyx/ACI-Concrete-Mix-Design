"""Module 7 - coarse aggregate (Sec. 5.3.6, Table 5.3.6)."""
from calculations import units as U
from data import aci_tables as T
from models import DesignError

FM_EXTRAP_LIMIT = 0.20   # software safeguard (the guide's App. B example extrapolates 0.10 below 2.40)


def bulk_volume_fraction(nmas_mm, fm):
    xs, ys = list(T.BULK_FM_POINTS), list(T.BULK_VOL_CA[nmas_mm])
    if xs[0] <= fm <= xs[-1]:
        return U.lerp_table(fm, xs, ys), False
    if fm < xs[0] - FM_EXTRAP_LIMIT - 1e-9 or fm > xs[-1] + FM_EXTRAP_LIMIT + 1e-9:
        raise DesignError([f"Fineness modulus {fm} is too far outside Table 5.3.6 (2.40-3.00) to extrapolate "
                           f"(software limit +/-{FM_EXTRAP_LIMIT})."])
    i = 0 if fm < xs[0] else len(xs) - 2
    return ys[i] + (ys[i + 1] - ys[i]) * (fm - xs[i]) / (xs[i + 1] - xs[i]), True


def coarse_aggregate_mass(nmas_mm, fm, dry_rodded, absorption_pct, less_workable, log):
    b, extrap = bulk_volume_fraction(nmas_mm, fm)
    if less_workable:
        b *= T.PAVEMENT_COARSE_FACTOR
    od = b * dry_rodded
    ssd = od * (1 + absorption_pct / 100)
    log.add("Coarse aggregate",
            "b/b0 from Table 5.3.6; m_OD = (b/b0) x dry-rodded unit weight; m_SSD = m_OD x (1 + A/100)",
            f"b/b0 = {b:.4f}{' (incl. +10 % for less workable concrete)' if less_workable else ''} (NMAS {T.SIZE_LABEL_IN[nmas_mm]} in., FM {fm:.2f}); {b:.4f} x {U.fmt('uw', dry_rodded)} "
            f"x (1 + {absorption_pct:g}/100)",
            f"m_OD = {U.fmt('conc', od)}, m_SSD = {U.fmt('conc', ssd)}", T.ref("T5.3.6"))
    if extrap:
        log.warn("Fineness modulus outside Table 5.3.6 range: linearly extrapolated (as in the guide's "
                 "App. B.6.1.4 example).")
    if not less_workable:
        log.note("Table 5.3.6 is for usual reinforced construction; select 'less workable concrete' to apply "
                 "the footnote's ~10 % increase (e.g. pavements).")
    return ssd
