# EEVEE capture with source-scene lighting (v0.3.13)

**Status:** A measured improvement to captured *color*, not to geometry.
**PR #1 only**; EEVEE first. No new PR and no change to main.

## Defect

Earlier `capture.temporary_render_scene` created unrelated area lights and
forced `Standard / Medium High Contrast` for every bake. Original scene
lights and the user's exposure/Look were not honored. This made baked beauty
textures disagree with the source even for a correctly projected hit.
Increasing shader nodes or ray-depth samples cannot correct this error.

## Fix

For each source scene, copy display device, color view transform, Look,
exposure and gamma to a disposable EEVEE capture scene. Link the original,
not-hidden-for-render **LIGHT objects** into that scene; do not copy, move,
modify, delete or recreate them. Never invent fill lighting in an unlit scene.
World is inherited as previously. Capture the source using the same static
lighting and color context as the original scene. On exiting, remove only the
temporary capture scene/camera and its temporary images. Original lights
remain linked to their original scene.

The capture is still **beauty, not albedo/normal/roughness/PBR**; emission
is used downstream and cannot react to light changes after baking. Other
objects' shadows, collection/view-layer restrictions, indirect bounce,
compositing, motion and animation are not yet guaranteed to match.

## Reproducible tests

Bforartists 3.5.1 AppImage, software EGL, EEVEE, Suzanne, orthographic
128×128 six-face capture, 8 capture samples; 260×260 beauty reference
from the original mesh, 8 output samples. High 32+3 primary ray steps,
two experimental multiview corrections and two-layer visibility guard.

| Camera | Previous RGB MAE | New RGB MAE | Silhouette IoU |
|---|---:|---:|---|
| Front | 2.883 | **2.146** | unchanged, 0.973 |
| 35° | 3.720 | **3.426** | unchanged, 0.965 |
| 45° | 3.743 | **3.057** | unchanged, 0.942 |
| 55° | 3.438 | **2.588** | unchanged, 0.934 |
| Side | 2.817 | **1.432** | unchanged, 0.955 |

Errors are white-composited mean RGB difference on a 0–255 scale.
Every reported new color value is lower on this specific fixture, but
**the strict Suzanne geometry/temporal gate still fails.** This does not fix
orbit snapping or an elongated head in the legacy mode.

Legacy three-card Baseline: front RGB 11.490→11.860 (**worse**);
45° 9.365→9.157; side 8.912→7.236. Still unusable for faithful geometry.
Do not promote it to production.

- `scripts/smoke_scene_lighting_bfa.py`: actual lamp identity/transform and
  energy/color invariant, matching view settings, six captures, no leaked
  scene objects, and zero synthetic lights in an unlit scene – **PASS**.
- `scripts/smoke_quality_bfa.py`: High 32+3, two source objects, restore
  and packed atlas – **PASS**.
- Local 88/88 Python tests – **PASS**.
- No new shader math nodes or per-frame texture fetches.
- No actual hardware GPU/VRAM benchmarks.

## Unsuccessful alternative (NOT MERGED)

A three-axis beauty blend using
`q(t)=p+t d` and angular weights
`w_i=n_i²/(Σ_j n_j²)` can be continuous across face boundaries.
But the wrong surface may be visible from an auxiliary view. On the local
Suzanne orbit, simple blending produced worst RGB 4.23 vs 3.81 and
depth-gated blending produced minimum silhouette IoU 0.886 vs 0.934.
Both were rejected, not included in the add-on. Correct multi-view
surface correspondence must precede blend-to-remove-popping.

References:
- https://shaderbits.com/blog/octahedral-impostors/
- https://arycama.github.io/2024/10/05/Imposters.html
- https://docs.blender.org/manual/en/3.5/render/eevee/materials/settings.html

The reported A/B measurements come from locally tested code, not an
independent re-run of the exact GitHub tree in Bforartists.
