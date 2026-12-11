"""Bforartists integration for atlas one-pixel transparent edge extrapolation.

From the repository root:
  AppRun -b --factory-startup --python-exit-code 1 \
    --python scripts/smoke_edge_padding_bfa.py
"""

from array import array
from pathlib import Path
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simplify.atlas import make_atlas

SIZE=16
SRC_Y=8
SRC_X=8
src=array('f', [0.0]) * (SIZE*SIZE*4)
i=4*(SRC_Y*SIZE+SRC_X)
src[i:i+4]=array('f',(.33,.75,1.0,1.0))

col=dep=None
try:
    col=make_atlas([src],SIZE,data=False)
    dep=make_atlas([src],SIZE,data=True)
    assert col.file_format=='PNG' and dep.file_format=='OPEN_EXR'
    assert col.packed_file is not None and dep.packed_file is not None
    neighbor=4*(SRC_Y*SIZE+SRC_X+1)
    for img in (col,dep):
        data=array('f',[0]) * (SIZE*SIZE*4)
        img.pixels.foreach_get(data)
        assert data[neighbor]>0.3,(img.name,data[neighbor])
        assert data[neighbor+1]>.7,(img.name,data[neighbor+1])
        assert data[neighbor+3]==0,(img.name,data[neighbor+3])
        assert data[i+3]==1,(img.name,data[i+3])
    # In the depth atlas B is second-surface validity; never extend it.
    data=array('f',[0]) * (SIZE*SIZE*4)
    dep.pixels.foreach_get(data)
    assert data[neighbor+2]==0,data[neighbor+2]
    print('SIMPLIFY_EDGE_PADDING_ATLAS_OK',flush=True)
finally:
    for img in (col,dep):
        if img is not None and bpy.data.images.get(img.name) is not None:
            bpy.data.images.remove(img)
