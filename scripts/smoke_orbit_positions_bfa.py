"""Fast real-Bforartists smoke for baked first-hit XYZ camera atlases."""
import math
from pathlib import Path
import sys
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simplify.baked_correspondence import bake_position_tile

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_monkey_add()
source = bpy.context.object
bpy.context.view_layer.update()
center = Vector((0,0,0))
rotation = Matrix.Identity(4).to_quaternion()
distance = math.hypot(6.,2.4)
elevation = math.atan2(2.4,6.)
span = 2*distance*math.tan(math.radians(36.2437192)*.5)
for angle in (35,45):
    az = math.radians(angle)
    outward = Vector((math.cos(elevation)*math.sin(az),
                      -math.cos(elevation)*math.cos(az),
                      math.sin(elevation)))
    right = Vector((math.cos(az), math.sin(az),0))
    up = outward.cross(right)
    tile, hits = bake_position_tile(source,center,rotation,right,up,outward,
                                    span,distance,64)
    assert len(tile) == 64*64*4
    assert 400 < hits < 900, ('unexpected Suzanne hit coverage',angle,hits)
    assert all(0<=v<=1 for v in tile), 'outside normalized XYZ RGBA'
    print('SIMPLIFY_BAKED_XYZ_PASS', angle, hits,flush=True)
