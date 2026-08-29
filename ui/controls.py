"""Mouse-drag orbit camera and orbit-reshaping sliders."""

import math

import numpy as np
from direct.gui.DirectGui import DirectLabel, DirectSlider
from direct.showbase.DirectObject import DirectObject
from panda3d.core import TextNode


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


class TimeScaleSlider:
    """Slider to slow down, pause, or speed up simulated time."""

    def __init__(self, time_scale_range, initial_time_scale, on_change):
        self._on_change = on_change

        self.label = DirectLabel(
            text="", scale=0.05, pos=(-1.2, 0, -0.85), text_fg=(1, 1, 1, 1),
            frameColor=(0, 0, 0, 0),
        )
        self.slider = DirectSlider(
            range=time_scale_range, value=initial_time_scale, pageSize=100,
            pos=(-1.0, 0, -0.92), scale=0.3, command=self._changed,
        )

        self._refresh_label()

    def _changed(self):
        self._refresh_label()
        self._on_change(self.slider["value"])

    def _refresh_label(self):
        self.label["text"] = f"Time scale: {self.slider['value']:.0f}x"


class TelemetryHUD:
    """Live position/velocity/altitude readout for the tracked satellite."""

    def __init__(self, body_radius_km):
        self.body_radius_km = body_radius_km
        self.label = DirectLabel(
            text="", scale=0.045, pos=(1.28, 0, 0.92), text_fg=(1, 1, 1, 1),
            text_align=TextNode.ARight, frameColor=(0, 0, 0, 0),
        )

    def update(self, r_km, v_km_s):
        altitude = np.linalg.norm(r_km) - self.body_radius_km
        self.label["text"] = (
            f"Position (km):  x={r_km[0]:9.1f}  y={r_km[1]:9.1f}  z={r_km[2]:9.1f}\n"
            f"Velocity (km/s): x={v_km_s[0]:7.3f}  y={v_km_s[1]:7.3f}  z={v_km_s[2]:7.3f}\n"
            f"Altitude: {altitude:.1f} km"
        )
