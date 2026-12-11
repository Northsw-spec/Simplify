"""P0-R3 adversarial geometric information test in REAL Bforartists bpy.

An oblique narrow tunnel is deliberately built in LOCAL mesh coordinates.
Its recessed end wall is visible to an oblique camera through the open tube,
yet occluded in ALL six principal orthographic FIRST-HIT source directions.
This distinguishes information loss from interpolation/coverage errors.

This test is a counterexample for six *single-surface RGBA captures*, not a
claim that Murphy's actual unpublished shader cannot reconstruct objects in
its supported application domain. It also does NOT prove P0 orbit behavior.
"""
from pathlib import Path
import math
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simplify.capture import face_orientation
from simplify.layout import FACES

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'

direction=Vector((1,1,1)).normalized()
rotate=Vector((0,0,1)).rotation_difference(direction)
verts=[]
polys=[]
poly_tags=[]

def box(label,x0,x1,y0,y1,z0,z1):
    """Add one separate solid box; entire assembly becomes ONE mesh."""
    base=len(verts)
    v=((x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
       (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1))
    verts.extend(tuple(rotate @ Vector(p)) for p in v)
    fs=((0,3,2,1),(4,5,6,7),(0,1,5,4),
        (2,3,7,6),(3,0,4,7),(1,2,6,5))
    polys.extend(tuple(base+i for i in f) for f in fs)
    poly_tags.extend([label]*len(fs))

# A 1.8-unit-long square tube, internal half-width 0.12. Its +Z end is
# OPEN, the other end CLOSED. Rotate the actual mesh to (1,1,1)/sqrt(3),
# while leaving the source object's coordinate axes and capture frame
# aligned with world XYZ, as they are for a real unrotated imported mesh.
box("LEFT_WALL",-.6,-.12,-.6,.6,-.9,.9)
box("RIGHT_WALL",.12,.6,-.6,.6,-.9,.9)
box("LOW_WALL",-.12,.12,-.6,-.12,-.9,.9)
box("HIGH_WALL",-.12,.12,.12,.6,-.9,.9)
box("RECESSED_END",-.12,.12,-.12,.12,-1.0,-.9)

mesh=bpy.data.meshes.new("P0-R3 rotated diagonal tunnel geometry")
mesh.from_pydata(verts,[],polys)
mesh.update()
obj=bpy.data.objects.new("P0-R3 source with invisible cardinal recess",mesh)
scene.collection.objects.link(obj)
bpy.context.view_layer.update()
assert obj.matrix_world.to_quaternion().angle<1e-8,(
    "the source capture basis should remain cardinal, not rotate with tunnel")
deps=bpy.context.evaluated_depsgraph_get()
bvh=BVHTree.FromObject(obj,deps)
assert bvh is not None

def hit_world(origin,d):
    inv=obj.matrix_world.inverted()
    local_origin=inv @ origin
    local_direction=(inv.to_3x3()@d).normalized()
    p,n,face_index,length=bvh.ray_cast(local_origin,local_direction,1e4)
    if p is None:
        return None,None
    return obj.matrix_world@p,face_index

# A real 3D perspective-view central ray sees the recess through the aperture.
oblique_camera=direction*4.0
recess,face_idx=hit_world(oblique_camera,-direction)
assert recess is not None,("no visible oblique hit")
axis_coordinate=recess.dot(direction)
assert -.93 < axis_coordinate < -.87,(
    "expected INNER RECESSED END at tunnel z=-.9",tuple(recess),axis_coordinate)
assert poly_tags[face_idx]=="RECESSED_END",(
    "visible oblique hit landed on wrong piece",face_idx,poly_tags[face_idx])

# Six ideal infinite-resolution orthographic first-hit cameras aimed at
# exactly the SAME visible 3D point cannot observe that frontmost interior
# surface. Hence no texture resolution or atlas packing fixes the omission.
cardinal=[]
epsilon=1e-3
for face in FACES:
    right,up,outward=face_orientation(obj.matrix_world.to_quaternion(),face)
    p,idx=hit_world(recess+4.0*outward,-outward)
    miss=float('inf') if p is None else (p-recess).length
    seen=miss <= epsilon
    cardinal.append((face,miss,seen,poly_tags[idx] if idx is not None else "MISS"))
    print("P0_R3_SIX_FIRST_HIT",face,
          "correspondence_error=%.6f"%miss,
          "recess_visible=%s"%seen,
          "front_piece=%s"%(poly_tags[idx] if idx is not None else "NONE"),
          flush=True)
assert len(cardinal)==6 and not any(p[2] for p in cardinal),(
    "the deliberate diagonal-tunnel counterexample was not occluded in all captures",
    cardinal)
print("P0_R3_GEOMETRIC_INFORMATION_COUNTEREXAMPLE_PASS",
      "source=diagonal_recess_one_mesh",
      "view=diagonal_111","visible_recess=true",
      "orthographic_first_hit_captures=6",
      "captures_seeing_recess=0",
      "real_bfa_bpy=%s"%bpy.app.version_string,
      "NOT_A_P0_ORBIT_PASS",flush=True)
