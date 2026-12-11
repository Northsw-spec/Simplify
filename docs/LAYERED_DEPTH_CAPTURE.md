# Two-layer orthographic BVH capture – Simplify 0.3.7

**Experimental DATA FOUNDATION, not finished layered-depth rendering.**
**Primary target: Bforartists 3.5.1 EEVEE; Cycles later.**

## Why multiple depth surfaces?

A first-hit depth map discards geometry behind the first triangle, making
novel-view disocclusion impossible to reconstruct accurately from a single
surface. *Layered Depth Images* (Shade et al., SIGGRAPH 1998) established
a multi-depth representation for image-based rendering. Visibility-aware
view-dependent texturing (Debevec, Yu and Borshukov, 1998) likewise
motivates checking which source view really sees a surface.

**No claim of solved occlusion is made.** This implementation captures
extra geometric data only; the EEVEE shader still reads first-hit R/A.
It neither blends source color views nor reconstructs hidden material.

## Data contract

Each orthographic source ray runs against the **evaluated mesh BVH**.
For the optional second layer, start a second BVH ray just behind the
first hit to avoid immediately re-hitting the same triangle. Both
surface depths share the normalized cube-face definition:

`d = clamp(0.5 - dot(hit_world - center, outward) / side, 0, 1)`.

Only hits with `d_second > d_first + 2 * epsilon_world/side` are stored,
where `epsilon_world = max(side * 1e-5, 1e-7)`. The first hit remains
bit-for-bit unmodified. The origin of the next ray is transformed from
world into source local coordinates for mirrored/rotated/nonuniform
object transforms.

The **existing one 32-bit RGBA OpenEXR atlas** encodes:

| Channel | First-hit default | Optional two-layer capture |
|---|---|---|
| R | nearest depth | nearest depth, unchanged |
| G | nearest depth | second depth (0 if absent) |
| B | nearest depth | second occupancy (1 or 0) |
| A | first occupancy | first occupancy, unchanged |

The first-hit shader reads R and A and does not use second-layer G/B.
There is **no additional GPU texture**, **no shader node**, and **no
additional runtime texture lookup** associated with optional capture.
CPU generation performs an extra raycast for each nonempty first hit,
so capture is slower. The option is OFF by default and explicitly
labelled **data only, not yet rendered**.

## Local verification, 2026-12-09

Source: user-provided Bforartists-3.5.1.AppImage (embedded Blender
3.6.0 Alpha), Linux x86_64 software OpenGL EGL.

- **50/50 pure Python unit tests PASS**, including six first/second
  packing, occupancy and invalid-order tests.
- A cube at 64x64 × six faces yields **24,576** valid second-surface
  pixels. An open plane correctly yields no second hit along its
  normal. A rotated/mirrored/nonuniform ellipsoid yields **3,596**
  second-surface pixels at 32x32 × six views.
- In both single- and two-layer captures, normalized first-hit depth R
  and first-hit occupancy A remain exactly equal on tested geometry.
- **OpenEXR** second depth G and occupancy B survive independent image
  reload from a packed atlas, with **41,488** valid second-depth pixels
  observed in the test 128x128 six-face ellipsoid capture.
- **EEVEE Smoke PASS:** 8 coarse steps and zero refinement use 10
  Image Texture nodes (9 depth + 1 color) even with secondary depth
  enabled; sources restore and owned atlases clean up.
- **Four-view golden regression PASS:** with option OFF or ON, EEVEE
  RGBA render pixels match the previous v0.3.6 baseline at four
  fixed views (maximum difference 0). Expected: G/B are not used.
- **.blend persistence PASS:** the saved two-layer single-plane
  source renders exactly the same RGBA pixels after reopen without
  the add-on enabled.
- Illustrative BVH CPU capture on 64x64 cube, six faces took about
  **0.05 s first-hit** vs **0.09 s first+second** on this AppImage,
  NOT a controlled hardware CPU/GPU benchmark.

## Important limits

- A "second hit" is the second encountered mesh surface; it may be the
  back face of a shell, not a second disjoint object. Two hits cannot
  encode three or more independently overlapping layers.
- Thin surfaces closer than the raycast epsilon may be merged; evaluate
  on additional thin/coplanar/concave and alpha-cutout fixtures.
- **Material transparency is not captured by geometric BVH**. An open
  plane gives one hit even though its material may display both sides.
- The second-layer color, normal, PBR, shadow, surface visibility and
  true multilayer compositing remain **NOT IMPLEMENTED**.
- Hardware GPU/VRAM, general Eevee responsiveness and export not measured.
- Further EEVEE integration must be opt-in and accepted by visual golden
  tests; preserve the first layer, material/data integrity and rollback.

## Research references

- J. Shade et al., *Layered Depth Images*, SIGGRAPH 1998:
  https://www.microsoft.com/en-us/research/publication/layered-depth-images/
- P. Debevec et al., *Efficient View-Dependent Image-Based Rendering with
  Projective Texture-Mapping*, 1998:
  https://www2.eecs.berkeley.edu/Pubs/TechRpts/1998/5676.html
- Blender 3.5 EEVEE material settings:
  https://docs.blender.org/manual/en/3.5/render/eevee/materials/settings.html
