# Simplify architecture, evidence and acceptance gates

## Evidence base

The user supplied the BCON26 talk *Imposter Syndrome* by Thomas R. Murphy as an MP4 and a full transcript. It establishes:

- An efficient target that uses six ortho capture directions (front/back/left/right/top/bottom).
- Object and incoming coordinates drive three virtual plane projections.
- Component swizzles and vector length comparisons choose valid visible samples, then packed UVs feed one atlas lookup in its streamlined solution.
- A single physical card can produce a volumetric illusion. Optional three **physical** cards improve shadows/reflections.
- Raycasting approximates per-face depths and a depth editor permits hand-correcting planes.
- Beyond the core: emission/AO/normal/roughness, multidepth slices, LOD, atlases, joining and game engine shader exports.

A talk does **not** reveal all production nodes, baking implementation, edge cases or mathematical constants. We must not label a derived approximation as the original implementation.

## v0.1.0 implemented modules

- `layout.py`: pure deterministic atlas placement/UV mapping, no Blender dependency.
- `capture.py`: six isolated Eevee orthographic render passes for each source; outputs RGBA tiles.
- `atlas.py`: assembles RGBA tiles and packs resulting image into the blend.
- `geometry.py`: constructs three crossed physical cards in original source space, with front/back UV layers and Backfacing UV selection. One image node/material per batch.
- `operators.py`: generate/restore/join and transactional cleanup (best-effort on failure).
- `ui.py`: View3D Sidebar panel and 3.5-compatible property group.

## Rules / invariants

1. Never delete or destructively edit the original mesh.
2. If any capture fails, leave source visibility unchanged and clean up temporary objects/images/materials.
3. The `.blend` must hold packed atlas bytes; don't leave hard dependencies on temporary files.
4. Operators must behave with the target 3.5 `bpy`, not require later APIs.
5. Exactly one material is used for proxies generated in a batch; merging across differing atlases is disallowed.
6. A self-contained material/mesh must remain usable after the add-on is uninstalled.
7. Clear documentation of unsupported functions is preferable to a fake “complete” implementation.

## Roadmap — criteria, not claims

### R1: Reproduce six-view capture and stable atlas [v0.1 baseline]
- Integration execution in **Bforartists 3.5.1** (open/install/generate/restore, save/reopen).
- Images of a cube, textured scanned asset, tree, concave mesh from all six axes.
- Confirm anti-aliased alpha, expected orientation, no UV requirements, no stale temp images.
- Verify reversible visibility after exceptions, multiple objects/materials, negative scales.

### R2: Exact single-card volumetric shader (highest-risk)
- Derive correct view ray in local **object coordinates** and projection intersections for 6 faces.
- Compute nearest valid face via vector lengths/comparators and swizzling.
- Combine projections into one atlas image lookup per channel, not six independent texture samples.
- Correct perspective, occlusion, camera rotations/translation, arbitrary object scaling and non-square volume.
- Pixel difference comparisons to actual source from 10+ calibrated camera positions.

### R3: Detail baking + depth editor
- Physically relevant base color (albedo), normal (space stated), metallic/roughness/alpha and emission/AO.
- Optional depth slices for transparent openings and concave objects.
- Raycast-derived depth limits, editable independent face depths and test cases.
- Side-by-side EEVEE/Cycles render tests of perspective, shadows and reflections.

### R4: Performance and LOD
- Shared atlas rect packer with rotation/proportional dimensions; proper padding/mips.
- Instance ID, batching, geometry join, real draw-call validation.
- Camera-distance LOD that renders reliably, works when saving/opening files and handles multiple cameras.
- Measured FPS, draw calls, VRAM and image error; publish benchmarks with scene/hardware details.

### R5: Exports
- Godot, Unity, UPBGE shader implementations and material import, tested in destination engines.
- Export complete PBR atlas data and geometry/instance metadata, supported versions documented.

## Required validation

The host application isn't available in the authoring environment at initial publication. Python compile and layout tests do not establish Bforartists runtime validity. `scripts/smoke_bpy.py` is an explicit integration test designed to run in Bforartists/Blender 3.5.x. Manual visual reference comparison to the user-provided 720p source video and the licensed original (if available) remains required for claiming visual equivalence.

## v0.2.0 update – experimental single-plane P0 proof of concept

The first core attempt is now in `simplify/volumetric.py`. **It is not validated in Bforartists 3.5.1.** Changes:

- `projection.py` is the pure Python source-of-truth for six face orientation, ray/AABB intersection and a second model of the branchless math-node formula. Tests check 5,000 randomized perspective rays against the independent slab solver.
- `capture.py` now uses explicit right/up/outward orthonormal face bases instead of relying on `to_track_quat` when the viewing axis aligns to ±Y. The `FACE_BASIS` enum is contractually shared with projection math.
- `volumetric.py` creates one real quad, a camera-tracking constraint, and a persistent Empty that supplies source-frame Object coordinates to the shader. Camera incoming ray is rotated into source space, intersected against normalized ±0.5 cube planes, nearest valid face is selected and packed UV fetched from a single Image Texture node. The image is shared; **the material is still duplicated per source**.
- `identity.py` supplies persistent source UUIDs and detects ambiguous copies so restore does not silently delete proxies after source renames.
- Owned image, material, mesh and anchor cleanup after restore prevents accumulation of unused assets across repeated runs.

**P0 limitations still blocking release:** no actual runtime/render test, perspective ray-box intersection rather than raycast-derived surface depth, no per-object material sharing after billboard rotation, source camera locked at generation, no proof of robust proxy alpha/shadow at oblique angles. Bforartists 3.5.1 shader node socket and render behavior remain unverified. Keep PR **DRAFT**.

**Next validation gate:** run `scripts/smoke_bpy.py` in actual 3.5.1 and inspect generated shader/output from six orthogonal directions plus diagonal angles. Do not equate passing math tests with a verified P0 shader. Once node-graph parity is demonstrated, implement evaluated-source bounds, depth maps and materially correct PBR passes.


## v0.3.0 – BVH-depth hybrid proof of concept

Single-plane now uses a conservative source classifier: if all six first-hit geometric depth tiles lie on the virtual bounding-cube surface with full occupancy, use the low-cost ray-box mapping. For other meshes generate six independent BVH first-hit depth tiles (evaluated geometry, object-space raycasting) and pack them into a second linear/non-color PNG atlas. A camera-facing quad then projects perspective rays into the source frame, selects the dominant source-facing orthographic depth field and marches 8 configurable steps, sampling the first covered depth before sampling beauty color. The two-source test validates separate shader strategies sharing one color atlas and correct Restore resource cleanup.

This is slower, sampled and not the original multi-plane low-sample shader. 8 steps currently cause 9 geometric-depth texture samples and one color lookup; alpha-masked foliage, concavities, materials/PBR and view-transition popping remain unresolved. It is an intermediate fidelity benchmark, not a finished rendering architecture.
