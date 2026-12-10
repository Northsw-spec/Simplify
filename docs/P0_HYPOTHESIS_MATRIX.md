# P0 competing hypotheses: full-sphere camera continuity

**2026-12-11.** Same Draft PR #1. **No 360-degree P0 acceptance is claimed.**
This is a falsification checklist for the actual *shader/runtime* instead of
repeating only the near-center singularity investigation. The release
requirement remains zero visible snapping during **free 3D viewport** orbit
and rendered-camera animation, all elevations, distances, speeds, scene
intersections, and roll. EEVEE in Bforartists 3.5.1 is primary.

| Independent hypothesis | Why it can cause a sudden visible change | Evidence / falsification test | Status |
| --- | --- | --- | --- |
| H01. Azimuth 0/360 wrapping | GPU modulo, floor and four neighboring capture indices switch | `azimuth_seam` actual RGBA triplet | Local test added; full 36 bins pending |
| H02. Angular bin weight/velocity | Hermite C1 weights are zero-slope at every capture bin: temporal slowdown even if no value jump | `azimuth_bin`, `elevation_bin`, independent first-order motion | Not solved; compare non-stalling 4-tap spline kernel |
| H03. Polar coordinate singularity | azimuth undefined at poles; arbitrary camera roll in naive look-at basis | **Continuously transported** frames through both poles; not a new look-at at each azimuth | Local test added |
| H04. Camera roll while fixed at pole | spatial reprojection rotates while capture basis is canonical | north/south pole roll triplets | Local test added |
| H05. Viewport CAMERA coordinate convention | runtime CAMERA->WORLD vector transform may differ in freely navigated VIEW_3D versus render camera | free-viewport interactive recorded sequence | **NOT VERIFIED; not covered by headless render-camera tests** |
| H06. Eye-plane singularity/cancellation | selection vector can become zero and view may reverse | exact opposed-eye-plane alpha and prior EEVEE zero-vector guard | Partial fix in previous commit, not global P0 |
| H07. Physical shell face switch | binary `inside_or_near` selects front/back shell face at a threshold, potentially changing depth/coverage | `hard_shell_gate`, `diagonal_shell_gate`, and center alpha | Local test added; depth continuity not solved |
| H08. Camera crosses shell surface | camera near clip may hide the front face before the rear face becomes valid | `actual_shell_surface`, all-pixel midpoint | Local test added |
| H09. Transparency ordering | EEVEE BLEND transparency is not guaranteed sorted per-pixel or per-triangle; double layers can appear or disappear | 50%-alpha atlas, center alpha across shell and oblique paths | Local test added; real scene occlusion pending |
| H10. Perspective/orthographic divergence | ortho selection must use orientation, perspective uses camera location | existing dedicated orthographic EEVEE smoke, perspective paths here | Partial |
| H11. Near-center/far-range transitions | smooth near-field correction may still produce finite precision view or UV discontinuities | `source_center`, `far_zoom` | Local test added |
| H12. Source-object transforms | mirroring, negative scale, non-uniform transforms and Euler/rotation frame mismatch | rotated/negative-scale actual EEVEE tests | **NOT VERIFIED** |
| H13. Occlusion depth changes | switching from near shell face to far face changes depth despite identical 2D color | test scene intersecting shell with foreground/opaque object | **NOT VERIFIED; architectural risk** |
| H14. Baked-view geometry correspondence | first-hit XYZ can change which source surface is selected at capture boundaries | 324-view real Suzanne, elevation-varying P0 and first-order motion | **NOT VERIFIED; single elevation previously checked** |
| H15. Angular/viewport timing | correct camera render does not prove that UI GPU redraw keeps up under fast orbit | real VIEW_3D capture with frame interval measurement | **NOT VERIFIED** |
| H16. Texture filtering/mipmap/atlas bleed | CLIP, half-texel inset and per-tile UV clipping may change contributions across captures | asymmetric spatial-gradient atlas, close angle triplets, higher-res controls | Partial |
| H17. Extreme viewing rays | tangencies / denominator zero may lead to NaN or huge UV before clamping | parallel ray analytic and EEVEE grazing-ray suite | **NOT VERIFIED** |
| H18. Temporal scoring false positives/negatives | invisible RGB changes create fake jumps; over-blur can hide frozen images | premultiplied RGBA **plus** first-order visible motion; source reference needed | Partial |

## Test execution and limitations

Run the fast real-EEVEE script:
```bash
bforartists -b --factory-startup --python-exit-code 1 \
  --python scripts/smoke_orbit_multiaxis_p0_bfa.py
```

It creates **15 physically continuous 3-frame camera trajectories / 45 rendered
frames** with a stationary shell and hidden source, using a 36×9 synthetically
asymmetric 16px atlas. It guards catastrophic alpha disappearance/double
compositing and visible 2nd-difference jumps in 64×64 EEVEE output, with
generous quantization bounds. It also reports first-order visible movement to
expose (not silently accept) frozen interpolation.

**The test intentionally cannot prove P0**: it does not exercise all 324 real
source captures or whole-image optical flow, all distance/roll/clip
combinations, scene intersection, multi-viewport redraw or human-visible
interactive timing. The acceptance matrix must keep these marked NOT VERIFIED.

Blender 3.5 documentation confirms that Alpha Blend ordering is view-dependent:
https://docs.blender.org/manual/en/3.5/render/eevee/materials/settings.html
