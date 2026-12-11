"""R1 native BFA EEVEE proof: actual ONE QUAD covers a perspective source.

Uses a CPU-updated quad deliberately: tests the mathematical geometry and
the EEVEE raster, NOT free VIEW_3D tracking, shader displacement, atlas
sampling or finished Murphy parity. Explicitly includes both pole crossings,
nonuniform/negative source scales, different roll and off-axis projection.

Run using the exact Bforartists 3.5.1 binary and EEVEE:
  xvfb-run -a bforartists -b --factory-startup --python-exit-code 1 \
    --python scripts/smoke_p0_single_plane_coverage_bfa.py
"""
from itertools import product
from math import cos, sin, radians
from pathlib import Path
import sys
import tempfile

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simplify.single_plane_basis import cover_source_with_one_plane

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.eevee.taa_render_samples=8
scene.render.resolution_x=72
scene.render.resolution_y=72
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.film_transparent=True
scene.view_settings.view_transform='Standard'

bpy.ops.mesh.primitive_cube_add(size=1)
source=bpy.context.object
source.name="R1 asymmetric original source"
source.scale=(1.23,-.83,1.13)
source.rotation_euler=(.3,-.25,.4)
source.location=(.2,-.12,.08)
bpy.context.view_layer.update()
world_bounds=tuple(tuple(source.matrix_world @ Vector(point))
                   for point in source.bound_box)
center=sum((Vector(p) for p in world_bounds),Vector((0,0,0)))/len(world_bounds)

mat=bpy.data.materials.new("R1 controlled white emission")
mat.use_nodes=True
nodes=mat.node_tree.nodes
nodes.clear()
em=nodes.new("ShaderNodeEmission")
em.inputs["Color"].default_value=(1,1,1,1)
out=nodes.new("ShaderNodeOutputMaterial")
mat.node_tree.links.new(em.outputs["Emission"],out.inputs["Surface"])
source.data.materials.clear()
source.data.materials.append(mat)

quad_mesh=bpy.data.meshes.new("R1 ONE quad coverage mesh")
quad_mesh.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],
                      [],[(0,1,2,3)])
quad_mesh.materials.append(mat)
quad=bpy.data.objects.new("R1 single physical coverage quad",quad_mesh)
scene.collection.objects.link(quad)
assert len(quad_mesh.polygons)==1 and len(quad_mesh.vertices)==4
assert not list(quad.constraints)

camera_data=bpy.data.cameras.new("R1 camera")
camera_data.type="PERSP"
camera_data.lens=50
camera_data.clip_start=.01
camera=bpy.data.objects.new("R1 camera",camera_data)
scene.collection.objects.link(camera)
scene.camera=camera

def pose_meridian(angle,roll=0):
    t=radians(angle)
    b=Vector((cos(t),0,sin(t)))
    r=Vector((0,1,0))
    u=Vector((-sin(t),0,cos(t)))
    rr=r*cos(radians(roll))+u*sin(radians(roll))
    uu=-r*sin(radians(roll))+u*cos(radians(roll))
    return rr,uu,b

def pose_longitude(angle,roll=0):
    t=radians(angle)
    b=Vector((cos(t),sin(t),0))
    r=Vector((-sin(t),cos(t),0))
    u=Vector((0,0,1))
    rr=r*cos(radians(roll))+u*sin(radians(roll))
    uu=-r*sin(radians(roll))+u*cos(radians(roll))
    return rr,uu,b

def render_mask(directory,tag):
    scene.render.filepath=str(directory/(tag+'.png'))
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(scene.render.filepath,check_existing=False)
    try:
        rgba=im.pixels[:]
        w,h=im.size
        return {(i%w,i//w) for i in range(w*h) if rgba[4*i+3]>.5}
    finally:
        bpy.data.images.remove(im)

poses=(
    ("azimuth0",pose_longitude(0),3.3),
    ("azimuth45",pose_longitude(45),3.3),
    ("azimuth179",pose_longitude(179),3.3),
    ("north89",pose_meridian(89),3.3),
    ("north90",pose_meridian(90),3.3),
    ("north91",pose_meridian(91),3.3),
    ("south270_roll37",pose_meridian(270,37),3.3),
    ("oblique_roll135",pose_longitude(63,135),2.5),
)
with tempfile.TemporaryDirectory(prefix="simplify_p0_coverage_") as folder:
    directory=Path(folder)
    for name,(right,up,backward),distance in poses:
        camera.location=center+distance*backward
        camera.rotation_mode='QUATERNION'
        camera.rotation_quaternion=Matrix((right,up,backward)).transposed().to_quaternion()
        frame=cover_source_with_one_plane(
            world_bounds,tuple(center),tuple(camera.location),
            tuple(right),tuple(up),tuple(backward),
            projection='PERSP',near_clip=camera_data.clip_start,margin=.05)
        # World-space vertices; object transform is identity. No TRACK_TO,
        # timer, extra shell/cube or second card is involved in this test.
        for vertex,world in zip(quad_mesh.vertices,frame.corners):
            vertex.co=world
        quad_mesh.update()

        source.hide_render=False
        quad.hide_render=True
        actual=render_mask(directory,name+"_source")

        source.hide_render=True
        quad.hide_render=False
        cover=render_mask(directory,name+"_quad")
        assert len(actual)>40 and len(cover)>40,(name,len(actual),len(cover))
        # One pixel of raster/anti-alias tolerance; the underlying projection
        # is exact and unit-tested without this allowance.
        buffered={(x+dx,y+dy) for x,y in cover
                  for dx,dy in product((-1,0,1),repeat=2)}
        missing=actual-buffered
        assert not missing,(
            "single-plane coverage lost source pixels",name,len(missing),
            len(actual),len(cover),sorted(missing)[:5])
        print("P0_R1_QUAD_SCREEN_COVERAGE",name,
              "source_pixels=%d" % len(actual),
              "quad_pixels=%d" % len(cover),
              "uncovered=0",
              "width=%.5f" % frame.half_width,
              "height=%.5f" % frame.half_height,flush=True)
print("P0_R1_EEVEE_ONE_QUAD_COVERAGE_PASS — geometry only; GUI P0 NOT RUN")
