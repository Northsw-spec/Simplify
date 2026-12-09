# Simplify — experimental impostor add-on for Bforartists 3.5.1

**Status: v0.3.0 EXPERIMENTAL, verified only on limited Bforartists AppImage fixtures. NOT feature-complete, production-ready, or identical to the original Imposter Cards.**

**BLOCKING (2026-12-09): BOTH current rendering modes fail realistic Suzanne tests.** User screenshots demonstrate an elongated head, snapping during orbit and intersecting cards. Current Single Plane uses a heavy independent ray-march algorithm, NOT the virtual-plane/vector-ordering approach actually demonstrated in BCON26. Do not treat successful Python tests, AppImage installation or green GitHub Actions as proof of acceptable EEVEE visual quality. The new source-based architecture analysis, strict source/inference separation, and independent analytic ray/virtual-plane reference are in [docs/BCON26_SOURCE_AUDIT.md](docs/BCON26_SOURCE_AUDIT.md). This is an architecture correction, not yet a rendering fix.

Simplify generates six orthographic Eevee captures per source object and packs them into one shared RGBA atlas. Two **experimental** impostor variants are available:

| Mode | Geometry | Shader | Expected limitations |
|---|---|---|---|
| **Three cards (baseline)** | 3 crossed quads | Front/back UV sampling with alpha clip | Plane intersections, lighting baked into captures, orientation artifacts |
| **Single card (experimental)** | 1 camera-facing quad | Per-fragment ray vs virtual box, six face selection and perspective-aware UV sampling | A box is not a true object depth field; requires scene camera, costly node network, per-source material, no reliable close-up depth/shadows |

**Important:** The single-card variant does not use Eevee material-output true displacement. It uses a camera-tracking constraint to orient a physical quad and a shader that simulates virtual cuboid sides. It is an independently developed starting point—not verified as the exact original shader.


## v0.3.0 geometric-depth hybrid – verified development status (2026-12-09)

The user's Bforartists 3.5.1 AppImage runs and embeds a **Blender 3.6.0 Alpha** API. Single-card generation now evaluates a six-view **BVH first-hit depth atlas** in addition to the color atlas. A source that fills all six faces of its virtual cuboid (e.g. a uniform cube) retains the inexpensive, original **RAYBOX** path. Other meshes use a depth-marched per-pixel perspective ray against a **dominant camera-facing orthographic face**, with a configurable **8 steps by default** (9 depth reads plus 1 color lookup). This reduces detached/ghost projections but is substantially more expensive than the original BCON26 concept and is not true multiview layered reconstruction.

**Measured EEVEE image difference (360x360, RGBA composited on white, RGB MAE 0–255):**

| View | v0.2.1 sphere | v0.3.0 sphere | v0.3.0 cube (unchanged) |
|---|---:|---:|---:|
| Diagonal | 11.774 | **4.010** | 0.841 |
| Reverse | 18.713 | **5.289** | 1.011 |
| Above | 11.430 | **3.040** | 1.418 |
| Side | 15.014 | **3.445** | 0.754 |

The sphere test uses a rotated, nonuniformly scaled sphere with six emissive face colors. These are **narrow test-case results**, not proof of accurate concave/transparent models or GPU performance. Material cutouts are not represented in geometric depth. Real material passes, multi-layer occlusion, smooth transitions between dominant faces, depth editing, LOD, efficient single-sample shader, engine exports and benchmarks remain open requirements.

**Verified in AppImage:** existing Smoke (cube/three cards/restore), new mixed two-source depth smoke (one RAYBOX, one DEPTH_MARCH, shared beauty atlas, packed depth atlas, no orphaned owned images), package install/enable/disable, .blend save+reopen without add-on (RGBA max pixel difference **0**), **22/22 Python tests**. In the packaged test script use `--python-exit-code 1` to propagate Python errors. The AppImage used software-EGL rendering; no real GPU draw-call metrics have been measured.

Run:
```sh
python -m unittest discover -s tests -v
python scripts/package.py
/path/to/AppRun -b --factory-startup --python-exit-code 1 --python scripts/smoke_bpy.py
/path/to/AppRun -b --factory-startup --python-exit-code 1 --python scripts/smoke_depth_bfa.py
/path/to/AppRun -b --factory-startup --python-exit-code 1 --python scripts/check_zip_bfa.py
```

All prior sections describing v0.2.x are historical context; this section is the current verified implementation status. Do not merge as a complete release.


## Target and governance

- **Bforartists 3.5.1 AppImage** (provided by user), reporting its internal `bpy.app.version_string` as **Blender 3.6.0 Alpha** (`b9ff5ae304ae`, May 9 2023). Traditional `bpy` add-on registration is used. Do not equate the Bforartists distribution version with its internal Blender API version.
- Product requirements: [`STYRDOKUMENT.md`](STYRDOKUMENT.md) in `main`.
- Agent instructions: [`MASTERPROMPT.md`](MASTERPROMPT.md) and [`AGENTS.md`](AGENTS.md) in `main`.
- Target Blender API: https://docs.blender.org/api/3.5/

## Installation and use

1. Download the CI artifact `Simplify-Bforartists-3.5.1`, or run `python scripts/package.py` and use the generated `Simplify_Bforartists_3.5.1.zip`.
2. In Bforartists 3.5.1 choose **Edit → Preferences → Add-ons → Install**, pick the ZIP, enable **Simplify: Impostor Cards (Experimental)**.
3. Open a 3D viewport in Object Mode, sidebar (`N`) → **Simplify**.
4. Select **1–8 visible mesh objects**. Select **Three cards** or **Single card (experimental)**, tile resolution, Eevee sample count; choose **Generate Impostors**. Generating six captures per object can block the UI.
5. **Single card requires an active scene camera BEFORE generation.** The plane tracks that chosen camera. Changing scene camera later does not automatically retarget existing constraints. Material references an invisible source-frame Empty, which must not be deleted manually.
6. **Restore Original Meshes** unhides sources, including renamed sources via persistent UUID metadata, and removes selected generated objects/unused Simplify-owned resources. **Join Impostors** is supported only for proxies sharing one baseline three-card material from the same batch. Single-card join is intentionally rejected.
7. Save `.blend`: atlas images are packed. The generated mesh/material remains renderable without Simplify enabled, provided the reference Empty and camera remain in the file.

## Implemented code

- Independent six-face camera orientations and six orthographic color/alpha captures (original model requires no UV maps).
- Shared texture atlas: many objects share one packed atlas **image**, though single-card shader currently requires a separate material per source. **One atlas is not a promise of one draw call.**
- Single-plane experimental perspective ray/slab intersection of a normalized virtual cube, nearest-face selection, one atlas image-texture node per source material.
- Three-card baseline retaining one shared material per batch; alpha-tested Principled BSDF; the single-card mode uses an emission/transparent mix for unlit captures.
- Non-destructive source hiding, persistent source UUID resolution on restore, same-atlas baseline joining, owned-resource cleanup.
- Pure-Python projection, identity and atlas tests plus `scripts/smoke_bpy.py` integration test now exercised in the user-supplied AppImage.

## Critical omissions and known risks

- **P0 shader was tested in the supplied AppImage**, using a six-color cube from four camera angles. Viewer-ray direction and double lighting bugs were fixed. There are still edge/alpha artifacts and perspective differences; complex materials and scenes remain unverified.
- Single-card mode is a **ray/AABB projection** of orthographic source images, not the original's verified depth-sorted or multi-slice volumetric algorithm; concavities, silhouette, intersections and occlusion can differ.
- Captures are baked from lit Eevee beauty images. Base color (unlit albedo), normal/roughness/metallic, emission, AO, depth and true PBR reconstruction are not implemented. Single-card now uses unlit emission to avoid double-lighting its captured beauty texture; the tri-card baseline still uses a lit Principled BSDF. Neither reconstructs original PBR.
- Capture bounds use the object bound box, not a fully evaluated bounds/raycast analysis. Geometry nodes, extreme modifiers, instanced collections and skewed transforms are not reliably covered.
- Single-card camera-target reference is fixed to the scene camera at generation. Joining such instances currently would break source coordinate references, so join is disabled for this mode.
- No depth editor, multi-slice, dynamic LOD, proportional atlas rectangle packing, shader-quality profiles, cancellation/progress, Godot/Unity/UPBGE export or pixel-level equivalence testing yet.
- UI is synchronous; repeated capture at large resolution can use substantial CPU/VRAM.
- All rendered image assets are approximate color captures; no guarantee of production-grade alpha sorting or lighting fidelity.

## Tests

```sh
python -m compileall -q simplify tests scripts
python -m unittest discover -s tests -v
python scripts/package.py
# Must be executed with an actual, installed Bforartists 3.5.1:
bforartists -b --python-exit-code 1 --python scripts/smoke_bpy.py
```

GitHub Actions runs syntax, *pure-Python* unit tests and packaging. It does **not** execute Blender/Bforartists. The smoke script **has passed** in the supplied Bforartists AppImage after correcting its API-version guard and removed-object assertion. Two-source join/restore and save/reopen also passed. All other acceptance gates remain separately tracked. See [`docs/TEST_STATUS.md`](docs/TEST_STATUS.md) and [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for what is and is not verified.

## Implementation provenance and license

The approach is independently derived from the user's supplied BCON26 talk/transcript and official public API documentation. The full production shader source of Imposter Cards was not supplied or reconstructed. No assertion of algorithmic identity or performance parity is made.

Licensed **GPL-3.0-or-later**, see [`LICENSE`](LICENSE).

## Runtime validation in the supplied AppImage (2026-12-09)

The Bforartists 3.5.1 AppImage supplied by the user **ran successfully** with surfaceless EGL. Its internal Blender API version reports **3.6.0 Alpha**, not 3.5.x. Both geometry modes passed generation/restore smoke tests. A two-source three-card join and restore passed with no remaining owned atlas; a saved single-card .blend reopened without the add-on and reproduced the same pixels. Four-view EEVEE comparison against a labeled six-face cube identified and fixed reversed view rays and double lighting. Cube edge seams were substantially reduced by matching the virtual-box and capture extent. **A rotated, nonuniform sphere currently FAILS visual validation** with duplicate/disconnected projections; depth-aware multi-face compositing is needed before Single can be considered correct for arbitrary geometry. Full PBR, multi-slice, real GUI testing, stress and GPU benchmarking are **not verified**. See [docs/TEST_STATUS.md](docs/TEST_STATUS.md).


## v0.3.1 quality-first depth controls

Per explicit product decision, BCON26 is not a shader-sampling ceiling.
Single-card depth quality has Preview 8, Standard 16, High 32 (**default**),
Ultra 64, Extreme 96 and Custom 4–128 ray-march intervals. DEPTH_MARCH
uses steps+1 depth image nodes and one final color image node. The GPU
runtime cost may be substantially higher, and 64–128 remain experimental.
Box-compatible sources continue using the simpler RAYBOX method.
Source-capture Eevee samples may now be set up to 512.
See [docs/QUALITY_POLICY.md](docs/QUALITY_POLICY.md).


## v0.3.2 — optional depth-hit refinement

The Single-plane **Depth Refinement** control accepts 0–8 bisection steps
(default 3) after the first coarse ray/depth hit. It adds one depth image
texture node for each refinement step; High (32) + 3 uses 37 texture nodes
(36 depth and one beauty-color node) in DEPTH_MARCH. RAYBOX-compatible cubes
still use one image node. The correction avoids fractional-alpha weighting of
unrelated ray distances, but remains an experimental accuracy measure, not
full multiview reconstruction. Compare render output across camera angles.


**Additional v0.3.2 runtime checks:** The local installation ZIP passed
install/enable/disable in the supplied Bforartists AppImage, and the saved
single-plane .blend rendered with **zero RGBA pixel differences** after
reopening without the add-on. The legacy 8-step, zero-refinement path also
passed its two-source cleanup test. Attempting an Ultra (64+3) visual test
on software EGL timed out before any proxy render; Ultra is **NOT VERIFIED**.
No conclusions about hardware GPU frame rate follow from this software test.


## v0.3.3 – faster shader graph, unchanged depth sample budget

DEPTH_MARCH now algebraically factors source-space ray projection, atlas UV
mapping and normalized depth into coefficients shared by all ray steps. On the
same 32 coarse + 3 refinement local Bforartists fixture, the shader graph
shrunk **2,058 → 1,309 total nodes** while keeping all **37 Image Texture
nodes**. The four-view image differences versus the previous shader are
negligible, but they are not exactly zero at every angle.

An Ultra 64+3 four-view test, which previously exceeded the software test
budget, **completed in 35.01 seconds** with the factored local source.
**Ultra produced worse image error than High in all four sphere views**, so
higher steps are not automatically better. Hardware GPU performance remains
unverified. See [docs/SHADER_AFFINE_OPT.md](docs/SHADER_AFFINE_OPT.md).


## v0.3.4: Full-precision depth atlas (EXR)

The six-face geometric first-hit **depth atlas** now uses a **32-bit float
OpenEXR** image (packed in .blend) rather than quantized 8-bit PNG. The
ordinary Eevee RGBA **color atlas remains PNG**, preserving the previous
capture and color pipeline. Depth values and opacity are stored at floating
point precision, to avoid adding ~1/255 quantization error in a shader that
may perform 32–128 coarse depth steps plus refinement. This increases the
texture memory / file size, which is an intentional quality-first tradeoff.

**Verified in the supplied Bforartists 3.5.1 AppImage (software EGL) on a
local patch:** atlas roundtrip maximum normalized channel error ≈ 2.37e-8
for EXR vs 0.001961 for 8-bit PNG. Production `make_atlas(data=True)`
passed float EXR packing and reloading, and High 32+3 two-source smoke passed.
Four-view rotated-sphere RGB errors stayed practically unchanged: improved
precision does **not** by itself resolve the dominant-view occlusion bug.
A saved single-plane .blend reopened without add-on and reproduced exact
RGBA pixels. Higher GPU/VRAM cost on hardware remains **NOT MEASURED**.


## v0.3.5: EEVEE-first, lean MathGraph without fewer depth samples

EEVEE in Bforartists 3.5.1 is the **primary production target**; Cycles
comes after EEVEE appearance, alpha, PBR and stability are verified. The
single-plane shader now builds math via a bpy-independent `MathGraph` helper
and shares exact common subexpressions, avoiding reassociation or reordered
floating-point operations. `MULTIPLY_ADD` evaluates affine `a*b+c` in one
EEVEE-supported node instead of two. In local AppImage 32+3 tests, graph
nodes decreased **1309 -> 1056** with **37 Image Texture nodes unchanged**.
Four 360x360 EEVEE RGBA sphere renders matched the previous local graph
**pixel-for-pixel**. This is graph equivalence, not proof of good PBR or
correct multiview occlusion, and not a hardware GPU speedup benchmark.
Research, formulas and limits: [docs/EEVEE_FIRST_ARCHITECTURE.md](docs/EEVEE_FIRST_ARCHITECTURE.md).


## v0.3.6: Optional 3-view depth consistency (EEVEE only)

The new **Experimental 3-View Correction** control is **OFF by default**.
When enabled (1–4 bounded iterations), the single-plane DEPTH_MARCH shader
checks its first ray hit against camera-facing orthographic X/Y/Z depth
fields and iteratively moves the candidate inward. High 32+3 plus two
iterations uses **43 Image Texture nodes** (previously 37) and approximately
**1,270 total shader nodes** in the tested scene. No full second ray march
is performed; affine atlas coefficients remain shared.

Four-view Bforartists EEVEE tests of a six-color rotated ellipsoid show a
small RGB error reduction in all tested angles, but **the silhouette remains
visibly incorrect**. This is a research path, not a fully reliable multi-
layer or multi-view surface reconstruction, nor an implemented PBR solution.
The baseline rendering (feature disabled) is unchanged, and saved .blend
files still render without Simplify enabled. See
[docs/MULTIVIEW_EXPERIMENT.md](docs/MULTIVIEW_EXPERIMENT.md).

## v0.3.7: experimental two-surface geometric depth capture

**EEVEE remains the priority over Cycles.** In Single Plane mode,
*Capture Hidden Depth (Experimental)* optionally performs a second
evaluated-BVH raycast per occupied orthographic pixel. Both surface depths
are encoded in the **same 32-bit RGBA OpenEXR atlas**:

- R = first depth; A = first-hit occupancy (both unchanged).
- G = second surface depth; B = second-hit occupancy.

The option is **OFF by default**, and the shader does **not yet sample G/B**.
It does not improve the visible rendering at this stage. No additional GPU
texture, GPU lookup or shader node is introduced for storing the data.
Optional second raycasts increase **CPU capture work**. Six-view EEVEE
golden comparisons, an EXR roundtrip, mirrored geometry, an open plane,
source Restore and .blend reopen were tested in the supplied AppImage.
Four render views were pixel-identical before/after this data-only change.
See [docs/LAYERED_DEPTH_CAPTURE.md](docs/LAYERED_DEPTH_CAPTURE.md).


## v0.3.8 — experimental second-depth visibility guard (EEVEE)

Single Plane offers an opt-in **Experimental Depth Interval Guard**, OFF by
default. It captures the second geometric BVH intersection into the existing
32-bit floating RGBA OpenEXR atlas, then rejects projected ray samples that
lie beyond that exit depth. Missing second surfaces (open meshes) are not
mistaken for exits. The same predicate is applied during binary refinement.
There are **no additional Image Texture nodes**, but the extra Math nodes
increase the shader graph size. This is not a hidden-color capture, alpha
cutout solution, or complete multi-view reconstruction.

In local EEVEE tests with 16 coarse + 3 refine steps and two experimental
multiview passes, four rotated sphere views improved RGB MAE from
2.458/4.769/2.491/3.313 to **0.624/0.880/0.844/1.224**. Silhouette IoU
increased to **0.981/0.973/0.979/0.983**. A concave torus view improved
RGB MAE from 8.599 to 0.972, IoU from 0.584 to 0.970. These are limited
fixtures, not general proof. Two of four High 32+3 viewpoints completed;
other High views exceeded the software test time budget. See
[docs/LAYER_INTERVAL_VISIBILITY.md](docs/LAYER_INTERVAL_VISIBILITY.md).


## v0.3.9 – EEVEE alpha-safe 1px atlas edge padding

The atlas builder now fills RGB values in transparent **color** texels and
first/second depth values in transparent **EXR** texels using the nearest
occupied neighbor within one texel. Crucially, occupancy alpha and the
second-hit validity flag never change, and each tile is processed separately.
This CPU-only bake step needs **zero new shader nodes or runtime texture
samples**, preserves linear filtering, and leaves original source tiles intact.

Local Bforartists EEVEE comparisons (16 coarse + 3 refinement steps, 2
multiview corrections, 2-layer guard): white-composited RGB MAE improved in
all four ellipsoid camera views (diagonal **0.6240→0.5958**, reverse
**0.8802→0.7773**, above **0.8436→0.7589**, side **1.2240→1.0965**) and on
a concave torus (**0.9715→0.8066**). Silhouette IoU **slightly regressed**
in one ellipsoid view and the torus. This improvement is real on the tested
fixtures, but neither perfect silhouettes nor general quality is proven.
61/61 local unit tests passed; the local Bforartists color/depth atlas,
two-source Restore, packaged ZIP and save/reopen tests passed.
See [docs/ATLAS_EDGE_PADDING.md](docs/ATLAS_EDGE_PADDING.md).


## EEVEE thin-feature quality gate – experimental research

An EEVEE regression fixture with thirteen very thin rods now tests whether
impostors preserve small silhouettes. Experimental changes that looked
better on the ellipsoid **failed** on these rods: changing depth-alpha
occupancy from 0.50 to 0.70 or doubling capture resolution to 256 px both
substantially reduced thin-silhouette IoU. Depth-mask dilation improved
IoU but made RGB error worse. Consequently, **none of these shortcuts is
adopted in the production shader**; the original depth-alpha threshold
remains 0.50.

A pure-Python RGB MAE / silhouette IoU / optional camera-sequence quality
module and CLI allow strict side-by-side EEVEE verification without adding
shader nodes, GPU texturing work or dependencies to the add-on. The golden
PNG analysis CLI optionally uses Pillow; Bforartists itself has no new
requirements. See [docs/THIN_FEATURE_QUALITY_GATE.md](docs/THIN_FEATURE_QUALITY_GATE.md).

## v0.3.10: EEVEE quality-constrained sampling-budget selector

A new **offline developer tool** chooses the lowest shader depth sampling
budget that passes both user-defined RGB-error and silhouette-IoU floors
**in every requested camera view**. It compares previously rendered PNGs,
refuses mismatched originals or missing views, and does not change Simplify's
quality defaults. No runtime shaders or atlas textures are altered.

In local Bforartists software-EGL EEVEE tests with 13 thin rods, 32 coarse
steps improved both metrics over 16: diagonal IoU **0.4995→0.6638**, front
IoU **0.5699→0.6744**. At 64 steps diagonal RGB MAE **regressed** versus
32, demonstrating non-monotonic quality. Using example thresholds IoU≥0.65
and RGB MAE≤0.9, the selector recommended the **cheaper 32-step** profile.
Mathematical segment-overlap variants did not pass quality gates and were
rejected, not added to the shader. Full evidence, formula and reproduction:
[docs/DEPTH_PROFILE_SELECTION.md](docs/DEPTH_PROFILE_SELECTION.md).


## v0.3.11 – EEVEE thin-feature preflight and optional safe cancellation

The single-card generator now diagnoses projected source geometry with occupied
depth runs just 1–2 texels wide. **Diagnose Thin Details** defaults on and
warns about potential aliasing without changing the existing shader.
**Protect Thin Details (Abort)** defaults off and lets users preserve their
originals instead of generating an impostor when the diagnostic detects risk.
The proxy records the result for further inspection.

Local Bforartists 3.5.1 AppImage testing flagged a 13-rod thin grill, but
did not flag the rotated solid ellipsoid. The opt-in cancel preserved original
objects and left no owned atlas; generation and Restore without protection
passed. **88/88** local Python tests passed. A 2×2 subpixel BVH experiment
improved silhouette IoU but **increased RGB error** and was rejected.
**This change does not improve the rendered image, increase GPU cost or alter
shader nodes.** It warns about an existing limitation and prevents unsafe
conversions when requested.
See [docs/THIN_FEATURE_PREFLIGHT.md](docs/THIN_FEATURE_PREFLIGHT.md).


## v0.3.12: Suzanne is a blocking visual regression, not a passing benchmark

A real **Suzanne** mesh reproduced severe defects shown by a Bforartists
user: **three-card Baseline** displays crossing, partly darkened image planes;
**Single Plane** elongates Suzanne's head at some diagonal camera angles and
has abrupt view changes during scene-camera orbit. A reproducible **EEVEE
visual quality gate now explicitly FAILS** all three tested configurations
(Baseline, previous Single default, and guarded multiview Single). Python
unit tests and GitHub Actions alone do not indicate that the app looks correct.

One verified correction: Baseline now uses emission + transparency for
already-lit EEVEE beauty captures instead of multiplying those captures
through Principled BSDF lighting again. This improves RGB error but cannot
repair the overlapping-card topology. For **new** scenes, the UI selects
Single Plane High(32)+3, 2 multiview depth corrections and two-layer visibility
by default. This is the best measured experimental mode for Suzanne and
concave torus, **not** release-ready; it increases shader cost and still fails
strict camera-orbit, silhouette and geometry standards. Existing saved
scene settings can preserve old values. The legacy 3-card option remains
selectable but is clearly flagged as visually incorrect for complex objects.

Run `scripts/qa_suzanne_eevee_bfa.py` in the Bforartists AppImage to produce
seven original/proxy camera-angle renders, RGB/silhouette/temporal measurements
and an intentionally **failing** quality gate. Detailed evidence, explicit
limits, pending architecture fixes and sources:
[docs/SUZANNE_EEVEE_ORBIT_REGRESSION.md](docs/SUZANNE_EEVEE_ORBIT_REGRESSION.md).

**EEVEE first, Cycles later.** PR #1 remains Draft. A green CI is **not**
proof that Suzanne or any complex mesh is reconstructed correctly.


## v0.3.13 – capture lighting and color management from the source scene

The EEVEE capture scene now **reuses visible original light objects and the
original scene's display/view transform, Look, exposure and gamma**. It does
not construct synthetic Key/Fill lighting. Lights are temporarily linked into
an isolated capture scene without mutating their transforms or intensities;
source objects are not deleted or changed. If the scene has no active lamps,
the capture scene invents none. Atlas format, alpha, depth samples, node graph
and per-frame EEVEE GPU costs are unchanged.

Five-angle Suzanne Single Plane 32+3 + 2 multiview + depth interval test in the
supplied Bforartists AppImage (software EGL) found RGB MAE decreased in each
angle versus the earlier local version: front 2.883→2.146, 35° 3.720→3.426,
45° 3.743→3.057, 55° 3.438→2.588, side 2.817→1.432 (0–255). Silhouette
IoU **did not change**, and the Suzanne quality gate still **fails**. Legacy
Baseline remains geometrically broken (three crossing cards); RGB improved
side-on but worsened slightly front-on. No claim of production readiness.
See [docs/SCENE_LIGHT_CAPTURE.md](docs/SCENE_LIGHT_CAPTURE.md).
