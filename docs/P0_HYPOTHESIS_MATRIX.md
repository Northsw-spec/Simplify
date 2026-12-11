# P0 competing hypotheses: full-sphere camera continuity

**2026-12-11.** Same Draft PR #1. **No 360-degree P0 acceptance is claimed.**
This is a falsification checklist for the actual *shader/runtime* instead of
repeating only the near-center singularity investigation. The release
requirement remains zero visible snapping during **free 3D viewport** orbit
and rendered-camera animation, all elevations, distances, speeds, scene
intersections, and roll. EEVEE in Bforartists 3.5.1 is primary.

| Independent hypothesis | Why it can cause a sudden visible change | Evidence / falsification test | Status |
| --- | --- | --- | --- |
| H01. Azimuth 0/360 wrapping | GPU modulo, floor and four neighboring capture indices switch | `azimuth_seam` actual RGBA triplet | Local test added; full 36 bins pending |
| H02. Angular bin weight/velocity | Hermite C1 weights are zero-slope at every capture bin: temporal slowdown even if no value jump | `azimuth_bin`, `elevation_bin`, independent first-order motion | Not solved; compare non-stalling 4-tap spline kernel |
| H03. Polar coordinate singularity | azimuth undefined at poles; arbitrary camera roll in naive look-at basis | **Continuously transported** frames through both poles; not a new look-at at each azimuth | Local test added |
| H04. Camera roll while fixed at pole | spatial reprojection rotates while capture basis is canonical | north/south pole roll triplets | Local test added |
| H05. Viewport CAMERA coordinate convention | runtime CAMERA->WORLD vector transform may differ in freely navigated VIEW_3D versus render camera | free-viewport interactive recorded sequence | **NOT VERIFIED; not covered by headless render-camera tests** |
| H06. Eye-plane singularity/cancellation | selection vector can become zero and view may reverse | exact opposed-eye-plane alpha and prior EEVEE zero-vector guard | Partial fix in previous commit, not global P0 |
| H07. Physical shell face switch | binary `inside_or_near` selects front/back shell face at a threshold, potentially changing depth/coverage | `hard_shell_gate`, `diagonal_shell_gate`, and center alpha | Local test added; depth continuity not solved |
| H08. Camera crosses shell surface | camera near clip may hide the front face before the rear face becomes valid | `actual_shell_surface`, all-pixel midpoint | Local test added |
| H09. Transparency ordering | EEVEE BLEND transparency is not guaranteed sorted per-pixel or per-triangle; double layers can appear or disappear | 50%-alpha atlas, center alpha across shell and oblique paths | Local test added; real scene occlusion pending |
| H10. Perspective/orthographic divergence | ortho selection must use orientation, perspective uses camera location | existing dedicated orthographic EEVEE smoke, perspective paths here | Partial |
| H11. Near-center/far-range transitions | smooth near-field correction may still produce finite precision view or UV discontinuities | `source_center`, `far_zoom` | Local test added |
| H12. Source-object transforms | mirroring, negative scale, non-uniform transforms and Euler/rotation frame mismatch | rotated/negative-scale actual EEVEE tests | **NOT VERIFIED** |
| H13. Occlusion depth changes | switching from near shell face to far face changes depth despite identical 2D color | test scene intersecting shell with foreground/opaque object | **NOT VERIFIED; architectural risk** |
| H14. Baked-view geometry correspondence | first-hit XYZ can change which source surface is selected at capture boundaries | 324-view real Suzanne, elevation-varying P0 and first-order motion | **NOT VERIFIED; single elevation previously checked** |
| H15. Angular/viewport timing | correct camera render does not prove that UI GPU redraw keeps up under fast orbit | real VIEW_3D capture with frame interval measurement | **NOT VERIFIED** |
| H16. Texture filtering/mipmap/atlas bleed | CLIP, half-texel inset and per-tile UV clipping may change contributions across captures | asymmetric spatial-gradient atlas, close angle triplets, higher-res controls | Partial |
| H17. Extreme viewing rays | tangencies / denominator zero may lead to NaN or huge UV before clamping | parallel ray analytic and EEVEE grazing-ray suite | **NOT VERIFIED** |
| H18. Temporal scoring false positives/negatives | invisible RGB changes create fake jumps; over-blur can hide frozen images | premultiplied RGBA **plus** first-order visible motion; source reference needed | Partial |

## Test execution and limitations

Run the fast real-EEVEE script:
```bash
bforartists -b --factory-startup --python-exit-code 1 \
  --python scripts/smoke_orbit_multiaxis_p0_bfa.py
```

It creates **15 physically continuous 3-frame camera trajectories / 45 rendered
frames** with a stationary shell and hidden source, using a 36×9 synthetically
asymmetric 16px atlas. It guards catastrophic alpha disappearance/double
compositing and visible 2nd-difference jumps in 64×64 EEVEE output, with
generous quantization bounds. It also reports first-order visible movement to
expose (not silently accept) frozen interpolation.

**The test intentionally cannot prove P0**: it does not exercise all 324 real
source captures or whole-image optical flow, all distance/roll/clip
combinations, scene intersection, multi-viewport redraw or human-visible
interactive timing. The acceptance matrix must keep these marked NOT VERIFIED.

Blender 3.5 documentation confirms that Alpha Blend ordering is view-dependent:
https://docs.blender.org/manual/en/3.5/render/eevee/materials/settings.html

## Opt-in 4-tap periodic C2 angular candidate (separate hypothesis)

The current two-capture C1 smoothstep weights are value-continuous with
zero derivative at every azimuth capture bin. Thus changing the angular
weights alone cannot preserve first-order motion through each captured
angle. This may produce a perceived stop/go cadence even if no *jump*
occurs. It is an independent problem from the near-center eye-plane
singularity.

Experimental `BSPLINE_AZ` (not the default) uses four periodic azimuth
capture indices `(i-1,i,i+1,i+2)` with a nonnegative cubic B-spline
basis, providing C2-continuous weight curves across the entire 360-degree
seam and generally **nonzero velocity at capture bins**. It combines
these with two pole-safe C1 elevation rows: 8 image texture nodes versus
4 in the existing color-shell baseline. No additional capture images
are needed. The existing four-neighbor C1 default and XYZ shader are
intentionally unchanged pending actual EEVEE A/B evidence.

- Implementation: `simplify/orbit.py`, opt-in keyword
  `p0_angular_kernel='BSPLINE_AZ'` for `make_volumetric_proxy`.
- Independent math tests: `tests/test_orbit_bspline.py` (periodic
  weights, partition of unity, C2 continuity, velocity retention,
  canonical pole behavior and validation).
- Actual Bforartists EEVEE A/B: `scripts/smoke_orbit_bspline_bfa.py`,
  which renders both shaders with a direction-coded color atlas.
- This is a **P0 research option**, not a guarantee of correct motion or
  source fidelity. Spline filtering softens some details and does not
  correct disocclusion, geometry correspondence, viewport redraw timing
  or perspective camera-distance mismatch.

**Explicit status: P0 full 360° still NOT VERIFIED.** Once genuine source
and interactive free-viewport footage corroborate a superior behavior,
a project-level choice of default can be justified by measured evidence,
not just a green shader compilation test.

## Opt-in rasterization-shell face-policy A/B: H07/H08/H09/H13

A third, independent candidate removes the discontinuous whole-object
`inside_or_near` switch. `p0_shell_face_policy='BACKFACE_ONLY'` samples
only the *exit* / backfacing surface for both outside and inside the
stationary envelope. Since all envelope fragments share the same ray-to-
virtual-plane mapping, it should avoid changing the physical face at
an arbitrary camera-distance threshold.

**Important competing failure hypothesis:** always using the far
shell raster surface can put its physical depth BEHIND other scene
geometry or even beyond the camera's far clip. These are potential
P0 visual disappearance/occlusion failures, not 'mere P1 fidelity',
and they must be measured before promotion. Original
`LEGACY_SWITCH` remains the default. Neither A/B has been accepted.

Real EEVEE experiment:
`scripts/smoke_orbit_shell_policy_bfa.py` compares the two policies
on axial/diagonal camera crossings, poles, at the exact shell surface,
near the center, and with an intentionally short far clipping plane.
A direction-coded 50%-opaque atlas detects double layers and missing
coverage. It also reports whole-image RGBA differences, but cannot
prove correctness of scene foreground occlusion or free 3D viewport
timing.

## Explicit full-sphere actual-source acceptance instrument

`scripts/qa_orbit_fullsphere_suzanne_bfa.py` is a **manual-only**
Bforartists 3.5.1 EEVEE research gate. It targets the **stationary**
`ORBIT_XYZ_ENVELOPE` or `ORBIT_ENVELOPE` rather than the older
**rotating single-quad** `ORBIT` candidate used by the legacy
`qa_orbit_p0_suzanne_bfa.py` script. The two must not be conflated.

The script makes 324 atlas slots from genuine Suzanne EEVEE captures
(254 rendered distinct views; 70 reused canonical polar views),
optionally bakes source XYZ via BVH, and evaluates original Suzanne
against a source-hidden static proxy for camera paths crossing azimuth
bins, elevation bins, both poles, pole roll, center and zoom. It reports
visible premultiplied RGBA second difference, relative excess, and
first-order motion retention; each path is represented by 3 matched
camera poses. It fails on detected local temporal jumps or frozen
motion in its sampled trajectories.

**Cost controls:** A preflight bound counts 254 source renders plus
6 reference/proxy renders per track, and requires explicit
`SIMPLIFY_FULLSPHERE_MAX_RENDERED_FRAMES` opt-in for dense testing.
Set `SIMPLIFY_FULLSPHERE_DENSE=1` for all 36 azimuth
boundaries at all 7 nonpolar elevation rings, plus elevation and pole
crossings. `SIMPLIFY_FULLSPHERE_CAPTURE_RES` defaults to 16, and
`SIMPLIFY_FULLSPHERE_OUTPUT_RES` to 64 to keep research viable; those
resolution limits do not prove final fidelity. Artifacts:
`qa_orbit_fullsphere/metrics.json` and per-pose images.

**Status: NOT RUN in official BFA yet.** The added instrument does
not itself certify P0, does not verify interactive VIEW_3D redraw timing,
and cannot guarantee no image-space jumps for every possible continuous
camera path. Real-world EEVEE P0 acceptance stays blocked.

## Opt-in manual A/B controls in the Bforartists sidebar

The addon sidebar can expose **P0 Angular Kernel** under
`ORBIT_ENVELOPE`: `C1` (unchanged default) and `BSPLINE_AZ`
(experimental, 8 color texture nodes). Only the color static-envelope
mode accepts this C2 option; XYZ continues to use the previous
four-neighbor C1 shader until real-source correspondence motion is
validated. The **P0 Shell Face** control is available in static color
and static XYZ envelope: `LEGACY_SWITCH` (unchanged default) versus
`BACKFACE_ONLY` (independent clip/occlusion hypothesis).

The UI still displays **P0 snap-free 360 orbit NOT VERIFIED**. Users
can compare continuous motion in a genuine 3D viewport after rendering
both modes; input controls do not certify the outcome. The headless
BFA test `scripts/smoke_orbit_ui_options_bfa.py` validates that both
options register, persist in scene properties for the session, and
that defaults remain unchanged; an AST test also validates operator
forwarding, including C2 rejection for unsupported XYZ modes.

## Real-source C2-vs-C1 motion countercheck (not synthetic pixels)

`scripts/qa_orbit_bspline_suzanne_bfa.py` reproduces both actual
Bforartists 3.5.1 EEVEE shaders on **genuine** source Suzanne captures
around the real 310-degree bin boundary: the union of five independent
capture poses `290,300,310,320,330` degrees, with actual source
references at `309.5,310.0,310.5` degrees. This union matters:
the spline's four-tap support changes at the 310-degree boundary, so
a mere four tiles would silently use an unrelated placeholder at
309.5 degrees and falsely attribute a failure to the spline.

The controlled A/B reports premultiplied three-frame midpoint
residual plus **first-order motion retention against the original
source** for both C1 and BSPLINE_AZ, without interpreting a low
second derivative as evidence of correct motion. It **does not**
automatically promote C2 on synthetic atlas improvements alone.
The same source geometry, camera and capture FOV are used for both
variants; source is hidden for proxy-only rendering.

This small actual-geometry test does not certify every azimuth,
elevation, zoom distance, scene-depth interaction, fast orbit, or
interactive VIEW_3D redraw. P0 remains NOT VERIFIED pending those.

## 2026-12-11 — real EEVEE falsification of BACKFACE_ONLY and soft transfer

Official real Bforartists 3.5.1 EEVEE
[run 48678621724](https://github.com/Northsw-spec/Simplify/actions/runs/48678621724)
**PASSED the controlled A/B**: legacy and backface-only produced
pixel-identical RGBA in 15 static-shell test poses. **But with a short
camera far clip** the backface-only mode disappeared at the center
(alpha 0) whereas legacy retained alpha 0.502. This is a decisive
counterexample to backface-only as a universal P0 solution. It remains
opt-in research, never default.

A *different* opt-in `SOFT_SWITCH` hypothesis now combines the
near surface and the exit surface over a C1-smooth outside-shell
transition zone of width 0.25 world units. Its independent no-bpy
reference implementation `simplify/orbit_shell_face_math.py` and
`tests/test_orbit_shell_face_math.py` express the intended property:
if both surfaces sample exactly the same virtual-ray color and have
original alpha A, use `A_back=A*w` and
`A_front=A*(1-w)/(1-A*w)`, so their alpha composite is exactly
A throughout the transfer. Naive `A*w` on both surfaces would dip
from alpha 0.5 to 0.4375 at half weight. The actual EEVEE shader
uses this formula and a C1 smoothstep camera-distance transfer.

The EEVEE A/B includes the critical interval from 2.75 (shell
surface) to 3.0 (legacy gate) and an explicitly adverse far
clipping configuration. **Do not infer production-ready depth
behavior from a formula or a synthetic test.** Scene occluders and
Eevee transparency ordering can still cause visual P0 changes.
The original legacy face switching remains the default while
the hypotheses are falsified.

## Graphical 3D viewport P0 screenshots (manual-only, NOT headless)

`scripts/qa_viewport_orbit_interactive_bfa.py` is a GUI-only
Bforartists 3.5.1 Text Editor instrument, not an ordinary headless CI
render script. It finds a visible static Simplify ray-envelope proxy,
records real `VIEW_3D` screenshot files with explicit
`RegionView3D.view_rotation`, distance and perspective while keeping
the proxy transform fixed, and restores the original viewport pose.

Default mode samples all 36 azimuth bin boundaries at two elevations,
both-pole angular crossings, camera roll at the poles and near-shell
zoom. `SIMPLIFY_VIEWPORT_DENSE=1` extends the bins through all seven
nonpolar elevation rows; this requires explicit
`SIMPLIFY_VIEWPORT_MAX_FRAMES` because GUI screenshot I/O is expensive.
The output `manifest.json` includes the camera poses and a PNG list.
To invoke in a graphical Bforartists session, generate a static ray
envelope first, then open and execute this script in the Text Editor.
Do NOT run with `-b`. This is opt-in and changes only the view;
the original view settings are restored in `finally`.

**Important limitation:** scripted viewport redraw/screenshot timings
include PNG I/O. They are NOT a measurement of actual frame pacing
under fast mouse navigation. They also do not replace independent
human examination of every captured contour, depth and viewpoint.
No rendered screenshot sequence is automatically a full P0 PASS.

## 2026-12-11 — real EEVEE C2 Suzanne motion, and near-clip counterexample

**Genuine 5-source-capture EEVEE A/B (run 48679789936):**
At 309.5→310.0→310.5 degrees, original Suzanne first-order
visible motion is 0.2591 then 0.3340. The stationary C1 shell gives
0.1030 (39.8% of source) then 0.1015 (30.4%), whereas opt-in C2
gives 0.1465 (56.5%) and 0.1425 (42.7%). Thus C2 increases measured
motion retention, rather than only changing synthetic RGB values.
The C2 second-order midpoint visible residual is 0.03467 vs 0.03955
for C1 in this local test. C2 is **still slower than the source** and
other elevations, real XYZ, geometry correspondence, viewport redraw
and full 360 orbit are NOT VERIFIED.

**Soft-shell hypothesis failed initial real EEVEE:** The first
`SOFT_SWITCH` implementation assumed that both front/near and
back/exit faces could blend wherever the camera's XYZ coordinate lay
between the physical shell and shell+0.25. At camera x=2.800, the
shell's front face is only 0.05 from the camera, **closer than the
Bforartists render camera's 0.10 near clip**. The first official BFA
run 48679789936 failed its own alpha invariant with center alpha
0.45098 rather than 0.5. This MUST NOT be suppressed as an image
quality issue: it is a P0 visible attenuation.

**Revised experimental hypothesis:** The alpha-conserving transfer
only becomes active beyond a conservative **near-clipping guard**:
`transfer_start = shell_half_extent + max(0.15,
1.5 * capture_camera.clip_start)`. Back/exit alone is selected
inside this protected interval, and the smooth transfer to the
front/entry surface takes a further 0.25 world units. The purely
mathematical reference and dedicated tests were adjusted to this
active clip-plane invariant. The real BFA A/B now checks camera
positions near 2.8, 2.9, 3.025 and 3.15 as well as short far clip.
A changed clip_start after generation or a separately configured
VIEW_3D near clip is **still not inherently tracked**, so this
experimental solution cannot be promoted on scene-camera success alone.
