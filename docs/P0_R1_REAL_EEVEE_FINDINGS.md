# P0-R1 / P0-R2: native evidence and architecture decision

**2026-12-11.** Same Draft PR #1. **P0 full-sphere NOT VERIFIED.**
This decision starts the architecture reset from [STYRDOKUMENT.md](../STYRDOKUMENT.md)
and [MASTERPROMPT.md](../MASTERPROMPT.md).

## R1: one physical quad, independent coverage math

Code:
- 'simplify/single_plane_basis.py' – pure Python camera-space conservative
  rectangle, true perspective/orthographic ray intersection with a plane
  through the source center, exact given supplied camera axes and world-space
  bounds. Explicitly raises on clipped/behind-near-plane geometry.
- 'tests/test_single_plane_basis.py' – nine unit tests, 5° sampled 360° yaw,
  360° meridian, both poles, full camera roll, negative/nonuniform source
  transform, off-axis center, invalid coordinate frames and near clipping.
- 'scripts/smoke_p0_single_plane_coverage_bfa.py' – actual EEVEE source
  silhouette vs exactly one opaque quad physically repositioned using
  the new math. **No atlas, source shading or interactive GUI involved.**

Evidence: [native Bforartists 3.5.1 Actions run #48683478395](https://github.com/Northsw-spec/Simplify/actions/runs/48683478395),
**PASS**. The build identifies itself to bpy as **Blender 3.6.0 Alpha**.

| Source camera pose | Source visible pixels | Quad visible pixels | Source pixels outside quad (1px antialias allowance) |
|---|---:|---:|---:|
| azimuth 0° | 1574 | 3248 | **0** |
| azimuth 45° | 1528 | 2880 | **0** |
| azimuth 179° | 1581 | 3248 | **0** |
| north 89° | 1523 | 3240 | **0** |
| north 90° | 1519 | 3132 | **0** |
| north 91° | 1516 | 3132 | **0** |
| south 270°, roll 37° | 1517 | 3472 | **0** |
| oblique yaw 63°, roll 135°, camera closer | 3051 | 5184 | **0** |

This verifies **raster coverage** in those actual samples. It does NOT mean
the proxy reproduces the source silhouette, depth, texture, hidden geometry,
scene occlusion, viewport rotation or any six-view picture content.
The quad is intentionally larger than the original alpha silhouette.

### R1 fatal dependency test: shader material displacement

Code: 'scripts/probe_p0_material_displacement_bfa.py'. For the SAME 96x96
perspective render and one quad, observe screen alpha coverage:

| Case | Visible pixels |
|---|---:|
| Plain physical quad | 1154 |
| Same quad with ShaderNodeDisplacement -> Material Output Displacement, height +1.5 | **1154** |
| Same quad, geometrically moved +1.5 toward camera (positive control) | **2914** |

Result printed by actual BFA 3.5.1 EEVEE:
'P0_R1_REAL_BFA_MATERIAL_DISPLACEMENT ... verdict=INERT_GEOMETRY'.
**Shader material displacement did NOT displace geometry** in this
configuration. Material Output has a Displacement input but this does not
prove Eevee vertex displacement. The physical control proves the camera
would show a displacement if vertices had actually moved.

**Decision:** do NOT use ShaderNodeDisplacement -> Material Output as
the single-plane view-facing geometry mechanism in this target release.
Do NOT blindly port a modern EEVEE Next displacement graph to this older
EEVEE. A different material mechanism must pass an equally controlled
physical coverage test before being approved; "node connected" is not enough.

## R2: six-view representation test (historical shader as control)

The next falsifier is 'scripts/probe_p0_sixview_real_source_bfa.py'.
It captures exactly six source views of asymmetrically colored Suzanne in
the actual BFA EEVEE, packs the real atlas, displays it on **one correctly
covering physical quad**, and compares original vs proxy at source axes,
intermediate 44.8°/45.0°/45.2°, and north-pole 89°/90°/91°.

**Important:** this R2 test uses the previous 'CENTER_BLEND_1' shader on
purpose as a challenged **historical control**. It is not a new preferred
Murphy reconstruction, and does not silently promote C1/C2 or 324 captures.
The test records IoU and premultiplied RGBA-based color difference and may
report a poor result while the diagnostic program itself executes correctly.
Only an original↔proxy image comparison with genuine source geometry can
determine whether improved card coverage was the main problem.

### First real R2 run — center-blend historical candidate falsified

[Native Bforartists 3.5.1 EEVEE run #48683857999](https://github.com/Northsw-spec/Simplify/actions/runs/48683857999)
**PASS as a completed diagnostic**, not as P0 acceptance. Six genuine RGBA
captures of asymmetrically painted Suzanne, 64px per view; independent 72px
original/proxy EEVEE comparison with correct R1 quad coverage:

| Pose | Silhouette IoU | Premultiplied RGB MAE (normalized 0–1) |
|---|---:|---:|
| yaw 0° | 0.88579 | 0.02728 |
| yaw 30° | **0.70415** | 0.07194 |
| yaw 44.8° | 0.73594 | 0.08079 |
| yaw 45° | 0.73712 | 0.08051 |
| yaw 45.2° | 0.73669 | 0.08049 |
| yaw 90° | 0.86961 | 0.04181 |
| north 89° | 0.81968 | 0.04208 |
| north 90° | 0.81133 | 0.04430 |
| north 91° | 0.80631 | 0.04619 |

**Finding:** exact quad coverage did NOT repair source-surface representation.
The prior three-center-plane color fusion still lacks correct correspondence
at real intermediate camera poses. The 44.8°–45.2° local trace also does not
by itself prove full temporal continuity, even if its three scalar values
are numerically close. **This specific CENTER_BLEND_1 candidate fails
fidelity and cannot be promoted as the Murphy core.**

### Second native R2 run — same source, two competing projection hypotheses

[Real EEVEE run #48684289461](https://github.com/Northsw-spec/Simplify/actions/runs/48684289461)
**PASS as a completed experiment**. Exactly the same original Suzanne,
six true capture images, camera poses, atlas, correctly sized one-quad
physical geometry and output settings. Only the shader selection changed:

| Angle | CENTER_BLEND_1 IoU | RAYBOX geometric first-face IoU |
|---|---:|---:|
| yaw 0° | 0.88579 | 0.50074 |
| yaw 30° | **0.70415** | **0.15253** |
| yaw 44.8° | 0.73594 | 0.30662 |
| yaw 45° | 0.73712 | 0.30916 |
| yaw 45.2° | 0.73669 | 0.30933 |
| yaw 90° | 0.86961 | 0.46772 |
| north 89° | 0.81968 | 0.59155 |
| north 90° | 0.81133 | 0.59569 |
| north 91° | 0.80631 | 0.59667 |
| **Worst of tested poses** | **0.70415** | **0.15253** |

**Result:** both historical color-only methods are rejected as verified
general-Suzanne six-view geometry. RAYBOX reproduces the intersections of
a VIRTUAL CUBE, not the actual irregular 3D surfaces: in the 30° test its
proxy has 2317 solid pixels against the original's 1257 pixels. Correct
ray/AABB math does not make the virtual surface equal the source object.
Center-blending is less wrong in these fixed comparisons but does not solve
3D correspondence or P0 motion. **Do not try to rescue either by silently
adding more atlas directions, spline weights, alpha fading or C1/C2 hacks.**

The Actions artifact named 'p0-r2-sixview-real-suzanne' contains **27
original/center-blend/raybox image comparisons** plus 'metrics.json'.
[Retrieve it from the run's Artifacts section](https://github.com/Northsw-spec/Simplify/actions/runs/48684289461).
This artifact was verified present (GitHub artifact ID 16472593327);
Actions retention expires **2026-12-18**, after which the test can be rerun.

**Interpretation limit:** silhouette IoU and premultiplied RGB MAE are
spatial-fidelity diagnostics, not a 360° no-snapping acceptance. No
interactive VIEW_3D motion evidence was collected in this run.

### R1.1 BFA production-oriented geometry adapter

A new 'simplify/single_plane_runtime.py' implements a synchronous,
non-destructive 'pose_single_plane(source, quad, viewer_position,
viewer_rotation, ...)' adapter. Its source bounds come from the evaluated
mesh and matrix (including modifier/negative scale), not a guessed static
cube. It updates **only the four vertices of a dedicated, unshared card**;
explicit guards prevent modifying the source or a shared mesh. It accepts
either an active viewport rotation or a render-camera rotation, so no
scene-camera TRACK_TO is baked into the math. Both R1 coverage and R2
genuine-source tests now call the SAME runtime adapter.

**CAUTION:** This adapter alone cannot schedule GUI redraws or make old
EEVEE true shader-displacement function. It is not a guarantee of
latency-free multi-viewport operation. Its native tests must be rerun
after integrating it; source-level code alone is NOT PASS.

## R3: falsify the assumption that six FIRST-HIT views contain every surface

The new 'scripts/probe_p0_sixview_visibility_bfa.py' creates **one
source mesh**, whose vertex geometry contains a narrow square tube pointing
diagonally in world XYZ, with a recessed closed end. The mesh's object
rotation remains identity; therefore six orthographic capture views
are still the six cardinal local axes.

The test casts a genuine bpy BVHTree perspective sightline down the
**oblique tunnel** and verifies that the end wall is visible. From that
same resulting 3D surface point, it casts six corresponding ideal,
infinite-resolution orthographic first-hit rays and verifies that none
of those six rays returns the visible interior surface. This is a
**constructive geometric counterexample**: no texture resolution,
alpha-weight smoothing, 324-view aesthetic comparison or tile padding
can recover a 3D point that a particular six-first-hit dataset never
observed. It does NOT prove that exact visual or continuous P0 appearance
is impossible with an approximate impostor or a richer capture format,
and it is NOT a reconstruction of Murphy's private implementation.

**Native experiment outcome: VERIFIED counterexample** in real BFA 3.5.1
[bpy 3.6.0 Alpha, Actions run #48685043254](https://github.com/Northsw-spec/Simplify/actions/runs/48685043254),
**Source validation PASS and native EEVEE/BVH workflow PASS**. Camera
on oblique direction (1,1,1) truly sees the inner recess. Exact
first-hit correspondence error (world-space modeled units):

| Six source directions | Nearest surface mismatch |
|---|---:|
| +X | 0.760769 |
| -X | 0.152154 |
| +Y | 0.760769 |
| -Y | 0.152154 |
| +Z | 1.039231 |
| -Z | 0.173204 |

All six first-hit rays reported 'recess_visible=False', even if
the same physical part is hit from behind: the observed 3D surface
**point** does not match the diagonal camera's visible point. Epsilon
1e-3; the smallest miss is ~0.152, so this is not numerical precision.

**Result scope:** This is a geometric BVH counterexample executed inside
the target real bpy binary, not a fully rendered GUI orbit test and not
a claim that the full private Murphy shader is known or disproven.

This matters architecturally for correspondence-aware depth/relief
candidate C: if any source surface can become visible in an intermediate
view while absent in every capture, a method requires additional
geometry/depth layers, adaptive extra capture directions, or an honestly
stated approximation. But **P0 first requires continuous motion**, not
pixel-identical rendering; the counterexample sets a real
representational bound, not an excuse to abandon 360° testing.

### R1b: adversarial evaluated-mesh modifier coverage

'scripts/smoke_p0_evaluated_modifier_bfa.py' verifies the reusable
'pose_single_plane' does not accidentally use the *unmodified* source
bounds: an unapplied 3-copy Array modifier expands the original cube,
and the ONE physical quad must cover ALL actually rendered EEVEE
source pixels. This is a native regression for evaluated geometry,
not shader texture correspondence. **Native result: PASS** in real
Bforartists 3.5.1 EEVEE, [run #48685960471](https://github.com/Northsw-spec/Simplify/actions/runs/48685960471):

| Measure | Observed value |
|---|---:|
| Original raw mesh X maximum (actual source.data vertices) | **0.55792** |
| Evaluated Array-modifier mesh X maximum | **3.54594** |
| Rendered source pixels (3 copied cubes) | **312** |
| Rendered one-quad pixels | **451** |
| Source pixels outside quad | **0** |

**Important correction:** The first R1b test wrongly used
'source.bound_box' as a raw pre-modifier baseline, then asserted that
'evaluated.bound_box' must exceed it. Those object-level cached bounds
are not reliable evidence of pre-/post-modifier differences. The fixed
preflight uses actual 'source.data.vertices' for the raw baseline and
'evaluated.to_mesh()' vertices for the evaluated result; the latter is
freed with 'to_mesh_clear()'. **We did NOT independently establish that
'evaluated Object.bound_box' is always stale in BFA.** The adapter now
avoids this ambiguity by reading the actual evaluated mesh vertices.

This PASS is an offline geometry/raster test, not a GUI-frame-pacing
measurement. Recomputing evaluated vertices on every mouse move is O(n)
and requires a cached/invalidation-aware implementation before P0 GUI.

## Architectural blockers that R1 does not solve

1. **Free VIEW_3D:** R1 explicitly updates physical vertex locations in
   Python before each render. It is not a continuous GPU/per-viewport
   implementation; a 60 Hz timer or scene-camera TRACK_TO is not a substitute
   for per-draw GUI proof. Two simultaneous differently oriented viewports
   cannot share one global mesh rotation and face both at once.
2. **Six-view information loss:** six orthographic RGBA images do not contain
   every hidden or subsequently revealed surface of a general concave mesh.
   3D correspondence/depth or an alternative representation may be necessary.
3. **Near-plane:** mathematical finite coverage is undefined for source
   bounds touching the perspective near plane; 'ValueError' is intentional,
   not a silent fallback. The P0 acceptance domain must not be narrowed
   without project-owner approval.
4. **EEVEE render geometry:** alpha blending/clipping, shadow/occlusion and
   actual source-ray/surface intersections remain unverified.

## Next decision and falsification gates

- **R2 has falsified both color-only baselines** even after correcting quad
  coverage. Build a minimal source-surface/depth-correspondence oracle tied
  to actual geometric hits, then compare against the original BVH and real
  EEVEE before building any new complicated shader. Do not equate cube face
  selection with actual object surface visibility.
- Experiment with a **separate runtime geometry mechanism** for actual VIEW_3D
  that is independent of the scene camera, with measured frame pacing,
  *before* asserting that physical single-plane operation is viable in
  Bforartists 3.5.1. Material Displacement is rejected until proven.
- If the required per-view geometry cannot be produced reliably in this
  EEVEE target, document that structural limitation and compare explicit
  tri-planar/detailed-depth or stationary-geometry alternatives. Never
  relabel a static box as a single physical plane to pass the requirements.

**Persistent state:** no merge, same Draft PR #1, main untouched,
P0 NOT VERIFIED, P1 not started.
