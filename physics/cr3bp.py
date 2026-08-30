"""Circular Restricted Three-Body Problem: nondimensional rotating-frame
dynamics, Lagrange points, and a fixed-step RK4 propagator.

State vectors are [x, y, z, vx, vy, vz] in nondimensional units: length unit
= primary separation, time unit chosen so the rotating frame has unit angular
rate. Primary 1 (larger body) sits at (-mu, 0, 0), primary 2 at (1-mu, 0, 0).
"""

import numpy as np

from physics.constants import EARTH_MOON_DISTANCE, EARTH_MU, MOON_MU


def effective_potential(x, y, z, mu):
    """Ω(x, y, z): the CR3BP effective (centrifugal + gravitational) potential."""
    r1 = np.sqrt((x + mu) ** 2 + y**2 + z**2)
    r2 = np.sqrt((x - 1 + mu) ** 2 + y**2 + z**2)
    return 0.5 * (x**2 + y**2) + (1 - mu) / r1 + mu / r2


def _potential_gradient(x, y, z, mu):
    r1 = np.sqrt((x + mu) ** 2 + y**2 + z**2)
    r2 = np.sqrt((x - 1 + mu) ** 2 + y**2 + z**2)
    domega_dx = x - (1 - mu) * (x + mu) / r1**3 - mu * (x - 1 + mu) / r2**3
    domega_dy = y - (1 - mu) * y / r1**3 - mu * y / r2**3
    domega_dz = -(1 - mu) * z / r1**3 - mu * z / r2**3
    return domega_dx, domega_dy, domega_dz


def equations_of_motion(t, state, mu):
    """State derivative for the CR3BP rotating-frame equations of motion."""
    x, y, z, vx, vy, vz = state
    domega_dx, domega_dy, domega_dz = _potential_gradient(x, y, z, mu)
    ax = 2 * vy + domega_dx
    ay = -2 * vx + domega_dy
    az = domega_dz
    return np.array([vx, vy, vz, ax, ay, az])


def jacobi_constant(state, mu):
    """Conserved energy-like quantity; used to validate the integrator."""
    x, y, z, vx, vy, vz = state
    omega = effective_potential(x, y, z, mu)
    speed_sq = vx**2 + vy**2 + vz**2
    return 2 * omega - speed_sq


def _rk4_step(state, t, dt, mu):
    k1 = equations_of_motion(t, state, mu)
    k2 = equations_of_motion(t + dt / 2, state + dt / 2 * k1, mu)
    k3 = equations_of_motion(t + dt / 2, state + dt / 2 * k2, mu)
    k4 = equations_of_motion(t + dt, state + dt * k3, mu)
    return state + (dt / 6) * (k1 + 2 * k2 + 2 * k3 + k4)


def propagate(state0, mu, t_span, dt):
    """Fixed-step RK4 propagation. Returns (times, states) arrays."""
    t0, tf = t_span
    n_steps = int(round((tf - t0) / dt))

    times = np.empty(n_steps + 1)
    states = np.empty((n_steps + 1, 6))
    times[0] = t0
    states[0] = state0

    state = np.array(state0, dtype=float)
    t = t0
    for k in range(1, n_steps + 1):
        state = _rk4_step(state, t, dt, mu)
        t += dt
        times[k] = t
        states[k] = state

    return times, states


def _newton_1d(f, x0, mu, tol=1e-12, max_iter=100):
    """Newton-Raphson on a scalar function f(x, mu), derivative by central diff."""
    x = x0
    h = 1e-6
    for _ in range(max_iter):
        fx = f(x, mu)
        dfdx = (f(x + h, mu) - f(x - h, mu)) / (2 * h)
        dx = fx / dfdx
        x -= dx
        if abs(dx) < tol:
            break
    return x


def _collinear_equation(x, mu):
    """∂Ω/∂x restricted to the x-axis (y = z = 0); its roots are L1, L2, L3."""
    r1 = x + mu
    r2 = x - 1 + mu
    return x - (1 - mu) * r1 / abs(r1) ** 3 - mu * r2 / abs(r2) ** 3


def lagrange_points(mu):
    """The 5 Lagrange points as nondimensional (x, y, z) barycentric coordinates."""
    l1_guess = 1 - mu - (mu / 3) ** (1 / 3)
    l2_guess = 1 - mu + (mu / 3) ** (1 / 3)
    l3_guess = -1 - 5 * mu / 12

    l1_x = _newton_1d(_collinear_equation, l1_guess, mu)
    l2_x = _newton_1d(_collinear_equation, l2_guess, mu)
    l3_x = _newton_1d(_collinear_equation, l3_guess, mu)

    l4_l5_x = 0.5 - mu
    l4_l5_y = np.sqrt(3) / 2

    return {
        "L1": np.array([l1_x, 0.0, 0.0]),
        "L2": np.array([l2_x, 0.0, 0.0]),
        "L3": np.array([l3_x, 0.0, 0.0]),
        "L4": np.array([l4_l5_x, l4_l5_y, 0.0]),
        "L5": np.array([l4_l5_x, -l4_l5_y, 0.0]),
    }


def mean_motion():
    """Angular rate (rad/s) of the Earth-Moon rotating frame."""
    return np.sqrt((EARTH_MU + MOON_MU) / EARTH_MOON_DISTANCE**3)


def to_earth_centered_km(nondim_point, mu):
    """Convert a CR3BP nondimensional barycentric point to Earth-centered km,
    still expressed in the rotating (synodic) frame."""
    earth_centered_nondim = np.asarray(nondim_point, dtype=float) + np.array([mu, 0.0, 0.0])
    return earth_centered_nondim * EARTH_MOON_DISTANCE
