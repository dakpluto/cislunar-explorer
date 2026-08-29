"""Panda3D app entry point — Milestone 3: Earth, orbit ring, and a satellite
animated in real time by the physics core."""

import numpy as np
from direct.showbase.ShowBase import ShowBase
from panda3d.core import AmbientLight, ClockObject, DirectionalLight, LineSegs, NodePath

from physics.constants import EARTH_MU, EARTH_RADIUS
from physics.kepler import elements_to_state
from scene.earth import make_earth
from scene.satellite import Satellite

KM_TO_UNITS = 1.0 / 1000.0  # 1 scene unit = 1000 km
GEO_ALTITUDE_A = 42164.0  # km, circular geostationary radius
TIME_SCALE = 2000.0  # simulated seconds per real second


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

        orbit_ring = make_orbit_ring(
            a=GEO_ALTITUDE_A, e=0.0, i=0.0, raan=0.0, argp=0.0, mu=EARTH_MU,
        )
        orbit_ring.reparentTo(self.render)

        self.satellite = Satellite(
            a=GEO_ALTITUDE_A, e=0.0, i=0.0, raan=0.0, argp=0.0, nu0=0.0,
            mu=EARTH_MU, km_to_units=KM_TO_UNITS,
        )
        self.satellite.node.reparentTo(self.render)

        self._setup_lighting()

        camera_distance = GEO_ALTITUDE_A * KM_TO_UNITS * 2.2
        self.camera.setPos(camera_distance, -camera_distance, camera_distance * 0.6)
        self.camera.lookAt(0, 0, 0)

        self.taskMgr.add(self._update_satellite, "update_satellite")

    def _update_satellite(self, task):
        dt_sim = ClockObject.getGlobalClock().getDt() * TIME_SCALE
        self.satellite.update(dt_sim)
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
