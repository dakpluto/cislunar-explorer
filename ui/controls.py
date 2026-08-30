"""Mouse-drag orbit camera and orbit-reshaping sliders."""

import math

import numpy as np
from direct.gui.DirectCheckButton import DirectCheckButton
from direct.gui.DirectGui import DirectButton, DirectEntry, DirectLabel, DirectSlider
from direct.showbase.DirectObject import DirectObject
from panda3d.core import Point3, TextNode, Vec3


class OrbitCamera(DirectObject):
    """Left-drag to orbit, middle-drag to pan, mouse wheel to zoom — the
    target point pans freely, so the camera isn't locked to orbiting the
    origin."""

    def __init__(self, base, target=(0, 0, 0), distance=20.0, azimuth=45.0,
                 elevation=30.0, min_distance=2.0, max_distance=500.0):
        self.base = base
        self.target = Point3(*target)
        self.distance = distance
        self.azimuth = azimuth
        self.elevation = elevation
        self.min_distance = min_distance
        self.max_distance = max_distance
        self._rotating = False
        self._panning = False
        self._last_mouse = None

        self.accept("mouse1", self._start_rotate)
        self.accept("mouse1-up", self._stop_rotate)
        self.accept("mouse2", self._start_pan)
        self.accept("mouse2-up", self._stop_pan)
        self.accept("wheel_up", self._zoom, [0.9])
        self.accept("wheel_down", self._zoom, [1.1])

        base.taskMgr.add(self._update, "orbit_camera_update")
        self._apply()

    def _start_rotate(self):
        self._rotating = True
        self._last_mouse = None

    def _stop_rotate(self):
        self._rotating = False

    def _start_pan(self):
        self._panning = True
        self._last_mouse = None

    def _stop_pan(self):
        self._panning = False

    def _zoom(self, factor):
        self.distance = max(self.min_distance, min(self.max_distance, self.distance * factor))
        self._apply()

    def _update(self, task):
        if self._rotating or self._panning:
            # Poll the raw OS pointer rather than mouseWatcherNode.getMouse():
            # the latter can stop updating mid-drag on some Windows setups
            # even though button up/down events keep arriving correctly.
            win = self.base.win
            if win.hasPointer(0):
                pointer = win.getPointer(0)
                x, y = pointer.getX(), pointer.getY()
                if self._last_mouse is not None:
                    dx = (x - self._last_mouse[0]) / win.getXSize()
                    dy = -(y - self._last_mouse[1]) / win.getYSize()
                    if self._rotating:
                        self._rotate(dx, dy)
                    else:
                        self._pan(dx, dy)
                self._last_mouse = (x, y)
        return task.cont

    def _rotate(self, dx, dy):
        self.azimuth -= dx * 180
        self.elevation = max(-89.0, min(89.0, self.elevation + dy * 180))
        self._apply()

    def _pan(self, dx, dy):
        quat = self.base.camera.getQuat(self.base.render)
        right, up = quat.getRight(), quat.getUp()
        pan_scale = self.distance
        self.target -= right * dx * pan_scale
        self.target -= up * dy * pan_scale
        self._apply()

    def _apply(self):
        az = math.radians(self.azimuth)
        el = math.radians(self.elevation)
        offset = Vec3(
            self.distance * math.cos(el) * math.cos(az),
            self.distance * math.cos(el) * math.sin(az),
            self.distance * math.sin(el),
        )
        self.base.camera.setPos(self.target + offset)
        self.base.camera.lookAt(self.target)


class LabeledSlider:
    """A DirectSlider with a text label above it and a numeric entry box
    beside it, so a value can be dragged or typed in directly."""

    def __init__(self, pos, value_range, value, format_value, on_change,
                 page_size=None, entry_format="{:.2f}"):
        self._format_value = format_value
        self._entry_format = entry_format
        self._value_range = value_range
        self._on_change = on_change

        label_pos = (pos[0], pos[1], pos[2] + 0.06)
        self.label = DirectLabel(
            text="", scale=0.045, pos=label_pos, text_fg=(1, 1, 1, 1),
            text_align=TextNode.ALeft, frameColor=(0, 0, 0, 0),
        )
        self.slider = DirectSlider(
            range=value_range, value=value,
            pageSize=page_size or (value_range[1] - value_range[0]) / 20,
            pos=pos, scale=0.22, command=self._changed,
        )
        entry_pos = (pos[0] + 0.32, pos[1], pos[2] - 0.02)
        self.entry = DirectEntry(
            initialText=entry_format.format(value), scale=0.045, width=6,
            numLines=1, pos=entry_pos, command=self._entry_submitted,
            frameColor=(0.15, 0.15, 0.15, 1), text_fg=(1, 1, 1, 1),
        )
        self._refresh_label()

    @property
    def value(self):
        return self.slider["value"]

    def _changed(self):
        self._refresh_label()
        self._refresh_entry()
        self._on_change()

    def _entry_submitted(self, text):
        try:
            new_value = float(text)
        except ValueError:
            self._refresh_entry()
            return

        lo, hi = self._value_range
        self.slider["value"] = max(lo, min(hi, new_value))
        self._changed()

    def _refresh_label(self):
        self.label["text"] = self._format_value(self.value)

    def _refresh_entry(self):
        self.entry.enterText(self._entry_format.format(self.value))


# (key, label format string, (min, max), default, entry format string)
ORBIT_ELEMENT_SPECS = [
    ("a", "Semi-major axis: {:.0f} km", (6878.0, 56378.0), 42164.0, "{:.0f}"),
    ("e", "Eccentricity: {:.2f}", (0.0, 0.8), 0.0, "{:.3f}"),
    ("i", "Inclination: {:.1f} deg", (0.0, 180.0), 0.0, "{:.1f}"),
    ("raan", "RAAN (Omega): {:.1f} deg", (0.0, 360.0), 0.0, "{:.1f}"),
    ("argp", "Arg. of periapsis (omega): {:.1f} deg", (0.0, 360.0), 0.0, "{:.1f}"),
    ("nu", "True anomaly (nu): {:.1f} deg", (0.0, 360.0), 0.0, "{:.1f}"),
]


class OrbitElementSliders:
    """Sliders for all 6 classical orbital elements, live-updating an orbit."""

    def __init__(self, on_change, defaults=None, top=0.88, spacing=0.13):
        defaults = defaults or {}
        self._on_change = on_change
        self._sliders = {}

        z = top
        for key, fmt, value_range, default, entry_fmt in ORBIT_ELEMENT_SPECS:
            self._sliders[key] = LabeledSlider(
                pos=(-1.0, 0, z), value_range=value_range,
                value=defaults.get(key, default),
                format_value=fmt.format, on_change=self._changed,
                entry_format=entry_fmt,
            )
            z -= spacing

    def _changed(self):
        self._on_change(self.values)

    @property
    def values(self):
        return {key: slider.value for key, slider in self._sliders.items()}


class TimeScaleSlider:
    """Slider to slow down, pause, or speed up simulated time."""

    def __init__(self, time_scale_range, initial_time_scale, on_change):
        self._on_change = on_change
        self._slider = LabeledSlider(
            pos=(-1.0, 0, -0.92), value_range=time_scale_range,
            value=initial_time_scale, format_value="Time scale: {:.0f}x".format,
            on_change=self._changed, page_size=100, entry_format="{:.0f}",
        )

    def _changed(self):
        self._on_change(self._slider.value)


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


LAGRANGE_POINT_COLORS = {
    "L1": (1.0, 0.2, 0.2, 1),
    "L2": (1.0, 0.6, 0.1, 1),
    "L3": (1.0, 1.0, 0.2, 1),
    "L4": (0.2, 1.0, 1.0, 1),
    "L5": (1.0, 0.2, 1.0, 1),
}


LAGRANGE_POINT_DIM_COLOR = (0.4, 0.4, 0.4, 1)


class LagrangePointLegend:
    """Legend mapping each Lagrange point marker to its color; click a name to
    toggle that marker on/off via on_toggle(name, visible)."""

    def __init__(self, on_toggle, pos=(1.28, 0, 0.6), spacing=0.06):
        self._on_toggle = on_toggle
        self._visible = {name: True for name in LAGRANGE_POINT_COLORS}
        self._buttons = {}

        z = pos[2]
        for name, color in LAGRANGE_POINT_COLORS.items():
            self._buttons[name] = DirectButton(
                text=name, scale=0.045, pos=(pos[0], pos[1], z),
                text_fg=color, text_align=TextNode.ARight,
                relief=None, pressEffect=0,
                command=self._toggle, extraArgs=[name],
            )
            z -= spacing

    def _toggle(self, name):
        visible = not self._visible[name]
        self._visible[name] = visible
        self._buttons[name]["text_fg"] = LAGRANGE_POINT_COLORS[name] if visible else LAGRANGE_POINT_DIM_COLOR
        self._on_toggle(name, visible)


class TrackedObjectsPanel:
    """Checklist of tracked objects/orbits — check/uncheck to show/hide each.

    Built incrementally via add_entry() rather than a fixed spec list, so new
    orbit types (orbit families, transfer trajectories, real satellites, ...)
    can register themselves as the scene grows, without redesigning this UI."""

    def __init__(self, pos=(-1.0, 0, -0.05), spacing=0.07, title="Tracked Objects"):
        self._pos = pos
        self._spacing = spacing
        self._next_z = pos[2] - 0.08

        DirectLabel(
            text=title, scale=0.05, pos=(pos[0], pos[1], pos[2]),
            text_fg=(1, 1, 1, 1), text_align=TextNode.ALeft, frameColor=(0, 0, 0, 0),
        )

    def add_entry(self, label, on_toggle, initial=True, color=(1, 1, 1, 1)):
        """Add a checkbox entry. on_toggle(visible) fires when it's clicked."""
        checkbox = DirectCheckButton(
            text=label, scale=0.045, pos=(self._pos[0], self._pos[1], self._next_z),
            text_fg=color, text_align=TextNode.ALeft, indicatorValue=initial,
            command=lambda value: on_toggle(bool(value)),
        )
        self._next_z -= self._spacing
        return checkbox
