# Affine depth projection – shader graph improvement (v0.3.3)

## Motivation
The v0.3.2 DEPTH_MARCH shader rebuilt a large network of vector scale,
vector addition, XYZ separation, face-projection arithmetic and atlas
mapping **for every ray sample**. High sampling values caused long node
construction and shader compilation times even in software OpenGL.

## Algebra and implementation
For one selected orthographic face, source-space ray positions are
`q(t)=p+t*d`. Their orthographic UV coordinates are affine functions
of ray parameter t:

```text
u(t) = u_origin + t * u_slope
v(t) = v_origin + t * v_slope
depth(t) = depth_origin + t * depth_slope
atlas_uv(t) = atlas_origin + t * atlas_slope
```

The six face selector weights are unchanged. Compute each origin/slope
*once*, then compose only small arithmetic nodes and texture sampling for
each depth step. **No depth samples or color samples are removed.**

## Reproducible development results
Source: Bforartists-3.5.1.AppImage supplied by the user, embedded
Blender 3.6.0 Alpha, Linux x86_64, **software EGL** (not a hardware GPU
benchmark). A rotated nonuniformly scaled sphere is used for DEPTH_MARCH.

- 32 coarse + 3 refinement steps: unchanged **37 Image Texture nodes**.
- Old shader: **2,058** total material nodes and 3,245 links.
- Factored shader: **1,309** nodes and 2,180 links (~36.4% fewer nodes).
- Unit tests: **33 PASS**, including 3 new affine mathematical equivalence
  tests of six faces, atlas mapping and normalized depth.
- Bforartists smoke: **PASS** for generation, atlas packing and restore.
- Four-view render comparison (360 × 360): previous vs factored shader
  RGBA pixel mean absolute difference **0 / 0.004 / 0 / 0.015** on the
  diagonal / reverse / above / side views. This is close equivalence,
  **not** a claim of exact pixel identity.
- An Ultra 64+3 four-view EEVEE software-render test of the factored local
  source **completed in 35.01 seconds** (full process). The prior
  un-factored 64+3 run had exceeded its test budget. These are not controlled
  hardware GPU speed measurements.

## Important quality regression at higher sampling
RGB image error after compositing over white, versus the original sphere,
scale 0–255 (lower is better):

| View | Factored High 32+3 | Factored Ultra 64+3 |
|---|---:|---:|
| Diagonal | 2.751 | 2.915 |
| Reverse | 5.449 | 5.975 |
| Above | 2.690 | 2.890 |
| Side | 3.894 | 4.619 |

**Ultra increased this fixture's error in every view** despite higher
sampling. Do not equate more depth steps with better reconstruction. The
next priority is more correct multi-view occlusion/surface selection,
not merely larger sampling loops.

## Limits and status
- The factored **local test copy** was visually compared. GitHub CI and
  Bforartists runs of the *exact GitHub commit* must be reported separately.
- Software EGL cannot establish frame time, shader compilation, VRAM cost or
  general GPU support on consumer graphics hardware.
- Complex transparent/concave models and physically correct PBR remain
  unverified. A single dominant atlas face is still a limiting assumption.
- Keep this PR in Draft until targeted quality and regression gates pass.
