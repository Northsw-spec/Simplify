# EEVEE sample-budget selection — measured, not guessed (v0.3.10)

**Scope: PR #1 only.** This is an offline developer tool that helps choose
**the smallest verified shader sampling budget** for a particular EEVEE
fixture and user-specified quality floors. It does not silently change the
add-on's Quality setting, and **Cycles is not the target** at this stage.

## Why a simple geometric interval failed

The existing two-depth interval guard requires a coarse ray point to land
inside a visible depth slab. Thin geometry can be entirely between steps.
An experimental segment-overlap candidate instead tested whether the coarse
segment [t_(i-1),t_i] overlaps the sampled depth interval:

```
  z_i >= D_front - epsilon
  z_(i-1) <= D_back + epsilon
```

This is necessary but **not sufficient** for visibility: it can accept
inconsistent depth samples from a neighboring or oblique orthographic ray.
On the 13-rod diagonal/front test it worsened both RGB MAE and IoU:

| View | Existing 16+3 (RGB/IoU) | Segment overlap (RGB/IoU) |
|---|---|---|
| Diagonal | 0.8332 / 0.4995 | **1.3083 / 0.4919** |
| Front | 1.0193 / 0.5699 | **1.9139 / 0.5010** |

Adding a final texture fetch and a strict point-in-depth confirmation
reduced false pixels but removed still more genuine geometry:

| View | Final-hit confirmation (RGB/IoU) |
|---|---|
| Diagonal | **1.2187 / 0.2087** |
| Front | **1.3238 / 0.4288** |

Both shader modifications are **REJECTED** and not in PR #1.
A proper fix needs consistent cross-view visibility and precise hit
selection, not only local interval endpoints.

## Controlled quality-vs-cost measurements

User-supplied Bforartists 3.5.1 AppImage, software EGL, EEVEE, 320×320
rendered scene of 13 thin rods and 2 crossbars, two poses. All runs used
128px six-face color/depth captures, 8 capture samples, 16 scene samples,
3 binary refinement steps, 2 multiview post-correction steps, and the
2-layer interval guard. **All original renders were pixel-identical** across
captures. These are local results, not a hardware GPU benchmark.

RGB MAE is on the 0–255 white-composited scale. Silhouette IoU is fraction,
higher is better.

| Coarse depth steps | Texture nodes (est.) | Diag RGB | Diag IoU | Front RGB | Front IoU |
|---:|---:|---:|---:|---:|---:|
| 16 | 27 | 0.8332 | 0.4995 | 1.0193 | 0.5699 |
| 24 | 35 | 0.6815 | 0.6325 | 0.9767 | 0.6094 |
| 32 | 43 | **0.6682** | 0.6638 | 0.8512 | 0.6744 |
| 64 | 75 | 0.7187 | **0.6856** | **0.8307** | **0.7117** |

The 64-step diagonal RGB error **regressed** compared with 32 despite more
samples and better IoU. No global numeric ranking of profiles is sound.
These texture-node counts represent material instances, **not** actual GPU
fetch or execution counts, shader compile duration or fps. Costs shown are
from the existing algorithm and settings.

## Quality-constrained offline selector

Selection is deliberately conservative. A profile is *feasible* only when:

```
  for every REQUIRED camera view v:
      RGB_MAE(v) <= caller_supplied_max_rgb
      silhouette_IoU(v) >= caller_supplied_min_iou
```

Among feasible profiles, choose one with the **fewest texture node instances**.
The algorithm refuses absent views, missing values, NaN and mismatched
reference files. No profile passes -> `null` recommendation, never silent
lowering of the requested quality bar.

To reproduce, supply output directories that each contain matched
`original_<view>.png` and `single_<view>.png` from Bforartists:

```
python scripts/select_eevee_depth_profile.py \
  --profile 16=/tmp/rods16 --profile 24=/tmp/rods24 \
  --profile 32=/tmp/rods32 --profile 64=/tmp/rods64 \
  --view diagonal front --min-iou 0.65 --max-rgb-mae 0.9 \
  --refine-steps 3 --multiview-steps 2 --output /tmp/selection.json
```

For **these specific example thresholds** and fixture, the result is 32
coarse steps: 24 fails both thresholds in at least one view; 32 and 64
pass; 32 has fewer sampler instances. The numerical floors are **examples**,
not project-wide acceptance thresholds. All image decoding is offline via
optional Pillow; the actual Simplify add-on requires no new package.

## Next architectural action

Implement a more principled cross-view surface intersection and color-layer
fusion, and test **thin rods, torus, ellipsoid, alpha/foliage and camera
orbit** before promoting any change. Measure shader nodes, GPU cost and EEVEE
frame time on real hardware. Favor quality at every acceptance gate.

External context:
- NVIDIA GPU Gems 3 [True Impostors](https://developer.nvidia.com/gpugems/gpugems3/part-iv-image-effects/chapter-21-true-impostors)
- NVIDIA GPU Gems 3 [Next-Generation SpeedTree Rendering](https://developer.nvidia.com/gpugems/gpugems3/part-i-geometry/chapter-4-next-generation-speedtree-rendering)
- [Blender 3.5 EEVEE material settings](https://docs.blender.org/manual/en/3.5/render/eevee/materials/settings.html)
