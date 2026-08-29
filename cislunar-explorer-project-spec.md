# Cislunar Explorer

An interactive 3D desktop app for modeling, exploring, and teaching Earth-Moon
orbital mechanics — lunar orbit families (NRHO, DRO, halo orbits), Lagrange
points, and the transfer trajectories that connect them.

## Why this project

Earth-orbit satellite trackers are common. A good interactive tool for
exploring *lunar* orbit families and the low-cost transfer paths between them
is not. This project treats that as the core value, not an add-on.

## Tech stack

- **Language:** Python
- **3D rendering:** Panda3D
- **Orbital mechanics libraries:** `poliastro` / `astropy` (two-body, Hohmann,
  delta-v), `sgp4` (TLE propagation, later phase), custom CR3BP solver for
  three/four-body dynamics
- **Why Python:** real astrodynamics libraries available, fast iteration,
  good AI-assisted coding support

## Design principle: build the central-body abstraction from day one

Every orbiting object stores which body it orbits and that body's
gravitational parameter (mu). The renderer draws position relative to a
parent body. This lets Earth+Moon-only code extend later to the Sun (four-body
problem) and other planets without a rewrite.

---

## Phase 1 — Physics core and static 3D scene

**Milestone 1: Physics core**
Pure Python module. Orbital elements in, position/velocity vectors out.
Kepler two-body math. No graphics yet — validate with printed values or
matplotlib plots.

**Milestone 2: Static 3D scene**
Textured Earth sphere in a Panda3D window, static orbit ring drawn around it.
Confirms the 3D pipeline and camera scale feel right.

**Milestone 3: Live animation**
A satellite object travels along the orbit ring in real time, driven by the
physics core updating every frame.

**Milestone 4: Camera and controls**
Mouse-drag orbit camera, sliders for altitude/eccentricity that reshape the
orbit live.

File structure:
```
orbit-sim/
├── physics/
│   ├── kepler.py        # orbital elements -> position/velocity
│   └── constants.py     # Earth mu, radius, etc.
├── scene/
│   ├── main.py           # Panda3D app entry point
│   ├── earth.py          # sphere mesh + texture
│   └── satellite.py      # satellite mesh + orbit-following logic
├── ui/
│   └── controls.py       # sliders, camera controls
└── assets/
    └── earth_texture.jpg
```

---

## Phase 2 — Earth-Moon CR3BP core

Add the Moon as a second gravitational body. Replace the pure two-body
Kepler engine with a Circular Restricted Three-Body Problem (CR3BP) solver
for anything involving the Moon's gravity meaningfully (i.e. everything past
this point).

**Lagrange points (Tier 1 — do this first)**
- Compute L1, L2, L3 via numerical root-finding on the collinear quintic
- Compute L4, L5 via closed-form equilateral triangle geometry
- Points are fixed in the Earth-Moon *rotating* frame, not inertial — the
  renderer must track system rotation and draw points relative to the
  current Earth-Moon line

**Orbit family library**
- Distant Retrograde Orbit (DRO) — wide stable loop around the Moon
- Near-Rectilinear Halo Orbit (NRHO) — near-polar loop close to the Moon at
  periapsis, far at apoapsis (genuinely 3D, doesn't read in a flat top-down
  view — a good argument for the 3D-first approach)
- L1/L2 halo orbits and Lyapunov orbits
- Each family gets a plain-language "what is this and why does it matter"
  description (DRO = stable long-term cargo loiter orbit; NRHO = low
  station-keeping lunar access, the orbit NASA's Gateway program was
  designed around before its March 2026 pause; L1 halo = classic staging
  point for lunar transfers)
- Halo/NRHO orbits require differential correction (numerical continuation)
  to compute as periodic solutions — implement using published initial
  conditions for known families rather than deriving from scratch

**Delta-v calculator**
- Start with Hohmann transfer between two circular orbits (`poliastro` has
  this built in)
- Extend later to inclination changes and combined maneuvers

---

## Phase 3 — Earth-Moon transfer trajectories

**Direct transfer (build first)**
Apollo-style. Single trans-lunar injection burn, ~3 day flight, high delta-v.
Close enough to CR3BP dynamics to be the first working transfer type, and has
well-documented real mission data to validate against.

**Free return**
A specific direct-transfer trajectory shaped so the spacecraft loops the Moon
and returns to Earth automatically with no additional burn (Apollo 8, and
Apollo 13's abort path). Same engine as direct transfer, different initial
conditions — not new physics.

**Low-energy / ballistic transfer (later — real complexity jump)**
CAPSTONE- and Hiten-style trajectories that ride invariant manifolds through
the Sun-Earth L1/L2 region, using solar gravity to arrive at the Moon for
very little fuel at the cost of weeks of flight time instead of days.
Requires extending the physics core to a four-body model (Sun + Earth + Moon
+ spacecraft), often approximated as patched Sun-Earth and Earth-Moon CR3BP
systems. This shares its underlying math with the DRO/NRHO/halo orbit work
in Phase 2, so tackle them together.

**Mission validation cases**
Chang'e missions used mixed strategies (direct transfers, a free-return test
flight for the Chang'e 5-T1 sample-return rehearsal) — good real-world cases
to validate direct and free-return trajectory code once built.

**Anchor feature:** a DRO-to-NRHO transfer is documented in NASA/Purdue
cislunar staging trade studies as unusually low delta-v. Once the orbit
family library and transfer designer both exist, this becomes a concrete,
explorable example instead of just a remembered fact from a paper.

**Transfer designer UI**
Pick a source orbit family and a destination, compute delta-v and
time-of-flight, animate the resulting transfer trajectory in the 3D scene.

---

## Phase 4 — Real satellite import (lower priority, secondary feature)

- Pull TLE (two-line element) data from Celestrak's public catalog API — no
  key required, searchable by name or NORAD catalog ID
- Parse and propagate with the `sgp4` library (the standard NORAD
  propagation algorithm — matches real-world tracking predictions, not just
  idealized Kepler ellipses)
- Render selected real satellites in the 3D scene for context alongside the
  modeled lunar orbit families

---

## Data pipeline (Phase 4 context)

```
Celestrak TLE feed
        |
Search and import (by name or NORAD ID)
        |
SGP4 propagator (real position/velocity over time)
        |
3D scene (Earth, Moon, selected satellite)
        |
Delta-v calculator (cost of a proposed orbit change)
```

---

## Rough overall roadmap

1. Phase 1 complete: working 2D-Kepler single-body orbit visualizer in 3D
2. Phase 2 complete: Earth-Moon CR3BP core, Lagrange points, DRO/NRHO/halo
   orbit library with descriptions
3. Phase 3 (direct + free return): working Apollo-style transfer trajectories
4. Phase 3 (ballistic/four-body): CAPSTONE/Hiten-style low-energy transfers,
   DRO-to-NRHO anchor demo
5. Phase 4: real satellite import via Celestrak/SGP4, as time allows

Earth+Moon only for now. Architecture should not need to be rewritten to
extend to the Sun or other bodies later — only the central-body abstraction
needs to gain new parent bodies.
