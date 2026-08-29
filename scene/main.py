"""Panda3D app entry point — Milestone 4: orbit camera and live orbit-shape
sliders, on top of the Earth/ring/satellite scene."""

import numpy as np
from direct.showbase.ShowBase import ShowBase
from panda3d.core import AmbientLight, ClockObject, DirectionalLight, LineSegs, NodePath

from physics.constants import EARTH_MU, EARTH_RADIUS
from physics.kepler import elements_to_state, true_anomaly_at_time
from scene.earth import make_earth
from scene.satellite import Satellite
from ui.controls import OrbitCamera, OrbitShapeSliders, TelemetryHUD, TimeScaleSlider

KM_TO_UNITS = 1.0 / 1000.0  # 1 scene unit = 1000 km
GEO_ALTITUDE_A = 42164.0  # km, circular geostationary radius
DEFAULT_TIME_SCALE = 2000.0  # simulated seconds per real second

ALTITUDE_RANGE = (500.0, 50000.0)  # km above Earth's surface
ECCENTRICITY_RANGE = (0.0, 0.8)
TIME_SCALE_RANGE = (0.0, 20000.0)  # 0 = paused


def make_orbit_ring(a, e, i, raan, argp, mu, segments=180, color=(1, 1, 0, 1)):
    """Draw a closed orbit path by sampling true anomaly around the ellipse."""
    segs = LineSegs()
    segs.setColor(*color)
    segs.setThickness(2.0)

    for k in range(segments + 1):
        nu = 2 * np.pi * k / segments
        r, _ = elements_to_state(a, e, i, raan, argp, nu, mu)
        point = r * KM_TO_UNITS
        if k == 0:
            segs.moveTo(*point)
        else:
            segs.drawTo(*point)

    return NodePath(segs.create())


class CislunarExplorer(ShowBase):
    def __init__(self):
        super().__init__()

        self.disableMouse()
        self.setBackgroundColor(0, 0, 0.02)

        earth = make_earth(EARTH_RADIUS * KM_TO_UNITS, "assets/earth_texture.jpg")
        earth.reparentTo(self.render)

        self.orbit_ring = None
        self.satellite = Satellite(
            a=GEO_ALTITUDE_A, e=0.0, i=0.0, raan=0.0, argp=0.0, nu0=0.0,
            mu=EARTH_MU, km_to_units=KM_TO_UNITS,
        )
        self.satellite.node.reparentTo(self.render)
        self._rebuild_ring(GEO_ALTITUDE_A, 0.0)

        self._setup_lighting()

        camera_distance = GEO_ALTITUDE_A * KM_TO_UNITS * 2.2
        self.orbit_camera = OrbitCamera(self, distance=camera_distance, azimuth=45.0, elevation=30.0)

        self.sliders = OrbitShapeSliders(
            altitude_range=ALTITUDE_RANGE,
            eccentricity_range=ECCENTRICITY_RANGE,
            initial_altitude=GEO_ALTITUDE_A - EARTH_RADIUS,
            initial_eccentricity=0.0,
            on_change=self._on_orbit_shape_changed,
        )

        self.telemetry = TelemetryHUD(EARTH_RADIUS)

        self.time_scale = DEFAULT_TIME_SCALE
        self.time_slider = TimeScaleSlider(
            TIME_SCALE_RANGE, DEFAULT_TIME_SCALE, self._on_time_scale_changed,
        )

        self.taskMgr.add(self._update_satellite, "update_satellite")

    def _on_time_scale_changed(self, time_scale):
        self.time_scale = time_scale

    def _rebuild_ring(self, a, e):
        if self.orbit_ring is not None:
            self.orbit_ring.removeNode()
        self.orbit_ring = make_orbit_ring(a=a, e=e, i=0.0, raan=0.0, argp=0.0, mu=EARTH_MU)
        self.orbit_ring.reparentTo(self.render)

    def _on_orbit_shape_changed(self, altitude, eccentricity):
        a = EARTH_RADIUS + altitude

        # Preserve the satellite's current orbital phase so reshaping the
        # orbit doesn't teleport it back to periapsis.
        current_nu = true_anomaly_at_time(
            self.satellite.a, self.satellite.e, EARTH_MU,
            self.satellite.nu0, self.satellite.elapsed,
        )
        self.satellite.a = a
        self.satellite.e = eccentricity
        self.satellite.nu0 = current_nu
        self.satellite.elapsed = 0.0

        self._rebuild_ring(a, eccentricity)

    def _update_satellite(self, task):
        dt_sim = ClockObject.getGlobalClock().getDt() * self.time_scale
        self.satellite.update(dt_sim)
        self.telemetry.update(self.satellite.r_km, self.satellite.v_km_s)
        return task.cont

    def _setup_lighting(self):
        ambient = AmbientLight("ambient")
        ambient.setColor((0.25, 0.25, 0.28, 1))
        self.render.setLight(self.render.attachNewNode(ambient))

        sun = DirectionalLight("sun")
        sun.setColor((1, 1, 0.95, 1))
        sun_np = self.render.attachNewNode(sun)
        sun_np.setHpr(45, -30, 0)
        self.render.setLight(sun_np)


def main():
    app = CislunarExplorer()
    app.run()


if __name__ == "__main__":
    main()
