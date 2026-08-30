"""Physical constants for two-body and CR3BP orbital mechanics. Units: km, s,
km^3/s^2."""

EARTH_MU = 398600.4418
EARTH_RADIUS = 6378.1363

MOON_MU = 4902.8000
MOON_RADIUS = 1737.4
EARTH_MOON_DISTANCE = 384400.0  # mean distance; CR3BP assumes a circular orbit

MU_EM = MOON_MU / (EARTH_MU + MOON_MU)  # CR3BP mass ratio, ~0.0121506
