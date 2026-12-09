# Quality-first directive — Simplify

**2026-12-09 — Explicit user decision:** BCON26 is a technical inspiration, not
a cap on samples, shader complexity or quality. Visual fidelity, stable
perspective, accurate depth and future material reconstruction take priority
over achieving one texture lookup. Many additional samples are authorized.

## Depth quality controls

| Profile | March intervals | Depth nodes + color node |
|---|---:|---:|
| Preview | 8 | 10 |
| Standard | 16 | 18 |
| High (default) | 32 | 34 |
| Ultra | 64 | 66 |
| Extreme | 96 | 98 |
| Custom | 4–128 | 6–130 |

These are graph node counts, **not** guaranteed executed GPU texture fetches.
RAYBOX special-case objects retain the one-color-node approach. High-level
settings may compile slowly or fail on some GPUs, and are not yet production
verified.

## Accuracy over premature optimization

- More samples may improve some viewpoints but worsen others. Establish
  quality via fixed-camera A/B render comparisons, not step count alone.
- Improve face transitions, multi-view consistency, alpha, depth data
  precision and PBR; sampling count by itself does not solve all artifacts.
- Record render quality, compile time, frame time, memory and driver details.
- Use resource guards and clear UI warnings; never sacrifice user scene
  data or make unbounded operations to pursue appearance.
- This user decision supersedes prior wording about matching the BCON26
  low-sampler design. That optimization is optional, not a release gate.
