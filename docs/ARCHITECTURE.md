# Simplify architecture, evidence and acceptance gates

## Evidence base

The user supplied the BCON26 talk *Imposter Syndrome* by Thomas R. Murphy as an MP4 and a full transcript. It establishes:

- Six orthographic source capture directions (front/back/left/right/top/bottom).
- Object and incoming coordinates drive three virtual plane projections.
- Swizzles and vector lengths choose visible samples; packed UVs feed one atlas lookup in the streamlined shader.
- A single physical card can produce a volumetric illusion. Optional three **physical** cards improve shadows/reflections.
- Raycasting approximates per-face depths and a depth editor permits hand-correcting planes.
- PBR/emission/AO, multidepth slices, LOD, atlases, joining and destination engine shaders are later features.

A talk does **not** reveal all production nodes, baking implementation, edge cases or mathematical constants. We must not label a derived approximation as the original implementation.

## v0.1.0 modules

- `layout.py`: deterministic atlas placement/UV mapping, no Blender dependency.
- `capture.py`: six isolated Eevee orthographic render passes for each source; outputs RGBA tiles.
- `atlas.py`: assembles RGBA tiles and packs resulting image into the blend.
- `geometry.py`: three crossed physical cards in original source space, with front/back UV layers and Backfacing UV selection. One image node/material per batch.
- `operators.py`: generate/restore/join and best-effort cleanup.
- `ui.py`: View3D Sidebar panel and 3.5-compatible property group.

## Invariants

1. Never delete or destructively edit the original mesh.
2. On capture failure, leave source visibility unchanged and clean up temp objects/images/materials.
3. The `.blend` must hold packed atlas bytes; don't depend on temporary files.
4. Work with the target 3.5 `bpy`, not require later APIs.
5. Exactly one material for proxies generated in a batch; merging differing atlases disallowed.
6. A self-contained material/mesh must remain usable after the add-on is uninstalled.
7. Unsupported functions are documented honestly.

## Next milestones and acceptance criteria

**R1: Six-view capture & atlas runtime proof.** Run in actual **Bforartists 3.5.1**: install, capture, restore, save/reopen, capture with cube/textured tree/concave prop; verify orientations and UVs, no stale temp images, negative scales and errors. This is not yet a verified release.

**R2: Single-card volumetric shader (highest risk).** Incoming view ray in local object space; ray/plane intersections and face selection via swizzles and vector-length comparisons; one atlas lookup per color channel; proper camera perspective/occlusion/scale; multiple calibrated comparison views.

**R3: Material fidelity + Depth Editor.** Bake albedo, normal, roughness, metallic, AO, emission and alpha; face depth via raycast; optional multiple depth slices; manually editable offsets; compare Eevee/Cycles lighting, shadows and reflections.

**R4: Performance and LOD.** Proportional rect packing/mip padding; automatic camera distance LOD; robust object joining/instance handling. Benchmark GPU draw calls, frame time, VRAM and image error; publish hardware details.

**R5: Exports.** Godot, Unity, UPBGE shader implementations; verify in target engines.

## Validation policy

GitHub Actions syntax/logic tests are **not** Bforartists integration tests. `scripts/smoke_bpy.py` is an explicit 3.5.x runtime test. For claims of visual equivalence, compare a licensed copy of the original add-on against calibrated renders, not only conference screenshots.
