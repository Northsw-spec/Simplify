# Validation status – Simplify development v0.2.1

**Date:** 2026-12-09. **Source:** user-supplied `Bforartists-3.5.1.AppImage`, x86_64 Linux. Extracted via `--appimage-extract` because FUSE was unavailable; launched `squashfs-root/AppRun` in background with surfaceless EGL (software rendering, no GPU performance claim).

**Critical environment fact:** This specific Bforartists 3.5.1 AppImage reports `bpy.app.version_string = "3.6.0 Alpha"`, Blender Git hash `b9ff5ae304ae`, build date `2023-05-09`. The app distribution version and embedded Blender API version **are not the same label**. Only this provided binary has been verified.

| Gate | Test | Environment | Current result |
|---|---|---|---|
| T0 | `python -m compileall` | Python 3.13 | **PASS** |
| T0 | `unittest discover`: atlas, identifiers, ray-box/projection | Python 3.13 | **PASS 18/18** |
| T1 | Background `scripts/smoke_bpy.py`: generate/restore in Tri and Single, pack image, source renamed | Supplied Bforartists AppImage, surfaceless EGL | **PASS** after two test-script fixes (internal version and accessing removed proxy RNA) |
| T1 | Two separate sources, shared atlas/material; Join→Restore; check no owned image leak | Supplied Bforartists AppImage | **PASS** after cleaning leftover zero-user meshes |
| T1 | Save and reopen a generated single-plane `.blend` with add-on disabled and render unchanged | Supplied Bforartists AppImage | **PASS**, reopened image difference: max 0, mean 0 over RGBA |
| T2 | Six-face color-coded emissive cube with four orbit views: reference vs Single | EEVEE, 360×360, 8 capture samples, 16 scene samples, white composite, software EGL | **PARTIAL**: face orientation fixed, visible edges/alpha artifacts remain |
| T2 | Mean absolute difference over composite RGB pixels (0–255) | Diagonal/reverse/above/side | **0.84 / 1.01 / 1.42 / 0.75** after also removing the 10% virtual-cube/capture-size mismatch (formerly 3.82 / 5.11 / 2.27 / 1.87) |
| T2 | Rotated nonuniformly scaled sphere, six color regions, four orbit viewpoints | EEVEE, 360×360, software EGL, Single | **FAIL**: detached duplicate projections/ghost silhouettes; color-composite RGB MAE **11.77 / 18.71 / 11.43 / 15.01** (diagonal/reverse/above/side) |
| T2 | Transparent foliage, concave mesh, close-up | Target environment | **NOT RUN** |
| T3 | Cancellation, injected failures, many-object stress, GUI interactions | Target environment | **NOT RUN** |
| T4 | GPU/VRAM/draw call benchmarks, engine exports | Target engines/hardware | **NOT RUN** |
| T5 | Pixel-exact parity with original Nacho Time add-on | Licensed original reference | **NOT RUN** |

## Bugs reproduced and fixed in this PR
1. The Blender Geometry node's Incoming vector points toward the viewer in this renderer, while our slab algorithm expected camera-to-fragment direction. The code used the opposite cube faces; insert a vector `SCALE -1` before local rotation.
2. Capturing a lit EEVEE beauty image, then shading the captured color with Principled BSDF caused a second lighting pass, visibly darkening the impostor. The Single prototype now uses **Emission + Transparent Mix** to present captured beauty. Real normal/PBR passes remain unimplemented.
3. `Join` retained a zero-user original mesh with a material slot, preventing the owned material/atlas from being freed during Restore. Remove only zero-user meshes discarded by that specific Join operation.
4. Integration smoke test assumed the Bforartists distribution version equals `bpy.app.version[:2]`, and later read `proxy.name` after deleting the proxy. The guard now accepts the observed embedded 3.6-Alpha API, and the name is saved before Restore.
5. The CLI may return exit status 0 even after Python traceback unless `--python-exit-code 1` is used. Include this flag in all runtime test commands.

6. The capture frame was previously 10% larger than the virtual cuboid that effectively represented the source. Aligning the capture extent with the cube reduced color-edge mismatch substantially on a symmetric six-color cube; nonuniform objects still need a separate per-axis depth/bounds design.

## Newly confirmed blocker from non-cubic geometry

A rotated UV sphere scaled (1.0, 0.65, 1.3) renders **incorrectly** in SINGLE_RAYBOX_POC. Some viewpoints show two disconnected textured patches and a floating intermediate edge, because projected orthographic captures are sampled on a virtual cube without depth-aware compositing. Fixing ray direction and capture extent was necessary but **not sufficient** for arbitrary meshes. Requirement F-005/F-006 remains **FAILED** for this fixture. Do not mark the single-plane shader feature complete or merge the PR as production-ready. Reproduce with `scripts/visual_sphere_bfa.py` and compare against `scripts/visual_bfa.py` cube control.

## Remaining critical limitations
- The single-card shader intersects a **virtual cube**, not the source's full depth field. Removing the 10% capture margin eliminated most cube edge seams, but non-cubic geometry, edge filtering and near-field perspective remain unverified.
- The captured image is an EEVEE **beauty** render, not unlit albedo. Emission avoids double-lighting but provides no correct PBR/shadows/reflections.
- Camera constraint references the camera chosen at generation. Source bounds are approximated from original local bounding box, not reliable for every modifier/instance.
- Full install/uninstall GUI manual test, negative/oblique scaling, depth editor, multi-slice, auto LOD, exports and representative asset benchmarks remain untested or unimplemented.
- Software EGL tests **cannot** support GPU performance claims.

## Reproduction
```bash
# From the repository root; replace binary with extracted AppImage AppRun path:
APP=/path/to/squashfs-root/AppRun
python -m unittest discover -s tests -v
"$APP" -b --factory-startup --python-exit-code 1 --python scripts/smoke_bpy.py
# Check for exact marker SIMPLIFY_SMOKE_OK and absence of traceback.
```

A passing smoke test **does not** satisfy the full project Definition of Done. Do not merge this draft as a complete release.
