# EEVEE-first shader architecture — v0.3.5

**Decision:** EEVEE in Bforartists 3.5.1 is the primary target. Correct
EEVEE appearance, alpha, PBR and camera stability must be accepted **before
Cycles** is considered complete.

## Math and graph construction

For ray `q(t)=p+t*d`, fixed face projections are affine:
`u(t)=u0+du*t`, `v(t)=v0+dv*t`, `z(t)=z0+dz*t`.
Factor ray projection once and use Blender 3.5 `ShaderNodeMath(MULTIPLY_ADD)`
to evaluate `a*b+c` in one node rather than building `MULTIPLY` and
`ADD`. The dedicated, bpy-independent `MathGraph` shares exactly equal
subexpressions, keyed by operation and **ordered** inputs. Labeled debug math
nodes remain unique. Never reorder floating-point operations silently.

## Controlled Bforartists EEVEE experiment, 2026-12-09

| Metric (depth 32+3) | Before | After |
|---|---:|---:|
| Material shader nodes | 1309 | **1056** |
| Material links | 2180 | **1924** |
| Image Texture nodes | 37 | **37** |
| Multiply Add nodes | — | **248** |
| Identical math expressions reused | — | **5** |

38 pure-Python unit tests **PASS**; Bforartists integration **PASS** for
cube + rotated ellipsoid, depth/beauty atlas, source restoration.
Four EEVEE 360×360 RGBA images from identical sphere and camera fixtures
are **pixel-identical** to the earlier v0.3.4 implementation.
This verifies **equivalence to the previous shader**, not fidelity to
the original mesh: view selection, complex occlusion, cutout alpha, proper
PBR and shadows are still incomplete.

These numbers are Blender graph node counts, **not** benchmarks of GPU
instructions, compile duration, memory or frame rate. Software EGL only.

## EEVEE-specific correctness constraints

EEVEE 3.5 does not reliably sort alpha-blended surfaces per fragment.
Evaluate Alpha Clip versus Alpha Hashed, including silhouettes, shadows and
dither stability. True multilayer impostors and relief mapping suggest
multi-depth and multi-view visibility as a future solution; these are
**research directions, not implemented features**.

## Sources

- GPU Gems 3, *True Impostors*: https://developer.nvidia.com/gpugems/gpugems3/part-iv-image-effects/chapter-21-true-impostors
- GPU Gems 3, *Relaxed Cone Stepping for Relief Mapping*: https://developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/chapter-18-relaxed-cone-stepping-relief-mapping
- Blender 3.5, EEVEE Material Settings: https://docs.blender.org/manual/en/3.5/render/eevee/materials/settings.html
- Blender 3.5, EEVEE Supported Nodes: https://docs.blender.org/manual/en/3.5/render/eevee/materials/nodes_support.html

Stay in PR #1 (Draft); no merge to main.


## v0.3.6 research: view-consistent first-surface correction

An optional bounded post-pass compares the candidate depth hit against
three source-facing orthographic depth fields. Math:
`z_i(t)=0.5-s_i(p_i+t*d_i)` and
`delta_i=max(0,D_i(u_i,v_i)-z_i(t)-epsilon)/(-s_i*d_i)` for usable axes.
The largest positive correction moves the candidate deeper into the cube.
Affine UV coefficients are shared, adding three texture nodes/iteration
and **no second full ray march**. Local sphere tests show modest fidelity
improvement but remaining severe silhouette/color artifacts; this is not
layered depth fusion. **EEVEE acceptance remains ahead of Cycles**.
See [MULTIVIEW_EXPERIMENT.md](MULTIVIEW_EXPERIMENT.md).
