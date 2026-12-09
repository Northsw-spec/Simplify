# Validation status – Simplify development v0.2.0

The following reports are per stage, not promises of a finished addon. The target host **Bforartists 3.5.1 is not installed in the current authoring environment.**

| Gate | Test | Environment | Current result |
|---|---|---|---|
| T0 | `python -m compileall -q simplify tests scripts` | Python 3.13 (pure syntax only) | PASS locally |
| T0 | `python -m unittest discover -s tests -v` | Python 3.13, no `bpy` | PASS locally: 18 tests |
| T0 | 5,000 random ray directions, node-equivalent formula vs independent ray/AABB | Python 3.13 | PASS locally |
| T0 | ZIP packaging via `python scripts/package.py` | Python 3.13 | PASS locally |
| T1 | `bforartists -b --python scripts/smoke_bpy.py` | Actual Bforartists 3.5.1 | **NOT RUN** |
| T1 | Real Blender `bpy` node material construction / alpha / packed atlas | Actual Bforartists 3.5.1 | **NOT RUN** |
| T2 | Orbiting camera, six-view orthographic atlas orientation, silhouette/PBR comparison | Actual Bforartists 3.5.1 | **NOT RUN** |
| T3 | Fault injection, repeated render/restore, rename/duplicate original, crash recovery | Actual Bforartists 3.5.1 | **NOT RUN** |
| T4 | Draw-call/CPU/GPU/VRAM benchmarks and engine exports | Target apps | **NOT RUN** |
| T5 | Reproducible A/B vs licensed original | Original addon, test fixtures | **NOT RUN** |

## Reproduction

1. Install Bforartists **3.5.1** on Linux; ensure `bforartists` command is in `PATH` or substitute absolute executable path.
2. In the repository root, run `bforartists -b --python scripts/smoke_bpy.py`.
3. Verify output contains `SIMPLIFY_SMOKE_OK`, and no unexpected errors or leaked Simplify anchor/atlas data.
4. Next render separate original/proxy objects from all 6 axes and four diagonal angles, with color-coded UV source sides; compare alpha, orientation, shadow and per-pixel image differences.
5. If any node property, material output, baked image or constraint behaves differently, record exact exception/stack trace, version and scene before changing code.

This test status must be refreshed when real evidence changes. No merge or release on T0-only evidence.
