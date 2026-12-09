# EEVEE thin-feature preflight – v0.3.11

**Conservative diagnostic and opt-in safety mechanism.** Not a new reconstruction algorithm or evidence of improved rendering. Development remains in **draft PR #1**; EEVEE is primary.

## Motivation and rejected experiments

The current depth atlas takes one BVH ray through each texel center and can miss subpixel meshes. Coarse ray marching can also step across thin depth intervals.

Local Bforartists 3.5.1 AppImage, software EGL, EEVEE, 13-rod grill, 128-pixel six-view captures, 320×320 final frames, 16+3 depth steps, 2 multiview corrections and two-layer visibility guard:

| Capture | Diagonal IoU | Front IoU | Diagonal RGB MAE | Front RGB MAE |
|---|---:|---:|---:|---:|
| Original 1 center ray / texel | 0.4995 | 0.5699 | 0.8332 | 1.0193 |
| 2×2 subpixel BVH, any hit | 0.5404 | 0.6024 | 0.8758 | 1.0737 |
| 2×2 subpixel BVH, 3/4 hits | 0.2888 | 0.3201 | 1.1119 | 1.5022 |

**Both experimental capture variants were rejected:** the first improves silhouettes but worsens RGB error; the stricter one worsens both. Neither is included in this commit.

## Mathematically defined risk metric

For the **first-hit alpha** in each depth tile define `M(x,y)=1` when `A(x,y) > 0.5`, otherwise zero. Let `Lx(x,y)` and `Ly(x,y)` be lengths of consecutive occupied runs along horizontal and vertical scanlines. Mark a pixel as potentially thin when

`T(x,y) = M(x,y) AND (Lx(x,y) <= 2 OR Ly(x,y) <= 2)`.

Report `r = sum(T)/sum(M)` as the **thin occupancy ratio** (or 0 for an empty face). A source is flagged if any of the six faces has at least **32 occupied pixels** with `r >= 0.25`. This is a conservative aliasing warning, not an objective fidelity metric. It is not a guarantee or bound on rendered errors; additional scenes may produce false positives and negatives.

The tool scans existing depth tiles **once on CPU**, with O(R²) time and two R²-byte masks per face. It requests no more BVH casts, produces no additional atlas or GPU resources, and never modifies depth, alpha, color, shader nodes or sample count.

In local Bforartists tests with 128px depth tiles:
- Rotated 13-rod grill: face thin ratios `[0.002, 0.002, 0.871, 0.871, 0.290, 0.290]`: flagged.
- Rotated solid, nonuniform ellipsoid: ratios `[0, 0, 0, 0, 0, 0]`: not flagged.

## UI and safe behavior

**Diagnose Thin Details** defaults on in Single-card mode. It displays a warning when a source may be undersampled, but otherwise leaves generation unchanged. **Protect Thin Details (Abort)** defaults off: when enabled, it rejects any conversion involving a flagged source without hiding or modifying user meshes. The temporary color atlas is cleaned up and no proxy is left. The decision is opt-in because image-space risk is only a heuristic. Accepted proxies store `simplify_thin_detail_risk`, `simplify_thin_detail_ratio` and `simplify_thin_detail_faces_json` metadata.

## Tests

- **PASS 88/88** local Python tests, including 10 new preflight cases.
- **PASS** Bforartists 3.5.1 headless: 13-rod grill detected, solid sphere not flagged.
- **PASS** Bforartists app operation: safe cancellation leaves originals visible and no owned atlas; disabling protection permits generation and successful Restore.
- **PASS** locally packaged add-on ZIP installation, enable and disable.
- No separate EEVEE visual validation of this exact GitHub commit; no hardware GPU/VRAM measurement; no claim that image quality is improved.

## Research

- NVIDIA GPU Gems 2: [Per-Pixel Displacement Mapping with Distance Functions](https://developer.nvidia.com/gpugems/gpugems2/part-i-geometric-complexity/chapter-8-pixel-displacement-mapping-distance-functions)
- NVIDIA GPU Gems 3: [Relaxed Cone Stepping for Relief Mapping](https://developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/chapter-18-relaxed-cone-stepping-relief-mapping)
- [Blender 3.5 EEVEE Material Settings](https://docs.blender.org/manual/en/3.5/render/eevee/materials/settings.html)

**Next:** jointly improve depth and color coverage for thin geometry, retaining the dual-metric golden test requirement. EEVEE before Cycles.
