"""Unit systems. All calculations run internally in SI; inputs and outputs are converted here."""
import math

KG_PER_LB = 0.45359237
MM_PER_IN = 25.4
M3_PER_YD3 = 0.764554857984
M3_PER_FT3 = 0.028316846592
MPA_PER_PSI = 0.006894757293168
KGM3_PER_LBYD3 = KG_PER_LB / M3_PER_YD3
KGM3_PER_LBFT3 = KG_PER_LB / M3_PER_FT3
WATER_DENSITY = 1000.0   # kg/m3 (ACI examples use 62.4 lb/ft3 = 999.5 kg/m3)

# kind -> (label, factor user->SI, display decimals)
_SYSTEMS = {
    "SI": {"stress": ("MPa", 1.0, 2), "length": ("mm", 1.0, 1), "uw": ("kg/m3", 1.0, 0),
           "conc": ("kg/m3", 1.0, 1), "vol": ("m3", 1.0, 3), "mass": ("kg", 1.0, 1),
           "absvol": ("m3/m3", 1.0, 4)},
    "US": {"stress": ("psi", MPA_PER_PSI, 0), "length": ("in.", MM_PER_IN, 2), "uw": ("lb/ft3", KGM3_PER_LBFT3, 1),
           "conc": ("lb/yd3", KGM3_PER_LBYD3, 0), "vol": ("yd3", M3_PER_YD3, 2), "mass": ("lb", KG_PER_LB, 1),
           "absvol": ("ft3/yd3", 1 / 27, 2)},
}
SYSTEM_TEXT = {"SI": "SI units        (MPa, mm, kg/m3)",
               "US": "Inch-pound units (psi, in., lb/ft3, lb/yd3)"}
_active = {"name": "SI"}


def set_system(name):
    _active["name"] = name


def label(kind):
    if kind == "temp":
        return "\u00b0F" if _active["name"] == "US" else "\u00b0C"
    return _SYSTEMS[_active["name"]][kind][0]


def to_si(kind, x):
    if kind == "temp":
        return (x - 32) * 5 / 9 if _active["name"] == "US" else x
    return x * _SYSTEMS[_active["name"]][kind][1]


def from_si(kind, x):
    if kind == "temp":
        return x * 9 / 5 + 32 if _active["name"] == "US" else x
    return x / _SYSTEMS[_active["name"]][kind][1]


def num(kind, x, d=None):
    d = (1 if kind == "temp" else _SYSTEMS[_active["name"]][kind][2]) if d is None else d
    return f"{from_si(kind, x):.{d}f}"


def fmt(kind, x, d=None):
    return f"{num(kind, x, d)} {label(kind)}"


# Conversions to the inch-pound values in which the ACI tables are printed
def mpa_to_psi(x): return x / MPA_PER_PSI
def psi_to_mpa(x): return x * MPA_PER_PSI
def lbyd3_to_kgm3(x): return x * KGM3_PER_LBYD3
def lbft3_to_kgm3(x): return x * KGM3_PER_LBFT3
def mm_to_in(x): return x / MM_PER_IN


def lerp_table(x, xs, ys):
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])
    raise ValueError("value outside table range")


def floor_to(x, step=0.01):
    return math.floor(x / step + 1e-9) * step
