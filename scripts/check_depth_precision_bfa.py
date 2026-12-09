"""Validate production depth-atlas packing in Bforartists 3.5.1.

From repository root:
  /path/to/AppRun -b --factory-startup --python-exit-code 1 \
    --python scripts/check_depth_precision_bfa.py
"""
from array import array
from pathlib import Path
import tempfile
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simplify.atlas import make_atlas

SIZE=16
pixels=array('f')
for j in range(SIZE*SIZE):
    value=(0.1234567 + 0.0012345*j) % 1.0
    pixels.extend((value,value,value,1.0 if j%7 else 0.0))

image=None
color=None
try:
    image=make_atlas([pixels], SIZE, data=True)
    color=make_atlas([pixels], SIZE, data=False)
    assert image['simplify_atlas_storage']=='FLOAT32_EXR'
    assert color['simplify_atlas_storage']=='RGBA8_PNG'
    assert image.file_format=='OPEN_EXR'
    assert color.file_format=='PNG'
    assert image.packed_file is not None and color.packed_file is not None
    assert image.depth==128,('expected RGBA32 float image',image.depth)
    with tempfile.TemporaryDirectory(prefix='simplify_precision_') as workdir:
        image.filepath_raw=str(Path(workdir)/'depth_recheck.exr')
        image.save()
        reloaded=bpy.data.images.load(image.filepath_raw,check_existing=False)
        try:
            actual=list(reloaded.pixels[:])
            target=list(pixels)
            assert len(actual)==len(target)
            delta=max(abs(x-y) for x,y in zip(actual,target))
            assert delta<1e-6, ('32-bit depth roundtrip', delta)
            print('SIMPLIFY_DEPTH_EXR_PRECISION_OK',delta,flush=True)
        finally:
            bpy.data.images.remove(reloaded)
finally:
    for img in (image,color):
        if img is not None and bpy.data.images.get(img.name) is not None:
            bpy.data.images.remove(img)
