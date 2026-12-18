"""Exposure-class requirements (Sec. 4.7.3, Tables 4.7.3a-d, 4.7.3.1, 4.7.3.2)."""
from dataclasses import dataclass, field
from calculations import units as U
from data import aci_tables as T

FC_TOL_MPA = 0.05   # soft-conversion tolerance (5000 psi = 34.47 MPa)

CEMENT_TYPES = {
    "C150-I": "ASTM C150 Type I", "C150-II": "ASTM C150 Type II", "C150-III": "ASTM C150 Type III",
    "C150-IV": "ASTM C150 Type IV", "C150-V": "ASTM C150 Type V",
    "C595-MS": "ASTM C595 blended cement, MS designation", "C595-HS": "ASTM C595 blended cement, HS designation",
    "C595-X": "ASTM C595 blended cement, no sulfate designation",
    "C1157-MS": "ASTM C1157 cement, MS", "C1157-HS": "ASTM C1157 cement, HS",
    "C1157-X": "ASTM C1157 cement, other",
}


@dataclass
class ExposureResult:
    max_wcm: object = None
    max_wcm_source: str = "none"
    min_fc_mpa: float = 0.0
    required_air_pct: object = None
    air_source: str = ""
    violations: list = field(default_factory=list)


def evaluate_exposure(sel, fc_mpa, nmas_mm, cement_type, fa_pct, slag_pct, sf_pct, log):
    r = ExposureResult()
    wc, fcs = [], []
    fkey = "F3P" if (sel.freeze == "F3" and sel.f3_plain) else sel.freeze
    skey = "S3-%d" % sel.s3_option if sel.sulfate == "S3" else sel.sulfate
    for lab, (w, f) in ((f"{fkey} (Table 4.7.3b)", T.FREEZE[fkey]), (f"{skey} (Table 4.7.3a)", T.SULFATE[skey]),
                        (f"{sel.water} (Table 4.7.3c)", T.WATER_CLASS[sel.water]),
                        (f"{sel.corrosion} (Table 4.7.3d)", T.CORROSION[sel.corrosion][:2])):
        if w is not None:
            wc.append((w, lab))
        fcs.append((f, lab))
    if wc:
        r.max_wcm, r.max_wcm_source = min(wc)
    fmax, fsrc = max(fcs)
    r.min_fc_mpa = U.psi_to_mpa(fmax)

    if fc_mpa + FC_TOL_MPA < r.min_fc_mpa:
        r.violations.append(f"Specified f'c = {U.fmt('stress', fc_mpa)} is below the exposure minimum "
                            f"{U.fmt('stress', r.min_fc_mpa)} ({fmax} psi, {fsrc}). Increase f'c.")

    if sel.freeze in ("F1", "F2", "F3"):
        air = (T.AIR_F1 if sel.freeze == "F1" else T.AIR_F2_F3)[nmas_mm]
        src = f"Table 4.7.3.1, {sel.freeze}, {T.SIZE_LABEL_IN[nmas_mm]} in."
        if sel.reduce_air_high_strength and U.mpa_to_psi(fc_mpa) >= T.AIR_REDUCTION_MIN_FC_PSI - 1:
            air -= T.AIR_REDUCTION_HIGH_STRENGTH_PCT
            src += " minus 1.0 point (f'c >= 5000 psi footnote)"
        r.required_air_pct, r.air_source = air, src
        log.note("Delivered air tolerance is +/-1.5 % (Table 4.7.3.1 footnote).")

    if sel.freeze == "F3":
        if fa_pct > 25 or slag_pct > 50 or sf_pct > 10 or fa_pct + slag_pct + sf_pct > 50 or fa_pct + sf_pct > 35:
            r.violations.append("SCM content exceeds Table 4.7.3.2 limits for Class F3 (fly ash 25 %, slag 50 %, "
                                "silica fume 10 %, total 50 %, fly ash + silica fume 35 %).")
        log.note("F3 also has 'additional requirements' per ACI 301-20 Table 4.2.1.1(b) - NOT contained in "
                 "ACI PRC-211.1-22; check ACI 301.")
    if sel.water in ("W1", "W2"):
        log.note(f"{sel.water} requires ACI 301-20 Sec. 4.2.2.6(a) additional provisions - outside ACI PRC-211.1-22.")
    if sel.corrosion != "C0":
        cl = T.CORROSION[sel.corrosion][3 if sel.prestressed else 2]
        log.note(f"Water-soluble chloride limit in concrete: {cl} % by mass of cementitious materials (Table 4.7.3d).")

    ct, ok, need = cement_type, True, ""
    if sel.sulfate == "S1":
        ok = ct in ("C150-II", "C150-V", "C595-MS", "C595-HS", "C1157-MS", "C1157-HS")
        need = "Type II / MS designation (Table 4.7.3a)"
        if ct in ("C150-I", "C150-III"):
            log.warn("S1: Type I/III acceptable only if C3A < 8 % (Table 4.7.3a footnote).")
            ok = True
    elif sel.sulfate in ("S2", "S3"):
        ok = ct in ("C150-V", "C595-HS", "C1157-HS")
        need = "Type V / HS designation (Table 4.7.3a)"
        if sel.sulfate == "S2" and ct in ("C150-I", "C150-III"):
            log.warn("S2: Type I/III acceptable only if C3A < 5 % (Table 4.7.3a footnote).")
            ok = True
        if sel.sulfate == "S3" and sel.s3_option == 1 and fa_pct + slag_pct == 0:
            log.warn("S3 Option 1 requires Type V/HS cement PLUS a pozzolan or slag cement.")
        log.note("Calcium chloride admixture is not permitted (Table 4.7.3a).")
    if not ok:
        log.warn(f"Cement type does not meet sulfate class {sel.sulfate}: need {need}.")

    mw = "none" if r.max_wcm is None else f"{r.max_wcm:.2f} ({r.max_wcm_source})"
    log.add("Exposure requirements",
            "w/cm,max = min(F, S, W, C limits);  f'c,min = max(F, S, W, C minimums)",
            f"F={sel.freeze}, S={sel.sulfate}, W={sel.water}, C={sel.corrosion}",
            f"w/cm,max = {mw}; f'c,min = {U.fmt('stress', r.min_fc_mpa)} ({fsrc})",
            "; ".join(T.ref(k) for k in ("T4.7.3a", "T4.7.3b", "T4.7.3c", "T4.7.3d")))
    return r
