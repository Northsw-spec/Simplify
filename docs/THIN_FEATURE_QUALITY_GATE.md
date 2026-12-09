# EEVEE golden tests for sub-texel geometry (2026-12-09)

**Scope:** Existing draft PR #1, Bforartists 3.5.1 EEVEE. This is a test
and architecture investigation, **not** a production-quality fix.

## Problem

A proxy can show a good RGB error against a simple ellipsoid but still erase
sub-texel cables, bars, lattice, foliage, or thin branches. A stricter depth
alpha threshold on a linearly filtered atlas masks out real narrow detail.
A larger depth texture does not automatically make the ray-depth solution
more accurate, especially when first-hit selection and secondary depth
windowing have their own approximations.

The material's EEVEE alpha-clip threshold (`0.12`) is *not* equivalent to the
depth hit occupancy threshold (`0.50`). The former clips the rendered color
opacity; the latter chooses a discrete surface point during ray marching.
Do not unify them without controlled tests. Experimentally lowering the depth
occupancy threshold to `0.12` made all four ellipsoid views worse.

## Controlled experiments

Source: Bforartists 3.5.1 AppImage supplied by the user, embedded Blender
3.6.0 Alpha, **EEVEE via software EGL**. Settings: 16 coarse depth steps,
3 refinement steps, 2 multiview corrections, 2-layer visibility guard,
8 source beauty-capture samples, 16 scene samples. RGB error is white-
composited RGB MAE on the 0–255 scale; silhouette uses alpha >=128 and IoU.
All results below are **local experimental source**, not a separately
rendered checkout of the exact GitHub commit.

### Rotated nonuniform ellipsoid (360×360, 128-pixel capture)

| View | Alpha threshold 0.50: RGB / IoU | Threshold 0.70: RGB / IoU | Threshold 0.12: RGB / IoU |
|---|---|---|---|
| Diagonal | 0.5958 / 0.98112 | 0.5883 / 0.98142 | 1.0482 / 0.95673 |
| Reverse | 0.7773 / 0.97578 | 0.7487 / 0.97907 | 1.8207 / 0.91607 |
| Above | 0.7589 / 0.98026 | 0.7445 / 0.98178 | 1.3544 / 0.93808 |
| Side | 1.0965 / 0.98211 | 1.0512 / 0.98631 | 1.8111 / 0.94592 |

### Concave torus (240×240, 128-pixel capture)

Threshold 0.50: **0.80658 RGB MAE / 0.96968 IoU**. Threshold 0.70:
**0.79451 RGB MAE / 0.97065 IoU**. The stricter setting helps this fixture.

### Thin grill (320×320; thirteen rods 0.014–0.022 source units wide)

| Camera | Depth threshold | Capture resolution | RGB MAE | IoU |
|---|---:|---:|---:|---:|
| Diagonal | 0.50 | 128 | 0.83316 | 0.49953 |
| Diagonal | 0.70 | 128 | 0.95812 | 0.36201 |
| Diagonal | 0.50 | 256 | 1.06738 | 0.37339 |
| Front | 0.50 | 128 | 1.01927 | 0.56989 |
| Front | 0.70 | 128 | 1.24079 | 0.40415 |
| Front | 0.50 | 256 | 1.47808 | 0.38572 |

The stricter threshold **destroys real thin silhouettes** despite helping
larger smooth/concave fixtures. Increasing capture resolution alone also
regressed both thin views. A separate experimental depth-mask dilation
slightly improved thin IoU (diagonal 0.49953 -> 0.54635, front 0.56989 ->
0.61662), but worsened RGB (0.83316 -> 0.95834; 1.01927 -> 1.20066).
**All three candidate shortcuts are rejected as production defaults.**

## New dual-metric quality gate

`quality_metrics.py` contains a dependency-free comparison:

- White-composited **RGB MAE** (lower is better)
- **Silhouette IoU** and missing/extra foreground pixel counts (IoU higher)
- Optional camera-sequence residual metric, only for **consecutive** poses

`evaluate_eevee_golden.py` optionally decodes PNG via Pillow, reports
structured JSON and exits with status **2** in strict mode if **either**
metric becomes worse, even if the other improves. It does not silently
trade off color against silhouette. Tolerances, if used, must be specified.

Run from the repo root after installing Pillow on the machine that analyzes
images (Pillow is not required by the add-on or Python unit tests):

```bash
# Generate matching original_*.png and single_*.png in Bforartists.
SIMPLIFY_THIN_OUTPUT=/tmp/thin_capture \
  AppRun -b --factory-startup --python-exit-code 1 \
  --python scripts/visual_thin_rods_bfa.py

# Compare a candidate with a known-good baseline at identical camera poses.
python scripts/evaluate_eevee_golden.py \
  --reference /tmp/thin_reference --baseline /tmp/thin_baseline \
  --candidate /tmp/thin_candidate --views diagonal front --strict
```

A clean tool result proves only the chosen fixture and settings. This does
not replace temporal orbit renders, independent source-color/PBR captures,
material transparency, spatial multi-layer colors or hardware GPU tests.

## Engineering decision and next work

**Keep depth-alpha threshold 0.50 as the default.** Avoid increasing
resolution as a blanket fix. The priority is improved **surface selection
and coverage-preserving reconstruction** at pixel-scale features, ideally
using multi-view color/depth validity rather than only modifying atlas
masks. Only promote an alternative after ellipsoid, torus, thin details and
camera-path tests all meet established quality gates. Preserve EEVEE-first
and no extra runtime nodes/texture-fetches unless measured quality needs them.

## External context

- Blender 3.5 EEVEE material transparency: https://docs.blender.org/manual/en/3.5/render/eevee/materials/settings.html
- Disocclusion mitigation for point-cloud impostors: https://doi.org/10.1145/2856400.2876016
- Depth map boundary error: https://www.sciencedirect.com/science/article/pii/S0923596513000593
