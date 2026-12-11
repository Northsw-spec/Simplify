# EEVEE multi-view consistency experiment (v0.3.6)

**Status:** Opt-in research prototype, OFF by default. Not full multi-view
surface fusion or layered depth imaging. EEVEE in Bforartists 3.5.1 is
the priority; Cycles is not an acceptance target yet.

## Why
A single dominant orthographic depth map loses surfaces visible from an
oblique perspective. Increasing the same view's ray-march sample budget
cannot recover absent occlusion data. Multi-view and layered-depth-image
research motivates explicit cross-view visibility tests.

## Mathematics and graph cost
For camera ray `q(t) = p + t*d`, source-facing axis sign `s_i` and
the normalized depth atlas, the ray's inward depth is
`z_i(t) = 0.5 - s_i*(p_i + d_i*t)`.

At a source-facing orthographic UV projection, sample first-hit depth
`D_i(u_i(t), v_i(t))`. The point lies in front of this view's first surface
when `z_i(t) < D_i(u_i(t),v_i(t)) - epsilon`. Continue inward by
`delta_i = max(0, D_i-z_i(t)-epsilon)/(-s_i*d_i)` where the ray speed
`-s_i*d_i > 0.05`. Use axes with camera-normal contribution above 0.30,
only valid image alpha and in-bound UV. Update
`t_next = min(t_exit, t + max(delta_x,delta_y,delta_z))`
for 1–4 fixed correction iterations.

Like the existing dominant-view shader, each orthographic UV and depth
expression is affine in ray parameter t. Factor their coefficients once
outside the loop. Each iteration adds **exactly three Image Texture nodes**.
There is no second full ray march. This is a fixed-UV Newton-style
approximation, **not an exact intersection of arbitrary 3D surfaces**.
It does not represent hidden second/third layers; when one depth view has
no visible surface or the scene is non-convex it may remain wrong.

## Reproducible Bforartists experiment

User-supplied Bforartists 3.5.1 AppImage, internal Blender 3.6.0 Alpha,
software EGL, EEVEE 360×360, 128-pixel six-face atlas, rotated nonuniform
sphere with six colored materials, four fixed camera angles. Baseline
32 coarse + 3 refinement steps; compare multi-view iterations 0 vs 2.
RGBA composited over white; lower RGB MAE is better:

| View | Baseline RGB MAE | 3-view RGB MAE | Baseline alpha-mask IoU | 3-view IoU |
|---|---:|---:|---:|---:|
| Diagonal | 2.7511 | 2.5380 | 0.7848 | 0.7849 |
| Reverse | 5.4553 | 5.0734 | 0.7129 | 0.7178 |
| Above | 2.6917 | 2.6082 | 0.8382 | 0.8394 |
| Side | 3.8967 | 3.8320 | 0.8419 | 0.8474 |

Full-frame error is diluted by white empty pixels; foreground-union RGB
MAE: **28.17→25.93**, **37.47→35.03**, **25.57→24.72**,
**20.96→20.60**, respectively. The silhouettes remain visibly imperfect
and the result is NOT production-quality.

- Baseline 32+3: **1056 shader nodes and 37 Image Texture nodes** in
  the locally tested shader graph.
- Experimental 32+3+2: **1270 nodes and 43 Image Texture nodes**.
- 44/44 pure Python tests passed on the updated local source.
- Two-source Bforartists smoke passed, including atlas cleanup/Restore.
- Saved single-plane .blend with multi-view material re-rendered with
  **zero RGBA pixel difference** after reopening without the add-on.
- With multi-view iterations 0 the local four test images were **pixel
  identical** to previous v0.3.5 renders.
- GPU hardware/VRAM/driver performance and complex foliage/transparent,
  open, negative-scaled or concave geometry: **NOT VERIFIED**.
- The exact GitHub commit needs separate CI and integration verification;
  the visual metrics above are from the locally tested test copy.

## Next steps
Implement correct visibility-aware multi-view **surface and color**
selection, then richer multi-layer capture to handle disocclusion and
transparent surfaces. Quality must improve while preserving a lean node
graph. The current mode is opt-in because it is not unequivocally better
for all geometries.

## Research references
- Hierarchical Image-Based Rendering using Texture Mapping Hardware:
  https://escholarship.org/uc/item/1sx886nk
- Free-viewpoint image based rendering with multi-layered depth maps:
  https://webspace.science.uu.nl/~veltk101/publications/art/optics2021.pdf
- Blender 3.5 EEVEE material settings:
  https://docs.blender.org/manual/en/3.5/render/eevee/materials/settings.html
- NVIDIA GPU Gems 3, Relaxed Cone Stepping for Relief Mapping:
  https://developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/chapter-18-relaxed-cone-stepping-relief-mapping
