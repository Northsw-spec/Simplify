# Simplify — Bforartists 3.5.1 impostor prototype

**Status: experimental v0.1.0, not a feature-complete or visually identical recreation of Imposter Cards: Nacho Time.**

Simplify currently creates **three intersecting, two-sided polygon cards** from selected meshes. The cards use a shared, packed RGBA atlas containing **six orthographic Eevee captures for each source mesh**. Selected source objects are hidden rather than destroyed; the add-on can restore them. Capture does not require UVs on the original mesh.

## Target

Bforartists **3.5.1**, built on Blender **3.5.1** (`bpy` 3.5). Uses the traditional Python add-on API. No Blender 4.x node APIs.

## Install

1. Download the CI artifact `Simplify-Bforartists-3.5.1` ZIP, or generate locally with `python scripts/package.py`.
2. In Bforartists 3.5.1 open **Edit → Preferences → Add-ons → Install**, pick `Simplify_Bforartists_3.5.1.zip`, then enable **Simplify: Impostor Cards (Prototype)**.
3. In an Object Mode 3D viewport open the sidebar (`N`) → **Simplify**.
4. Select 1–8 visible mesh objects, set tile resolution/samples, and choose **Generate Impostors**. Rendering performs **six Eevee passes per object** and can block the UI while processing.
5. Choose **Join Impostors** for proxies generated in **the same batch**, or **Restore Original Meshes** to unhide originals and remove proxies.

Save the `.blend`: atlas images are packed into the blend file. The impostor mesh and shader remain usable even without the add-on installed.

## Currently implemented

- Six distinct orthographic RGBA renders (+X, −X, +Y, −Y, +Z, −Z) per selected source mesh.
- Dedicated temporary capture scene, camera and studio lighting; the user's render settings are not intentionally changed.
- Square-ish, dimension-bounded atlas; each source has six cells, multiple sources share one material and one image sampler.
- Three physical crossed cards with correct front/back UVs for all six views. Alpha-tested Principled BSDF material.
- Non-destructive source hiding, restore, and join only for same-atlas proxies.
- Static layout unit tests and a Bforartists/Blender 3.5 background integration smoke script.

## Critical limitations

- **Not the original single-plane volumetric perspective shader**. This version uses three *physical* crossed planes with orthographic source captures; close-up perspective, accurate occlusion and silhouette depth are not solved. It can show plane intersection artifacts.
- Source mesh local bounding boxes, not full evaluated geometry or multipass raycasts, frame captures. Large modifiers, instances, geometry nodes or exceptional transforms can be clipped.
- Color/alpha captures are baked by Eevee with studio lighting. PBR normal/roughness/metallic, emission, ambient occlusion, depth slices, per-pixel perspective correction and direct-light accurate reconstruction are **not implemented**.
- There is **no automatic distance LOD**, depth editor or Unity/Godot export in v0.1.0.
- Equal-size atlas tiles, not a bin/hungry-packer optimized rectangle layout.
- Automatic joining across *separate* batches is deliberately blocked: it would not achieve the same single-material result.
- Rendering is synchronous; high sample counts and more selected meshes may take substantial time.
- The source-to-proxy references are currently object **names**; renaming or deleting sources manually may prevent automatic restore.
- Scene lighting and blend/color management can affect the atlas and shading; no claim of pixel fidelity to the source object.

## Verification

```sh
python -m compileall -q simplify tests scripts
python -m unittest discover -s tests -v
python scripts/package.py
# Integration smoke requires a locally installed Bforartists 3.5.1 or Blender 3.5.1:
bforartists -b --python scripts/smoke_bpy.py
```

GitHub Actions runs syntax, pure-Python layout and packaging tests only. **It does not prove that the Blender operators work.** Run the integration smoke script and visually evaluate six views, alpha, foreground overlap, render engine behavior, saving/reopening, and material persistence in the target application before treating this as production-ready.

## Independent implementation

The approach is based on the publicly demonstrated six-view impostor principle, but the code here is newly authored. It does not claim to copy a proprietary shader graph or match the original package's internal source. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for milestones and acceptance criteria.

License intent: GPL-3.0-or-later.
