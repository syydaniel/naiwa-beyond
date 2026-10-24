"""Scene 'Prologue' (the 24 s opening: a grand dried lake, the stranded boat, the empty village).
Shares the Dust environment, launch set and the opening B-roll sets by linking their collections; own cameras, plates,
compositor copy and frame range 1-560. Re-runnable."""
import bpy
dust = bpy.data.scenes["Dust"]
pro = bpy.data.scenes.get("Prologue") or bpy.data.scenes.new("Prologue")
for cn in ("DUST_ENV", "LAUNCH", "BROLL_A1", "BROLL_A1_V2", "BROLL_A1_SIM", "PH_LIB"):
    c = bpy.data.collections[cn]
    if c.name not in [x.name for x in pro.collection.children]:
        pro.collection.children.link(c)
pro.world = dust.world
pro.frame_start, pro.frame_end = 1, 560
r, d = pro.render, dust.render
r.engine = d.engine; r.resolution_x, r.resolution_y, r.resolution_percentage = d.resolution_x, d.resolution_y, 100
r.fps = d.fps; r.film_transparent = False; r.use_motion_blur = d.use_motion_blur
r.motion_blur_shutter = d.motion_blur_shutter
for k in ("taa_render_samples", "use_shadows", "shadow_ray_count", "shadow_step_count", "volumetric_tile_size",
          "volumetric_samples", "volumetric_start", "volumetric_end", "use_volumetric_shadows", "use_raytracing",
          "ray_tracing_method", "fast_gi_method", "use_fast_gi", "volumetric_light_clamp", "use_bokeh_jittered",
          "bokeh_max_size", "bokeh_threshold", "use_gtao", "gtao_distance"):
    if hasattr(dust.eevee, k):
        try:
            setattr(pro.eevee, k, getattr(dust.eevee, k))
        except Exception as e:
            print("eevee", k, e)
try:
    rt, rd = pro.eevee.ray_tracing_options, dust.eevee.ray_tracing_options
    for k in ("resolution_scale", "trace_max_roughness", "screen_trace_quality", "screen_trace_thickness", "use_denoise"):
        setattr(rt, k, getattr(rd, k))
except Exception as e:
    print("rt", e)
vs, vd = pro.view_settings, dust.view_settings
vs.view_transform, vs.look, vs.exposure, vs.gamma = vd.view_transform, vd.look, vd.exposure, vd.gamma
pro.display_settings.display_device = dust.display_settings.display_device
# compositor: a copy of Dust's, its Render Layers pointed at this scene
cg = bpy.data.node_groups.get("COMP_Prologue")
if cg is None:
    cg = dust.compositing_node_group.copy(); cg.name = "COMP_Prologue"
for n in cg.nodes:
    if n.type == 'R_LAYERS':
        n.scene = pro
pro.compositing_node_group = cg
pro.render.use_compositing = True
cams = bpy.data.collections.get("PRO_CAMS") or bpy.data.collections.new("PRO_CAMS")
if cams.name not in [x.name for x in pro.collection.children]:
    pro.collection.children.link(cams)
print("Prologue scene ready:", [c.name for c in pro.collection.children])
