"""Experimental ONE physical card / six-face perspective ray-box shader.

This independently derived node construction is deliberately a proof of
concept, not a reconstruction of Thomas Murphy's undisclosed full material.
The material implements a camera ray vs. virtual cube with a single Image
Texture node, changing face and per-pixel UV as the camera moves.

The proxy uses a TRACK_TO camera constraint, while a separate persistent
empty is the source-space frame.  This decouples capture coordinates from
billboard rotation.  A separate material is required for each source at this
stage; materials all reference the SAME shared atlas image.  Joining these
single-card objects is intentionally unsupported until per-object shader
metadata and space transforms work on joined meshes.
"""

import bpy
from mathutils import Matrix, Vector

from .layout import atlas_grid
from .shader_math import MathGraph
from .multiview_nodes import correct_multiview_depth


def _matmul(a, b):
    return a @ b


def _voperation(nodes, links, operation, a, b=None):
    node = nodes.new('ShaderNodeVectorMath')
    node.operation = operation
    for index, val in enumerate((a, b)):
        if val is None:
            continue
        if isinstance(val, (tuple, list, Vector)):
            node.inputs[index].default_value = val
        else:
            links.new(val, node.inputs[index])
    return node.outputs[0]


def make_volumetric_material(image, depth_image, anchor, source_rotation, source_index,
                             source_count, resolution, projection_method, depth_steps, refine_steps=0, fusion_steps=0,
                             layer_window=False):
    """Produce six-face virtual box intersection and single color/alpha lookup.

    P := source-frame fragment position (Object from anchor); incoming :=
    camera-to-fragment direction rotated back to source axes; entry side is
    the near slab along that incoming line.  In contrast to ordinary flipbooks,
    each fragment has its own perspective-correct intersection/UV position.
    """
    material = bpy.data.materials.new('Simplify Volumetric %03d' % source_index)
    material.use_nodes = True
    material.blend_method = 'CLIP'
    material.alpha_threshold = 0.12
    material.use_backface_culling = False
    try:
        nodes = material.node_tree.nodes
        links = material.node_tree.links
        nodes.clear()

        # Reuse exact expressions in this one material. Never reorder FP inputs.
        math_graph = MathGraph(nodes, links)
        f = math_graph.operation
        mul_add = math_graph.multiply_add

        texcoords = nodes.new('ShaderNodeTexCoord')
        texcoords.object = anchor
        texcoords.label = 'Stable source frame; never rotates with billboard'
        geom = nodes.new('ShaderNodeNewGeometry')
        geom.label = 'Camera to pixel incoming ray (world space)'
        rotate = nodes.new('ShaderNodeVectorRotate')
        rotate.rotation_type = 'EULER_XYZ'
        rotate.inputs['Rotation'].default_value = source_rotation.inverted().to_euler()
        # Geometry Incoming points towards the viewer in this Bforartists AppImage.
        # The slab intersection expects a camera-to-surface ray, so reverse it.
        incoming_ray = nodes.new('ShaderNodeVectorMath')
        incoming_ray.operation = 'SCALE'
        links.new(geom.outputs['Incoming'], incoming_ray.inputs[0])
        incoming_ray.inputs[3].default_value = -1.0
        links.new(incoming_ray.outputs[0], rotate.inputs['Vector'])
        direction = nodes.new('ShaderNodeVectorMath')
        direction.operation = 'NORMALIZE'
        links.new(rotate.outputs['Vector'], direction.inputs[0])

        p = nodes.new('ShaderNodeSeparateXYZ')
        d = nodes.new('ShaderNodeSeparateXYZ')
        links.new(texcoords.outputs['Object'], p.inputs['Vector'])
        links.new(direction.outputs['Vector'], d.inputs['Vector'])

        near, far, signed_positive, signed_dir = [], [], [], []
        for axis in 'XYZ':
            pp = p.outputs[axis]
            dd = d.outputs[axis]
            positive = f('GREATER_THAN', dd, 0.0)
            signed_positive.append(positive)
            sign = f('SIGN', f('ADD', dd, 1e-8))
            signed_dir.append(sign)
            safe = f('MULTIPLY', sign, f('MAXIMUM', f('ABSOLUTE', dd), 1e-5))
            lo = f('DIVIDE', f('SUBTRACT', -0.5, pp), safe)
            hi = f('DIVIDE', f('SUBTRACT', +0.5, pp), safe)
            near.append(f('MINIMUM', lo, hi))
            far.append(f('MAXIMUM', lo, hi))

        enter = f('MAXIMUM', f('MAXIMUM', near[0], near[1]), near[2])
        leave = f('MINIMUM', f('MINIMUM', far[0], far[1]), far[2])
        # Tangential contact at a pixel is clipped to avoid numerical flicker.
        valid = f('GREATER_THAN', leave, f('ADD', enter, 1e-6),
                  label='Cube slab interval not empty')

        if projection_method == 'RAYBOX':
            # First face is the axis with the largest near t. On ties, X then Y.
            choose_x = f('MULTIPLY',
                         f('GREATER_THAN', near[0], f('SUBTRACT', near[1], 1e-6)),
                         f('GREATER_THAN', near[0], f('SUBTRACT', near[2], 1e-6)))
            choose_y = f('MULTIPLY', f('SUBTRACT', 1.0, choose_x),
                         f('GREATER_THAN', near[1], f('SUBTRACT', near[2], 1e-6)))
            choose_z = f('SUBTRACT', f('SUBTRACT', 1.0, choose_x), choose_y)

            # Hit = P + enter * direction in source-space normalized cube units.
            scaled = nodes.new('ShaderNodeVectorMath')
            scaled.operation = 'SCALE'
            links.new(direction.outputs['Vector'], scaled.inputs[0])
            links.new(enter, scaled.inputs[3])
            hit = _voperation(nodes, links, 'ADD', texcoords.outputs['Object'],
                              scaled.outputs[0])
            h = nodes.new('ShaderNodeSeparateXYZ')
            links.new(hit, h.inputs['Vector'])
            x, y, z = (h.outputs[axis] for axis in 'XYZ')

            # Coordinates consistent with projection.FACE_BASIS and capture axes:
            # X: u=.5+sign(dx)*z, v=.5+y
            # Y: u=.5+x, v=.5+sign(dy)*z
            # Z: u=.5-sign(dz)*x, v=.5+y
            projected_u = f('ADD', 0.5,
                f('ADD',
                    f('MULTIPLY', choose_x, f('MULTIPLY', signed_dir[0], z)),
                    f('SUBTRACT',
                        f('MULTIPLY', choose_y, x),
                        f('MULTIPLY', choose_z, f('MULTIPLY', signed_dir[2], x)))))
            projected_v = f('ADD', 0.5,
                f('ADD',
                    f('MULTIPLY', f('ADD', choose_x, choose_z), y),
                    f('MULTIPLY', choose_y, f('MULTIPLY', signed_dir[1], z))))

            # Face indices fixed: POS_X 0, NEG_X 1, POS_Y 2, NEG_Y 3,
            #                     POS_Z 4, NEG_Z 5.
            chosen_face = f('ADD',
                f('ADD',
                    f('MULTIPLY', choose_x, signed_positive[0]),
                    f('MULTIPLY', choose_y, f('ADD', 2, signed_positive[1]))),
                f('MULTIPLY', choose_z, f('ADD', 4, signed_positive[2])))
            tile = f('ADD', source_index * 6, chosen_face)
            columns, rows = atlas_grid(source_count * 6, resolution)
            tile_col = f('MODULO', tile, float(columns))
            tile_row = f('FLOOR', f('DIVIDE', tile, float(columns)))
            inset = 0.5 / resolution
            width = 1.0 - 2.0 * inset
            atlas_u = f('DIVIDE', f('ADD', tile_col,
                               f('ADD', inset, f('MULTIPLY', projected_u, width))),
                        float(columns))
            atlas_v = f('DIVIDE', f('ADD', tile_row,
                               f('ADD', inset, f('MULTIPLY', projected_v, width))),
                        float(rows))
            uv = nodes.new('ShaderNodeCombineXYZ')
            links.new(atlas_u, uv.inputs['X'])
            links.new(atlas_v, uv.inputs['Y'])

            image_node = nodes.new('ShaderNodeTexImage')
            image_node.image = image
            image_node.interpolation = 'Linear'
            image_node.extension = 'CLIP'
            image_node.label = 'ONE color/alpha atlas lookup for six candidate faces'
            links.new(uv.outputs['Vector'], image_node.inputs['Vector'])

        elif projection_method == 'DEPTH_MARCH':
            # The constrained quad's world normal chooses ONE source-facing face;
            # using per-pixel Incoming for choice duplicated curved silhouettes.
            rot_norm=nodes.new('ShaderNodeVectorRotate')
            rot_norm.rotation_type='EULER_XYZ'
            rot_norm.inputs['Rotation'].default_value=source_rotation.inverted().to_euler()
            links.new(geom.outputs['Normal'],rot_norm.inputs['Vector'])
            n=nodes.new('ShaderNodeSeparateXYZ')
            links.new(rot_norm.outputs['Vector'],n.inputs['Vector'])
            nx,ny,nz=(n.outputs[k] for k in 'XYZ')
            ax,ay,az=(f('ABSOLUTE',v) for v in (nx,ny,nz))
            cx=f('MULTIPLY',f('GREATER_THAN',ax,f('SUBTRACT',ay,1e-5)),f('GREATER_THAN',ax,f('SUBTRACT',az,1e-5)))
            cy=f('MULTIPLY',f('SUBTRACT',1,cx),f('GREATER_THAN',ay,f('SUBTRACT',az,1e-5)))
            cz=f('SUBTRACT',f('SUBTRACT',1,cx),cy)
            sx,sy,sz=(f('SIGN',f('ADD',n,1e-7)) for n in (nx,ny,nz))
            face_idx=f('ADD',f('ADD',f('MULTIPLY',cx,f('LESS_THAN',nx,0)),
                f('MULTIPLY',cy,f('ADD',2,f('LESS_THAN',ny,0)))),
                f('MULTIPLY',cz,f('ADD',4,f('LESS_THAN',nz,0))))
            tile=f('ADD',source_index*6,face_idx)
            columns,rows=atlas_grid(source_count*6,resolution)
            tile_col=f('MODULO',tile,float(columns))
            tile_row=f('FLOOR',f('DIVIDE',tile,float(columns)))
            inset=.5/resolution
            width=1.0-2.0*inset
            
            # UV and depth are affine in ray distance t for any fixed face.
            # Factor their origins/slopes once per shader invocation instead
            # of re-creating vector and atlas projection nodes at each depth
            # sample. This leaves the sampling count and visual algorithm intact.
            x_weight=f('ADD',cy,f('MULTIPLY',cz,sz))
            z_weight=f('MULTIPLY',-1.0,f('MULTIPLY',cx,sx))
            y_weight=f('ADD',cx,cz)
            vz_weight=f('MULTIPLY',-1.0,f('MULTIPLY',cy,sy))
            u_origin=f('ADD',.5,f('ADD',
                f('MULTIPLY',x_weight,p.outputs['X']),
                f('MULTIPLY',z_weight,p.outputs['Z'])))
            u_slope=f('ADD',
                f('MULTIPLY',x_weight,d.outputs['X']),
                f('MULTIPLY',z_weight,d.outputs['Z']))
            v_origin=f('ADD',.5,f('ADD',
                f('MULTIPLY',y_weight,p.outputs['Y']),
                f('MULTIPLY',vz_weight,p.outputs['Z'])))
            v_slope=f('ADD',
                f('MULTIPLY',y_weight,d.outputs['Y']),
                f('MULTIPLY',vz_weight,d.outputs['Z']))

            def projected_uv(t):
                return (mul_add(u_slope,t,u_origin),
                        mul_add(v_slope,t,v_origin))

            atlas_u_origin=f('DIVIDE',f('ADD',tile_col,
                f('ADD',inset,f('MULTIPLY',u_origin,width))),float(columns))
            atlas_v_origin=f('DIVIDE',f('ADD',tile_row,
                f('ADD',inset,f('MULTIPLY',v_origin,width))),float(rows))
            atlas_u_slope=f('MULTIPLY',u_slope,width/float(columns))
            atlas_v_slope=f('MULTIPLY',v_slope,width/float(rows))

            def atlas_uv_at(t):
                pu=mul_add(atlas_u_slope,t,atlas_u_origin)
                pv=mul_add(atlas_v_slope,t,atlas_v_origin)
                out=nodes.new('ShaderNodeCombineXYZ')
                links.new(pu,out.inputs['X'])
                links.new(pv,out.inputs['Y'])
                return out.outputs['Vector']

            pa=f('ADD',f('ADD',f('MULTIPLY',cx,p.outputs['X']),
                             f('MULTIPLY',cy,p.outputs['Y'])),
                       f('MULTIPLY',cz,p.outputs['Z']))
            da=f('ADD',f('ADD',f('MULTIPLY',cx,d.outputs['X']),
                             f('MULTIPLY',cy,d.outputs['Y'])),
                       f('MULTIPLY',cz,d.outputs['Z']))
            sgn=f('ADD',f('ADD',f('MULTIPLY',cx,sx),
                              f('MULTIPLY',cy,sy)),f('MULTIPLY',cz,sz))
            depth_origin=f('SUBTRACT',.5,f('MULTIPLY',sgn,pa))
            depth_slope=f('MULTIPLY',-1.0,f('MULTIPLY',sgn,da))

            def depth_at(t):
                return mul_add(depth_slope,t,depth_origin)

            # First-hit search against orthographic source depth.
            # High-sampling experimental POC, not the optimized original shader.
            span=f('SUBTRACT',leave,enter)
            seen=0.0
            first_t=0.0
            for iteration in range(depth_steps+1):
                t=mul_add(span,float(iteration)/depth_steps,enter)
                uu,vv=projected_uv(t)
                sampler=nodes.new('ShaderNodeTexImage')
                sampler.image=depth_image
                sampler.interpolation='Linear'
                sampler.extension='CLIP'
                sampler.label='Geometric depth %02d' % iteration
                links.new(atlas_uv_at(t),sampler.inputs['Vector'])
                rgb=nodes.new('ShaderNodeSeparateRGB')
                links.new(sampler.outputs['Color'],rgb.inputs['Image'])
                current=depth_at(t)
                reached=f('GREATER_THAN',current,f('SUBTRACT',rgb.outputs['R'],.007))
                inside=f('MULTIPLY',
                         f('MULTIPLY',f('GREATER_THAN',uu,0),f('LESS_THAN',uu,1)),
                         f('MULTIPLY',f('GREATER_THAN',vv,0),f('LESS_THAN',vv,1)))
                # Binary depth occupancy prevents fractional alpha from
                # blending unrelated ray distances into a false surface.
                occupied=f('GREATER_THAN',sampler.outputs['Alpha'],.5)
                candidate=f('MULTIPLY',occupied,f('MULTIPLY',reached,inside))
                if layer_window:
                    # Bound first-hit occupancy by secondary RGBA32 EXR G/B.
                    second_absent=f('LESS_THAN',rgb.outputs['B'],.5)
                    before_exit=f('LESS_THAN',current,
                                  f('ADD',rgb.outputs['G'],.007))
                    interval=f('MAXIMUM',second_absent,before_exit)
                    candidate=f('MULTIPLY',candidate,interval)
                take=f('MULTIPLY',f('SUBTRACT',1.0,seen),candidate)
                first_t=mul_add(take,t,first_t)
                seen=f('ADD',seen,take)
            # Bounded bisection of the earliest occupied coarse interval.
            # BCON26's low texture lookup count is not a quality ceiling.
            if refine_steps:
                dt=f('DIVIDE',span,float(depth_steps))
                low_t=f('MAXIMUM',enter,f('SUBTRACT',first_t,dt))
                high_t=first_t
                for iteration in range(refine_steps):
                    mid_t=f('MULTIPLY',.5,f('ADD',low_t,high_t))
                    um,vm=projected_uv(mid_t)
                    sampler=nodes.new('ShaderNodeTexImage')
                    sampler.image=depth_image
                    sampler.interpolation='Linear'
                    sampler.extension='CLIP'
                    sampler.label='Depth bisection %02d' % iteration
                    links.new(atlas_uv_at(mid_t),sampler.inputs['Vector'])
                    rgb=nodes.new('ShaderNodeSeparateRGB')
                    links.new(sampler.outputs['Color'],rgb.inputs['Image'])
                    current=depth_at(mid_t)
                    reached=f('GREATER_THAN',current,f('SUBTRACT',rgb.outputs['R'],.007))
                    inside=f('MULTIPLY',
                        f('MULTIPLY',f('GREATER_THAN',um,0),f('LESS_THAN',um,1)),
                        f('MULTIPLY',f('GREATER_THAN',vm,0),f('LESS_THAN',vm,1)))
                    occupied=f('GREATER_THAN',sampler.outputs['Alpha'],.5)
                    hit_mid=f('MULTIPLY',occupied,f('MULTIPLY',reached,inside))
                    if layer_window:
                        second_absent=f('LESS_THAN',rgb.outputs['B'],.5)
                        before_exit=f('LESS_THAN',current,
                                      f('ADD',rgb.outputs['G'],.007))
                        interval=f('MAXIMUM',second_absent,before_exit)
                        hit_mid=f('MULTIPLY',hit_mid,interval)
                    miss_mid=f('SUBTRACT',1.0,hit_mid)
                    new_high=f('ADD',f('MULTIPLY',hit_mid,mid_t),
                                     f('MULTIPLY',miss_mid,high_t))
                    low_t=f('ADD',f('MULTIPLY',hit_mid,low_t),
                                  f('MULTIPLY',miss_mid,mid_t))
                    high_t=new_high
                first_t=high_t

            # Opt-in multi-view first-surface consistency check. Default=0
            # preserves the preexisting dominant-view rendering exactly.
            if fusion_steps:
                first_t, _added_textures = correct_multiview_depth(
                    nodes, links, f, mul_add,
                    tuple(p.outputs[axis] for axis in 'XYZ'),
                    tuple(d.outputs[axis] for axis in 'XYZ'),
                    (nx, ny, nz), depth_image, source_index,
                    source_count, resolution, first_t, leave, fusion_steps)
            uu,vv=projected_uv(first_t)
            valid=f('MULTIPLY',valid,seen)
            image_node=nodes.new('ShaderNodeTexImage')
            image_node.image=image
            image_node.interpolation='Linear'
            image_node.extension='CLIP'
            image_node.label='Depth-adjusted color atlas lookup'
            links.new(atlas_uv_at(first_t),image_node.inputs['Vector'])
        else:
            raise ValueError('Unsupported projection method')
        # Captures currently store illuminated EEVEE beauty colors, not separate
        # albedo/PBR channels. Re-lighting through Principled double-darkens.
        # Use unlit emission until semantic PBR capture is implemented.
        emissive = nodes.new('ShaderNodeEmission')
        emissive.label = 'Display captured beauty colors without re-lighting'
        links.new(image_node.outputs['Color'], emissive.inputs['Color'])
        transparent = nodes.new('ShaderNodeBsdfTransparent')
        alpha = f('MULTIPLY', image_node.outputs['Alpha'], valid)
        mixed = nodes.new('ShaderNodeMixShader')
        links.new(alpha, mixed.inputs[0])
        links.new(transparent.outputs['BSDF'], mixed.inputs[1])
        links.new(emissive.outputs['Emission'], mixed.inputs[2])
        output = nodes.new('ShaderNodeOutputMaterial')
        links.new(mixed.outputs[0], output.inputs['Surface'])
        material['simplify_affine_depth'] = projection_method == 'DEPTH_MARCH'
        material['simplify_shared_math_expressions'] = math_graph.cache_hits
        material['simplify_multiview_steps'] = fusion_steps if projection_method == 'DEPTH_MARCH' else 0
        material['simplify_layer_window'] = bool(layer_window and projection_method == 'DEPTH_MARCH')
        material['simplify_mode'] = 'SINGLE_RAYBOX_POC'
        material['simplify_projection_method'] = projection_method
        material['simplify_depth_steps'] = depth_steps if projection_method == 'DEPTH_MARCH' else 0
        material['simplify_refine_steps'] = refine_steps if projection_method == 'DEPTH_MARCH' else 0
        return material
    except Exception:
        bpy.data.materials.remove(material)
        raise


def make_volumetric_proxy(source, frame, image, depth_image, source_index, source_count,
                          resolution, camera, projection_method, depth_steps, refine_steps=0, fusion_steps=0,
                          layer_window=False, p0_angular_kernel='C1',
                          p0_shell_face_policy='LEGACY_SWITCH'):
    """Return a camera-facing single quad with independent capture-frame empty."""
    center, side, rotation = frame
    matrix = Matrix.Translation(center) @ rotation.to_matrix().to_4x4()
    uniform = Matrix.Diagonal((side, side, side, 1.0))
    anchor = None
    mesh = None
    material = None
    proxy = None
    try:
        anchor = bpy.data.objects.new('Simplify_Reference_' + source.name, None)
        source_collection = source.users_collection[0] if source.users_collection else bpy.context.collection
        source_collection.objects.link(anchor)
        anchor.matrix_world = matrix @ uniform
        anchor['simplify_owned_anchor'] = True
        anchor.empty_display_size = 0.05
        anchor.hide_render = True
        anchor.hide_set(True)

        is_orbit = projection_method in {
            'ORBIT', 'ORBIT_XYZ', 'ORBIT_ENVELOPE', 'ORBIT_XYZ_ENVELOPE'}
        is_envelope = projection_method in {
            'ORBIT_ENVELOPE', 'ORBIT_XYZ_ENVELOPE'}
        is_xyz = projection_method in {'ORBIT_XYZ', 'ORBIT_XYZ_ENVELOPE'}
        envelope_side = None
        if is_envelope:
            from .capture import object_frame
            envelope_side = max(object_frame(source)[1], side) * 1.10
        if is_orbit:
            from .orbit import make_orbit_material
            distance = (camera.matrix_world.translation - center).length
            material = make_orbit_material(
                image, center, rotation, source_index, source_count,
                resolution, side, position_image=(
                    depth_image if is_xyz else None),
                camera_distance=distance,
                capture_perspective=camera.data.type == 'PERSP',
                static_envelope=is_envelope,
                envelope_half_extent=(envelope_side * .5 if is_envelope else None),
                angular_kernel=p0_angular_kernel,
                shell_face_policy=p0_shell_face_policy,
                capture_camera_clip_start=camera.data.clip_start)
        elif projection_method == 'VIRTUAL3':
            from .virtual_planes_nodes import make_virtual_planes_material
            material = make_virtual_planes_material(
                image, anchor, rotation, source_index, source_count, resolution)
        else:
            material = make_volumetric_material(image, depth_image, anchor, rotation,
                                                source_index, source_count, resolution,
                                                projection_method, depth_steps, refine_steps,
                                                fusion_steps, layer_window)
        mesh = bpy.data.meshes.new(
            ('Simplify_StaticRayEnvelope_' if is_envelope else
             'Simplify_SinglePlane_') + source.name)
        if is_envelope:
            # Enclose source geometry AND the virtual screen at bake scale.
            # 12 triangles / 6 closed front surfaces, never crossing cards.
            # All surfaces use EXACTLY the same view-ray projection; there
            # is no cube-face sampling, view switch, or TRACK_TO constraint.
            a = envelope_side / (2.0 * side)
            verts = [(-a,-a,-a),(a,-a,-a),(a,a,-a),(-a,a,-a),
                     (-a,-a,a),(a,-a,a),(a,a,a),(-a,a,a)]
            faces = [(3,2,1,0), (4,5,6,7),
                     (0,1,5,4), (2,3,7,6),
                     (3,0,4,7), (1,2,6,5)]
            mesh.from_pydata(verts, [], faces)
        else:
            mesh.from_pydata([(-1, -1, 0), (1, -1, 0),
                              (1, 1, 0), (-1, 1, 0)], [],
                             [(0, 1, 2, 3)])
        mesh.materials.append(material)
        if is_orbit and not is_envelope:
            uv_layer = mesh.uv_layers.new(name='Simplify Orbit Card')
            for polygon in mesh.polygons:
                for loop_idx in polygon.loop_indices:
                    vertex_idx = mesh.loops[loop_idx].vertex_index
                    co = mesh.vertices[vertex_idx].co
                    uv_layer.data[loop_idx].uv = ((co.x + 1.0) * .5,
                                                   (co.y + 1.0) * .5)
        proxy = bpy.data.objects.new('Simplify_' + source.name, mesh)
        source_collection.objects.link(proxy)
        proxy.matrix_world = matrix @ uniform
        if is_envelope:
            # This envelope remains fixed in source space during free orbit.
            # P0 orientation is intrinsic to the shader: no Python tick.
            pass
        elif is_orbit:
            # Scene-camera TRACK_TO conflicts with the user's free VIEW_3D
            # navigation and can expose a quad edge in viewport orbit.
            # Use explicit quaternion alignment from the active viewport,
            # with scene-camera orientation for headless/rendering.
            proxy.rotation_mode = 'QUATERNION'
            proxy.rotation_quaternion = camera.matrix_world.to_quaternion()
        else:
            track = proxy.constraints.new('TRACK_TO')
            track.name = 'Simplify: face bake camera'
            track.target = camera
            track.track_axis = 'TRACK_Z'
            track.up_axis = 'UP_Y'
        proxy['simplify_anchor'] = anchor.name
        proxy['simplify_source'] = source.name
        proxy['simplify_kind'] = (
            'STATIC_ORBIT_ENVELOPE_POC' if is_envelope else
            'SINGLE_ORBIT_POC' if is_orbit else
            'SINGLE_VIRTUAL3_POC' if projection_method == 'VIRTUAL3'
            else 'SINGLE_RAYBOX_POC')
        proxy['simplify_projection_method'] = projection_method
        proxy['simplify_depth_steps'] = depth_steps if projection_method == 'DEPTH_MARCH' else 0
        proxy['simplify_refine_steps'] = refine_steps if projection_method == 'DEPTH_MARCH' else 0
        proxy['simplify_multiview_steps'] = fusion_steps if projection_method == 'DEPTH_MARCH' else 0
        proxy['simplify_layer_window'] = bool(layer_window and projection_method == 'DEPTH_MARCH')
        proxy['simplify_version'] = (
            '0.3.16' if is_envelope else
            '0.3.15' if projection_method == 'ORBIT_XYZ' else
            '0.3.14' if projection_method == 'ORBIT' else
            '0.3.9' if projection_method == 'VIRTUAL3' else '0.3.8')
        if is_orbit and not is_envelope:
            from .view_tracking import ensure_view_tracking
            ensure_view_tracking()
        return proxy
    except Exception:
        if proxy is not None:
            bpy.data.objects.remove(proxy, do_unlink=True)
        if mesh is not None and mesh.users == 0:
            bpy.data.meshes.remove(mesh)
        if material is not None and material.users == 0:
            bpy.data.materials.remove(material)
        if anchor is not None:
            bpy.data.objects.remove(anchor, do_unlink=True)
        raise
