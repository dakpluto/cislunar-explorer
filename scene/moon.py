"""Moon sphere mesh (plain gray placeholder material)."""

from panda3d.core import Vec4

from scene.geometry import make_uv_sphere


def make_moon(radius, stacks=24, slices=48, color=(0.6, 0.6, 0.62, 1)):
    """Build a plain gray Moon NodePath of the given radius (scene units)."""
    moon_np = make_uv_sphere(radius, stacks, slices, name="moon")
    moon_np.setColor(Vec4(*color))
    return moon_np
