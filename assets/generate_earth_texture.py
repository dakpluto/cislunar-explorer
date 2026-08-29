"""Generate a placeholder equirectangular Earth texture (no internet access
required). Swap assets/earth_texture.jpg for a real Blue Marble texture later
without changing any scene code.

Run with: python -m assets.generate_earth_texture
"""

import numpy as np
from PIL import Image

WIDTH, HEIGHT = 1024, 512
OCEAN = np.array([25, 60, 120])
LAND = np.array([60, 110, 50])


def main():
    rng = np.random.default_rng(seed=0)

    # Smooth value noise: sum of a few random low-frequency grids, upsampled.
    noise = np.zeros((HEIGHT, WIDTH))
    for scale, weight in ((6, 0.5), (12, 0.3), (24, 0.2)):
        small = rng.random((scale, scale * 2))
        img = Image.fromarray((small * 255).astype(np.uint8))
        noise += weight * np.asarray(img.resize((WIDTH, HEIGHT), Image.BICUBIC)) / 255.0

    land_mask = noise > np.percentile(noise, 62)

    pixels = np.where(land_mask[..., None], LAND, OCEAN).astype(np.uint8)
    Image.fromarray(pixels, mode="RGB").save("assets/earth_texture.jpg", quality=90)
    print("Wrote assets/earth_texture.jpg")


if __name__ == "__main__":
    main()
