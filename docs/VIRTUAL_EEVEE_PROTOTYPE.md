# Independent VIRTUAL3 EEVEE baseline (PR #1, research)

> **Current actual Bforartists 3.5.1 verdict (2026-12-09):** Every candidate
> still fails the full Suzanne gate. The best isolated alternate
> `ORBIT` candidate (36×9 perspective captures, 4-neighbor alpha-weighted
> interpolation) yields worst silhouette IoU **0.97817** (needs 0.980),
> RGB MAE **2.96977** (passes 3.0), orbit residual **3.11962**
> (needs at most 2.0). See [current TEST_STATUS.md](TEST_STATUS.md).
> Default `SINGLE` remains experimental and PR #1 stays Draft.
> The historical VIRTUAL3 reference description below documents the first
> rejected candidate; it is **not** the current ORBIT implementation.


**Status:** Implemented as an opt-in analytic/3-plane shader prototype.
There is **no claim of direct source/code parity with Thomas R. Murphy**.
The source audit is in [BCON26_SOURCE_AUDIT.md](BCON26_SOURCE_AUDIT.md).
The original depth ray marcher remains accessible in **Legacy ray/depth
experiment** for comparison. No change to `main`.

## Critical scope and mathematical equivalence

For a ray through a point inside the normalized cube, choosing the
nearest in-bounds plane among three viewer-facing axis planes is
mathematically equivalent to the entry face of a ray/AABB intersection.
The 2,000-ray tests confirm this limited fact. Therefore the current
VIRTUAL3 mode **does not establish a novel visibility or depth solution**.
It does NOT prove recreation of Murphy's length-sort or shader-displacement
formulation. This is a cheap isolated research baseline, not a finished
BCON26 implementation.

Until real Bforartists renders meet the fidelity gates, VIRTUAL3 is
explicitly opt-in. The previously rendered (also imperfect) SINGLE mode
remains the new-scene default. Neither mode is release-ready.

## What differs

- A single physical card remains camera-tracked by a Blender `TRACK_TO`
  constraint. True shader-based camera-facing displacement, user-perspective
  orbit tracking and nonuniform/negative-scale validation are **NOT SOLVED**.
- A stable per-source anchor defines `[-0.5,+0.5]^3`. Geometry Incoming is
  reversed and rotated into this source frame, then analytically intersected
  against three viewer-facing axis planes.
- Each candidate gets a bounded atlas UV and validity flag; the nearest
  *valid virtual plane* is selected before **one Image Texture node**.
- No depth texture is captured in VIRTUAL3 mode. No per-pixel ray marching,
  extra BVH layers or secondary-depth correction are used. Beauty capture is
  displayed with Emission to avoid double-lighting.

### Limitations / reject gates

This is *not* full volumetric reconstruction: alpha holes in the first
selected view do not reveal another candidate; cutout silhouettes, concave
occlusion, oblique distortion, proximity, shadows and PBR can fail. The
coordinate derivation assumes the shader's Geometry Incoming convention
observed in the project's specific AppImage; target BFA runtime must verify.
A graph containing one Image Texture node does not prove one GPU fetch or
better performance. A render completing does not prove visual correctness.

## Tests

- **T0 mathematical reference:** `python -m unittest discover -s tests -v`.
  New tests compare 2,000 deterministic interior rays with the independent
  slab/AABB entry oracle and cover six axis orientations.
- **T1 Bforartists:** `bforartists -b --factory-startup --python-exit-code 1
  --python scripts/smoke_virtual_bfa.py`. Checks shader construction, one atlas node and six color-coded axis-view
  32px EEVEE renders (PNG center-pixel color/alpha assertions). This does **not**
  validate off-axis fidelity. The smoke also tests Generate/Restore,
  no depth layers and owned-resource cleanup. **NOT RUN in current environment.**
- **T2 image fidelity (BLOCKING):** generate one VIRTUAL3 impostor of the six-
  color cube, Suzanne, rotated ellipsoid and thin/transparent objects; compare
  original and proxy at front, 35, 40, 45, 50, 55 degrees and 360-degree
  orbit, including user-perspective and different camera distances. Look for
  seams, elongated silhouettes, face snapping, wrong color and alpha holes.
  **NOT RUN.** `scripts/qa_suzanne_eevee_bfa.py` now adds a
  `virtual3` dataset with per-view RGB, silhouette and orbit residual
  comparisons against the earlier modes. Known-failing legacy modes are
  reported but do not force the new candidate gate to fail. The JSON also
  records view-by-view regression reasons versus `single_high`.
  Reject quality regressions.
- **T3–T5:** stress, hardware timing/export and original product A/B: NOT RUN.

**This is independently derived reference math, not a reconstruction of an
undisclosed production graph.** Source: BCON26 *Imposter Syndrome* talk and
official product docs listed in source audit.

## Bforartists 3.5.1 empirical correction: center-aligned blending

The first actual EEVEE orbit render on the target binary decisively rejected
the earlier nearest-cube-face VIRTUAL3: worst Suzanne silhouette IoU 0.146,
RGB MAE 23.539. Captured renders visibly showed three cube walls. Smoke
tests proved only that the shader rendered and Generate/Restore worked.

CENTER_BLEND_1 replaces nearest cube-face selection with 3 perspective-ray
intersections against the THREE planes through the source CENTER. Each
candidate reads the same beauty atlas via its own Image Texture node,
with signed-axis selection, tile-specific UV bounds, camera-ray angular
weights (absolute direction to the 8th power), and premultiplied-alpha
color fusion. It still uses ONE physical billboard mesh and ONE packed
beauty atlas. There are THREE texture nodes; do not claim one fetch.
No depth-aware occlusion, ghost suppression or exact Murphy replication
is claimed. Suzanne real EEVEE quality gate remains authoritative.

## Alternative research path: ORBIT (not Murphy)

The real Bforartists 3.5.1 experiment on CENTER_BLEND_1 still failed:
worst Suzanne silhouette IoU 0.697 vs SINGLE_HIGH 0.931, caused by
double-exposed facial features at oblique angles. Do not silently use it
as a working default.

A separate, opt-in `ORBIT` candidate captures 24 azimuths x 6
elevations (144 directions) into ONE packed RGBA atlas per source. It
uses a single physical camera-tracked card and one atlas Image Texture.
A constant camera-to-source-center direction selects a single closest
tile for all pixels, avoiding both cubical walls and overlapping cards.
Unlike Murphy's technique, this increases capture count and storage,
and may show discrete frame popping, parallax error, and perspective
differences. Its result must be evaluated using actual Suzanne images;
not assumed to pass merely because it renders.

## Orbit image diagnosis and camera-matched revision

The first target EEVEE ORBIT render passed the lifecycle and showed one
coherent head, but FAILED the strict image gate: worst IoU 0.896 and
RGB MAE 6.778 at 24x6 viewpoints, 128px orthographic capture.
The first problem is a known mismatch: screenshot orbit used a 55 mm
perspective camera, but the orbit captures were orthographic with a
15-degree elevation ring nearest to the 21.8-degree camera elevation.

Revision ORBIT_CAMERA_MATCH_1 now records the source scene camera's type,
lens, sensor and radial distance (or orthographic scale), captures from
36x9 orientations, and scales the physical card to the resulting
perspective frame width. It is an opt-in experimental mode, restricted
to one source per generation with a preflight atlas-capacity guard.
Lens-shifted cameras are explicitly unsupported, not silently
approximated. The BFA3.5.1 image gate is still required; no acceptance
is claimed ahead of real renders. Viewpoints are still nearest-neighbor
and may pop at angle-bin boundaries. Captures are distance-specific.

## ORBIT_ANGULAR_BILINEAR_1 (unaccepted experiment)

The camera-matched 36x9, 256px ORBIT nearest-image test rendered
Suzanne with a coherent single-card head, and improved the *worst*
silhouette from 0.896 to 0.922, RGB MAE from 6.778 to 3.651,
and orbit residual from 7.195 to 3.958. It still FAILED the strict
quality gate and can pop across the 10-degree azimuth bins.

This revision interpolates the nearest 2 azimuth frames x nearest
2 elevation frames (4 texture taps to ONE shared atlas). Color blending
is alpha-premultiplied, with explicit tile/quad bounds; clip threshold
raised to 0.5. These captures differ by 10 degrees horizontally and
20 vertically, rather than the former failed blending of 90-degree
axis captures. This may reduce view popping but can soften/ghost
silhouettes. The new Bforartists image-fidelity test decides; no claim
of accuracy or Murphy parity before it passes.
