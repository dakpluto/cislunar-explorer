"""Panda3D app entry point — Phase 1 (Earth/ring/satellite/camera/sliders) plus
Phase 2a: the Moon and the 5 Lagrange points, rotating with the Earth-Moon
synodic frame."""

import math

import numpy as np
from direct.showbase.ShowBase import ShowBase
from panda3d.core import AmbientLight, ClockObject, DirectionalLight, LineSegs, NodePath, Vec4

from physics.constants import EARTH_MOON_DISTANCE, EARTH_MU, EARTH_RADIUS, MOON_RADIUS, MU_EM
from physics.cr3bp import lagrange_points, mean_motion, to_earth_centered_km
from physics.kepler import elements_to_state
from scene.earth import make_earth
from scene.geometry import make_uv_sphere
from scene.moon import make_moon
from scene.satellite import Satellite
from ui.controls import (
    LAGRANGE_POINT_COLORS,
    LagrangePointLegend,
    OrbitCamera,
    OrbitElementSliders,
    TelemetryHUD,
    TimeScaleSlider,
    TrackedObjectsPanel,
)

KM_TO_UNITS = 1.0 / 1000.0  # 1 scene unit = 1000 km
GEO_ALTITUDE_A = 42164.0  # km, circular geostationary radius
DEFAULT_TIME_SCALE = 2000.0  # simulated seconds per real second
LAGRANGE_MARKER_RADIUS = 3.0  # scene units

TIME_SCALE_RANGE = (0.0, 20000.0)  # 0 = paused


def _rotate_z(vec, theta):
    """Rotate a 3-vector about the z-axis by theta radians."""
    c, s = math.cos(theta), math.sin(theta)
    x, y, z = vec
    return np.array([c * x - s * y, s * x + c * y, z])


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
        self.satellite_orbit_visible = True
        self.satellite = Satellite(
            a=GEO_ALTITUDE_A, e=0.0, i=0.0, raan=0.0, argp=0.0, nu0=0.0,
            mu=EARTH_MU, km_to_units=KM_TO_UNITS,
        )
        self.satellite.node.reparentTo(self.render)
        self._rebuild_ring(GEO_ALTITUDE_A, 0.0, 0.0, 0.0, 0.0)

        self.moon = make_moon(MOON_RADIUS * KM_TO_UNITS)
        self.moon.reparentTo(self.render)
        self._moon_km = to_earth_centered_km(np.array([1 - MU_EM, 0.0, 0.0]), MU_EM)

        self.moon_orbit_ring = make_orbit_ring(
            a=EARTH_MOON_DISTANCE, e=0.0, i=0.0, raan=0.0, argp=0.0, mu=EARTH_MU,
            color=(0.6, 0.6, 0.6, 1),
        )
        self.moon_orbit_ring.reparentTo(self.render)

        lagrange_nondim = lagrange_points(MU_EM)
        self._lagrange_points_km = {
            name: to_earth_centered_km(point, MU_EM) for name, point in lagrange_nondim.items()
        }
        self.l_point_markers = {}
        for name, color in LAGRANGE_POINT_COLORS.items():
            marker = make_uv_sphere(LAGRANGE_MARKER_RADIUS, stacks=12, slices=16, name=name)
            marker.setColor(Vec4(*color))
            marker.reparentTo(self.render)
            self.l_point_markers[name] = marker

        self.synodic_theta = 0.0
        self._update_synodic_frame()

        self._setup_lighting()

        camera_distance = EARTH_MOON_DISTANCE * KM_TO_UNITS * 1.3
        self.orbit_camera = OrbitCamera(
            self, distance=camera_distance, azimuth=45.0, elevation=30.0, max_distance=2000.0,
        )

        self.orbit_sliders = OrbitElementSliders(
            on_change=self._on_orbit_elements_changed,
            defaults={"a": GEO_ALTITUDE_A},
        )

        self.telemetry = TelemetryHUD(EARTH_RADIUS)
        self.lagrange_legend = LagrangePointLegend(on_toggle=self._on_lagrange_toggle)

        self.tracked_objects_panel = TrackedObjectsPanel()
        self.tracked_objects_panel.add_entry(
            "Satellite orbit", self._on_satellite_orbit_toggle, color=(1, 1, 0, 1),
        )
        self.tracked_objects_panel.add_entry(
            "Moon orbit", self._on_moon_orbit_toggle, color=(0.7, 0.7, 0.7, 1),
        )

        self.time_scale = DEFAULT_TIME_SCALE
        self.time_slider = TimeScaleSlider(
            TIME_SCALE_RANGE, DEFAULT_TIME_SCALE, self._on_time_scale_changed,
        )

        self.taskMgr.add(self._update, "update_scene")

    def _on_time_scale_changed(self, time_scale):
        self.time_scale = time_scale

    def _on_lagrange_toggle(self, name, visible):
        marker = self.l_point_markers[name]
        if visible:
            marker.show()
        else:
            marker.hide()

    def _on_satellite_orbit_toggle(self, visible):
        self.satellite_orbit_visible = visible
        if visible:
            self.orbit_ring.show()
        else:
            self.orbit_ring.hide()

    def _on_moon_orbit_toggle(self, visible):
        if visible:
            self.moon_orbit_ring.show()
        else:
            self.moon_orbit_ring.hide()

    def _update_synodic_frame(self):
        self.moon.setPos(*(_rotate_z(self._moon_km, self.synodic_theta) * KM_TO_UNITS))
        for name, marker in self.l_point_markers.items():
            point_km = self._lagrange_points_km[name]
            marker.setPos(*(_rotate_z(point_km, self.synodic_theta) * KM_TO_UNITS))

    def _rebuild_ring(self, a, e, i, raan, argp):
        if self.orbit_ring is not None:
            self.orbit_ring.removeNode()
        self.orbit_ring = make_orbit_ring(a=a, e=e, i=i, raan=raan, argp=argp, mu=EARTH_MU)
        self.orbit_ring.reparentTo(self.render)
        if not self.satellite_orbit_visible:
            self.orbit_ring.hide()

    def _on_orbit_elements_changed(self, values):
        a, e = values["a"], values["e"]
        i = math.radians(values["i"])
        raan = math.radians(values["raan"])
        argp = math.radians(values["argp"])
        nu = math.radians(values["nu"])

        self.satellite.a = a
        self.satellite.e = e
        self.satellite.i = i
        self.satellite.raan = raan
        self.satellite.argp = argp
        self.satellite.nu0 = nu
        self.satellite.elapsed = 0.0

        self._rebuild_ring(a, e, i, raan, argp)

    def _update(self, task):
        dt_sim = ClockObject.getGlobalClock().getDt() * self.time_scale

        self.satellite.update(dt_sim)
        self.telemetry.update(self.satellite.r_km, self.satellite.v_km_s)

        self.synodic_theta += dt_sim * mean_motion()
        self._update_synodic_frame()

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
