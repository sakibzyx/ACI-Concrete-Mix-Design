"""Modules 12 & 13 - orchestration, final proportions, batch quantities, paste volume and density check."""
from calculations import units as U
from calculations.absolute_volume import check_balance, known_volumes, volume_of
from calculations.air_content import determine_air
from calculations.cementitious import cementitious_content, split_cementitious
from calculations.coarse_aggregate import coarse_aggregate_mass
from calculations.exposure import evaluate_exposure
from calculations.fine_aggregate import fine_aggregate_mass
from calculations.mixing_water import build_adjustments, estimate_mixing_water
from calculations.moisture_correction import moisture_correction
from calculations.required_strength import required_average_strength
from calculations.water_cement_ratio import fit_curve, select_wcm
from data import aci_tables as T
from models import DesignError, InputError, MixResult, StepLog
from validation import validate_inputs


def _density_check(inp, fresh, log):
    req = inp.required_dry_density_kg_m3
    if req is None:
        return None
    lo, hi = (U.lbft3_to_kgm3(x) for x in T.DENSITY_LOSS_LB_FT3)
    est_hi, est_lo = fresh - lo, fresh - hi          # oven-dry density estimates (8 / 10 lb/ft3 loss)
    status = "OK" if est_lo >= req else ("MARGINAL" if est_hi >= req else "NOT MET")
    log.add("High-density check: oven-dry density", "oven-dry = fresh density - drying loss (8 to 10 lb/ft3)",
            f"fresh {U.fmt('uw', fresh)}; loss {U.fmt('uw', lo)} to {U.fmt('uw', hi)}; required {U.fmt('uw', req)}",
            f"estimated oven-dry {U.fmt('uw', est_lo)} to {U.fmt('uw', est_hi)} -> {status}", T.ref("SB3"))
    if status != "OK":
        log.warn(f"Required oven-dry density {U.fmt('uw', req)} is {status.lower()} (estimated "
                 f"{U.fmt('uw', est_lo)}-{U.fmt('uw', est_hi)}). Measure the real drying loss on cylinders "
                 "(Appendix B.3) and adjust aggregates/air.")
    return {"required": req, "fresh": fresh, "est_low": est_lo, "est_high": est_hi, "status": status}


def design_mix(inp, water=None, cm=None, fa_fraction=None):
    """Design a mix. Optional overrides serve the post-trial-batch and paste-volume procedures:
    water / cm (kg/m3) replace the table-based values; fa_fraction fixes the fine share of aggregate volume."""
    errors, warns = validate_inputs(inp)
    if errors:
        raise InputError(errors)
    log = StepLog()
    for w in warns:
        log.warn(w)
    nmas = T.canonical_size(inp.ca.nmas_mm)

    fcr, basis = required_average_strength(inp.fc_mpa, inp.strength_method, inp.fcr_user_mpa,
                                           inp.std_dev_mpa, inp.n_tests, log)
    ex = evaluate_exposure(inp.exposure, inp.fc_mpa, nmas, inp.cement_type, inp.fly_ash.pct,
                           inp.slag.pct, inp.silica_fume.pct, log)
    if ex.violations:
        raise DesignError(ex.violations)
    if not inp.air_entrained and ex.required_air_pct is not None:
        raise DesignError([f"Exposure class {inp.exposure.freeze} requires air-entrained concrete "
                           "(Table 4.7.3.1). Re-run with air entrainment."])

    air = determine_air(nmas, inp.air_entrained, ex, inp.target_air_pct, log)
    adj = build_adjustments(inp.ca.rounded, inp.fa.manufactured, inp.fly_ash.pct, inp.slag.pct,
                            inp.silica_fume.pct, inp.admixture, inp.concrete_temp_c, log)
    slump_in, water_tab = estimate_mixing_water(inp.slump_mm, nmas, inp.air_entrained, adj, log)
    if water is None:
        water = water_tab
    else:
        log.add("Mixing water (overridden)", "W taken from the trial-batch / paste-volume procedure",
                f"table value {U.fmt('conc', water_tab)} replaced", f"W = {U.fmt('conc', water)}", T.ref("S5.3.10"))
    curve = fit_curve(inp.lab_curve) if inp.lab_curve else None
    wcm_strength, wcm, wsrc = select_wcm(fcr, inp.air_entrained, ex.max_wcm, ex.max_wcm_source, log, curve)
    if cm is None:
        cm, wcm_actual = cementitious_content(water, wcm, inp.min_cm_kg_m3, log)
    else:
        wcm_actual = water / cm
        log.add("Cementitious content (overridden)", "cm taken from the trial-batch / paste-volume procedure",
                f"water {U.num('conc', water)} / cm {U.num('conc', cm)}",
                f"cm = {U.fmt('conc', cm)}, actual w/cm = {wcm_actual:.3f}", T.ref("S5.3.10"))
        if ex.max_wcm is not None and wcm_actual > ex.max_wcm + 1e-9:
            log.warn(f"Resulting w/cm {wcm_actual:.3f} exceeds the exposure maximum {ex.max_wcm:.2f}.")
    scm = split_cementitious(cm, inp.fly_ash.pct, inp.slag.pct, inp.silica_fume.pct,
                             inp.fly_ash.fly_ash_class, log)
    sgs = {"Cement": inp.cement_sg, "Fly Ash": inp.fly_ash.sg, "GGBS": inp.slag.sg,
           "Silica Fume": inp.silica_fume.sg}

    adm = inp.admixture
    adm_mass = cm * adm.dosage_pct / 100
    adm_water = adm_mass * adm.water_content_pct / 100
    counted = adm_water / cm >= 0.01                 # Sec. 5.3.3.1: count if w/cm changes by >= 0.01
    adm_vol = max(volume_of(adm_mass, adm.sg) - (adm_water / U.WATER_DENSITY if counted else 0.0), 0.0) if adm_mass > 0 else 0.0
    if adm_water > 0:
        log.add("Water in liquid admixture", "w_adm = m_adm x water content;  counted if w_adm / cm >= 0.01",
                f"{U.num('conc', adm_mass, 2)} x {adm.water_content_pct:g} % ; change in w/cm = {adm_water / cm:.4f}",
                f"w_adm = {U.num('conc', adm_water, 2)} {U.label('conc')} - " + ("counted as mixing water" if counted else "neglected (< 0.01)"),
                T.ref("S5.3.3.1"))
    elif adm_mass > 0:
        log.note("Water in liquid admixtures is not deducted (water content not entered); count it if it changes "
                 "w/cm by >= 0.01 (Sec. 5.3.3.1, ASTM C94/C1602).")

    if fa_fraction is None:
        ca_ssd = coarse_aggregate_mass(nmas, inp.fa.fineness_modulus, inp.ca.dry_rodded_kg_m3,
                                       inp.ca.absorption_pct, inp.less_workable, log)
        vols = known_volumes(water, scm, sgs, adm_vol, air, ca_ssd, inp.ca.sg_ssd, log)
        vfa, fa_mass = fine_aggregate_mass(sum(vols.values()), inp.fa.sg_ssd, log)
    else:
        vols = known_volumes(water, scm, sgs, adm_vol, air)
        agg = 1.0 - sum(vols.values())
        if agg <= 0:
            raise DesignError(["No volume left for aggregate: check the target paste volume and air content."])
        vols["Coarse Aggregate"], vfa = (1 - fa_fraction) * agg, fa_fraction * agg
        ca_ssd, fa_mass = vols["Coarse Aggregate"] * inp.ca.sg_ssd * U.WATER_DENSITY, vfa * inp.fa.sg_ssd * U.WATER_DENSITY
        log.add("Aggregate by constant fine : coarse volume ratio", "V_agg = 1 - sum(V_other);  V_fa = f x V_agg",
                f"V_agg = {U.fmt('absvol', agg)}, fine fraction f = {fa_fraction:.3f}",
                f"V_fa = {U.fmt('absvol', vfa)}, V_ca = {U.fmt('absvol', vols['Coarse Aggregate'])}", T.ref("S9.5"))
    vols["Fine Aggregate"] = vfa
    if not check_balance(vols, log):
        raise DesignError(["Internal error: absolute volumes do not sum to the unit volume."])
    if adm_mass > 0:
        log.add("Admixture quantity", "m_adm = cm x dosage% / 100", f"{U.num('conc', cm)} x {adm.dosage_pct:g}/100",
                f"{U.num('conc', adm_mass, 2)} {U.label('conc')}", T.ref("S6.3"))

    masses = {"Cement": scm["Cement"], "Fly Ash": scm["Fly Ash"], "GGBS": scm["GGBS"],
              "Silica Fume": scm["Silica Fume"], "Water": water, "Fine Aggregate": fa_mass,
              "Coarse Aggregate": ca_ssd, "Admixture": adm_mass}
    moist = moisture_correction(fa_mass, inp.fa, ca_ssd, inp.ca, water, adm_water if counted else 0.0, log)

    total = sum(masses.values())
    density = {"fresh": total, "air_free": total / (1 - air / 100)}
    log.add("Design weight summary", "Total = sum of constituent weights (SSD);  air-free density = Total / (1 - air)",
            f"total = {U.fmt('conc', total)}",
            f"fresh density {U.fmt('conc', density['fresh'])}, air-free {U.fmt('conc', density['air_free'])} (per unit volume)",
            T.ref("S5.3.8"))
    paste = vols["Water"] + sum(vols[k] for k in ("Cement", "Fly Ash", "GGBS", "Silica Fume"))
    log.add("Paste volume", "PV = V_water + V_cementitious (% of concrete volume)",
            f"{U.num('absvol', vols['Water'])} + {U.num('absvol', paste - vols['Water'])}", f"PV = {paste * 100:.1f} %",
            T.ref("S9.5"))
    dcheck = _density_check(inp, density["fresh"], log)

    V = inp.volume_m3
    batch = {k: m * V for k, m in masses.items() if m > 0}
    batch["Fine Aggregate (wet)"] = moist["fa_wet"] * V
    batch["Coarse Aggregate (wet)"] = moist["ca_wet"] * V
    batch["Water to add"] = moist["water_to_add"] * V
    log.add("Batch quantities", "Quantity = (mass per unit volume) x batch volume",
            f"batch volume = {U.fmt('vol', V)}", f"cement = {U.fmt('mass', batch['Cement'])}", T.ref("S5.3.9.1"))
    log.note("Proportions are a first approximation: verify by trial batch (ASTM C192) - Sec. 1.3, 5.3.9-5.3.10.")
    log.note("Cement/SCM specific gravities are user-supplied; 3.15 is typical for ASTM C150 (Sec. 4.7.5, A.3.1).")
    return MixResult(inp, log, fcr, basis, ex, air, slump_in, water, wcm_strength, wcm, wsrc, cm, wcm_actual,
                     masses, vols, moist, batch, density, paste, adm_water, counted, curve, dcheck)
