"""Sanity-check the CR3BP core: Lagrange points and the RK4 integrator.

Run with: python -m physics.validate_cr3bp
"""

import numpy as np

from physics.constants import MU_EM
from physics.cr3bp import _collinear_equation, jacobi_constant, lagrange_points, propagate


def check_collinear_points_are_roots():
    """L1/L2/L3 must satisfy the collinear equation they were solved from."""
    points = lagrange_points(MU_EM)
    for name in ("L1", "L2", "L3"):
        x = points[name][0]
        residual = _collinear_equation(x, MU_EM)
        print(f"{name}: x = {x:.10f}, residual = {residual:.2e}")
        assert abs(residual) < 1e-9


def check_collinear_points_match_reference():
    """Cross-check against widely cited Earth-Moon reference values."""
    points = lagrange_points(MU_EM)
    reference = {"L1": 0.8369151, "L2": 1.1556819, "L3": -1.0050626}
    for name, expected in reference.items():
        x = points[name][0]
        print(f"{name}: x = {x:.7f} (reference ~{expected})")
        assert abs(x - expected) < 1e-3


def check_equilateral_triangle_points():
    """L4/L5 must be exactly 1 (nondim) from both primaries."""
    mu = MU_EM
    p1 = np.array([-mu, 0.0, 0.0])
    p2 = np.array([1 - mu, 0.0, 0.0])
    points = lagrange_points(mu)
    for name in ("L4", "L5"):
        p = points[name]
        d1 = np.linalg.norm(p - p1)
        d2 = np.linalg.norm(p - p2)
        print(f"{name}: distance to primary 1 = {d1:.10f}, to primary 2 = {d2:.10f}")
        assert np.isclose(d1, 1.0)
        assert np.isclose(d2, 1.0)


def check_jacobi_constant_conserved():
    """Propagating should conserve the Jacobi constant if the equations of
    motion and RK4 integrator are implemented correctly. This particular
    initial condition happens to pass very close to the Moon (~1460 km at
    closest approach), a genuinely stiff near-singular encounter, so it needs
    a fine step size to stay accurate."""
    mu = MU_EM
    state0 = np.array([0.9, 0.05, 0.0, 0.0, 0.3, 0.0])
    c0 = jacobi_constant(state0, mu)

    _times, states = propagate(state0, mu, t_span=(0.0, 2.0), dt=0.0001)
    c_final = jacobi_constant(states[-1], mu)

    print(f"Jacobi constant: initial = {c0:.10f}, final = {c_final:.10f}")
    assert np.isclose(c0, c_final, atol=1e-5)


if __name__ == "__main__":
    check_collinear_points_are_roots()
    print()
    check_collinear_points_match_reference()
    print()
    check_equilateral_triangle_points()
    print()
    check_jacobi_constant_conserved()
    print("\nAll checks passed.")
