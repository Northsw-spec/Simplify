# Quality-first directive — Simplify

**2026-12-09 — Explicit user decision:** BCON26 is a technical inspiration, not
a cap on samples, shader complexity or quality. Visual fidelity, stable
perspective, accurate depth and future material reconstruction take priority
over achieving one texture lookup. Many additional samples are authorized.

## Depth quality controls

| Profile | March intervals | Depth nodes + color node |
|---|---:|---:|
| Preview | 8 | 10 |
| Standard | 16 | 18 |
| High (default) | 32 | 34 |
| Ultra | 64 | 66 |
| Extreme | 96 | 98 |
| Custom | 4–128 | 6–130 |

These are graph node counts, **not** guaranteed executed GPU texture fetches.
RAYBOX special-case objects retain the one-color-node approach. High-level
settings may compile slowly or fail on some GPUs, and are not yet production
verified.

## Accuracy over premature optimization

- More samples may improve some viewpoints but worsen others. Establish
  quality via fixed-camera A/B render comparisons, not step count alone.
- Improve face transitions, multi-view consistency, alpha, depth data
  precision and PBR; sampling count by itself does not solve all artifacts.
- Record render quality, compile time, frame time, memory and driver details.
- Use resource guards and clear UI warnings; never sacrifice user scene
  data or make unbounded operations to pursue appearance.
- This user decision supersedes prior wording about matching the BCON26
  low-sampler design. That optimization is optional, not a release gate.


## v0.3.2 sub-step refinement — optional and experimental

Following the coarse search, 0–8 bounded binary refinement steps inspect the
first occupied depth interval. Default is 3. The coarse depth hit is selected
using **binary** alpha occupancy rather than blending independent ray distances.
Each refinement adds one depth atlas texture node. High(32)+3 has 37 total
image texture nodes in the DEPTH_MARCH graph (36 depth, 1 color). Special-case
RAYBOX geometry retains one atlas image node.

This can improve the surface intersection on a few test angles, but does not
solve non-dominant face visibility, disocclusion, accurate PBR or shadowing.
The algorithm remains deliberately slower than the BCON26 reference; that
reference is not an allowed quality ceiling. The 64–128-step presets and
8-step refinement maximum still require real GPU/driver performance testing.


## Precision of captured depth data (v0.3.4)

For geometry-derived first-hit depth, the image storage precision is separate
from the number of shader samples. Quantizing normalized depth to 8-bit PNG
can introduce up to ~0.00196 depth error from rounding alone, regardless of
ray-march quality. Simplify therefore packs depth and alpha into **32-bit
floating OpenEXR**; the color/beauty atlas remains 8-bit PNG. A local
AppImage-based numerical roundtrip confirms near float32 error. This can
increase packed scene size, system RAM and GPU memory. Maintain independent
checks for true source geometry occlusion and shader depth quality: a more
precise texture cannot correct a wrong projection model.


## EEVEE before Cycles; node hygiene without quality regression

The primary target is the user-supplied Bforartists 3.5.1 EEVEE render
engine. EEVEE visual correctness and robust production workflows are
required **before** claiming Cycles readiness. Do not equate Blender graph
node count with GPU instructions, frame time or texture fetches. Share exact
math subexpressions and factor affine ray projection; preserve sampling
count unless a controlled EEVEE render establishes equivalent or superior
accuracy. Require image golden regressions, mathematical unit tests and
node budget reporting for changes to shared shader code.
