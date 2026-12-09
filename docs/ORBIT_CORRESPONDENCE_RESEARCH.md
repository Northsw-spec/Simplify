# ORBIT P0 reconstruction research — 2026-12-09

**Branch:** feature/bfa351-impostor-foundation; **PR #1** remains Draft. **No claim of achieved snap-free orbit.** The target is Bforartists 3.5.1 EEVEE before Cycles. The supplied AppImage filename says 3.5.1 but its internal runtime string reports **3.6.0 Alpha**; both that distinction and CI's exact official 3.5.1 binary must be retained in test evidence.

## What was proven with real EEVEE

All comparisons below are controlled local experiments with 256×256 Suzanne captures (55 mm lens, radius ~6.462, 8/16-sample EEVEE depending on experiment), rather than a passing test of the entire add-on. RGB MAE is measured on foreground pixels common to the original and proxy. The values come from saved output PNG comparisons.

| Reference and reconstruction at 40° | Silhouette IoU | Foreground RGB MAE |
|---|---:|---:|
| One exact-view billboard, no interpolation (separate front-view experiment) | 0.99739 | 4.36 |
| Two captures (35°, 45°), orthographic UV approximation | 0.99174 | 15.26 |
| Same captures, projective correction of the **billboard plane** | 0.98957 | 16.75 |
| Same captures, screen-aligned UV approximation | 0.98607 | 16.45 |
| Same captures, **ground-truth mesh BVH intersection** at 40° and true 3D reprojected hits | **0.99781** | **2.91** |
| Same captures, **baked 3D per-pixel source positions only** during display, iteratively inverse warped (CPU research, 5 iterations) | 0.98198 | **3.41** |

The ground-truth BVH experiment is **not** a complete impostor because it still raycasts the original mesh at runtime. It is an upper-bound engineering oracle. The baked-XYZ variant never reads original geometry during reprojection and improves color correspondence substantially, but has **holes at occlusion/silhouette boundaries**; its IoU is below the unwarped baseline. These holes may introduce P0 snapping and must not be hidden.

## Why perspective correction was reverted from ORBIT's default

Pinhole projection is mathematically correct when given the true 3D surface point. It is **not** guaranteed to improve images when wrongly treating a billboard fragment as that surface point. At 40°, both IoU and RGB got worse in real target-renderer comparison. Therefore production ORBIT still uses the better A/B-measured approximate mapping while a new geometry-aware backend is developed.

The pure no-bpy pinhole oracle in \`simplify/orbit_projection_reference.py\` and 12,000-point tests remain as future backend references, **not** a claim that the camera-only warp fixed appearance.

## Architecture path for a genuinely smooth orbit

1. **Keep one physical front-facing plane; never expose physical cross-card edges.**
2. In preprocessing, bake the **first visible 3D source hit** for each perspective capture, into an RGBA floating-point position atlas using the existing source frame and deterministic bottom-left atlas layout. This is the new \`simplify/baked_correspondence.py\` foundation.
3. At display time, use the atlas (not the original mesh) to iteratively invert the projection for a target pixel, then sample the neighboring beauty views at corresponding *surface points*. Interpolate continuously over azimuth/elevation including canonical polar captures.
4. Address boundary holes, overlap, disocclusion, and layer depth separately. Surface correspondence must not switch abruptly between depth layers; use multiple layers/confidence or another verified continuous representation as needed.
5. Verify in real 3.5.1 EEVEE with both dense continuous viewport orbit and rendered 360° sequence, multiple elevations and distances. Record abrupt temporal changes separately from color/shadow/detail fidelity. Any snap is **P0 FAILED**; static texture, lighting, and occlusion fidelity are P1, except if they cause temporal snapping.

## Tests and limitations

- Local independent geometry study: 12,000 exact pinhole ray comparisons passed; 324 camera-basis orthogonality checks passed.
- Supplied AppImage: 64px Suzanne XYZ capture at 35° and 45° passed (657 and 650 ray hits).
- New repository T1 smoke: \`scripts/smoke_orbit_positions_bfa.py\`, tested in real BFA prior to publication via equivalent local geometry.
- Captures are not yet integrated into the live ORBIT shader. Full 324-view capture throughput, GPU memory, min/max depth handling, negative transforms, source animation, multi-layer occlusion, viewport timing and continuity are NOT VERIFIED.
- **Do not mark P0-ORBIT verified or merge PR #1.**


## Real EEVEE shader proof (not merged into user-facing ORBIT)

The same two baked XYZ views (35°, 45°) were sampled by a material shader
running in the **user-supplied AppImage**. The first GPU candidate iteratively
inverted surface positions with **5 steps per view** (12 Image Texture nodes,
395 Blender shader nodes), with RGB MAE **5.18** but silhouette IoU **0.91642**
due to missing/unstable edge hits.

A second version preserves the **baseline planar-image silhouette/alpha**
and uses the baked XYZ solution only where it has valid surface-position
confidence. This real EEVEE shader contained **14 Image Texture nodes and
441 shader nodes** in the two-view research fixture. At 40° it achieved:
- **silhouette IoU 0.99174**, equal to the baseline planar UV shader;
- **foreground RGB MAE 5.68** instead of **15.26** baseline;
- **RGBA image MAE 2.359** instead of **3.280** baseline.

The result is a reproducible technical lead, NOT a finished ORBIT mode:
the fixture only represents two captures and one camera elevation, and it
has not been integrated into the product's 36×9 image atlas. It does NOT prove
fully smooth camera navigation or correct disocclusion, animation, lighting,
PBR or shadow. A full multi-view backend requires confidence blending,
float-data atlas padding in all XYZ channels, careful image ownership,
capture cost controls and dense P0 transition gates. P0 remains FAILED /
NOT VERIFIED until continuous viewport and render orbits have been tested.


## Opt-in 324-view XYZ shader integration — implementation status

A new selectable `ORBIT_XYZ` research mode now connects the offline source-BVH
3D first-hit capture, 32-bit EXR position atlas and actual 4-neighbor EEVEE
shader. It uses three independent fixed-point inverse-warp iterations per
neighbor, rotates the correction into the candidate camera basis, and blends
its position-corrected **color** using continuous XYZ confidence. The existing
ORBIT RGBA alpha/silhouette remains the fallback; a missing position map
cannot cause the impostor to disappear. Exactly one physical quad is used.

The XYZ BVH is created once for the 324-view bake; exact polar captures are
reused. The experimental mode limits tile resolution to 128px to bound runtime
and VRAM. Transparent position tile padding carries all R/G/B position
coordinates but never adds alpha coverage; ordinary depth atlases preserve
third-channel second-hit validity semantics. Original `ORBIT` remains
unchanged and available for A/B comparison. These are engineering changes,
**not evidence of improved 360-degree fidelity or absence of snapping**.

New actual-engine smoke test: `scripts/smoke_orbit_xyz_bfa.py`, which uses
a small synthetic atlas to exercise shader compilation, alpha continuity,
EXR persistence, one-card alignment and source restoration, without an
expensive additional 324-color-frame render. The synthetic fixture is not
an image-fidelity acceptance. **P0 remains NOT VERIFIED;** full Suzanne
comparison must be run independently and should reject the new shader if it
makes image quality or temporal continuity worse.


## Correcting the false-positive P0 midpoint diagnostic

The previous P0 image test had a **real measurement defect**: it compared
raw R/G/B values even when the image alpha was zero. In EEVEE, the invisible
color values in completely transparent pixels can vary sharply without any
visible change. This inflated reported discontinuities and was not a valid
measurement of snapping.

Reanalyzing the actual 192×192 RGBA screenshots from successful run
[48404180540](https://github.com/Northsw-spec/Simplify/actions/runs/48404180540)
with premultiplied color and alpha separately produced:

| 0.2° midpoint | Source visible RGBA MAE | ORBIT visible RGBA MAE | Excess |
|---|---:|---:|---:|
| North pole | 0.13207 | 0.12228 | 0 |
| South pole | 0.08776 | 0.09521 | 0.00745 |
| Azimuth seam | 0.23381 | 0.12941 | 0 |
| Azimuth bin boundary | 0.16988 | 0.08280 | 0 |

The old north-pole report of excess **4.60077** was substantially caused by
invisible RGB content. The new shared QA helper includes *premultiplied RGB
MAE, alpha MAE, peak pixel error and 99.9th percentile pixel error* so
localized visible artifacts cannot hide behind an image-wide average. These
four samples do NOT prove all-around P0 acceptance: view tracking and every
other angle/elevation must still pass continuous human-observed testing.

## True 2-view integrated shader A/B: verified EEVEE

From run [48409484800](https://github.com/Northsw-spec/Simplify/actions/runs/48409484800),
Suzanne was captured in the actual EEVEE engine at azimuth 310°/320° and
viewed at 315°, elevation 22.5° with its source mesh hidden. The production
\`ORBIT\` shader and opt-in \`ORBIT_XYZ\` shader used identical packed real
capture data. Color MAE improved **2.61485 → 1.73687** (**33.6% lower**)
with silhouette IoU unchanged at **0.982163**. All CI steps PASSED. This is
proof of measured quality improvement at ONE between-view pose, **not**
P0 snap-free 360° acceptance.

A separate signed-distance voxel volume was also tested using the supplied
AppImage as a possible angle-switch-free architecture. Even with **96³**
voxels its Suzanne silhouette IoU varied around **0.74–0.88** across 16
camera directions: too low to replace the current candidate. This was an
isolated research test, NOT merged into the addon.

To limit unnecessary GitHub Actions costs, the expensive 324-capture
Suzanne gate is now explicitly invoked with \`[full-p0]\` in a commit
message (or through a supported workflow_dispatch); fast actual-EEVEE
smokes and the two-view integrated comparison still run on relevant pushes.
Do not interpret a green smoke-only run as P0 acceptance.

## Web research and static ray-envelope breakthrough (2026-12-09)

External references reviewed:

- Blender 3.5 Python Message Bus: https://docs.blender.org/api/3.5/bpy.msgbus.html
- Viewport Sync Pro technical explanation of navigation polling: https://github.com/Pranav-Game-Dev/Viewport-Sync-Pro
- NVIDIA GPU Gems 3, Chapter 21, True Impostors: https://developer.nvidia.com/gpugems/gpugems3/part-iv-image-effects/chapter-21-true-impostors
- Shaderbits Octahedral Impostors, polar/ghosting discussion: https://shaderbits.com/blog/octahedral-impostors/

Blender's message bus does NOT guarantee notification of modal RegionView3D
navigation; even a 60 Hz timer cannot prove the one physical card is
oriented before every viewport redraw. The new independently selectable
`ORBIT_ENVELOPE` and `ORBIT_XYZ_ENVELOPE` therefore eliminate the need for
CPU billboard rotation: a static, closed 12-triangle rasterization shell
is used only to shade view rays, and all its front-facing fragments
map to the SAME virtual camera-facing image plane through source center.
These are NOT six separate impostor cards and NOT a cube-face atlas.
The shell can be stationary in world space and still use all 324 actual
color/XYZ captures through the original view-dependent shader.

Projection for world surface fragment P, incoming eye ray I, camera
back-axis N and source center O:

    Q = P - dot(P-O,N) / dot(I,N) * I

The intersection is independent of which depth/face of the shell was hit.
The denominator must KEEP ITS SIGN. A first integrated EEVEE smoke test
failed because the graph used MAXIMUM(positive epsilon, denominator).
On the actual BFA shader, denominator may validly be negative; the clamp
sent Q outside the atlas and rendered a completely transparent scene.
This was reproduced locally with the exact packaged add-on, isolated
to the final alpha and ray-plane math, fixed in commit df08bf79, and
retested against the user's uploaded BFA AppImage.

Independent AppImage evidence:

- The standalone static-envelope prototype using a single exactly
  matching Suzanne image produced silhouette IoU 0.997391 and RGB MAE
  0.882 vs the source at the matching camera position.
- Moving the same static-shell prototype through 11 perspectives
  including exact +/-90 degree poles without changing its transform
  gave cross-view silhouette IoU 0.99981 to 1.00000 (one reused image).
- After signed-ray fix, the actual packaged ORBIT_ENVELOPE material
  rendered 14 directions (including poles, seams and obliques) with
  the **same 3352/4096 alpha-covered pixels** and **alpha-mask IoU
  1.00000 between ALL tested poses**, with synthetic 324-view direction
  colors changing continuously. No object rotation or view tracker.
- The same tests used a static source-hidden Suzanne and synthetic
  atlas colors. They prove envelope projection and coverage stability,
  NOT 360-degree silhouette correctness of Suzanne's actual baked views.

Real-engine regression tests added:

- `scripts/smoke_orbit_envelope_bfa.py`: tests ORBIT_ENVELOPE and
  ORBIT_XYZ_ENVELOPE at 14 view directions in Bforartists EEVEE,
  with full-screen alpha coverage comparison, source-hidden bake,
  no constraints and unchanged object transform.
- `scripts/qa_orbit_xyz_ab_bfa.py`: four-way A/B using Suzanne's real
  310/320-degree captures at 315 degrees and 22.5-degree elevation.
- `tests/test_static_envelope_math.py`: 12,000 random perspective rays
  plus orthographic and sign-invariance cases.

Limitations: shell surfaces have different physical depths and may
interact incorrectly with other scene geometry; the viewpoint can enter
the enclosing shell; 324-view correspondence, silhouettes, partial
occlusion, close-up parallax, lighting, and continuous user-controlled
free-viewport motion still need independent complete P0 acceptance.
Keep EEVEE first, Cycles secondary, PR #1 Draft. Do not merge based
only on this technical smoke.

## Official four-way A/B after test fixture correction

The original four-way test mistakenly passed no XYZ atlas to
`ORBIT_XYZ_ENVELOPE`, making that result accidentally equal to
`ORBIT_ENVELOPE`. Fixed the fixture with an explicit material assertion in
commit `66aae12e`; official Bforartists EEVEE run
[48414918256](https://github.com/Northsw-spec/Simplify/actions/runs/48414918256)
then **PASSED ALL steps** and reported the following 128px, 315-degree
Suzanne comparisons (real 310/320-degree color/XYZ captures; source mesh
hidden during proxy renders):

| Variant | White-composite RGB MAE | Silhouette IoU |
|---|---:|---:|
| Original ORBIT quad | 2.614851 | 0.982163 |
| ORBIT_XYZ quad | 1.736870 | 0.982163 |
| Static ORBIT_ENVELOPE | 2.614851 | 0.982163 |
| Static **ORBIT_XYZ_ENVELOPE** | **1.737168** | **0.982163** |

The stationary XYZ envelope reproduced the same 33.6% color improvement
as rotating ORBIT_XYZ, with unchanged measured silhouette. This verifies
one interpolation pose, NOT 360-degree orbit fidelity or viewer-distance
independence. A separate local AppImage fixture produced RGB error 1.170
but used different rendering/test arrangements: **prefer the official
1.737168** as the reproducible regression baseline.

A local source-vs-XYZ-envelope temporal triplet at **314.8°,315°,315.2°**
showed premultiplied RGBA midpoint residual **0.16931** for original
Suzanne and **0.03286** for the stationary XYZ envelope. The result is not
proof of P0 (smoothing can reduce image-space residual). This span is now
tested in the shared CI two-view test with exact source/candidate images,
and the synthetic 23-pose envelope smoke checks alpha coverage and color
continuity near azimuth seams and both poles. Full 360 free viewport remains
a BLOCKING unresolved P0 gate.

## Local real-capture 360-degree Suzanne orbit scan — 2026-12-09

An independent full-ring diagnostic was run against the user's uploaded
Bforartists 3.5.1 AppImage, using the current production
`ORBIT_XYZ_ENVELOPE` material and its STATIC 6-face raster shell.

Test fixture: original Suzanne mesh with two area lights; active 55 mm
perspective camera, radius 6.462 Blender units, fixed elevation +22.5°.
36 genuine color captures spaced at 10° (one full azimuth ring) plus
36 corresponding first-hit XYZ tiles, both baked at **32x32 px**.
These were placed at the normal ring-5 indices in the 36x9 atlas and
other slots supplied unused placeholders; the display used the original
source-hidden XYZ envelope at 64x64 px (4 EEVEE samples).
26 original/proxy matched camera frames, including 9.8/10/10.2°,
179.8/180/180.2°, and 359.8/360/360.2°, were compared.

**Results across the 26 matched views:**

- Worst silhouette IoU **0.929363** (at 260°); mean IoU **0.945833**.
- Worst white-composite RGB MAE **5.453387** (at 100°); mean **4.306833**.
- Quality is far below the 0.980 IoU / 3.0 RGB acceptance thresholds
  at this deliberately low capture resolution. This cannot be
  called a visually faithful general-purpose Suzanne impostor.
- The 6-face XYZ envelope remained stationary throughout the test.

Visible alpha-premultiplied RGBA *second-difference* temporal probes:

| Azimuth transition | Original midpoint MAE | XYZ-envelope midpoint MAE | Excess |
|---|---:|---:|---:|
| 9.8 / 10.0 / 10.2 | 0.143536 | 0.087349 | 0.000000 |
| 179.8 / 180.0 / 180.2 | 0.163400 | 0.070106 | 0.000000 |
| 359.8 / 360.0 / 360.2 | 0.136435 | 0.085157 | 0.000000 |

No visible excess temporal error was measured at these three
transitions. **This does not prove P0**: the sample count is sparse,
blurry images can score artificially well in such a metric, and
free viewport navigation, arbitrary camera roll, close-up distance
and pole transition behavior with genuine source imagery remain
unverified. A higher-resolution repeat is needed for appearance QA;
the previous 128 px two-view result must not be conflated with this
32 px full-ring scan.

**Practical controls added to UI in commit 708dfca2:**
selectable 32 / 64 px orbit previews, clear 254-distinct-render cost
notice, an explicit disabled Generate button for XYZ modes when the
chosen resolution exceeds 128 px, and correct static-envelope labels
(a virtual plane, not a physical camera-following card).

**EEVEE transparency limitation:** Blender 3.6's documented Alpha Blend
behavior does not guarantee per-fragment triangle depth ordering:
https://docs.blender.org/manual/en/3.6/render/eevee/materials/settings.html
Even with front-face culling, the static shell's interaction with
other scene geometry needs separate tests before shipping. This is
not an excuse to mark P0 motion as complete.

## P0 corrections: orthographic selection and zoom-through-shell — 2026-12-09

### Incorrect orthographic atlas selection

Previously the shader chose a source capture according to camera world **position minus source center** regardless of projection. An ORTHO view must instead be selected by camera **orientation**, because all view rays are parallel. With a fixed orthographic camera position and -10/0/+10 degree yaw, the previous EEVEE shader returned red channel [0.502,0.502,0.502] and showed the wrong source direction.

Commit https://github.com/Northsw-spec/Simplify/commit/c0cd2c702c6267943647568ca13201a29dab7087 makes ORTHO use a CAMERA-to-WORLD Vector Transform of the camera-backwards axis, while PERSP retains the center-to-camera direction. The static ray envelope reuses the actual orientation vector.

Real Bforartists AppImage after the fix: red [0.561,0.502,0.439], alpha 1.0 at all three poses. The official Bforartists 3.5.1 EEVEE run https://github.com/Northsw-spec/Simplify/actions/runs/48418732542 PASSED, including the new three-pose orthographic test.

### Impostor disappeared when zooming inside the shell

The static 6-face raster shell previously used hardware backface culling, causing the impostor to disappear when the camera crossed inside it: alpha jumped from 1.0 to 0.0. Disabling backface culling alone was also incorrect: both intersected shell faces were composited, making a 50%-opaque atlas 75% opaque from outside.

Commit https://github.com/Northsw-spec/Simplify/commit/537939704425973e7cca04577a5ae9ab4c5aa382 computes the source-aligned shell half-extent once and uses a shader-side Backfacing plus camera-inside/near predicate to select exactly ONE face (front outside, rear inside). It disables the hardware culling while preserving one-layer alpha. A 0.25 world-unit experimental margin selects the rear face before the front face is hidden by the view near-clipping plane.

In the actual uploaded AppImage, a 50%-opaque texture gave center alpha 0.50196 at all nine tested distances: 8, 4, 3.001, 2.999, 2.751, 2.749, 2, 1, and 0.5 Blender units. This includes the edge of a shell of half-extent 2.75 and the camera-front/backface switch boundary at 3.0. The virtual projection stayed fixed, with no object rotation.

New regression: scripts/smoke_orbit_shell_zoom_bfa.py. This tests that zooming does not cause a blank image or double alpha, and that the shell remains static. The older envelope smoke test was updated for the material revision.

**Limitations:** These demonstrations used synthetic atlas colors, not complete Suzanne close-up image fidelity. Hard face selection and the 0.25 margin are not proven for arbitrary viewport near-clipping ranges or transparent objects overlapping the impostor. Full P0 no-snapping 360-degree free-view orbit remains NOT VERIFIED; P1 geometry/material accuracy remains secondary. Continue in Draft PR #1, EEVEE first and Cycles later.

## P0: camera transform convention + virtual billboard through the eye — 2026-12-09

**Engineering sources consulted:**
- [Blender 3.5 Vector Transform API](https://docs.blender.org/api/3.5/bpy.types.ShaderNodeVectorTransform.html): camera/world vector transforms are shader node operations, not Python view-matrix multiplication.
- [Blender 3.5 Geometry node](https://docs.blender.org/manual/en/3.5/render/shader_nodes/input/geometry.html): per-pixel Incoming and Backfacing signals.
- [NVIDIA GPU Gems 3 True Impostors](https://developer.nvidia.com/gpugems/gpugems3/part-iv-image-effects/chapter-21-true-impostors): depth and actual view-ray intersection, including layered surface limitations.
- [Blender 3.6 EEVEE transparency limitations](https://docs.blender.org/manual/en/3.6/render/eevee/materials/settings.html): no guaranteed per-fragment triangle sorting.

### Verified defect 1: the ORTHO capture view was selected backwards

A real Bforartists AppImage shader using the CAMERA-to-WORLD Vector
Transform node showed that its local (0,0,+1) was mapped to the WORLD
camera-FORWARD axis, opposite the real camera-back vector inferred from
the Blender Python matrix. The previous ORTHO regression proved only
that a rotating camera changed the image: it had accidentally asserted
the WRONG sign of the captured source view.

Corrected the shader to use CAMERA (0,0,-1). With an ORTHO camera
rotating in place at -10°,0°,+10°, the red channel now reads
0.43922,0.50196,0.56078, matching the actual expected view direction;
the previous shader produced 0.56078,0.50196,0.43922. The regression
test now asserts the ABSOLUTE direction instead of mere change.

### Verified defect 2: the virtual image plane coincided with the eye

The static six-face raster shell projects each fragment along the actual
view ray onto a virtual plane through the ORIGINAL source center. If
the perspective camera reaches that center, the camera position-minus-
source vector is (0,0,0) and the image plane intersects the eye. Both
the atlas direction and projected image become degenerate; the real
prior EEVEE shader showed alpha=0 (fully transparent) at camera distance
**exactly zero**, for 0°,90° and 180° camera directions. Previous
tests at distance 0.5 therefore did not cover this defect.

New method (implemented in commit f16ab58f): within a radius
R = 0.65 × shell half-extent, compute a cubic-smooth C1 weight
w = smoothstep(clamp(1 - distance/R,0,1)); otherwise w=0.
Use (camera-center vector) + (R×w×camera-back vector) for capture view
selection, and shift the virtual plane by (-R×w) along that back vector.
Thus at source center a well-defined camera direction and a virtual
image plane IN FRONT of the eye remain available. At or beyond R,
w is exactly zero and the earlier shader math is unchanged.

Actual Bforartists AppImage proof with the production static-envelope
material and a spatially asymmetric directional atlas:

| Camera distance | Test directions | Center alpha | Result |
|---|---|---|---|
| 6 | 0°,90°,180° | 1 | pixel-identical to old shader |
| 1 | 0°,90°,180° | 1 | views remain distinct |
| 0.1 | 0°,90°,180° | 1 | views remain distinct |
| **0** | **0°,90°,180°** | **1** | previously alpha=0; now visible |

At distance zero the three center-pixel red values are
**182/255**, **118/255**, **55/255** (0°,90°,180°).
At distance six the same three red values are identical pixel-for-pixel
to the previous software build. A separate 50%-opacity test rendered
0.50196 alpha BOTH at distance six and exactly at center, with no
double-compositing. These prove an improvement in the static shader
geometry, not Suzanne shape correctness.

New reproducible tests: scripts/smoke_orbit_center_bfa.py,
the corrected scripts/smoke_orbit_ortho_bfa.py, and
tests/test_orbit_near_center.py (6 independent pure-math unit tests).

**Known limits:** The new virtual plane is only an image projection
surrogate, not true intersection with Suzanne's opaque mesh. The
interior of a complex self-occluding mesh cannot be reconstructed
correctly from one surface depth per captured direction. The
distance-dependent near-field fallback requires dense genuine-source
image QA, non-collinear viewer/object cases, multiple-layers and
varying clip planes. It is not proof of P0 completely snapping-free
orbit in every viewport configuration. DO NOT MERGE PR #1.

## C1 angular interpolation — measured EEVEE comparison, 2026-12-09

Online background: Shaderbits Octahedral Impostors (https://shaderbits.com/blog/octahedral-impostors/) and Amplify Impostors manual (https://wiki.amplify.pt/index.php?title=Unity_Products:Amplify_Impostors/Manual) both explain why blending neighboring views avoids binary popping but can introduce ghosting. NVIDIA True Impostors (https://developer.nvidia.com/gpugems/gpugems3/part-iv-image-effects/chapter-21-true-impostors) explains why one depth layer cannot reconstruct all occluded surfaces.

Static ORBIT_ENVELOPE and ORBIT_XYZ_ENVELOPE now ease BOTH azimuth and elevation weights with cubic smoothstep: t²(3−2t). This preserves the same values at every tile boundary/midpoint, but sets the interpolation weight derivative to zero at each capture boundary; canonically oriented polar captures no longer have a linear-in-angle contribution from the adjacent ring right at the pole. Original ORBIT and ORBIT_XYZ quads remain on linear weights for controlled A/B.

Real user-supplied Bforartists AppImage, 64px EEVEE output, 4 samples, 16px asymmetric synthetic atlas, same static shell and material except changing LINEAR vs C1 weights, measured alpha-premultiplied visible RGBA 3-frame second difference:

| Angular transition | Linear | C1 eased | Reduction |
|---|---:|---:|---:|
| Azimuth seam 359.8/0/0.2 | 0.11245 | 0.06834 | 39.2% |
| Azimuth boundary 9.8/10/10.2 | 0.09923 | 0.05088 | 48.7% |
| Elevation boundary 22.3/22.5/22.7 | 0.09359 | 0.02563 | 72.6% |
| North pole nearby frames | 0.12473 | 0.02578 | 79.3% |
| South pole nearby frames | 0.11676 | 0.02158 | 81.5% |

The updated material uses a stationary 6-face raster shell; no timer, view tracking or crossed physical cards. Local test scripts were run with the two versions of the same packaged shader and same input fixture. A reproducible manual BFA probe is scripts/qa_orbit_c1_transition_bfa.py; six pure-Python angular weight tests also verify C1 and periodicity.

**Limitations:** Synthetic textures measure temporal shader behavior, NOT Suzanne shape, color, disocclusion or full sphere P0. A blurrier or smoother-looking impostor can score artificially well. These values do not prove zero snapping in arbitrary viewport movement. The previous 32px real-Suzanne full-ring scan still failed appearance limits (worst IoU ~0.929); the newly configurable manual script can scan all 36 boundaries at 128px, but higher resolution and multilayer occlusion remain unverified.

To request the full dense single-elevation manual QA scan, set environment variables SIMPLIFY_RING_DENSE=1, SIMPLIFY_RING_CAPTURE_RES=128, SIMPLIFY_RING_OUTPUT_RES=128, SIMPLIFY_RING_RENDER_SAMPLES=8, and SIMPLIFY_RING_ELEVATION_INDEX=5 before running scripts/qa_orbit_ring_suzanne_bfa.py in the real Bforartists app. This launches 36 genuine capture renders plus 108 source and 108 proxy reference renders, so it must NOT run automatically on every CI commit. For different elevations choose ring index 1..7; the exact poles require separate testing.

**Status:** P0 full 360°, varying distance, close-view occlusion, and free VIEW_3D remain BLOCKED. Keep PR #1 Draft. EEVEE first, Cycles second.
