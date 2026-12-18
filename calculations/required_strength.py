"""Module 1 - required average compressive strength f'cr (ACI PRC-211.1-22 Sec. 4.7.4)."""
from calculations import units as U
from data import aci_tables as T
from models import DesignError


def k_factor(n_tests):
    """Table 4.7.4.3 (linear interpolation allowed by the table note)."""
    if n_tests < 15:
        raise DesignError(["Fewer than 15 tests: Table 4.7.4.3 does not apply; use Table 4.7.4.1."])
    if n_tests >= 30:
        return 1.0
    return U.lerp_table(n_tests, [p[0] for p in T.K_FACTORS], [p[1] for p in T.K_FACTORS])


def required_average_strength(fc_mpa, method, fcr_user_mpa, std_dev_mpa, n_tests, log):
    """Return (fcr_mpa, basis). Computed in psi exactly as printed in the guide."""
    fc = U.mpa_to_psi(fc_mpa)
    if method == "user":
        log.add("Required average strength f'cr", "f'cr supplied by the user",
                f"f'cr = {U.fmt('stress', fcr_user_mpa)}", f"f'cr = {U.fmt('stress', fcr_user_mpa)}",
                T.ref("S4.7.4"))
        return fcr_user_mpa, "user-supplied"

    if method == "no_data":
        if fc < 3000:
            fcr, eq = fc + 1000, "f'cr = f'c + 1000 psi  (f'c < 3000 psi)"
        elif fc <= 5000:
            fcr, eq = fc + 1200, "f'cr = f'c + 1200 psi  (3000 <= f'c <= 5000 psi)"
        else:
            fcr, eq = 1.1 * fc + 700, "f'cr = 1.10 f'c + 700 psi  (f'c > 5000 psi)"
        sub = f"f'c = {fc:.0f} psi -> f'cr = {fcr:.0f} psi"
        basis = "Table 4.7.4.1 (no standard-deviation data)"
        ref = T.ref("T4.7.4.1")
    else:
        s = U.mpa_to_psi(std_dev_mpa)
        k = k_factor(n_tests)
        ks = k * s
        a = fc + 1.34 * ks
        if fc <= 5000:
            b = fc + 2.33 * ks - 500
            eq = "f'cr = larger of [f'c + 1.34 k s ; f'c + 2.33 k s - 500]  (f'c <= 5000 psi)"
            sub = f"k = {k:.3f}, s = {s:.0f} psi: [{a:.0f} ; {b:.0f}] psi"
        else:
            b = 0.90 * fc + 2.33 * ks
            eq = "f'cr = larger of [f'c + 1.34 k s ; 0.90 f'c + 2.33 k s]  (f'c > 5000 psi)"
            sub = f"k = {k:.3f}, s = {s:.0f} psi: [{a:.0f} ; {b:.0f}] psi"
        fcr = max(a, b)
        basis = f"Table 4.7.4.4 (s = {U.fmt('stress', std_dev_mpa)}, {n_tests} tests, k = {k:.2f})"
        ref = T.ref("T4.7.4.4") + "; " + T.ref("T4.7.4.3")
    fcr_mpa = U.psi_to_mpa(fcr)
    log.add("Required average strength f'cr", eq, sub, f"f'cr = {U.fmt('stress', fcr_mpa)}", ref)
    return fcr_mpa, basis
