"""Earth sphere mesh + texture."""

import math

from panda3d.core import (
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    NodePath,
    Texture,
)


def make_earth(radius, texture_path, stacks=32, slices=64):
    """Build a UV-sphere NodePath of the given radius (scene units), textured
    with an equirectangular image."""
    vformat = GeomVertexFormat.getV3n3t2()
    vdata = GeomVertexData("earth", vformat, Geom.UHStatic)
    vdata.setNumRows((stacks + 1) * (slices + 1))

    vertex = GeomVertexWriter(vdata, "vertex")
    normal = GeomVertexWriter(vdata, "normal")
    texcoord = GeomVertexWriter(vdata, "texcoord")

    for i in range(stacks + 1):
        v = i / stacks
        phi = v * math.pi  # 0 at north pole, pi at south pole
        for j in range(slices + 1):
            u = j / slices
            theta = u * 2 * math.pi

            x = math.sin(phi) * math.cos(theta)
            y = math.sin(phi) * math.sin(theta)
            z = math.cos(phi)

            vertex.addData3(x * radius, y * radius, z * radius)
            normal.addData3(x, y, z)
            texcoord.addData2(u, 1.0 - v)

    triangles = GeomTriangles(Geom.UHStatic)
    for i in range(stacks):
        for j in range(slices):
            a = i * (slices + 1) + j
            b = a + slices + 1

            triangles.addVertices(a, b, a + 1)
            triangles.addVertices(b, b + 1, a + 1)

    geom = Geom(vdata)
    geom.addPrimitive(triangles)

    node = GeomNode("earth")
    node.addGeom(geom)
    earth_np = NodePath(node)

    # UV-sphere winding can come out inverted depending on axis convention;
    # two-sided rendering keeps the sphere visible regardless.
    earth_np.setTwoSided(True)

    texture = Texture()
    texture.read(texture_path)
    earth_np.setTexture(texture)

    return earth_np
