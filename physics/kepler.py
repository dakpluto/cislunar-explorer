"""Classical orbital elements -> Cartesian state vectors (two-body Kepler)."""

import numpy as np


def elements_to_state(a, e, i, raan, argp, nu, mu):
    """Convert classical orbital elements to a position/velocity state vector.

    Args:
        a: semi-major axis (km)
        e: eccentricity
        i: inclination (rad)
        raan: right ascension of ascending node (rad)
        argp: argument of periapsis (rad)
        nu: true anomaly (rad)
        mu: gravitational parameter of the central body (km^3/s^2)

    Returns:
        (r, v): position vector (km) and velocity vector (km/s), each a
        length-3 numpy array in the central body's inertial frame.
    """
    p = a * (1 - e**2)
    r_mag = p / (1 + e * np.cos(nu))

    r_pf = r_mag * np.array([np.cos(nu), np.sin(nu), 0.0])
    v_pf = np.sqrt(mu / p) * np.array([-np.sin(nu), e + np.cos(nu), 0.0])

    r = _perifocal_to_inertial(raan, i, argp) @ r_pf
    v = _perifocal_to_inertial(raan, i, argp) @ v_pf
    return r, v


def orbital_period(a, mu):
    """Orbital period (s) via Kepler's third law."""
    return 2 * np.pi * np.sqrt(a**3 / mu)


def _perifocal_to_inertial(raan, i, argp):
    """Rotation matrix from the perifocal frame to the inertial frame."""
    cr, sr = np.cos(raan), np.sin(raan)
    ci, si = np.cos(i), np.sin(i)
    cw, sw = np.cos(argp), np.sin(argp)

    return np.array([
        [cr * cw - sr * sw * ci, -cr * sw - sr * cw * ci, sr * si],
        [sr * cw + cr * sw * ci, -sr * sw + cr * cw * ci, -cr * si],
        [sw * si, cw * si, ci],
    ])
