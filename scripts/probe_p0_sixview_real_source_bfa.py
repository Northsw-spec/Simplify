"""R2 adversarial test: do SIX REAL captures + ONE properly covering card
already reproduce motion on genuine, asymmetric geometry in target EEVEE?

Research diagnostic, NOT acceptance. Compares CENTER_BLEND_1 and RAYBOX
virtual-plane shaders as DELIBERATELY challenged historical controls,
but replaces its old oversized/undersized fixed card with exact R1
projection coverage. If quality remains poor, its six-view color
correspondence/visibility model (not mere quad size) is falsified.

Run Bforartists 3.5.1 headless with:
  xvfb-run -a bforartists -b --factory-startup --python-exit-code 1 \
    --python scripts/probe_p0_sixview_real_source_bfa.py
"""
from math import cos,sin,radians
from pathlib import Path
import sys
import json

import bpy
from mathutils import Matrix,Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simplify.atlas import make_atlas
from simplify.capture import object_frame,capture_sources
from simplify.single_plane_basis import cover_source_with_one_plane
from simplify.virtual_planes_nodes import make_virtual_planes_material
from simplify.volumetric import make_volumetric_material

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE"
scene.eevee.taa_render_samples=8
scene.render.resolution_x=72
scene.render.resolution_y=72
scene.render.resolution_percentage=100
scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.view_settings.view_transform='Standard'

bpy.ops.mesh.primitive_monkey_add()
source=bpy.context.object
source.name="R2 asymmetrically painted Suzanne"
source.rotation_euler=(.11,.2,-.18)
source.scale=(1.03,.82,1.12)
source.location=(.1,-.15,.05)
palette=((1,.1,.1,1),(.12,1,.15,1),(.14,.26,1,1),(.95,.62,.1,1))
for index,color in enumerate(palette):
    mat=bpy.data.materials.new("R2 source emission "+str(index))
    mat.use_nodes=True
    nd=mat.node_tree.nodes
    nd.clear()
    emission=nd.new("ShaderNodeEmission")
    emission.inputs['Color'].default_value=color
    output=nd.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(emission.outputs['Emission'],output.inputs['Surface'])
    source.data.materials.append(mat)
for poly in source.data.polygons:
    x,y,z=poly.center
    poly.material_index=(0 if x < -.1 else 1 if z > .15 else
                         2 if y > .03 else 3)
bpy.context.view_layer.update()
center,side,rotation=object_frame(source)
world_bounds=tuple(tuple(source.matrix_world @ Vector(c)) for c in source.bound_box)

camdata=bpy.data.cameras.new("R2 real capture comparison camera")
camdata.type='PERSP'
camdata.lens=55
camdata.clip_start=.01
cam=bpy.data.objects.new("R2 real comparison camera",camdata)
scene.collection.objects.link(cam)
scene.camera=cam

# Exactly SIX capture images, reused as the only beauty-source data.
tile_size=64
tiles,frames=capture_sources(bpy.context,[source],tile_size,8)
assert len(tiles)==6 and len(frames)==1
assert all(len(p)==tile_size*tile_size*4 for p in tiles)
atlas=make_atlas(tiles,tile_size)
anchor=bpy.data.objects.new("R2 original source-space anchor",None)
scene.collection.objects.link(anchor)
anchor.matrix_world=(Matrix.Translation(center)
                     @ rotation.to_matrix().to_4x4()
                     @ Matrix.Diagonal((side,side,side,1)))
material=make_virtual_planes_material(atlas,anchor,rotation,0,1,tile_size)
assert material['simplify_projection_revision']=='CENTER_BLEND_1'
raybox_material=make_volumetric_material(atlas,None,anchor,rotation,0,1,
                                        tile_size,'RAYBOX',8)
assert raybox_material['simplify_projection_method']=='RAYBOX'

quadmesh=bpy.data.meshes.new("R2 one actual physical quad")
quadmesh.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],
                     [(0,1,2,3)])
quadmesh.materials.append(material)
proxy=bpy.data.objects.new("R2 single-plane six-view candidate",quadmesh)
scene.collection.objects.link(proxy)
assert len(proxy.data.polygons)==1 and not list(proxy.constraints)

def orientation(degree,mode):
    t=radians(degree)
    if mode=='yaw':
        backward=Vector((cos(t),sin(t),0))
        right=Vector((-sin(t),cos(t),0))
        up=Vector((0,0,1))
    else:
        backward=Vector((cos(t),0,sin(t)))
        right=Vector((0,1,0))
        up=Vector((-sin(t),0,cos(t)))
    return right,up,backward

def render_rgba(dir,label):
    scene.render.filepath=str(dir/(label+'.png'))
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    loaded=bpy.data.images.load(scene.render.filepath,check_existing=False)
    try:
        return tuple(loaded.pixels[:])
    finally:
        bpy.data.images.remove(loaded)

def score(real,approx):
    # Whole-image alpha intersection/union and premultiplied RGB distance.
    count=len(real)//4
    rm={p for p in range(count) if real[4*p+3]>.5}
    pm={p for p in range(count) if approx[4*p+3]>.5}
    iou=len(rm&pm)/max(1,len(rm|pm))
    residual=sum(abs(real[4*p+c]*real[4*p+3]
                     -approx[4*p+c]*approx[4*p+3])
                 for p in range(count) for c in range(3))/(3*count)
    return iou,residual,len(rm),len(pm)

poses=(('yaw0','yaw',0),('yaw30','yaw',30),
       ('yaw44_8','yaw',44.8),('yaw45','yaw',45),
       ('yaw45_2','yaw',45.2),('yaw90','yaw',90),
       ('north89','meridian',89),('north90','meridian',90),
       ('north91','meridian',91))
results=[]
directory=Path.cwd()/"qa_p0_sixview_r2"
directory.mkdir(parents=True,exist_ok=True)
for name,mode,angle in poses:
    right,up,backward=orientation(angle,mode)
    cam.location=center+5*backward
    cam.rotation_mode='QUATERNION'
    cam.rotation_quaternion=Matrix((right,up,backward)).transposed().to_quaternion()
    frame=cover_source_with_one_plane(
        world_bounds,tuple(center),tuple(cam.location),
        tuple(right),tuple(up),tuple(backward),
        projection='PERSP',near_clip=camdata.clip_start,margin=.05)
    for vertex,co in zip(quadmesh.vertices,frame.corners):
        vertex.co=co
    quadmesh.update()
    source.hide_render=False
    proxy.hide_render=True
    true_rgba=render_rgba(directory,name+'_source')
    assert sum(true_rgba[3::4])>50,(name,'no original source pixels')
    source.hide_render=True
    proxy.hide_render=False
    candidates={}
    for candidate,candidate_mat in (('center_blend',material),
                                    ('geometric_raybox',raybox_material)):
        quadmesh.materials[0]=candidate_mat
        approx=render_rgba(directory,name+'_'+candidate)
        iou,mae,src_count,impostor_count=score(true_rgba,approx)
        candidates[candidate]={
            'iou':round(iou,6),
            'premultiplied_mae':round(mae,6),
            'source_pixels':src_count,
            'proxy_pixels':impostor_count
        }
        print("P0_R2_COMPARE",name,candidate,
              'iou=%.5f'%iou,'premultiplied_mae=%.5f'%mae,
              'real=%d'%src_count,'proxy=%d'%impostor_count,
              flush=True)
    results.append({'pose':name,'degrees':angle,'type':mode,
                    'candidates':candidates})
worst={candidate:min(item['candidates'][candidate]['iou']
                    for item in results)
       for candidate in ('center_blend','geometric_raybox')}
metrics={
    'bfa_runtime':bpy.app.version_string,
    'render_engine':scene.render.engine,
    'source':'asymmetrically colored real Suzanne with transformed mesh',
    'captures':6,
    'source_capture_resolution':tile_size,
    'output_resolution':[72,72],
    'geometry':'one physical quad, explicit R1 perspective coverage, one polygon',
    'candidate_semantics':{
        'center_blend':'historical three center virtual projection color blend',
        'geometric_raybox':'historical nearest virtual box entry first-face',
    },
    'tested_in_gui':False,
    'P0_full_orbit_verified':False,
    'worst_iou':worst,
    'poses':results
}
(directory/'metrics.json').write_text(json.dumps(metrics,indent=2),
                                      encoding='utf-8')
print("P0_R2_SIX_VIEW_COMPETING_HYPOTHESES",
      "captures=6","physical_cards=1",
      "center_blend_worst_iou=%.5f"%worst['center_blend'],
      "raybox_worst_iou=%.5f"%worst['geometric_raybox'],
      "GUI_NOT_RUN","NOT_A_P0_PASS",flush=True)
