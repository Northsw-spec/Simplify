# Two-depth visibility interval — experimental EEVEE test (v0.3.8)

**PR #1 only. OFF by default.** EEVEE in Bforartists 3.5.1 is the target.
This is a geometry-based depth heuristic, not general layered-color or PBR.

## Mathematical basis

For a candidate perspective point `q(t)=p+t*d`, let `z(t)` denote its
normalized inward coordinate in the selected orthographic source-view frame.
A depth texel from the existing RGBA32 OpenEXR atlas holds the nearest
surface depth `D0=R`, the second intersection `D1=G`, a second-hit flag
`B`, and the first-hit occupancy `A`.

The previous first-hit condition accepted `z(t)>D0-epsilon` even
**arbitrarily far behind the second surface**. The optional guard adds:

```text
first_present = A > 0.5
second_present = B > 0.5
front_reached = z(t) > D0 - epsilon
not_past_exit = NOT second_present OR z(t) < D1 + epsilon
accept = first_present AND front_reached AND not_past_exit
         AND u_inside AND v_inside
```

Here `epsilon=0.007` matches the existing near-surface tolerance.
Apply the same guard in coarse ray marching and binary refinement, or the
refinement would no longer refine the same visibility predicate. Where
there is no second hit, no artificial exit plane is introduced.

**No new texture nodes:** reuse G/B from the EXR sample already performed
for R/A. More Math nodes are needed per sample. Enabling the guard also
enables two-layer BVH capture automatically; the original behavior and
RAYBOX special case remain available.

This is **not** a true multi-layer visibility solution. It only constrains
the first interval on one orthographic ray. Disconnected shells, thin
features, alpha cutout, nonmanifold meshes and third+ surfaces can fail.
The extra depth is not a second color atlas; hidden colors are not
reconstructed. Do not silently promote to the default.

## Test method and measured results, 2026-12-09

Source: user-provided Bforartists 3.5.1 AppImage, internal Blender 3.6.0
Alpha API, software OpenGL EGL, **EEVEE**. Orthographic captures 128 px,
8 capture samples, 16 scene samples, 2 multiview post-correction iterations.

Four-view six-color rotated/nonuniform ellipsoid, 16 coarse + 3 refine:
RGB mean absolute error (0–255, lower is better), white composite:

| Angle | Old | Guard | Silhouette IoU old → guard |
|---|---:|---:|---|
| Diagonal | 2.458 | **0.624** | 0.788 → **0.981** |
| Reverse | 4.769 | **0.880** | 0.727 → **0.973** |
| Above | 2.491 | **0.844** | 0.847 → **0.979** |
| Side | 3.313 | **1.224** | 0.870 → **0.983** |

A procedurally generated concave torus at 240×240, 16+3 depth steps:
RGB error **8.599 → 0.972**, silhouette IoU **0.584 → 0.970**.
Small fringe errors remain.

High 32+3 (same multiview settings) completed only 2/4 views before
the software test time budget; RGB errors diagonal **2.538 → 0.657**,
reverse **5.073 → 1.019**. This is a **PARTIAL** run, not full High
validation.

Local pure Python suite **55/55 PASS**; Bforartists two-source generation,
packed atlas and Restore PASS, ZIP installation/enable/disable PASS.
Reopened 16+3 .blend without enabled add-on: maximum RGBA pixel error **0**.
With High 32+3 + 2 multiview passes, the test material had **1450 nodes**
and **43 Image Texture nodes**; no extra texture reads were introduced.

These results apply to the **locally tested implementation**, not an
independent render of the exact GitHub commit. Hardware GPU/VRAM benchmarks,
complex transparency, multi-shell geometry and Cycles are NOT RUN.

## Research

- Layered depth image visibility and disocclusion:
  https://link.springer.com/article/10.1186/s13640-016-0109-6
- Multiple-layer impostors:
  https://www.cs.princeton.edu/courses/archive/spr01/cs598b/papers/schaufler98a.pdf
- Blender 3.5 EEVEE material transparency constraints:
  https://docs.blender.org/manual/en/3.5/render/eevee/materials/settings.html

Continue development in **draft PR #1**. EEVEE before Cycles.
