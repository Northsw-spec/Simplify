"""Conservative Blender-3.5-era UI. No Blender 4.x extension API required."""

import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty


class SIMPLIFY_PG_settings(bpy.types.PropertyGroup):
    geometry_mode: EnumProperty(
        name='Geometry / Shader',
        description='EEVEE-first experiments: static envelope for timer-free orbit, XYZ for depth-aware reprojection; P0 not yet verified',
        items=[('VIRTUAL3', 'Virtual 3-plane (research)', 'Three alpha-weighted six-view projections; fails visual orbit acceptance'),
               ('ORBIT', 'Orbit P0: one card (experimental)', 'One front-facing physical card, 324 directional captures including exact poles; 4-neighbor roll-aware reprojection; snapping NOT VERIFIED'),
               ('ORBIT_XYZ', 'Orbit XYZ (experimental)', 'Experimental 3D first-hit capture, 128px only; one billboard with continuous fallback; P0 NOT VERIFIED'),
               ('ORBIT_ENVELOPE', 'Static ray envelope (P0 experiment)', 'Closed 6-face raster shell with continuous camera-ray projection; NEVER a plane edge, no viewport timer; geometry fidelity not verified'),
               ('ORBIT_XYZ_ENVELOPE', 'Static ray envelope + XYZ (experimental)', 'Static 6-face shell + 324-view XYZ atlas, 128px tiles, no viewport tracking timer; not yet P0 verified'),
               ('TRIPLANAR', 'Legacy 3 crossed cards (rejected)', 'Rejected for main orbit requirement: visible card intersections and distortion'),
               ('SINGLE', 'Legacy ray/depth experiment', 'Expensive, incomplete ray-box / depth-march comparison')],
        default='SINGLE',
    )
    p0_angular_kernel: EnumProperty(
        name='P0 Angular Kernel',
        description='Opt-in camera-motion experiment. C2 azimuth interpolates with 8 texture nodes but is NOT full-sphere P0 verified',
        items=[
            ('C1','Baseline C1 (4 atlas samples)','Current four-sample atlas interpolation; zero angular weight slope at capture bins'),
            ('BSPLINE_AZ','C2 azimuth spline (8 atlas samples)','Four periodic azimuth taps times two elevation rows; non-stalling weights; experimental and potentially blurrier'),
        ],
        default='C1',
    )
    p0_shell_face_policy: EnumProperty(
        name='P0 Shell Face',
        description='Opt-in face-selection experiment. Backface-only can be clipped or occluded at depth',
        items=[
            ('LEGACY_SWITCH','Baseline shell switch','Choose near or far shell face using existing hard camera-side threshold'),
            ('BACKFACE_ONLY','Backface-only (experimental)','No hard camera-side switch; exit face may be clipped or incorrectly occluded'),
            ('SOFT_SWITCH','Soft switch (experimental)','C1 shell-side transition with analytically compensated two-layer alpha; EEVEE occlusion unverified'),
        ],
        default='LEGACY_SWITCH',
    )
    tile_resolution: EnumProperty(
        name='Tile Resolution',
        description='Per captured view: 6 legacy views or 324 orbit atlas slots (254 distinct renders)',
        items=[('32', '32 px', 'Very fast orbit motion diagnostic; visibly blurry'),
               ('64', '64 px', 'Orbit continuity preview; reduced fidelity'),
               ('128', '128 px', 'XYZ orbit maximum; moderately expensive'),
               ('256', '256 px', 'Balanced'),
               ('512', '512 px', 'Higher texture quality')],
        default='256',
    )
    render_samples: IntProperty(
        name='Eevee Samples',
        description='Samples per EEVEE capture; orbit captures 254 distinct viewpoints',
        default=64, min=8, max=512,
    )
    depth_quality: EnumProperty(
        name='Depth Quality',
        description='Quality-first presets; the BCON26 sampler count is not a limit',
        items=[
            ('PREVIEW', 'Preview (8)', 'Quick preview'),
            ('STANDARD', 'Standard (16)', 'Improved depth accuracy'),
            ('HIGH', 'High (32)', 'Default quality-first tracing'),
            ('ULTRA', 'Ultra (64)', 'Heavy shader, experimental'),
            ('EXTREME', 'Extreme (96)', 'Very large node graph, experimental'),
            ('CUSTOM', 'Custom (4-128)', 'Choose precise depth trace intervals'),
        ],
        default='HIGH',
    )
    depth_refine_steps: IntProperty(
        name='Depth Refinement',
        description='Bisection samples after first ray/depth hit; 0 disables, 3 is default',
        default=3, min=0, max=8,
    )
    multiview_steps: IntProperty(
        name='Experimental 3-View Correction',
        description='Check orthographic XYZ depth consistency after primary ray hit; raises GPU cost',
        default=2, min=0, max=4,
    )
    capture_secondary_depth: BoolProperty(
        name='Capture Hidden Depth (Experimental)',
        description='Store second BVH surface depth in EXR G/B; currently data-only, no visible improvement',
        default=False,
    )
    use_layered_visibility: BoolProperty(
        name='Experimental Depth Interval Guard',
        description="Use second surface G/B to reject hits behind the view's second surface; improved Suzanne and torus fixtures, still experimental",
        default=True,
    )
    warn_thin_features: BoolProperty(
        name='Diagnose Thin Details',
        description='Analyze already captured depth tiles for 1–2 texel wide features; heuristic warning, not a visual test',
        default=True,
    )
    abort_on_thin_risk: BoolProperty(
        name='Protect Thin Details (Abort)',
        description='Cancel impostor generation before hiding any original mesh if thin-feature risk is detected; opt-in fail-safe',
        default=False,
    )
    depth_steps: IntProperty(
        name='Custom Depth Steps',
        description='4-128 march intervals; larger values use more shader resources',
        default=32, min=4, max=128,
    )


class SIMPLIFY_PT_main(bpy.types.Panel):
    bl_label = 'Simplify (Prototype)'
    bl_idname = 'SIMPLIFY_PT_main'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Simplify'

    def draw(self, context):
        layout = self.layout
        settings = context.scene.simplify_settings
        column = layout.column(align=True)
        column.label(text='Capture: 6 faces or 324 orbit views')
        column.prop(settings, 'geometry_mode')
        column.prop(settings, 'tile_resolution')
        column.prop(settings, 'render_samples')
        xyz_mode = settings.geometry_mode in {'ORBIT_XYZ', 'ORBIT_XYZ_ENVELOPE'}
        orbit_mode = settings.geometry_mode in {
            'ORBIT', 'ORBIT_XYZ', 'ORBIT_ENVELOPE', 'ORBIT_XYZ_ENVELOPE'}
        invalid_xyz_resolution = xyz_mode and int(settings.tile_resolution) > 128
        if orbit_mode:
            column.label(text='254 distinct EEVEE captures; 324 atlas slots', icon='INFO')
        if settings.geometry_mode == 'ORBIT_ENVELOPE':
            column.prop(settings, 'p0_angular_kernel')
            if settings.p0_angular_kernel == 'BSPLINE_AZ':
                column.label(text='C2: 8 atlas samples, NOT P0 verified', icon='ERROR')
        if settings.geometry_mode in {'ORBIT_ENVELOPE','ORBIT_XYZ_ENVELOPE'}:
            column.prop(settings, 'p0_shell_face_policy')
            if settings.p0_shell_face_policy == 'BACKFACE_ONLY':
                column.label(text='Backface mode may clip/occlude!', icon='ERROR')
            elif settings.p0_shell_face_policy == 'SOFT_SWITCH':
                column.label(text='Soft shell: alpha/scene depth NOT verified', icon='ERROR')
        if invalid_xyz_resolution:
            column.label(text='XYZ: select 32, 64 or 128 px before Generate', icon='ERROR')
        if settings.geometry_mode == 'SINGLE':
            from .quality import resolve_depth_steps
            column.prop(settings, 'depth_quality')
            if settings.depth_quality == 'CUSTOM':
                column.prop(settings, 'depth_steps')
            steps = resolve_depth_steps(settings.depth_quality, settings.depth_steps)
            from .quality import estimated_total_texture_nodes
            column.prop(settings, 'depth_refine_steps')
            column.prop(settings, 'multiview_steps')
            column.prop(settings, 'capture_secondary_depth')
            column.prop(settings, 'use_layered_visibility')
            column.prop(settings, 'warn_thin_features')
            column.prop(settings, 'abort_on_thin_risk')
            if settings.abort_on_thin_risk:
                column.label(text='Thin detail risk cancels conversion', icon='INFO')
            if settings.use_layered_visibility:
                column.label(text='Experimental: uses two-depth interval', icon='ERROR')
            elif settings.capture_secondary_depth:
                column.label(text='Second depth: stored only, not yet rendered', icon='INFO')
            column.label(text='%d texture nodes for DEPTH_MARCH' %
                         estimated_total_texture_nodes(steps, settings.depth_refine_steps, settings.multiview_steps))
            if steps >= 64:
                column.label(text='High shader/GPU cost: experimental', icon='ERROR')
        column.separator()
        generate_row = column.row()
        generate_row.enabled = not invalid_xyz_resolution
        generate_row.operator('simplify.generate', icon='RENDER_RESULT')
        column.operator('simplify.join', icon='AUTOMERGE_ON')
        column.operator('simplify.restore', icon='LOOP_BACK')
        layout.separator()
        if settings.geometry_mode == 'VIRTUAL3':
            layout.label(text='Virtual3: research, EEVEE NOT verified', icon='ERROR')
            layout.label(text='One sample, no alpha-hole fallback or true depth')
            layout.label(text='Scene camera tracking only; no viewport orbit')
        elif settings.geometry_mode in {'ORBIT','ORBIT_XYZ',
                                        'ORBIT_ENVELOPE','ORBIT_XYZ_ENVELOPE'}:
            layout.label(text='P0: SNAP-FREE ORBIT NOT VERIFIED', icon='ERROR')
            if settings.geometry_mode in {'ORBIT_ENVELOPE','ORBIT_XYZ_ENVELOPE'}:
                layout.label(text='One VIRTUAL camera-facing plane', icon='INFO')
                layout.label(text='Static 6-face raster shell; no visible card edge', icon='INFO')
                layout.label(text='No TRACK_TO or 60 Hz viewport timer', icon='INFO')
            else:
                layout.label(text='One physical camera-facing card', icon='INFO')
                layout.label(text='Timer/msgbus tracking; edge risk on fast orbit', icon='ERROR')
                layout.label(text='P0: full-view orbit NOT VERIFIED', icon='ERROR')
            if settings.geometry_mode in {'ORBIT_XYZ','ORBIT_XYZ_ENVELOPE'}:
                layout.label(text='XYZ tiles: 32-128px allowed; bake costly', icon='ERROR')
                layout.label(text='P0: correspondence STILL UNVERIFIED', icon='ERROR')
            else:
                layout.label(text='Pole/reprojection experiment; image QA pending', icon='ERROR')
        elif settings.geometry_mode == 'SINGLE':
            layout.label(text='Legacy depth path: camera required', icon='INFO')
            layout.label(text='Suzanne orbit still fails fidelity gate', icon='ERROR')
            layout.label(text='Depth POC: not yet final PBR')
        else:
            layout.label(text='Legacy crossed cards: orbit rejected', icon='ERROR')
        layout.label(text='True PBR / displaced billboard not yet verified')
