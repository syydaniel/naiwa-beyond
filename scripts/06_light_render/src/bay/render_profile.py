"""Fast-but-clean Cycles profile for the M3 Max (exec'd by render scripts). QUALITY = 'preview' | 'final'.
Metal GPU only, adaptive sampling, GPU OIDN with albedo+normal, light tree, persistent data (BVH kept between frames),
outdoor-tuned bounces, filter glossy against fireflies."""
import bpy
def apply_profile(sc, quality="preview"):
    c = sc.cycles; sc.render.engine = 'CYCLES'; c.device = 'GPU'
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        pr.compute_device_type = 'METAL'; pr.refresh_devices()
        for dv in pr.devices:
            dv.use = (dv.type != 'CPU')
    except Exception as e:
        print("prefs", e)
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.03 if quality == "preview" else 0.012
    c.samples = 64 if quality == "preview" else 384
    c.adaptive_min_samples = 0 if quality == "preview" else 32
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'
    try:
        c.denoising_use_gpu = True
    except Exception:
        pass
    c.use_light_tree = True
    c.max_bounces = 8; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 8
    c.volume_bounces = 8 if quality == 'preview' else 16; c.transparent_max_bounces = 24
    c.blur_glossy = 0.6; c.caustics_reflective = True; c.caustics_refractive = True
    c.volume_step_rate = 1.0 if quality == "final" else 2.0
    c.texture_limit_render = 'OFF'
    sc.render.use_persistent_data = True
    sc.render.film_transparent = False
