"""Satellite mesh + orbit-following logic."""

from panda3d.core import Vec4

from physics.kepler import elements_to_state, true_anomaly_at_time
from scene.geometry import make_uv_sphere


class Satellite:
    """A satellite that follows a Kepler orbit, advanced by elapsed sim time."""

    def __init__(self, a, e, i, raan, argp, nu0, mu, km_to_units,
                 radius_units=0.15, color=(1, 0.3, 0.3, 1)):
        self.a = a
        self.e = e
        self.i = i
        self.raan = raan
        self.argp = argp
        self.nu0 = nu0
        self.mu = mu
        self.km_to_units = km_to_units
        self.elapsed = 0.0

        self.node = make_uv_sphere(radius_units, stacks=12, slices=16, name="satellite")
        self.node.setColor(Vec4(*color))

        self.r_km = None
        self.v_km_s = None

    def update(self, dt_sim):
        """Advance by dt_sim seconds of simulated time and move the mesh."""
        self.elapsed += dt_sim
        nu = true_anomaly_at_time(self.a, self.e, self.mu, self.nu0, self.elapsed)
        r, v = elements_to_state(self.a, self.e, self.i, self.raan, self.argp, nu, self.mu)
        self.r_km = r
        self.v_km_s = v
        self.node.setPos(*(r * self.km_to_units))
