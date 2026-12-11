"""R1 architecture gate: is material Displacement actual geometry in THIS EEVEE?

No assumption about modern EEVEE/EEVEE Next. Three controlled target-BFA
renders compare a plain one-quad plane, the SAME plane with a shader
Displacement input, and a geometrically translated real mesh.
The result is a PROBE, not a feature and not full P0 acceptance.

Run:
  xvfb-run -a bforartists -b --factory-startup --python-exit-code 1 \
    --python scripts/probe_p0_material_displacement_bfa.py
"""
from pathlib import Path
import tempfile

import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
scene.render.resolution_x = 96
scene.render.resolution_y = 96
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'

cam_data = bpy.data.cameras.new("R1 controlled camera")
cam = bpy.data.objects.new("R1 controlled camera", cam_data)
scene.collection.objects.link(cam)
cam.location = (0,0,4)
cam_data.lens = 50
cam_data.clip_start = .01
scene.camera = cam

mesh = bpy.data.meshes.new("R1 one physical quad")
mesh.from_pydata([(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)],
                 [],[(0,1,2,3)])
obj = bpy.data.objects.new("R1 physical quad",mesh)
scene.collection.objects.link(obj)
mat = bpy.data.materials.new("R1 displacement hypothesis")
mat.use_nodes = True
nodes = mat.node_tree.nodes
nodes.clear()
links = mat.node_tree.links
emission=nodes.new("ShaderNodeEmission")
emission.inputs["Color"].default_value = (1,1,1,1)
output=nodes.new("ShaderNodeOutputMaterial")
links.new(emission.outputs["Emission"],output.inputs["Surface"])
mesh.materials.append(mat)

def render_coverage(output_dir, name):
    scene.render.filepath = str(output_dir / (name + ".png"))
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(scene.render.filepath,check_existing=False)
    try:
        # Count actual camera raster coverage, not color/shading.
        px=im.pixels[:]
        return sum(px[i]>.5 for i in range(3,len(px),4))
    finally:
        bpy.data.images.remove(im)

with tempfile.TemporaryDirectory(prefix="simplify_p0_shader_disp_") as folder:
    directory = Path(folder)
    baseline=render_coverage(directory,"physical_plane")
    assert baseline>100, ("material probe baseline invisibility",baseline)

    disp=nodes.new("ShaderNodeDisplacement")
    disp.inputs["Height"].default_value=1.5
    disp.inputs["Midlevel"].default_value=0.0
    disp.inputs["Scale"].default_value=1.0
    assert "Displacement" in output.inputs
    links.new(disp.outputs["Displacement"],output.inputs["Displacement"])
    shader=render_coverage(directory,"material_displacement_plus1_5")

    # Control: same quad actually moved toward a perspective camera.
    obj.location.z=1.5
    links.remove(output.inputs["Displacement"].links[0])
    physical=render_coverage(directory,"real_mesh_translated_plus1_5")

    assert physical > baseline*1.5, (
        "invalid experimental control; physical mesh did not change coverage",
        baseline, physical)
    if abs(shader-baseline)/baseline < .06:
        verdict="INERT_GEOMETRY"
    elif abs(shader-physical)/physical < .12:
        verdict="MOVES_GEOMETRY"
    else:
        verdict="PARTIAL_OR_UNEXPECTED"
    print("P0_R1_REAL_BFA_MATERIAL_DISPLACEMENT",
          "bpy_version=%s" % bpy.app.version_string,
          "eevee=BLENDER_EEVEE",
          "baseline=%d" % baseline,
          "shader=%d" % shader,
          "physical_control=%d" % physical,
          "verdict=%s" % verdict,flush=True)
    # This gate measures the capability, not an assumed positive outcome.
    # A shader socket that exists but does not displace vertices is NOT
    # a valid R1 architecture. The next decision must use this verdict.
