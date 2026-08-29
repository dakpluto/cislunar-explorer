"""Earth sphere mesh + texture."""

from panda3d.core import Texture

from scene.geometry import make_uv_sphere


def make_earth(radius, texture_path, stacks=32, slices=64):
    """Build a textured Earth NodePath of the given radius (scene units)."""
    earth_np = make_uv_sphere(radius, stacks, slices, name="earth")

    texture = Texture()
    texture.read(texture_path)
    earth_np.setTexture(texture)

    return earth_np
