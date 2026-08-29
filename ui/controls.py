"""Mouse-drag orbit camera and orbit-reshaping sliders."""

import math

from direct.gui.DirectGui import DirectLabel, DirectSlider
from direct.showbase.DirectObject import DirectObject


class OrbitCamera(DirectObject):
    """Left-drag to orbit, mouse wheel to zoom, around a fixed target point."""

    def __init__(self, base, target=(0, 0, 0), distance=20.0, azimuth=45.0,
                 elevation=30.0, min_distance=2.0, max_distance=500.0):
        self.base = base
        self.target = target
        self.distance = distance
        self.azimuth = azimuth
        self.elevation = elevation
        self.min_distance = min_distance
        self.max_distance = max_distance
        self._dragging = False
        self._last_mouse = None

        self.accept("mouse1", self._start_drag)
        self.accept("mouse1-up", self._stop_drag)
        self.accept("wheel_up", self._zoom, [0.9])
        self.accept("wheel_down", self._zoom, [1.1])

        base.taskMgr.add(self._update, "orbit_camera_update")
        self._apply()

    def _start_drag(self):
        self._dragging = True
        self._last_mouse = None

    def _stop_drag(self):
        self._dragging = False

    def _zoom(self, factor):
        self.distance = max(self.min_distance, min(self.max_distance, self.distance * factor))
        self._apply()

    def _update(self, task):
        mw = self.base.mouseWatcherNode
        if self._dragging and mw.hasMouse():
            mouse = mw.getMouse()
            if self._last_mouse is not None:
                dx = mouse.getX() - self._last_mouse.getX()
                dy = mouse.getY() - self._last_mouse.getY()
                self.azimuth -= dx * 180
                self.elevation = max(-89.0, min(89.0, self.elevation + dy * 180))
                self._apply()
            self._last_mouse = mouse
        return task.cont

    def _apply(self):
        az = math.radians(self.azimuth)
        el = math.radians(self.elevation)
        x = self.distance * math.cos(el) * math.cos(az)
        y = self.distance * math.cos(el) * math.sin(az)
        z = self.distance * math.sin(el)
        self.base.camera.setPos(x + self.target[0], y + self.target[1], z + self.target[2])
        self.base.camera.lookAt(*self.target)


class OrbitShapeSliders:
    """Altitude/eccentricity sliders that reshape an orbit live via on_change."""

    def __init__(self, altitude_range, eccentricity_range, initial_altitude,
                 initial_eccentricity, on_change):
        self._on_change = on_change

        self.altitude_label = DirectLabel(
            text="", scale=0.05, pos=(-1.2, 0, 0.9), text_fg=(1, 1, 1, 1),
            frameColor=(0, 0, 0, 0),
        )
        self.altitude_slider = DirectSlider(
            range=altitude_range, value=initial_altitude, pageSize=1000,
            pos=(-1.0, 0, 0.83), scale=0.3, command=self._changed,
        )

        self.eccentricity_label = DirectLabel(
            text="", scale=0.05, pos=(-1.2, 0, 0.72), text_fg=(1, 1, 1, 1),
            frameColor=(0, 0, 0, 0),
        )
        self.eccentricity_slider = DirectSlider(
            range=eccentricity_range, value=initial_eccentricity, pageSize=0.05,
            pos=(-1.0, 0, 0.65), scale=0.3, command=self._changed,
        )

        self._refresh_labels()

    def _changed(self):
        self._refresh_labels()
        self._on_change(self.altitude_slider["value"], self.eccentricity_slider["value"])

    def _refresh_labels(self):
        self.altitude_label["text"] = f"Altitude: {self.altitude_slider['value']:.0f} km"
        self.eccentricity_label["text"] = f"Eccentricity: {self.eccentricity_slider['value']:.2f}"
