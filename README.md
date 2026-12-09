# Simplify — experimental impostor add-on for Bforartists 3.5.1

**Status: v0.2.1 development prototype; cube smoke and visual tests pass in user-supplied Bforartists 3.5.1 AppImage, but many production requirements remain UNVERIFIED. This is NOT an identical reimplementation of Imposter Cards: Nacho Time.**

Simplify generates six orthographic Eevee captures per source object and packs them into one shared RGBA atlas. Two **experimental** impostor variants are available:

| Mode | Geometry | Shader | Expected limitations |
|---|---|---|---|
| **Three cards (baseline)** | 3 crossed quads | Front/back UV sampling with alpha clip | Plane intersections, lighting baked into captures, orientation artifacts |
| **Single card (experimental)** | 1 camera-facing quad | Per-fragment ray vs virtual box, six face selection and perspective-aware UV sampling | A box is not a true object depth field; requires scene camera, costly node network, per-source material, no reliable close-up depth/shadows |

**Important:** The single-card variant does not use Eevee material-output true displacement. It uses a camera-tracking constraint to orient a physical quad and a shader that simulates virtual cuboid sides. It is an independently developed starting point—not verified as the exact original shader.

## Target and governance

- **Bforartists 3.5.1 AppImage** (provided by user), reporting its internal `bpy.app.version_string` as **Blender 3.6.0 Alpha** (`b9ff5ae304ae`, May 9 2023). Traditional `bpy` add-on registration is used. Do not equate the Bforartists distribution version with its internal Blender API version.
- Product requirements: [`STYRDOKUMENT.md`](STYRDOKUMENT.md) in `main`.
- Agent instructions: [`MASTERPROMPT.md`](MASTERPROMPT.md) and [`AGENTS.md`](AGENTS.md) in `main`.
- Target Blender API: https://docs.blender.org/api/3.5/

## Installation and use

1. Download the CI artifact `Simplify-Bforartists-3.5.1`, or run `python scripts/package.py` and use the generated `Simplify_Bforartists_3.5.1.zip`.
2. In Bforartists 3.5.1 choose **Edit → Preferences → Add-ons → Install**, pick the ZIP, enable **Simplify: Impostor Cards (Experimental)**.
3. Open a 3D viewport in Object Mode, sidebar (`N`) → **Simplify**.
4. Select **1–8 visible mesh objects**. Select **Three cards** or **Single card (experimental)**, tile resolution, Eevee sample count; choose **Generate Impostors**. Generating six captures per object can block the UI.
5. **Single card requires an active scene camera BEFORE generation.** The plane tracks that chosen camera. Changing scene camera later does not automatically retarget existing constraints. Material references an invisible source-frame Empty, which must not be deleted manually.
6. **Restore Original Meshes** unhides sources, including renamed sources via persistent UUID metadata, and removes selected generated objects/unused Simplify-owned resources. **Join Impostors** is supported only for proxies sharing one baseline three-card material from the same batch. Single-card join is intentionally rejected.
7. Save `.blend`: atlas images are packed. The generated mesh/material remains renderable without Simplify enabled, provided the reference Empty and camera remain in the file.

## Implemented code

- Independent six-face camera orientations and six orthographic color/alpha captures (original model requires no UV maps).
- Shared texture atlas: many objects share one packed atlas **image**, though single-card shader currently requires a separate material per source. **One atlas is not a promise of one draw call.**
- Single-plane experimental perspective ray/slab intersection of a normalized virtual cube, nearest-face selection, one atlas image-texture node per source material.
- Three-card baseline retaining one shared material per batch; alpha-tested Principled BSDF; the single-card mode uses an emission/transparent mix for unlit captures.
- Non-destructive source hiding, persistent source UUID resolution on restore, same-atlas baseline joining, owned-resource cleanup.
- Pure-Python projection, identity and atlas tests plus `scripts/smoke_bpy.py` integration test now exercised in the user-supplied AppImage.

## Critical omissions and known risks

- **P0 shader was tested in the supplied AppImage**, using a six-color cube from four camera angles. Viewer-ray direction and double lighting bugs were fixed. There are still edge/alpha artifacts and perspective differences; complex materials and scenes remain unverified.
- Single-card mode is a **ray/AABB projection** of orthographic source images, not the original's verified depth-sorted or multi-slice volumetric algorithm; concavities, silhouette, intersections and occlusion can differ.
- Captures are baked from lit Eevee beauty images. Base color (unlit albedo), normal/roughness/metallic, emission, AO, depth and true PBR reconstruction are not implemented. Single-card now uses unlit emission to avoid double-lighting its captured beauty texture; the tri-card baseline still uses a lit Principled BSDF. Neither reconstructs original PBR.
- Capture bounds use the object bound box, not a fully evaluated bounds/raycast analysis. Geometry nodes, extreme modifiers, instanced collections and skewed transforms are not reliably covered.
- Single-card camera-target reference is fixed to the scene camera at generation. Joining such instances currently would break source coordinate references, so join is disabled for this mode.
- No depth editor, multi-slice, dynamic LOD, proportional atlas rectangle packing, shader-quality profiles, cancellation/progress, Godot/Unity/UPBGE export or pixel-level equivalence testing yet.
- UI is synchronous; repeated capture at large resolution can use substantial CPU/VRAM.
- All rendered image assets are approximate color captures; no guarantee of production-grade alpha sorting or lighting fidelity.

## Tests

```sh
python -m compileall -q simplify tests scripts
python -m unittest discover -s tests -v
python scripts/package.py
# Must be executed with an actual, installed Bforartists 3.5.1:
bforartists -b --python-exit-code 1 --python scripts/smoke_bpy.py
```

GitHub Actions runs syntax, *pure-Python* unit tests and packaging. It does **not** execute Blender/Bforartists. The smoke script **has passed** in the supplied Bforartists AppImage after correcting its API-version guard and removed-object assertion. Two-source join/restore and save/reopen also passed. All other acceptance gates remain separately tracked. See [`docs/TEST_STATUS.md`](docs/TEST_STATUS.md) and [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for what is and is not verified.

## Implementation provenance and license

The approach is independently derived from the user's supplied BCON26 talk/transcript and official public API documentation. The full production shader source of Imposter Cards was not supplied or reconstructed. No assertion of algorithmic identity or performance parity is made.

Licensed **GPL-3.0-or-later**, see [`LICENSE`](LICENSE).

## Runtime validation in the supplied AppImage (2026-12-09)

The Bforartists 3.5.1 AppImage supplied by the user **ran successfully** with surfaceless EGL. Its internal Blender API version reports **3.6.0 Alpha**, not 3.5.x. Both geometry modes passed generation/restore smoke tests. A two-source three-card join and restore passed with no remaining owned atlas; a saved single-card .blend reopened without the add-on and reproduced the same pixels. Four-view EEVEE comparison against a labeled six-face cube identified and fixed reversed view rays and double lighting. Cube edge seams were substantially reduced by matching the virtual-box and capture extent. **A rotated, nonuniform sphere currently FAILS visual validation** with duplicate/disconnected projections; depth-aware multi-face compositing is needed before Single can be considered correct for arbitrary geometry. Full PBR, multi-slice, real GUI testing, stress and GPU benchmarking are **not verified**. See [docs/TEST_STATUS.md](docs/TEST_STATUS.md).
