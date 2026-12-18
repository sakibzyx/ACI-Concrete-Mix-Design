"""Module 4 - air content (Sec. 4.6, Table 5.3.3, Table 4.7.3.1)."""
from data import aci_tables as T
from models import DesignError


def determine_air(nmas_mm, air_entrained, exposure, target_air_pct, log):
    if air_entrained:
        if exposure.required_air_pct is not None:
            air, src = exposure.required_air_pct, exposure.air_source
        elif target_air_pct is None:
            raise DesignError(["Air-entrained concrete without a freezing-thaw class needs a "
                               "user-specified target air content."])
        else:
            air, src = target_air_pct, "user-specified target (no F-class air requirement)"
        log.note("Each added 1 % air lowers strength ~5 % (Sec. 4.6.3); verify strength by trial batch.")
    else:
        air, src = T.ENTRAPPED_AIR_PCT[nmas_mm], f"Table 5.3.3 entrapped air, {T.SIZE_LABEL_IN[nmas_mm]} in."
    log.add("Air content", "Air % from Table 5.3.3 / Table 4.7.3.1 (design at the permitted maximum, Sec. 4.6)",
            src, f"air = {air:.2f} %", T.ref("T5.3.3") + "; " + T.ref("T4.7.3.1"))
    return air
