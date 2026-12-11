"""R1 modifier preflight: evaluated geometry coverage, NOT original bound_box.

Bforartists 3.5.1 EEVEE, one quad, a three-instance Array modifier with
unapplied evaluated geometry. A physically visible copy must be inside
the final conservative quad even though it lies outside the original
source object's unmodified bounding box.

No bake, no atlas, no UI frame-pacing acceptance.
"""
from pathlib import Path
import sys
import tempfile

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simplify.single_plane_runtime import evaluated_world_bounds,pose_single_plane

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.render.resolution_x=96
scene.render.resolution_y=96
scene.render.resolution_percentage=100
scene.eevee.taa_render_samples=8
scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.view_settings.view_transform='Standard'

bpy.ops.mesh.primitive_cube_add(size=1)
source=bpy.context.object
source.name='R1 source with live Array modifier'
array=source.modifiers.new(name='Three Actual Copies',type='ARRAY')
array.count=3
array.use_relative_offset=True
array.use_constant_offset=False
array.relative_offset_displace=(1.5,0,0)
source.rotation_euler=(0,.08,.04)

material=bpy.data.materials.new('R1 white visible emission')
material.use_nodes=True
nodes=material.node_tree.nodes
nodes.clear()
links=material.node_tree.links
em=nodes.new('ShaderNodeEmission')
em.inputs['Color'].default_value=(1,1,1,1)
output=nodes.new('ShaderNodeOutputMaterial')
links.new(em.outputs['Emission'],output.inputs['Surface'])
source.data.materials.append(material)

mesh=bpy.data.meshes.new('R1 single quad for evaluated modifier')
mesh.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],
                 [],[(0,1,2,3)])
mesh.materials.append(material)
quad=bpy.data.objects.new('R1 correctly sized eval card',mesh)
scene.collection.objects.link(quad)

cam_data=bpy.data.cameras.new('R1 modifier camera')
cam_data.clip_start=.01
cam_data.lens=35
camera=bpy.data.objects.new('R1 modifier camera',cam_data)
scene.collection.objects.link(camera)
camera.location=(1,0,10)
scene.camera=camera
bpy.context.view_layer.update()
# The evaluated object's bound_box may expose cached modifier extents.
# Compare against the actual ORIGINAL mesh vertices, never either Object.bound_box.
raw=[source.matrix_world @ v.co for v in source.data.vertices]
deformed=[Vector(p) for p in evaluated_world_bounds(source)]
assert max(v.x for v in deformed)-min(v.x for v in deformed)>2.0,(
    'Array modifier missing from evaluated bounds')
print('P0_R1B_COMPARE_BOUNDING',
      'raw_xmax=%.5f'%max(v.x for v in raw),
      'evaluated_xmax=%.5f'%max(v.x for v in deformed),
      'raw_xmin=%.5f'%min(v.x for v in raw),
      'evaluated_xmin=%.5f'%min(v.x for v in deformed),
      flush=True)
assert max(v.x for v in deformed)>max(v.x for v in raw)+.8,(
    'R1 preflight must detect expanded modifier-generated geometry',
    max(v.x for v in raw),max(v.x for v in deformed))

frame=pose_single_plane(source,quad,
    viewer_position=tuple(camera.location),
    viewer_rotation=camera.matrix_world.to_quaternion(),
    projection='PERSP',near_clip=cam_data.clip_start,margin=.05)
assert len(frame.corners)==4
assert len(quad.data.polygons)==1 and len(quad.constraints)==0

def mask(folder,name):
    scene.render.filepath=str(folder/(name+'.png'))
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(scene.render.filepath,check_existing=False)
    try:
        w,h=im.size
        rgba=im.pixels[:]
        return {(i%w,i//w) for i in range(w*h) if rgba[4*i+3]>.5}
    finally:
        bpy.data.images.remove(im)
with tempfile.TemporaryDirectory(prefix='simplify_r1_modifier_') as output:
    directory=Path(output)
    source.hide_render=False; quad.hide_render=True
    actual=mask(directory,'evaluated_source')
    source.hide_render=True; quad.hide_render=False
    coverage=mask(directory,'one_quad')
    expanded={(x+dx,y+dy) for x,y in coverage
              for dx in (-1,0,1) for dy in (-1,0,1)}
    miss=actual-expanded
    assert len(actual)>200 and len(coverage)>len(actual),(
        'unexpected raster coverage',len(actual),len(coverage))
    assert not miss,('evaluated Array modifier outside one quad',
                     len(miss),sorted(miss)[:6])
    print('P0_R1_REAL_EEVEE_MODIFIER_COVERAGE_PASS',
          'source_pixels=%d'%len(actual),
          'one_quad_pixels=%d'%len(coverage),
          'uncovered=0',
          'source_unmodified_bound_max_x=%.3f'%max(v.x for v in raw),
          'evaluated_max_x=%.3f'%max(v.x for v in deformed),
          'one_physical_quad=true',
          'VIEW_3D_NOT_RUN',flush=True)
