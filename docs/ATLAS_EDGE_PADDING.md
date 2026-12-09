# One-texel atlas edge extrapolation – EEVEE (v0.3.9)

**Status:** Experimentally tested on specific fixtures; not proof of production visual fidelity. Development stays in **draft PR #1**. EEVEE before Cycles.

## Why this is needed

With bilinear texture interpolation, `X(u,v) = Σ w_i X_i`. When a captured source-view boundary is surrounded by fully transparent texels whose RGB/depth channels are zero, mixing the zeros with actual surface texels can darken colors and bias the geometric first-hit depth, producing thin contours/fringes.

We now extrapolate valid values **one texel** into empty pixels independently *within each captured atlas tile*. A transparent pixel copies R/G/B from the nearest occupied neighbor for the beauty PNG; a depth EXR copies only R/G (first and second depths). **Alpha occupancy A and second-hit flag B never change.** Extrapolated values become available to bilinear filtering but cannot independently create a valid hit. Captured source arrays are not modified; the padding is applied on the CPU once at atlas assembly.

The existing shader and texture filtering are unchanged, as are atlas dimensions and two packed image assets. **No additional shader nodes, depth samples, texture fetches or runtime GPU ALU.** For fixed one-texel radius, CPU work scales as O(resolution²) per tile. The temporary per-tile copy adds CPU memory during capture, not per-frame GPU texture memory.

## Controlled local Bforartists tests

User-supplied Bforartists 3.5.1 AppImage (embedded Blender 3.6.0 Alpha), software EGL, EEVEE, 360×360 rotated/nonuniform emissive ellipsoid, 128-pixel six-view capture, 16 coarse + 3 refinement depth steps, 2 multiview corrections, 2-layer visibility guard enabled.

RGB error is white-composited **mean absolute RGB error (0–255), lower is better**. Silhouette IoU is intersection/union of alpha > 0.5, higher is better.

| Camera | Baseline RGB | Padded RGB | IoU baseline | IoU padded |
|---|---:|---:|---:|---:|
| Diagonal | 0.6240 | **0.5958** | 0.9807 | **0.9811** |
| Reverse | 0.8802 | **0.7773** | 0.9729 | **0.9758** |
| Above | 0.8436 | **0.7589** | 0.9787 | **0.9803** |
| Side | 1.2240 | **1.0965** | 0.9826 | 0.9821 |

**Concave torus** at 240×240, 16+3 depth steps: RGB error **0.9715 → 0.8066**; IoU **0.97023 → 0.96968**. This small silhouette regression must not be hidden. A nearest-texel depth filter also improved some RGB results but worsened IoU in three of four ellipsoid views, so it was **not adopted**.

Pure Python: **61/61 unit tests PASS**, 6 new cases verifying unchanged source pixels, unchanged alpha, unchanged second-hit flag, no two-pixel dilation, bounds checking and input validation. Bforartists local integration: color PNG and float EXR packing PASS, two-source generation/restore PASS, local ZIP install/disable PASS, scene reopen without add-on and exact RGBA match at saved camera PASS.

## Caveats and performance

- No claim of optimal silhouette: small IoU regressions were observed; additional thin, layered, transparent, high-contrast and moving-camera fixtures remain necessary.
- Geometric depth capture is not material-aware; alpha-cutout foliage and semi-transparent materials remain unsupported by accurate BVH visibility.
- This is not a GPU benchmark. Approximate standalone local Python CPU tile costs: 128² 0.017 s, 256² 0.10 s, 512² 0.29 s. Hardware-dependent; not a Bforartists performance claim.
- This operation does not fix disocclusion, missing hidden color, wrong face selection, actual PBR, temporal flicker or EEVEE transparent sorting.

## Source research

- EEVEE transparency/material caveats: https://docs.blender.org/manual/en/3.5/render/eevee/materials/settings.html
- Depth image border/disocclusion problems: https://link.springer.com/article/10.1186/s13640-016-0109-6
- Parallax mapping and silhouette limits: https://assassin-plus.github.io/posts/Parallax-Mapping/

This file documents the **local implementation**, not an independent visual render of the exact GitHub commit.
