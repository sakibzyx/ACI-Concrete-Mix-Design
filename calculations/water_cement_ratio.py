"""Module 2 - water-cementitious materials ratio w/cm (Sec. 4.7.1, 4.7.4.5, 5.3.4, Table 5.3.4)."""
import math

from calculations import units as U
from data import aci_tables as T
from models import DesignError


def wcm_from_strength(fcr_mpa, air_entrained):
    """Interpolate Table 5.3.4. No extrapolation: outside the table the guide gives no value."""
    fcr = U.mpa_to_psi(fcr_mpa)
    col = 2 if air_entrained else 1
    pts = [(row[0], row[col]) for row in T.WCM_TABLE if row[col] is not None]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    if fcr < xs[0] - 1 or fcr > xs[-1] + 1:
        kind = "air-entrained" if air_entrained else "non-air-entrained"
        raise DesignError([
            f"f'cr = {U.fmt('stress', fcr_mpa)} is outside Table 5.3.4 for {kind} concrete "
            f"({U.fmt('stress', U.psi_to_mpa(xs[0]))} to {U.fmt('stress', U.psi_to_mpa(xs[-1]))}). "
            "Enter your laboratory trial-batch w/cm-strength results (Sec. 4.7.4.5) to design beyond the table, "
            "or see ACI 211.4R for high-strength concrete."])
    return U.lerp_table(min(max(fcr, xs[0]), xs[-1]), xs, ys)


def fit_curve(points):
    """Least-squares fit of ln(f) = a + b*(w/cm) to laboratory results [(w/cm, MPa), ...] (needs >= 3 points).
    The guide (Sec. 4.7.4.5, Ch. 8 three-point curve) does not prescribe a fitting form; an Abrams-type
    semi-logarithmic relationship is used and the fit quality (R2) is reported."""
    pts = sorted((float(w), float(f)) for w, f in points)
    if len(pts) < 3 or len({round(w, 6) for w, _ in pts}) < 3:
        raise DesignError(["A laboratory w/cm-strength curve needs at least 3 results with different w/cm."])
    xs, ys = [w for w, _ in pts], [math.log(f) for _, f in pts]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    a = my - b * mx
    if b >= 0:
        raise DesignError(["Laboratory results show strength rising with w/cm: check the data."])
    ss_tot = sum((y - my) ** 2 for y in ys)
    ss_res = sum((y - (a + b * x)) ** 2 for x, y in zip(xs, ys))
    return {"a": a, "b": b, "r2": 1 - ss_res / ss_tot if ss_tot > 0 else 1.0, "points": pts}


def wcm_from_curve(fcr_mpa, curve):
    w = (math.log(fcr_mpa) - curve["a"]) / curve["b"]
    lo, hi = curve["points"][0][0], curve["points"][-1][0]
    if w < lo - 0.005 or w > hi + 0.005:
        raise DesignError([f"f'cr = {U.fmt('stress', fcr_mpa)} needs w/cm = {w:.3f}, outside the tested range "
                           f"{lo:.2f}-{hi:.2f}. Run additional trial batches (Ch. 8) that bracket this strength."])
    return w


def select_wcm(fcr_mpa, air_entrained, exposure_max_wcm, exposure_source, log, curve=None):
    if curve:
        raw, label = wcm_from_curve(fcr_mpa, curve), "laboratory curve"
        log.add("w/cm from laboratory curve", "ln(f'cr) = a + b x (w/cm)  ->  w/cm = (ln f'cr - a) / b",
                f"a = {curve['a']:.4f}, b = {curve['b']:.4f}, R2 = {curve['r2']:.3f}, {len(curve['points'])} results; "
                f"f'cr = {U.fmt('stress', fcr_mpa)}", f"w/cm = {raw:.4f}", T.ref("S4.7.4.5"))
        if curve["r2"] < 0.90:
            log.warn(f"Laboratory curve fit is poor (R2 = {curve['r2']:.2f}); check or repeat the trial batches.")
        log.note("Laboratory curve: semi-logarithmic least-squares fit; the guide does not prescribe a fitting form.")
    else:
        raw, label = wcm_from_strength(fcr_mpa, air_entrained), "Table 5.3.4"
        col = "air-entrained" if air_entrained else "non-air-entrained"
        log.add("w/cm from strength", f"Linear interpolation of Table 5.3.4 at f'cr ({col})",
                f"f'cr = {U.mpa_to_psi(fcr_mpa):.0f} psi -> w/cm = {raw:.4f}", f"w/cm = {raw:.4f}", T.ref("T5.3.4"))
        log.note("Table 5.3.4 values are for concrete with not more than 2 % air (non-AE) or 6 % total air (AE); "
                 "confirm strength with trial batches (Sec. 5.3.4).")
    rounded = U.floor_to(raw, 0.01)
    selected, source = rounded, f"strength, {label}"
    if exposure_max_wcm is not None and exposure_max_wcm < rounded:
        selected, source = exposure_max_wcm, f"durability, {exposure_source}"
    mx = "none" if exposure_max_wcm is None else f"{exposure_max_wcm:.2f}"
    log.add("Selected w/cm", "w/cm = lowest of (strength, exposure, specification); strength value truncated to 0.01",
            f"strength = {rounded:.2f}; exposure maximum = {mx}",
            f"w/cm = {selected:.2f}  [governing: {source}]", T.ref("S4.7.1"))
    if selected < 0.33:
        log.warn("w/cm < 0.33: Table 5.3.4 footnote - may require chemical admixtures, SCMs and higher "
                 "cementitious content; verify by trial batches.")
    return rounded, selected, source
