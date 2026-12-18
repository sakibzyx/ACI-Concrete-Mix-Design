"""Post-design procedure: trial-batch adjustment (Sec. 5.3.10)."""
from dataclasses import dataclass

from calculations import units as U
from calculations.final_mix import design_mix
from data import aci_tables as T
from models import DesignError, StepLog

CM_KEYS = ("Cement", "Fly Ash", "GGBS", "Silica Fume")


# ---------------------------------------------------------------- trial batch (Sec. 5.3.10)
@dataclass
class TrialResult:
    log: StepLog
    rows: list
    result: object
    relative_yield: float
    water_old: float
    water_new: float
    cm_old: float
    cm_new: float


def cement_efficiency_cm(cm_trial, measured, target):
    """Sec. 5.3.10.3 / Example 3: cm needed for the target strength at constant water.
    efficiency = measured strength / cm;  extra cm = (target - measured) / efficiency."""
    return cm_trial + (target - measured) / (measured / cm_trial)


def trial_batch_adjustment(r, trial_volume_m3, water_batched_kg, density_kg_m3, air_pct, slump_mm, strength_mpa=None):
    inp, m, V, K = r.inputs, r.moisture, trial_volume_m3, U.KGM3_PER_LBYD3
    if min(V, water_batched_kg, density_kg_m3) <= 0:
        raise DesignError(["Trial batch volume, water and density must be positive."])
    log = StepLog()
    solids = sum(r.masses[k] * V for k in CM_KEYS + ("Admixture",))
    fa_wet, ca_wet = m["fa_wet"] * V, m["ca_wet"] * V
    total = solids + water_batched_kg + fa_wet + ca_wet
    Y = total / density_kg_m3
    ry = Y / V
    log.add("Trial batch yield", "Y = total batch weight / fresh density;  R_Y = Y / Y_design  (Eq. 4.7.9.2)",
            f"batch weight {U.fmt('mass', total)} / density {U.fmt('uw', density_kg_m3)} = {U.fmt('vol', Y, 4)}; "
            f"design volume {U.fmt('vol', V, 4)}", f"R_Y = {ry:.3f}", T.ref("S4.7.9"))
    if not T.YIELD_TOLERANCE[0] <= ry <= T.YIELD_TOLERANCE[1]:
        log.warn(f"Relative yield {ry:.3f} is outside 0.98-1.02 (Sec. 4.7.9.3): check batching and measured density.")

    free = (m["fa_free"] + m["ca_free"]) * V
    adm_w = r.adm_water * V if r.adm_water_counted else 0.0
    net = water_batched_kg + free + adm_w
    w_per = net / Y
    log.add("Net mixing water of the trial batch", "net water = batched water + free water on aggregates (+ admixture water)",
            f"{U.num('mass', water_batched_kg)} + {U.num('mass', free)} + {U.num('mass', adm_w)}",
            f"{U.fmt('mass', net)}  ->  per unit volume (/ yield) = {U.fmt('conc', w_per)}", T.ref("S5.3.10"))

    d_in = (inp.slump_mm - slump_mm) / U.MM_PER_IN
    dw_slump = d_in * T.SLUMP_WATER_LB_PER_IN * K
    dw_air = -T.AIR_WATER_LB_PER_PCT * K * (r.air_pct - air_pct) if inp.air_entrained else 0.0
    log.add("Slump adjustment (Adjustment 1)", "dW = 10 lb/yd3 per 1 in. of required slump change",
            f"target {U.fmt('length', inp.slump_mm)}, measured {U.fmt('length', slump_mm)} ({d_in:+.2f} in.)",
            f"dW = {U.fmt('conc', dw_slump)}", T.ref("S5.3.10"))
    log.add("Air adjustment (Adjustment 2)", "dW = -5 lb/yd3 per 1 % air to be gained (air-entrained concrete only)",
            f"target {r.air_pct:.1f} %, measured {air_pct:.1f} %", f"dW = {U.fmt('conc', dw_air)}", T.ref("S5.3.10"))
    w_new = w_per + dw_slump + dw_air
    if w_new <= 0:
        raise DesignError(["Adjusted mixing water is not positive: check the trial-batch data."])
    log.add("New mixing water", "W_new = W_trial + dW_slump + dW_air",
            f"{U.num('conc', w_per)} + ({U.num('conc', dw_slump)}) + ({U.num('conc', dw_air)})",
            f"W_new = {U.fmt('conc', w_new)}", T.ref("S5.3.10"))

    cm_trial = sum(r.masses[k] * V for k in CM_KEYS) / Y
    if strength_mpa:
        cm_target = cement_efficiency_cm(cm_trial, strength_mpa, r.fcr_mpa)
        wcm_t = w_per / cm_target
        log.add("Strength adjustment (Adjustment 3, cementitious efficiency)",
                "efficiency = f_trial / cm;  cm_needed = cm + (f'cr - f_trial) / efficiency;  w/cm = W_trial / cm_needed",
                f"f_trial {U.fmt('stress', strength_mpa)}, f'cr {U.fmt('stress', r.fcr_mpa)}, cm_trial {U.fmt('conc', cm_trial)}",
                f"efficiency {strength_mpa / cm_trial:.4f} MPa per kg/m3; target w/cm = {wcm_t:.3f}", T.ref("S5.3.10"))
    else:
        wcm_t = r.wcm_actual
        log.add("w/cm maintained", "w/cm kept at the design value (no trial strength entered)",
                f"w/cm = {wcm_t:.3f}", f"target w/cm = {wcm_t:.3f}", T.ref("S5.3.10"))
    if r.exposure.max_wcm is not None and wcm_t > r.exposure.max_wcm:
        wcm_t = r.exposure.max_wcm
        log.warn(f"Target w/cm limited to the exposure maximum {wcm_t:.2f}.")
    cm_new = max(w_new / wcm_t, inp.min_cm_kg_m3)
    log.add("New cementitious content", "cm_new = W_new / (w/cm)", f"{U.num('conc', w_new)} / {wcm_t:.3f}",
            f"cm_new = {U.fmt('conc', cm_new)}", T.ref("S5.3.10"))
    log.note("Water per unit volume divides the trial water by the measured yield (Sec. 5.3.10.1); the guide's "
             "Example 1 multiplies by 27 without that division, giving slightly different rounding.")

    new = design_mix(inp, water=w_new, cm=cm_new)
    rows = [("Relative yield", f"{ry:.3f}"), ("Measured slump / air", f"{U.fmt('length', slump_mm)} / {air_pct:.1f} %"),
            ("Mixing water: design -> adjusted", f"{U.num('conc', r.water)} -> {U.num('conc', w_new)} {U.label('conc')}"),
            ("Cementitious: design -> adjusted", f"{U.num('conc', r.cm)} -> {U.num('conc', cm_new)} {U.label('conc')}"),
            ("w/cm: design -> adjusted", f"{r.wcm_actual:.3f} -> {new.wcm_actual:.3f}")]
    return TrialResult(log, rows, new, ry, r.water, w_new, r.cm, cm_new)


