# CURRENT validation — Draft PR #1, Bforartists 3.5.1 only (2026-12-09)

**Not release-ready.** This section records the actual Bforartists 3.5.1
GitHub Actions runs on Ubuntu/Xvfb/Mesa and overrides the older historical
headings below. It does NOT claim working viewport User Perspective, perfect
silhouettes, accurate occlusion, shader-performance parity or Murphy code parity.
`main` is unchanged.

- **T0 PASS:** commit `1a1de9dd` source validation, 104/104 Python
  unit tests, syntax compilation, ZIP packaging and archive integrity.
  GitHub run [48237678658](https://github.com/Northsw-spec/Simplify/actions/runs/48237678658).
- **T1 PASS:** official Bforartists v3.5.1 Linux binary SHA256-checked,
  the six atlas-face color EEVEE renders, Generate/Restore and owned resource
  cleanup on the branch. This does **not** establish appearance fidelity.
- **T2 FAIL (blocking):** actual seven-view Suzanne EEVEE orbit check at
  0°, 35°, 40°, 45°, 50°, 55°, 90°. The strict test needs RGB MAE <= 3,
  silhouette IoU >= 0.980 and temporal residual MAE <= 2.0 for ALL views.
  GitHub run [48237678679](https://github.com/Northsw-spec/Simplify/actions/runs/48237678679),
  including PNGs and `metrics.json` as its evidence artifact.

| Candidate | Worst silhouette IoU (higher better) | Worst RGB MAE (lower better) | Worst temporal residual (lower better) | Outcome |
|---|---:|---:|---:|---|
| VIRTUAL3 nearest cube-face | 0.146 | 23.539 | 15.388 | FAIL: virtual cube walls |
| VIRTUAL3 center-plane 3-view blend | 0.697 | 11.908 | 6.395 | FAIL: double facial features |
| ORBIT 24×6 orthographic nearest | 0.896 | 6.778 | 7.195 | FAIL: camera mismatch |
| ORBIT 36×9 perspective nearest | 0.922 | 3.651 | 3.958 | FAIL: view snapping |
| **ORBIT 36×9 perspective 4-neighbor blend** | **0.97817** | **2.96977** | **3.11962** | **FAIL: blur/ghosting between captures** |
| Legacy SINGLE high-depth | 0.93117 | 3.50953 | 5.13015 | FAIL: stretched/corrupt features |

**Important:** The last ORBIT mode is substantially better visually and uses
one physical card and one packed atlas, but makes four atlas texture samples
and captures 324 viewpoints at 256px per capture. It is an alternative
opt-in prototype rather than the original six-view Murphy method. Mid-angle
captures visibly crossfade misaligned geometry at 35°/45°/55°. Further
threshold tweaking cannot restore missing geometric correspondence.
Depth-/surface-aware view reprojection and user-perspective tracking are
still unresolved. Full 360° GUI/hardware and camera-distance stress is
not run. Keep this PR **Draft**.

---

## Historical validation – v0.3.0 (2026-12-09)

All results in this section were obtained with the **user-provided Bforartists 3.5.1 AppImage**, whose internal API reports Blender 3.6.0 Alpha, using software OpenGL EGL (not a GPU benchmark).

| Gate | Current result |
|---|---|
| T0 syntax and pure unit tests | **PASS 22/22** |
| T1 old cube/three-card smoke and Restore | **PASS** in AppImage |
| T1 new two-source hybrid smoke (cube + rotated ellipsoid) | **PASS**, correct RAYBOX/DEPTH_MARCH choices, shared color atlas, two packed images and no owned-resource leaks on Restore |
| T1 packaged ZIP install/enable/disable | **PASS** for v0.3.0 |
| T1 depth-mode .blend reopen without add-on | **PASS**, 360×360 RGBA max pixel difference 0, two embedded atlas images |
| T2 six-color cube from four angles | **PASS only for this fixture**; RGB MAE 0.841/1.011/1.418/0.754 |
| T2 rotated nonuniform sphere from four angles | **IMPROVED / PARTIAL**, RGB MAE 4.010/5.289/3.040/3.445 versus 11.774/18.713/11.430/15.014 previously |
| T2 complex scenes, transparent foliage, concave models | **NOT RUN** |
| T3 failure injection/large-batch stress, T4 GPU performance/engine exports, T5 original-add-on parity | **NOT RUN** |

The sphere improvement removes the prominent detached duplications seen in v0.2.1 but does not establish depth, PBR, multi-slice, self-shadow, transparency, or performance equivalence. **F-005/F-006 remain IN PROGRESS**. The experiment requires 9 depth + 1 color samples at the default 8 steps and does not meet the final low-cost shader target.

---

## Historical v0.2.1 baseline (superseded for changed features)

**Date:** 2026-12-09. **Source:** user-supplied `Bforartists-3.5.1.AppImage`, x86_64 Linux. Extracted via `--appimage-extract` because FUSE was unavailable; launched `squashfs-root/AppRun` in background with surfaceless EGL (software rendering, no GPU performance claim).

**Critical environment fact:** This specific Bforartists 3.5.1 AppImage reports `bpy.app.version_string = "3.6.0 Alpha"`, Blender Git hash `b9ff5ae304ae`, build date `2023-05-09`. The app distribution version and embedded Blender API version **are not the same label**. Only this provided binary has been verified.

| Gate | Test | Environment | Current result |
|---|---|---|---|
| T0 | `python -m compileall` | Python 3.13 | **PASS** |
| T0 | `unittest discover`: atlas, identifiers, ray-box/projection | Python 3.13 | **PASS 18/18** |
| T1 | Background `scripts/smoke_bpy.py`: generate/restore in Tri and Single, pack image, source renamed | Supplied Bforartists AppImage, surfaceless EGL | **PASS** after two test-script fixes (internal version and accessing removed proxy RNA) |
| T1 | Two separate sources, shared atlas/material; Join→Restore; check no owned image leak | Supplied Bforartists AppImage | **PASS** after cleaning leftover zero-user meshes |
| T1 | Save and reopen a generated single-plane `.blend` with add-on disabled and render unchanged | Supplied Bforartists AppImage | **PASS**, reopened image difference: max 0, mean 0 over RGBA |
| T2 | Six-face color-coded emissive cube with four orbit views: reference vs Single | EEVEE, 360×360, 8 capture samples, 16 scene samples, white composite, software EGL | **PARTIAL**: face orientation fixed, visible edges/alpha artifacts remain |
| T2 | Mean absolute difference over composite RGB pixels (0–255) | Diagonal/reverse/above/side | **0.84 / 1.01 / 1.42 / 0.75** after also removing the 10% virtual-cube/capture-size mismatch (formerly 3.82 / 5.11 / 2.27 / 1.87) |
| T2 | Rotated nonuniformly scaled sphere, six color regions, four orbit viewpoints | EEVEE, 360×360, software EGL, Single | **FAIL**: detached duplicate projections/ghost silhouettes; color-composite RGB MAE **11.77 / 18.71 / 11.43 / 15.01** (diagonal/reverse/above/side) |
| T2 | Transparent foliage, concave mesh, close-up | Target environment | **NOT RUN** |
| T3 | Cancellation, injected failures, many-object stress, GUI interactions | Target environment | **NOT RUN** |
| T4 | GPU/VRAM/draw call benchmarks, engine exports | Target engines/hardware | **NOT RUN** |
| T5 | Pixel-exact parity with original Nacho Time add-on | Licensed original reference | **NOT RUN** |

## Bugs reproduced and fixed in this PR
1. The Blender Geometry node's Incoming vector points toward the viewer in this renderer, while our slab algorithm expected camera-to-fragment direction. The code used the opposite cube faces; insert a vector `SCALE -1` before local rotation.
2. Capturing a lit EEVEE beauty image, then shading the captured color with Principled BSDF caused a second lighting pass, visibly darkening the impostor. The Single prototype now uses **Emission + Transparent Mix** to present captured beauty. Real normal/PBR passes remain unimplemented.
3. `Join` retained a zero-user original mesh with a material slot, preventing the owned material/atlas from being freed during Restore. Remove only zero-user meshes discarded by that specific Join operation.
4. Integration smoke test assumed the Bforartists distribution version equals `bpy.app.version[:2]`, and later read `proxy.name` after deleting the proxy. The guard now accepts the observed embedded 3.6-Alpha API, and the name is saved before Restore.
5. The CLI may return exit status 0 even after Python traceback unless `--python-exit-code 1` is used. Include this flag in all runtime test commands.

6. The capture frame was previously 10% larger than the virtual cuboid that effectively represented the source. Aligning the capture extent with the cube reduced color-edge mismatch substantially on a symmetric six-color cube; nonuniform objects still need a separate per-axis depth/bounds design.

## Newly confirmed blocker from non-cubic geometry

A rotated UV sphere scaled (1.0, 0.65, 1.3) renders **incorrectly** in SINGLE_RAYBOX_POC. Some viewpoints show two disconnected textured patches and a floating intermediate edge, because projected orthographic captures are sampled on a virtual cube without depth-aware compositing. Fixing ray direction and capture extent was necessary but **not sufficient** for arbitrary meshes. Requirement F-005/F-006 remains **FAILED** for this fixture. Do not mark the single-plane shader feature complete or merge the PR as production-ready. Reproduce with `scripts/visual_sphere_bfa.py` and compare against `scripts/visual_bfa.py` cube control.

## Remaining critical limitations
- The single-card shader intersects a **virtual cube**, not the source's full depth field. Removing the 10% capture margin eliminated most cube edge seams, but non-cubic geometry, edge filtering and near-field perspective remain unverified.
- The captured image is an EEVEE **beauty** render, not unlit albedo. Emission avoids double-lighting but provides no correct PBR/shadows/reflections.
- Camera constraint references the camera chosen at generation. Source bounds are approximated from original local bounding box, not reliable for every modifier/instance.
- Full install/uninstall GUI manual test, negative/oblique scaling, depth editor, multi-slice, auto LOD, exports and representative asset benchmarks remain untested or unimplemented.
- Software EGL tests **cannot** support GPU performance claims.

## Reproduction
```bash
# From the repository root; replace binary with extracted AppImage AppRun path:
APP=/path/to/squashfs-root/AppRun
python -m unittest discover -s tests -v
"$APP" -b --factory-startup --python-exit-code 1 --python scripts/smoke_bpy.py
# Check for exact marker SIMPLIFY_SMOKE_OK and absence of traceback.
```

A passing smoke test **does not** satisfy the full project Definition of Done. Do not merge this draft as a complete release.


## v0.3.1 quality directive and test evidence (2026-12-09)

The user explicitly authorizes substantially more samples than BCON26.
On a **local development copy**, the 26 Python unit tests passed and the
provided Bforartists AppImage passed two-source 32-step generation/atlas/
restore integration. Four-view rotated ellipsoid EEVEE comparisons (RGB
MAE, 0–255):

| View | 8 steps | 32 steps |
|---|---:|---:|
| Diagonal | 4.010 | 2.775 |
| Reverse | 5.289 | 5.754 |
| Above | 3.040 | 2.711 |
| Side | 3.445 | 3.882 |

Average across these views: 3.946 → 3.781. Higher steps did **not**
improve every viewpoint. Ultra/Extreme/Custom maximum are **NOT RUN** on
real GPU hardware. The exact branch revision after this patch is **NOT YET
visually retested**; the results above refer to a local development copy.


## v0.3.2 local depth bisection tests (2026-12-09)

**Local patched source, not a claim that the GitHub commit was run:** 30/30
pure Python tests PASS. The supplied Bforartists 3.5.1 AppImage (embedded
Blender 3.6.0 Alpha, software EGL) passed generation of two sources, 37 atlas
texture nodes in the depth-march material, packed atlases, and source
restoration with 32 coarse + 3 bisection steps.

Four-view rotated nonuniform sphere, same 360x360 camera/material conditions,
RGB mean absolute error against original, scale 0–255 (lower is better):

| View | Existing 32 | 32+3 refinement |
|---|---:|---:|
| Diagonal | 2.775 | 2.751 |
| Reverse | 5.754 | 5.448 |
| Above | 2.711 | 2.690 |
| Side | 3.882 | 3.892 |

**Three views improved slightly; one became slightly worse.** This is a
partial improvement, not a production-ready solution. The shader still has
silhouette/color artifacts; full face fusion and accurate PBR are not
implemented. No GPU hardware performance measurement has been conducted.


### Additional 0.3.2 integration checks and Ultra resource limit

- **PASS**: locally rebuilt v0.3.2 ZIP installs, enables and disables in the
  user-provided Bforartists AppImage. The refinement setting is present.
- **PASS**: re-opening the single-plane saved .blend with add-on disabled
  renders **RGBA max pixel difference 0**, mean difference 0, compared with
  the pre-save image. Both packed atlas images remain referenced.
- **PASS**: zero-refinement (8 coarse steps) legacy two-source smoke still
  restores original objects and deletes owned atlases.
- **INCOMPLETE / TIMEOUT**: a 64-step + 3-refinement four-view EEVEE visual
  run on software EGL reached the test-time limit before producing its first
  proxy render, although all four original reference views and six source
  capture views were generated. No visual result, GPU performance claim, or
  functional PASS can be inferred for Ultra. Treat as a measured *software
  execution/compilation risk*, not proof that Ultra is broken on real GPUs.
  Do not repeat this expensive check on every commit; use a time-bounded
  dedicated GPU profiling run when suitable hardware is available.


## v0.3.3 affine depth projection local runtime evaluation

- **T0 PASS:** 33/33 pure Python unit tests, including 3 independent
  equivalence tests for six face bases, affine atlas UV and ray depth.
- **T1 PASS on local refactored source:** user-supplied Bforartists 3.5.1
  AppImage, software EGL, High 32+3 generation, packed atlas, restore.
- **Graph size 32+3:** 2,058 → 1,309 material nodes; textures remain 37.
- **T2 near-equivalent:** four-view image mean RGBA pixel difference of
  0.000 / 0.004 / 0.000 / 0.015 versus the previous version.
- **T2 Ultra 64+3:** local four-view EEVEE test finished in 35.01 seconds
  (full process). Previous unoptimized software test hit its time budget.
  Against the sphere's original render, RGB errors after white alpha
  compositing (0–255): High 32+3 = **2.751, 5.449, 2.690, 3.894**;
  Ultra 64+3 = **2.915, 5.975, 2.890, 4.619**. Ultra is therefore **worse
  at all four tested angles**, despite more sampling.
- **NOT RUN:** hardware GPU compile/frame/VRAM benchmarks and full multi-view
  fusion, foliage, concave occlusion, accurate PBR and original-add-on A/B.

This evaluation was on a local patch. The *exact GitHub commit* will need
its own CI and Bforartists verification; CI-only success does not establish
render correctness. The earlier v0.3.2 Ultra timeout remains a historical
fact for the earlier shader architecture.


## v0.3.4 float-depth atlas tests – local runtime (2026-12-09)

User-supplied Bforartists 3.5.1 AppImage, embedded Blender 3.6.0 Alpha,
software EGL. The branch's **new code requires its own CI check** after push.

- **PASS** isolated 4×4 image file roundtrip with non-grid-aligned depth and
  alpha values: 8-bit PNG max abs normalized channel error **0.00196080**;
  32-bit EXR max abs error **2.37e-8**. Independent reload via bpy image API.
- **PASS** production `make_atlas(data=True)` with packed RGBA32 float EXR:
  atlas file format, alpha occupancy, and file reload max error **0** for the
  tested float32 values; production `make_atlas(data=False)` remains PNG.
- **PASS** two-source High(32)+3 generation, packed color and depth atlases,
  restore and no atlas leaks via `scripts/smoke_quality_bfa.py`.
- **PASS** save and reopen of single-plane .blend without enabled add-on,
  same four-view test scene. The saved last-camera image versus reopened
  render had RGBA **maximum difference 0**, mean difference 0.
- **T2 no meaningful gain yet**: sphere RGB MAE old PNG depth vs new float
  EXR depth over diagonal/reverse/above/side was **2.7506→2.7511**,
  **5.4490→5.4553**, **2.6897→2.6917**, **3.8940→3.8967** respectively.
  Changes are near zero and not an improvement. Better multiview visibility,
  silhouettes and PBR are still the key outstanding tasks.
- **NOT RUN** hardware GPU memory/compiler benchmarking; EXR consumes more
  memory than RGBA8 PNG and must be budgeted for large batches.


## v0.3.5 EEVEE-first MathGraph experiment, local Bforartists (2026-12-09)

- **PASS 38/38** pure Python tests, including five tests of MathGraph's
  ordered-input exact expression cache and three-input MULTIPLY_ADD nodes.
- **PASS T1 in local AppImage:** cube RAYBOX and rotated ellipsoid
  DEPTH_MARCH 32+3 generated and packed; restore removed owned atlases.
- **T1 metric:** depth shader graph **1,056 nodes**, **1,924 links**,
  **248 MULTIPLY_ADD** and **37 Image Texture** nodes; previously 1,309
  nodes and 2,180 links with unchanged depth sample budget.
- **PASS T2 local four-view equivalence:** same six-color ellipsoid, EEVEE,
  360x360, four fixed angles; max and mean RGBA pixel difference zero versus
  old v0.3.4 output. This does **not** solve current color/silhouette errors
  versus the real 3D source mesh.
- **NOT MEASURED:** hardware GPU frame rate, shader compile time, memory,
  actual executed texture fetch count; node count isn't frame time.
- **NOT VERIFIED:** full multiview reconstruction, cutout transparency,
  true albedo/normal/PBR, Cycles. EEVEE must be completed first.
- **Exact in-GitHub commit** not separately executed in Bforartists by CI;
  the above results are from the locally tested implementation.


## v0.3.6 local EEVEE multi-view consistency experiment (2026-12-09)

- **PASS 43/43** pure-Python unit tests after adding 5 orthographic
  projection/depth-correction cases.
- **PASS local EEVEE Bforartists AppImage:** High 32+3 two-source smoke,
  one RAYBOX and one multi-view depth asset, packed atlases and Restore;
  **43 Image Texture nodes, 1270 total shader nodes** in depth material.
- **PASS legacy default regression:** multiview OFF yielded pixel-identical
  EEVEE results against the previous 0.3.5 sphere renders.
- **PASS .blend persistence:** reopened without add-on, 0 max/mean RGBA
  pixel difference in the saved camera view.
- **PARTIAL:** four-view sphere RGB MAE improved 2.7511→2.5380,
  5.4553→5.0734, 2.6917→2.6082, 3.8967→3.8320. Alpha-mask IoU
  remains only 0.7849, 0.7178, 0.8394, 0.8474. Ghost contours and
  color differences remain plainly visible: **NOT release-quality**.
- **NOT RUN:** hardware GPU compile/frame/VRAM benchmarks, complex
  transparent/concave/open meshes, true multilayer occlusion, PBR.

This is local test evidence; the GitHub commit's CI is separate. Mode OFF
by default. See docs/MULTIVIEW_EXPERIMENT.md.

- **Extra v0.3.6 quality-budget regression:** 44/44 Python tests PASS in
  the local revised test copy; the UI now includes the 3×iteration
  multiview sampling cost, rather than incorrectly showing only the
  baseline texture count. The current commit's exact runtime remains a
  separate verification gate.

## v0.3.7: optional second-hit BVH depth capture — local testing

- **T0 PASS:** 50/50 pure Python unit tests, including packing and hit
  ordering tests for two layers in one EXR RGBA texel.
- **T1 PASS:** supplied Bforartists AppImage: cube's front/back surfaces,
  an open plane with no second hit, and a rotated/mirrored nonuniform
  ellipsoid. First depth R and first occupancy A remain unchanged.
- **T1 PASS:** second depth in G and valid-second flag in B, EXR reload
  (41,488 populated second-hit samples), EEVEE smoke, source restoration
  and owned-image cleanup.
- **T2 PASS (regression only):** optional secondary capture ON/OFF each
  gives **zero maximum RGBA pixel difference** against v0.3.6 over four
  controlled orbit views. This does **not** prove improved visual quality:
  the current shader uses only R/A.
- **T1 PASS:** .blend save/reopen with add-on disabled gives zero RGBA
  pixel difference versus the presave last-camera render.
- **T4 NOT RUN:** GPU/VRAM benchmarks or reproducible hardware CPU timing.
- **NOT IMPLEMENTED:** layered-depth occlusion/fusion, alpha-aware BVH
  capture, physically correct PBR or Cycles.

Source is the local tested patch. The pushed GitHub revision needs its
own CI and runtime verification. Details in docs/LAYERED_DEPTH_CAPTURE.md.


## v0.3.8 opt-in layered-visibility test record (local Bforartists)

- **PASS 55/55** pure-Python unit tests, including depth window predicates.
- **PASS** Bforartists AppImage EEVEE integration for two objects, source
  restore, one packed float EXR depth atlas and one color atlas, no leaks.
- **PASS** ZIP install/enable/disable for the locally built 0.3.8 package.
- **PASS** saved .blend reopened with add-on disabled, same rendered 360×360
  RGBA image, maximum pixel difference 0.
- **Four-view rotated ellipsoid**, 16+3 depth and two multiview passes,
  RGB MAE 0–255 before → guard: 2.458→0.624, 4.769→0.880,
  2.491→0.844, 3.313→1.224. Silhouette IoU before → guard:
  0.788→0.981, 0.727→0.973, 0.847→0.979, 0.870→0.983.
- **Concave torus one-view**, same depth settings, RGB MAE 8.599→0.972,
  silhouette IoU 0.584→0.970. Small fringe artifacts remain visible.
- **High 32+3 partial**: only diagonal and reverse sphere angles completed
  before software timeout, errors 2.538→0.657 and 5.073→1.019. **Not a
  complete High validation**; never claim all four High angles passed.
- Shader graph at High 32+3 + two multiview passes: 1450 Math/misc nodes,
  43 Image Texture nodes (unchanged texture sample-node budget).
- **NOT RUN** hardware GPU frame/VRAM benchmarks, complete alpha-cutout,
  disconnected multi-shell, animated temporal stability, true hidden-color
  capture and Cycles. EEVEE remains first priority.

**Important:** these measurements used a locally tested implementation.
The exact GitHub commit requires independent runtime validation; green CI
alone does not establish visually correct EEVEE behavior. The guard remains
experimental and disabled by default until additional hard cases pass.


## v0.3.9 EEVEE atlas edge padding (local experimental tests, 2026-12-09)

- **PASS 61/61** pure Python tests, including 6 new source-data and mask tests.
- **PASS** Bforartists 3.5.1 AppImage (embedded Blender 3.6.0 Alpha), software
  EGL: packed color PNG and float depth EXR retained 1px padded channels;
  alpha A and secondary-depth flag B were **not** expanded.
- **PASS** two-source generation, single RAYBOX and DEPTH_MARCH 32+3 with
  2 multiview steps, 2 depth layers, atlas packing and full Restore.
  DEPTH_MARCH still **1450 nodes / 43 Image Texture nodes** in this fixture.
- **PASS** local v0.3.9 ZIP install, enable, disable.
- **PASS** save and reopen of single-plane .blend without enabled add-on;
  RGBA image at the saved camera pixel-identical before/after.
- **T2 partial improvement:** four-view ellipsoid RGB MAE (0–255):
  0.6240→0.5958, 0.8802→0.7773, 0.8436→0.7589, 1.2240→1.0965;
  concave torus RGB MAE 0.9715→0.8066. Silhouette IoU declined marginally
  in the side ellipsoid view (0.98262→0.98211) and torus
  (0.97023→0.96968). Do not hide these regressions.
- **NOT MEASURED:** real GPU timing, VRAM and compilation costs, quality on
  foliage/transparent meshes, temporal camera paths, Cycles.

These are **local source** results. The exact GitHub commit still requires
its own CI and, for full fidelity claims, a separate Bforartists visual run.
See docs/ATLAS_EDGE_PADDING.md for method, metrics and research.


## EEVEE thin-geometry audit and regression tooling (2026-12-09)

- **PASS 69/69** pure Python tests, including eight new strict golden-image
  metric tests, no `bpy`, no Pillow for core metrics.
- **PASS T1** local existing Bforartists 3.5.1 AppImage software EEVEE 128px
  two-angle, thirteen-thin-rod fixture rendering (original and generated
  single-plane proxy); the fixture was completed at 128 and 256px.
- **PASS** standalone comparison CLI: `--strict` exits **2** on both thin
  views for tested threshold 0.70 and exits **0** for the same threshold on
  four smooth ellipsoid views. Both results are correctly classified.
- **REJECTED** blanket depth occupancy threshold 0.12 and 0.70, automatic
  256px capture for thin objects, and narrow-only depth mask dilation. Each
  has demonstrated quality regression on at least one visual dimension.
- **Known deficiency:** thin rods at 128px have IoU only 0.49953 diagonal
  / 0.56989 front in the test. This is an unresolved visual-fidelity failure.
- **No new shader nodes or runtime texture fetches** are introduced by this
  test/diagnostic change; GPU time and VRAM remain not measured.

Detailed results, fixtures and web references:
[docs/THIN_FEATURE_QUALITY_GATE.md](THIN_FEATURE_QUALITY_GATE.md).

## v0.3.10 EEVEE thin-feature sample sweep / offline selector (local, 2026-12-09)

- **PASS 78/78** Python unit tests, including 9 tests of profile selection,
  both-metric thresholds, complete view coverage, missing values and NaN.
- **PASS local EEVEE** thirteen-thin-rod fixture (diagonal and front) at
  16, 24, 32 and 64 depth steps; original renders **pixel-identical**.
- **PASS offline selector CLI** with real output PNG images: 32 steps
  recommended at caller-supplied IoU≥0.65 and RGB MAE≤0.9 across both views.
- **REJECTED, not merged into runtime**: interval-overlap shader changes
  degraded both RGB and silhouette on thin rods; a final-hit validation
  made the silhouette worse. Details in docs/DEPTH_PROFILE_SELECTION.md.
- **PASS local add-on ZIP installation, enable and disable** in Bforartists.
- **NOT MEASURED** hardware frame time, shader compile time, hardware GPU
  memory. The measured improvement is fixture-specific; other geometry may
  prefer a different budget, and high quality is not yet demonstrated.


## v0.3.11 EEVEE thin-detail preflight (local test, 2026-12-09)

- **PASS 88/88** local Python tests (10 new preflight cases).
- **PASS** Bforartists 3.5.1: six-view depth scan flagged the rotated
  13-rod grill (thin occupancy ratio up to 0.871), not the thick ellipsoid.
- **PASS** optional conversion abort left the original visible, without
  proxy objects or orphaned owned atlas images.
- **PASS** with protection disabled, normal generation recorded
  diagnostic metadata and subsequent Restore cleaned up.
- **PASS** local v0.3.11 add-on ZIP installation, enable and disable.
- **REJECTED** supersampled BVH depth experiments: 2×2 any-hit
  raised silhouette IoU but worsened RGB MAE in both thin-rod views;
  3/4 coverage worsened both metrics. Neither is included.
- **UNMODIFIED** rendered reconstruction, node count and texture fetches.
  Preflight uses existing depth tile data on CPU at capture time.
- **NOT RUN** hardware GPU benchmarks or an independent EEVEE
  visual regression for the exact new GitHub commit.

See docs/THIN_FEATURE_PREFLIGHT.md for formulas and measured results.


## v0.3.12 user-found Suzanne geometry and camera orbit regression (2026-12-09)

- **VISUAL QUALITY: FAIL / release blocker.** The current six-face
  reconstruction produces elongated Suzanne head and abrupt face selection
  near camera angles 40–50°, also in actual render-camera orbit.
- **REPRODUCED** in local supplied Bforartists 3.5.1 AppImage, software EGL
  EEVEE, 260x260 perspective renders of Suzanne from 0,35,40,45,50,55,90 deg.
  Separate high-quality 32+3 / multi-view 2 / two-depth guard also fails.
  See docs/SUZANNE_EEVEE_ORBIT_REGRESSION.md for raw metrics/method.
- **GATE intentionally FAILS for ALL**: Baseline worst RGB MAE 11.490,
  silhouette IoU 0.731, temporal residual 6.232; previous Single worst RGB
  5.622, IoU 0.665, temporal 7.382; guarded multiview Single worst RGB
  3.806, IoU 0.934, temporal 5.344. Provisional limits are RGB<=3.0,
  IoU>=0.98, 5-degree temporal residual<=2.0. These are image comparison
  metrics, not GPU benchmarks.
- **PASS partial fix**: Legacy Baseline uses unlit emission of Eevee beauty,
  avoiding double lighting; separate black-composited three-view RGB MAE
  improved front 19.345->15.847, diagonal 15.781->14.522, side
  14.091->10.635. **Topology/silhouette unchanged**, still FAIL.
- **PASS local technical tests**: 88 pure-Python units, both geometry modes
  generate/restore, 32+3 texture-count regression, 8-step depth legacy,
  layered-depth capture, multiview integration, thin-feature preflight,
  install and disable ZIP version 0.3.12 in Bforartists AppImage.
- **Quality-first experimental defaults** for new scenes: Single Plane,
  32+3 depth, multiview=2, two-layer guard enabled. Cost is higher;
  this is a temporary reduction of gross distortion, not a real fix.
- **NOT IMPLEMENTED/NOT VERIFIED**: continuous view blending, general
  occlusion and material fidelity, smooth viewport camera orbit, EEVEE
  visual release quality, Cycles production support or hardware GPU timing.
- The Suzanne QA script *must not be claimed to pass*. It exits nonzero
  after writing diagnostic PNGs and JSON, until the visual faults are fixed.


## v0.3.13 scene-faithful EEVEE beauty capture (2026-12-09)

- **PASS 88/88** local pure-Python tests (unchanged existing suite).
- **PASS** Bforartists 3.5.1 AppImage software-EGL: isolated capture scene
  inherits source-scene view transform/Look/exposure/gamma and links existing
  lamp objects without changing transform/intensity/color; both source and
  lamp remain in original scene after capture and the temporary scene is
  removed. No synthetic lamps in a scene with all lamps disabled.
- **PASS** six-face Suzanne capture via `capture_sources` at 32×32,
  8 samples; two-source High 32+3 quality smoke/Restore passed locally.
- **PASS local EEVEE A/B five angles** with High 32+3 + 2 multiview + 2-layer
  interval: Suzanne white-composited RGB MAE front 2.883→2.146,
  35° 3.720→3.426, 45° 3.743→3.057, 55° 3.438→2.588,
  side 2.817→1.432. **Silhouette IoU unchanged** and still unacceptable
  (minimum ≈0.934); this is a color/capture improvement, not a geometric fix.
- **Baseline A/B partial:** at front 11.490→11.860 (REGRESSION), at 45°
  9.365→9.157, side 8.912→7.236. Crossed-card geometry remains unacceptable.
- **REJECTED local experiments (not pushed):** unweighted three-view color
  mixing worsened RGB and depth-visibility-weighted mixing dropped silhouette
  IoU ≈0.934→0.886. Do not equate smooth blends with correct surfaces.
- **NOT MEASURED:** hardware GPU, fully shadowed scenes, cycles, animated lights
  and multi-object interreflection; beauty captures are frozen lighting.
- **QUALITY BLOCKER** Suzanne camera orbit remains red. The exact GitHub
  commit is covered by CI and separately targeted runtime smoke where stated,
  not an independent full GitHub-SHA EEVEE image suite.
