# BCON26 original-source audit — architecture correction

**2026-12-09 — BLOCKING VISUAL/ARCHITECTURAL DEFECT. Existing PR #1 only.**
This is based on the user-uploaded 23:35 video *Imposter Syndrome — BCON26 - Blender*, its full user-uploaded transcript, the official Imposter Cards docs, and Thomas Murphy's Blender Artists statements. It documents the evidence, not a reconstruction of private source code.

## Evidence directly present in the talk

| Video time | Observed technique | Evidentiary status |
|---|---|---|
| 04:45–05:25 | Geometry Incoming and Texture Coordinate Object form a small math chain that projects onto a virtual pseudo-3D plane and produces texture coordinates. | Video and transcript |
| 05:30–05:45 | A shader-based camera-facing plane derived from transformed camera and object coordinates, subtracted into Material Output displacement. | Video and transcript; not complete final production graph |
| 06:00–06:20 | Three VIRTUAL projection branches, with vector coordinates combined BEFORE the texture lookup. Uses Length and greater/less comparisons to sort virtual surfaces. | Video and transcript |
| 06:35–07:20 | Six orthographic source captures: +/-X, +/-Y, +/-Z, packed in an atlas. | Video and transcript |
| 09:35–10:30 | Depth editor and additional normal/emission/AO and depth/parallax options. | Video and transcript |
| 10:50–12:10 | An optional different mode adds TWO more PHYSICAL planes for shadows/reflections. | Video and transcript |
| 18:50–19:45 | Murphy contrasts failed AI billboard shader graphs with a minimal correct graph; a dot product corrects scaling of the plane. | Video and transcript; exact socket numbers not all legible |

**Distinguish:** three virtual projections IN ONE physical plane are not the same thing as three physical crossed cards. A demonstration with ONE color texture lookup is not a claim that the complete PBR production material uses one texture/fetch. Official documentation reports two textures for Low, three for Medium and High, with additional node math in High. Murphy separately discusses merging vectors before image sampling, reducing 9 to 3 samples for a three-physical-plane case. This is the actual source-backed performance principle: resolve coordinates and visibility cheaply BEFORE sampling.

Official product documents:
https://superhivemarket.com/products/imposter-cards-nacho-time/docs

Developer's statements:
https://blenderartists.org/t/imposter-cards/1639864

## Source-backed diagnosis of Simplify

**Verified code mismatch, not speculation about the original proprietary implementation:**

- The existing Single Plane geometry uses Python TRACK_TO aimed at the scene camera, NOT the demonstrated shader displacement and scaling construction. It also fails user-perspective orbits in the current design.
- DEPTH_MARCH/secondary EXR depth/three-axis post-correction is an independently developed and expensive per-pixel ray-march strategy. The video does not prescribe it as the basic BCON26 method.
- Current depth shader chooses ONE dominant face for the final color lookup; sharp axis boundaries contribute to the observed Suzanne transition problem. Do not equate this with the video's Length/Greater/Less virtual-plane ordering.
- Baseline is three PHYSICAL crossed planes with a sampled atlas. Its current Suzanne appearance is severely distorted. That mode is not the original single-card/three-VIRTUAL-plane core.
- The user supplied screenshots of elongation and snapping. Local Suzanne EEVEE orbit quality comparisons have FAILED despite green unit tests and Actions builds. Green CI never establishes that either rendering mode is production-quality.

## Analytic reconstruction proposed for independent validation

This is **our mathematical proposal**, not recovered proprietary shader code. With a perspective camera ray in a single object-local frame:

    r(t) = C + t * D
    plane_i: dot(n_i, r(t) - Q_i) = 0
    t_i = dot(n_i, Q_i - C) / dot(n_i, D)
    projected_position_i = C + t_i * D
    u_i = 0.5 + dot(projected_position_i - Q_i, right_i) / width_i
    v_i = 0.5 + dot(projected_position_i - Q_i, up_i) / height_i

The intended reference graph would generate three virtual-axis candidates and determine their ordering using camera-relative lengths (subject to verified coverage/occlusion), finally choosing/combining the appropriate atlas UVs ahead of image lookups. The exact length sorting convention, alpha strategy, swizzle signs, depth editor offsets and scaling formula are **NOT disclosed completely**; they must be derived/tested, not invented or asserted as Murphy's implementation.

The new bpy-free *simplify/virtual_planes_reference.py* is an intentionally bounded research oracle; it validates six face bases, perspective UVs, ray-plane math, order and scale invariants. It cannot yet handle alpha holes, disocclusion, missing rear colors or EEVEE displacement compatibility. These tests are not evidence of correct rendering.

## Corrected EEVEE-first sequence

1. Reproduce one minimal virtual plane directly against the frame at 05:15, verify UV handedness and perspective response in the supplied Bforartists 3.5.1 EEVEE.
2. Replicate/test shader camera-facing and object-scale compensation from the 05:40 and 19:35 demonstrations. Test both a moving scene camera and an orbiting User Perspective view, plus rotation, nonuniform/negative scale and translated origin.
3. Build the three virtual projection branches, six source views and measured per-fragment occlusion ordering. Reduce sampling by combining coordinates BEFORE the texture read. No arbitrary ray marching as an assumed prerequisite.
4. Gate Suzanne front/35/40/45/50/55/side and continuous orbit, with the original mesh as reference. Reject elongation, snapping, large silhouette failures and ghost colors; also test thin rods, hollow geometry and transparent edges. A successful build without visual success is FAILURE.
5. Only after the core is visually reliable: optional three-PHYSICAL-plane shadows/reflections, depth slices, normalized PBR passes/normal maps, AO/emission, per-object atlas/join and LOD. EEVEE must pass before Cycles is considered done.
6. Measure total shader nodes, texture lookup nodes, actual GPU texture samples, VRAM and render times separately from fidelity. One sample is a demonstrated core optimization, not an absolute performance ceiling. Existing heavy shaders remain a quarantined experimental comparison, not release baseline.

The original full add-on source is not available here. Do not claim exact architecture/code identity or superiority without an authentic A/B test. The developer also describes Imposter Cards as principally intended for medium/far LOD, not mathematically perfect close-up hero assets. The user's higher quality target remains valid but is a future goal, not an achieved feature.

**Project instruction:** Stay in existing open draft PR #1, feature/bfa351-impostor-foundation; do not merge and do not modify main.
