"""Milestone 1 validation: sanity-check elements_to_state against known orbits.

Run with: python -m physics.validate
"""

import numpy as np

from physics.constants import EARTH_MU, EARTH_RADIUS
from physics.kepler import elements_to_state, orbital_period


def check_circular_leo():
    """ISS-like circular orbit: |r| == a and |v| == circular velocity."""
    a = EARTH_RADIUS + 400.0
    e = 0.0
    i = np.radians(51.6)

    r, v = elements_to_state(a, e, i, raan=0.0, argp=0.0, nu=0.0, mu=EARTH_MU)
    period_min = orbital_period(a, EARTH_MU) / 60.0
    v_circular = np.sqrt(EARTH_MU / a)

    print(f"Circular LEO: |r| = {np.linalg.norm(r):.3f} km (expected {a:.3f})")
    print(f"Circular LEO: |v| = {np.linalg.norm(v):.5f} km/s (expected {v_circular:.5f})")
    print(f"Circular LEO: period = {period_min:.2f} min (ISS ~92.7 min)")

    assert np.isclose(np.linalg.norm(r), a)
    assert np.isclose(np.linalg.norm(v), v_circular)


def check_elliptical_apsides():
    """Periapsis/apoapsis distances should match a(1-e) and a(1+e)."""
    a, e = 26600.0, 0.74  # Molniya-like
    i = np.radians(63.4)

    r_peri, _ = elements_to_state(a, e, i, raan=0.0, argp=0.0, nu=0.0, mu=EARTH_MU)
    r_apo, _ = elements_to_state(a, e, i, raan=0.0, argp=0.0, nu=np.pi, mu=EARTH_MU)

    print(f"Elliptical: r_periapsis = {np.linalg.norm(r_peri):.3f} km (expected {a * (1 - e):.3f})")
    print(f"Elliptical: r_apoapsis  = {np.linalg.norm(r_apo):.3f} km (expected {a * (1 + e):.3f})")

    assert np.isclose(np.linalg.norm(r_peri), a * (1 - e))
    assert np.isclose(np.linalg.norm(r_apo), a * (1 + e))


if __name__ == "__main__":
    check_circular_leo()
    print()
    check_elliptical_apsides()
    print("\nAll checks passed.")
