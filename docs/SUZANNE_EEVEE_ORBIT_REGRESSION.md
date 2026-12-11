# Suzanne quality incident: EEVEE camera-orbit regression (v0.3.12)

**Status: BLOCKER.** The current Simplify code does **not** satisfy acceptable
visual fidelity for a common real mesh (Blender's Suzanne). This is observed
in the user's Bforartists screenshots and independently reproduced with a
small Bforartists 3.5.1 EEVEE test scene. The test runner deliberately exits
with failure. Do **not** interpret Python-unit / GitHub Actions PASS as a
passing appearance or production-readiness result.

## Reproduction

Run in the supplied Bforartists 3.5.1 AppImage, from repo root:

```bash
EGL_PLATFORM=surfaceless /path/to/AppRun -b --factory-startup \
  --python-exit-code 1 --python scripts/qa_suzanne_eevee_bfa.py
```

This produces source and impostor EEVEE PNGs and `qa_suzanne_eevee/metrics.json`.
The script creates Suzanne, a simple opaque Principled material, two EEVEE
area lights and a perspective camera orbiting 0°, 35°, 40°, 45°, 50°, 55°,
90°. Image size 260×260, viewport scene sample count 8, six 128×128 beauty
view captures, render samples 8. Four datasets:

1. Original mesh at all camera angles.
2. Legacy **Baseline** crossed-card impostor, with the corrected *unlit
   display of pre-lit EEVEE beauty* to avoid second lighting pass.
3. Single Plane 32 coarse + 3 refinement steps, with multiview=0 and
   layered visibility off (the old Single default).
4. Single Plane 32+3, multiview=2, with two-depth visibility guard on (the
   new **best available experimental default** for new scenes).

White-composited per-pixel RGB MAE and silhouette IoU are computed by
`simplify.quality_metrics.compare_rgba`. The difference between proxy and
source *frame-to-frame* image change is measured by `temporal_residual_mae`
for consecutive 5° orbit increments. Lower is better for MAE/residual;
higher is better for IoU. All three proxy configurations FAILED the
**provisional** Suzanne acceptance limits: worst RGB error <= 3.0/255,
minimum silhouette IoU >= 0.98, and 5° temporal residual <= 2.0/255.

### Measured on local test images (2026-12-09)

| Variant | Worst RGB MAE | Worst silhouette IoU | Worst 5° temporal residual | Provisional QA |
|---|---:|---:|---:|---|
| Baseline (corrected emission) | 11.490 | 0.731 | 6.232 | **FAIL** |
| Single old default | 5.622 | 0.665 | 7.382 | **FAIL** |
| Single 32+3, multiview=2, guard on | 3.806 | 0.934 | 5.344 | **FAIL** |

A separate three-view A/B using the exact same Baseline source mesh and
capture showed that changing the Baseline's `Principled BSDF` to
`Transparent BSDF + Emission` improved black-composited RGB MAE:
front **19.345 → 15.847**, diagonal **15.781 → 14.522**, side
**14.091 → 10.635**. The silhouettes did **not** improve. The overlapping
card topology is intrinsically wrong for arbitrary 3D objects; the BSDF
change only fixes double-lighting.

Increasing multiview correction iterations from two to four in another
controlled three-view EEVEE run did not help Suzanne:

| View | 2 iterations RGB MAE | 4 iterations RGB MAE | 2 → 4 silhouette IoU |
|---|---:|---:|---|
| Front | 3.570 | 3.578 | 0.9727 → 0.9724 |
| Diagonal | 3.821 | 3.883 | 0.9630 → 0.9600 |
| Side | 3.796 | 3.804 | 0.9598 → 0.9594 |

Do **not** increase multiview steps merely to hide the distortion.

## Root causes, confirmed vs suspected

**Confirmed from code:** Baseline uses three intersecting, physically
rendered polygons with no depth-resolved mutual occlusion. Its previous
material fed a pre-lit EEVEE beauty capture into a lit Principled BSDF. The
v0.3.12 change switches to emission + transparent mix; this improves
lighting but cannot fix geometry.

**Confirmed from code:** Single Plane's shader chooses the dominant
orthographic source direction by hard comparisons of the three absolute
camera-facing normal components, e.g. `|nx| > |ny|`. At tie boundaries near
45° the selected face can switch abruptly, changing atlas projection and
color even when the camera moves smoothly. The optional multiview
*depth correction* does not blend corresponding colors across those faces.

**Confirmed from testing:** Single Plane's perspective-reconstructed head
is grossly elongated for some diagonal camera angles with the original
single-view depth method. Depth-window guarding + multiview materially
reduces the deformation but has residual dark speckling/disocclusion and
still fails orbit temporal/silhouette checks. A hard face switch is a
plausible source of snapping, but the measured temporal residual is not a
proof that it is the **only** cause.

**Separate viewport problem:** The proxy's `TRACK_TO` constraint points to
the scene camera, not an arbitrary `User Perspective` viewport. However,
the user's observation that **camera orbit itself snaps** confirms that
fixing viewport tracking alone will not solve the renderer.

## Temporary mitigation / product policy

- New scenes default to Single Plane, High 32+3, multiview 2 and layered
  visibility on. This gives substantially better *measured* Suzanne and
  concave torus fidelity than the prior defaults, at extra GPU shader cost
  (**43 vs 37 Image Texture nodes** in the reference High fixture).
- Legacy three-card Baseline is retained for compatibility, but clearly
  marked **visually incorrect** on complex objects.
- Both modes remain **experimental**. No statement of impeccable/excellent
  rendering, EEVEE production readiness, or motion stability is justified.
- Existing `.blend` scene settings may keep older chosen values; defaults
  apply to new settings, not retroactively to saved projects.
- Do not use more coarse depth or post-correction steps as a substitute for
  correct view continuity and true surface visibility.

## Required architectural work before release

1. Replace abrupt six-face color switching with continuous, depth-aware
   multi-view color selection and validate no ghosting around boundaries.
2. Improve surface reconstruction: depth from dominant views alone is
   insufficient for occlusion, thin features and hidden color.
3. Replace 3 crossed-plane Baseline with correct occlusion architecture or
   keep it retired as legacy preview, not production quality.
4. Test Suzanne at many angles, distances and with camera motion; verify
   color, silhouette, geometry proportions and temporal stability *together*.
5. Benchmark real GPU EEVEE compilation, render time and VRAM independently
   of counting shader nodes. Cycles is not the acceptance priority.

Research: [Blender 3.5 Geometry Input](https://docs.blender.org/manual/en/3.5/render/shader_nodes/input/geometry.html),
[Blender Track-To](https://docs.blender.org/manual/en/3.6/animation/constraints/tracking/track_to.html),
[Octahedral Impostors](https://shaderbits.com/blog/octahedral-impostors/),
[Unreal Impostor Baker](https://dev.epicgames.com/documentation/unreal-engine/impostor-baker-plugin-in-unreal-engine).

**Workflow restriction:** All future code work stays in the already-open
Draft PR #1. Main unchanged unless user explicitly requests otherwise.