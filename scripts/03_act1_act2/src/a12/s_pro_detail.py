"""Prologue detail pass, a PRE script for src/a12/render_pro.py (in memory only, the work copy is not saved). Without it
P1 (the aerial over the dried lotus fields) reads as a flat diorama: nothing moves but the camera, the haze is uniform.
 - cloud shadows: a shadow-only noise layer 350 m up drifting with the wind, soft-edged by the sun's 2.5 deg disc
   (all three shots, so the light stays continuous);
 - P1 only: a ground-hugging dust layer whose sheets stream across the plain (volume, densest at the ground) and
   three dust devils (twisting columns 60-110 m tall) wandering over the fields;
 - P1 only: EEVEE volumetrics out to 1200 m (the plain is 150-700 m from the lens);
 - everywhere: one LOD per village scan; P3: wind in the doorway (curtains, chimes); P2 / P3: blowing sand at
   ground level.
env PD_CLOUD, PD_DUST, PD_DEVIL, PD_SAND (gains), PD_NOCLOUD / PD_NODUST / PD_NODEVIL / PD_NOSAND = 1 to switch a part
off."""
import bpy, math, os
from mathutils import Vector
pro = bpy.data.scenes["Prologue"]
G = lambda k, d: float(os.environ.get(k, d))
P1_END = 240                                                   # P1 + handle


def fcurves_of(idb):
    ad = idb.animation_data; out = []
    if ad and ad.action:
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    return out


def time_value(nt, name, speed=1.0):
    """a Value node = scene seconds x speed (a driver, so it renders right on any frame)"""
    v = nt.nodes.new("ShaderNodeValue"); v.name = name
    fc = v.outputs[0].driver_add("default_value"); fc.driver.type = 'SCRIPTED'; fc.driver.expression = f"frame / 24.0 * {speed}"
    return v.outputs[0]


def link_obj(o):
    c = bpy.data.collections.get("PRO_DETAIL") or bpy.data.collections.new("PRO_DETAIL")
    if c.name not in [x.name for x in pro.collection.children]:
        pro.collection.children.link(c)
    c.objects.link(o)


def box_mesh(name, sx, sy, sz):
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    bm.to_mesh(me); bm.free(); return me


def only_p1(o):
    o.hide_render = False; o.keyframe_insert("hide_render", frame=1)
    o.hide_render = True; o.keyframe_insert("hide_render", frame=P1_END + 1)
    for fc in fcurves_of(o):
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT'


# ---------------------------------------------------------------- cloud shadows
if os.environ.get("PD_NOCLOUD") != "1":
    me = bpy.data.meshes.new("PRO_CloudShadow")
    me.from_pydata([(-2500, -2500, 0), (2500, -2500, 0), (2500, 2500, 0), (-2500, 2500, 0)], [], [(0, 1, 2, 3)])
    cs = bpy.data.objects.new("PRO_CloudShadow", me); cs.location = (0, 150, 350); link_obj(cs)
    for a in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
        setattr(cs, a, False)
    cs.visible_shadow = True
    m = bpy.data.materials.new("PRO_CloudShadowM"); m.surface_render_method = 'DITHERED'
    try:
        m.use_transparent_shadow = True
    except Exception:
        pass
    nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    co = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); L(co.outputs["Object"], mp.inputs["Vector"])
    t = time_value(nt, "PD_T", 6.0)                                        # 6 m/s
    off = N.new("ShaderNodeCombineXYZ"); L(t, off.inputs["X"]); L(t, off.inputs["Y"])   # drifts NE (toward the storm's lee)
    neg = N.new("ShaderNodeVectorMath"); neg.operation = 'SCALE'; L(off.outputs[0], neg.inputs[0]); neg.inputs["Scale"].default_value = -0.7
    L(neg.outputs[0], mp.inputs["Location"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.0035 * 1.0; nz.inputs["Detail"].default_value = 5.0
    nz.inputs["Roughness"].default_value = 0.55; L(mp.outputs[0], nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); L(nz.outputs["Fac"], mr.inputs["Value"])
    mr.inputs["From Min"].default_value = 0.52; mr.inputs["From Max"].default_value = 0.62; mr.interpolation_type = 'SMOOTHSTEP'
    gain = N.new("ShaderNodeMath"); gain.operation = 'MULTIPLY'; L(mr.outputs[0], gain.inputs[0]); gain.inputs[1].default_value = G("PD_CLOUD", "0.85")
    tr = N.new("ShaderNodeBsdfTransparent"); df = N.new("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = (0, 0, 0, 1)
    mx = N.new("ShaderNodeMixShader"); L(gain.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(df.outputs[0], mx.inputs[2])
    L(mx.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])
    me.materials.append(m)

# ---------------------------------------------------------------- P1: drifting dust sheets over the plain
if os.environ.get("PD_NODUST") != "1":
    dl = bpy.data.objects.new("PRO_DustLayer", box_mesh("PRO_DustLayer", 1500, 1500, 36)); dl.location = (-40, 260, 17); link_obj(dl)
    m = bpy.data.materials.new("PRO_DustLayerM"); nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    co = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); L(co.outputs["Object"], sp.inputs[0])
    t = time_value(nt, "PD_T", 1.0)
    cx = N.new("ShaderNodeCombineXYZ")                                     # streams along +x at 9 m/s, stretched with the wind
    def mm(op, a, b):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b)):
            (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else L(x, n.inputs[i]))
        return n.outputs[0]
    L(mm('MULTIPLY', mm('SUBTRACT', sp.outputs["X"], mm('MULTIPLY', t, 9.0)), 0.006), cx.inputs["X"])
    L(mm('MULTIPLY', sp.outputs["Y"], 0.016), cx.inputs["Y"]); L(mm('MULTIPLY', sp.outputs["Z"], 0.05), cx.inputs["Z"])
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = '4D'; nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 6.0
    nz.inputs["Roughness"].default_value = 0.62; L(cx.outputs[0], nz.inputs["Vector"]); L(mm('MULTIPLY', t, 0.05), nz.inputs["W"])
    mr = N.new("ShaderNodeMapRange"); L(nz.outputs["Fac"], mr.inputs["Value"]); mr.inputs["From Min"].default_value = 0.46; mr.inputs["From Max"].default_value = 0.72
    hz = N.new("ShaderNodeMapRange"); L(sp.outputs["Z"], hz.inputs["Value"])                  # object z: -18 (ground) .. +18
    hz.inputs["From Min"].default_value = -18.0; hz.inputs["From Max"].default_value = 4.0; hz.inputs["To Min"].default_value = 1.0; hz.inputs["To Max"].default_value = 0.0
    dens = mm('MULTIPLY', mm('MULTIPLY', mr.outputs[0], mm('POWER', hz.outputs[0], 1.6)), G("PD_DUST", "0.012"))
    pv = N.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (0.86, 0.66, 0.44, 1); pv.inputs["Anisotropy"].default_value = 0.45
    L(dens, pv.inputs["Density"]); L(pv.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Volume"])
    dl.data.materials.append(m); dl.visible_shadow = False; only_p1(dl)

# ---------------------------------------------------------------- P1: dust devils wandering over the fields
if os.environ.get("PD_NODEVIL") != "1":
    DEVILS = [((-70, 150), 6.0, 95.0, 0.0), ((70, 230), 4.5, 70.0, 1.7), ((-190, 330), 8.0, 115.0, 3.1)]
    for i, ((x, y), r, h, ph) in enumerate(DEVILS):
        o = bpy.data.objects.new(f"PRO_DustDevil{i}", box_mesh(f"PRO_DustDevil{i}", r * 7, r * 7, h)); link_obj(o)
        for f, dx, dy in ((1, 0, 0), (P1_END, 22 + 6 * i, 9 - 5 * i)):                # wander ~25 m over the shot
            o.location = (x + dx, y + dy, h / 2); o.keyframe_insert("location", frame=f)
        m = bpy.data.materials.new(f"PRO_DustDevilM{i}"); nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
        def mm(op, a, b=None):
            n = N.new("ShaderNodeMath"); n.operation = op
            for j, xx in enumerate((a, b)):
                if xx is None:
                    continue
                (n.inputs[j].__setattr__("default_value", xx) if isinstance(xx, (int, float)) else L(xx, n.inputs[j]))
            return n.outputs[0]
        co = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); L(co.outputs["Object"], sp.inputs[0])
        t = time_value(nt, "PD_T", 1.0)
        zn = mm('ADD', mm('DIVIDE', sp.outputs["Z"], h), 0.5)                               # 0 at the ground .. 1 at the top
        lean = mm('MULTIPLY', mm('POWER', zn, 1.5), r * 2.2)                                # the column leans downwind
        sway = mm('MULTIPLY', mm('SINE', mm('ADD', mm('MULTIPLY', zn, 4.0), mm('ADD', mm('MULTIPLY', t, 0.9), ph))), r * 0.8)
        X = mm('SUBTRACT', mm('SUBTRACT', sp.outputs["X"], lean), sway); Y = sp.outputs["Y"]
        rad = mm('SQRT', mm('ADD', mm('MULTIPLY', X, X), mm('MULTIPLY', Y, Y)))
        width = mm('ADD', r * 0.55, mm('MULTIPLY', zn, r * 1.6))                             # funnel: wider at the top
        core = mm('EXPONENT', mm('MULTIPLY', mm('POWER', mm('DIVIDE', rad, width), 2.0), -1.0))
        ang = mm('ARCTAN2', Y, X)
        cz = N.new("ShaderNodeCombineXYZ")                                                 # swirl: rotating angle bands
        L(mm('MULTIPLY', mm('SUBTRACT', ang, mm('MULTIPLY', t, 3.2)), 1.2), cz.inputs["X"])
        L(mm('MULTIPLY', zn, 7.0), cz.inputs["Y"]); L(mm('MULTIPLY', mm('DIVIDE', rad, width), 1.5), cz.inputs["Z"])
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.4; nz.inputs["Detail"].default_value = 5.0; L(cz.outputs[0], nz.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); L(nz.outputs["Fac"], mr.inputs["Value"]); mr.inputs["From Min"].default_value = 0.38; mr.inputs["From Max"].default_value = 0.7
        topfade = mm('SUBTRACT', 1.0, mm('POWER', zn, 2.5)); base = mm('MINIMUM', 1.0, mm('MULTIPLY', zn, 12.0))
        dens = mm('MULTIPLY', mm('MULTIPLY', mm('MULTIPLY', core, mr.outputs[0]), mm('MULTIPLY', topfade, base)), G("PD_DEVIL", "0.16"))
        pv = N.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (0.88, 0.7, 0.48, 1); pv.inputs["Anisotropy"].default_value = 0.35
        L(dens, pv.inputs["Density"]); L(pv.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Volume"])
        o.data.materials.append(m); o.visible_shadow = False; only_p1(o)

# ---------------------------------------------------------------- everywhere: one LOD per asset
# the village scans sit with all four LODs visible on top of each other (126 of 128 LOD1-3 copies render):
# keep LOD0 only (no interpenetrating duplicates, a quarter of the geometry)
_lod = 0
for o in bpy.data.objects:
    if any(t in o.name for t in ("_LOD1", "_LOD2", "_LOD3")) and not o.hide_render:
        o.hide_render = True; _lod += 1

# ---------------------------------------------------------------- P3: wind in the doorway (curtains, chimes)
WIND_T = lambda f: f / 24.0
for cn in ("BR3_CurtainL.003", "BR3_CurtainR.002"):
    o = bpy.data.objects.get(cn)
    if o is None:
        continue
    for md in o.modifiers:
        if md.type == 'CLOTH':
            md.show_render = False; md.show_viewport = False        # its cache does not cover the Prologue's frames
    vg = o.vertex_groups.get("PD_hang") or o.vertex_groups.new(name="PD_hang")
    zs = [(o.matrix_world @ v.co).z for v in o.data.vertices]; ztop, zbot = max(zs), min(zs)
    for v in o.data.vertices:                                       # pinned at the rod, free at the hem
        z = (o.matrix_world @ v.co).z; w = ((ztop - z) / max(1e-6, ztop - zbot)) ** 1.4
        vg.add([v.index], w, 'REPLACE')
    tex = bpy.data.textures.get("PD_CurtainWind") or bpy.data.textures.new("PD_CurtainWind", 'CLOUDS')
    tex.noise_scale = 0.35; tex.noise_depth = 2
    dsp = o.modifiers.new("PD_wind", 'DISPLACE'); dsp.texture = tex; dsp.texture_coords = 'GLOBAL'; dsp.direction = 'NORMAL'
    dsp.vertex_group = "PD_hang"; dsp.strength = 0.14; dsp.mid_level = 0.5
    em = bpy.data.objects.get("PD_WindEmpty") or bpy.data.objects.new("PD_WindEmpty", None)
    if em.name not in pro.collection.objects:
        pro.collection.objects.link(em)
    dsp.texture_coords = 'OBJECT'; dsp.texture_coords_object = em
    # the empty drifts with the wind: the noise blows through the cloth
    for f, x in ((1, 0.0), (584, 584 / 24.0 * 1.6)):
        em.location = (x, 0.3 * x, 0); em.keyframe_insert("location", frame=f)
    for fc in fcurves_of(em):
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
    first = next((i for i, m in enumerate(o.modifiers) if m.type in ('SOLIDIFY', 'SUBSURF')), None)   # on the thin sheet:
    if first is not None:                                                                            # before thickness
        o.modifiers.move(o.modifiers.find("PD_wind"), first)                                         # and smoothing
CHIMES = [bpy.data.objects.get(f"BR_ChimeRod{i}") for i in range(5)]
CH0 = {o.name: (o.matrix_world.copy(), max((o.matrix_world @ v.co).z for v in o.data.vertices)) for o in CHIMES if o}


def _pro_wind(scn, *_):
    if scn.name not in ("Prologue", "Dust"):                          # the same village opens Act 1 (CAM_A1_huts)
        return
    t = WIND_T(scn.frame_current)
    from mathutils import Matrix
    for i, o in enumerate(CHIMES):
        if o is None:
            continue
        M0, ztop = CH0[o.name]; piv = M0.translation.copy(); piv.z = ztop
        a = math.radians(5.0 * math.sin(t * (2.1 + 0.37 * i) + i * 1.3) + 2.0 * math.sin(t * 5.3 + i))
        b = math.radians(3.0 * math.sin(t * (1.7 + 0.29 * i) + i * 0.7))
        R = Matrix.Translation(piv) @ Matrix.Rotation(a, 4, 'X') @ Matrix.Rotation(b, 4, 'Y') @ Matrix.Translation(-piv)
        o.matrix_world = R @ M0


bpy.app.handlers.frame_change_pre[:] = [h for h in bpy.app.handlers.frame_change_pre if getattr(h, "__name__", "") != "_pro_wind"]
bpy.app.handlers.frame_change_pre.append(_pro_wind)

# ---------------------------------------------------------------- P2 / P3: blowing sand at ground level
if os.environ.get("PD_NOSAND") != "1":
    for nm, ctr, size, f0, f1 in (("PRO_SandP2", None, (60, 60, 2.4), 217, 408), ("PRO_SandP3", None, (40, 40, 2.4), 385, 584)):
        cam = bpy.data.objects["CAM_P2" if nm.endswith("P2") else "CAM_P3"]; pro.frame_set((f0 + f1) // 2)
        cp = cam.matrix_world.translation; fwd = (cam.matrix_world.to_3x3() @ Vector((0, 0, -1))); fwd.z = 0; fwd.normalize()
        o = bpy.data.objects.new(nm, box_mesh(nm, *size)); link_obj(o)
        o.location = (cp.x + fwd.x * 18, cp.y + fwd.y * 18, size[2] / 2 - 0.05)
        m = bpy.data.materials.new(nm + "M"); nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
        def mm(op, a, b=None):
            n = N.new("ShaderNodeMath"); n.operation = op
            for j, xx in enumerate((a, b)):
                if xx is None:
                    continue
                (n.inputs[j].__setattr__("default_value", xx) if isinstance(xx, (int, float)) else L(xx, n.inputs[j]))
            return n.outputs[0]
        co = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); L(co.outputs["Object"], sp.inputs[0])
        t = time_value(nt, "PD_T", 1.0)
        cz = N.new("ShaderNodeCombineXYZ")                                  # streams along +x at 3 m/s, long and low
        L(mm('MULTIPLY', mm('SUBTRACT', sp.outputs["X"], mm('MULTIPLY', t, 3.0)), 0.35), cz.inputs["X"])
        L(mm('MULTIPLY', sp.outputs["Y"], 1.6), cz.inputs["Y"]); L(mm('MULTIPLY', sp.outputs["Z"], 2.0), cz.inputs["Z"])
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 6.0
        nz.inputs["Roughness"].default_value = 0.6; L(cz.outputs[0], nz.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); L(nz.outputs["Fac"], mr.inputs["Value"]); mr.inputs["From Min"].default_value = 0.5; mr.inputs["From Max"].default_value = 0.75
        hz = N.new("ShaderNodeMapRange"); L(sp.outputs["Z"], hz.inputs["Value"])
        hz.inputs["From Min"].default_value = -size[2] / 2; hz.inputs["From Max"].default_value = size[2] / 2
        hz.inputs["To Min"].default_value = 1.0; hz.inputs["To Max"].default_value = 0.0
        dens = mm('MULTIPLY', mm('MULTIPLY', mr.outputs[0], mm('POWER', hz.outputs[0], 2.0)), G("PD_SAND", "0.35"))
        pv = N.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (0.82, 0.62, 0.42, 1); pv.inputs["Anisotropy"].default_value = 0.5
        L(dens, pv.inputs["Density"]); L(pv.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Volume"])
        o.data.materials.append(m); o.visible_shadow = False
        o.hide_render = True; o.keyframe_insert("hide_render", frame=1); o.keyframe_insert("hide_render", frame=f1 + 1)
        o.hide_render = False; o.keyframe_insert("hide_render", frame=f0)
        for fc in fcurves_of(o):
            for k in fc.keyframe_points:
                k.interpolation = 'CONSTANT'
print("s_pro_detail: hid", _lod, "LOD1-3 duplicates; P3 curtains flutter, chimes swing; P2/P3 blowing sand")

# ---------------------------------------------------------------- P1: volumetrics reach the plain
def _pro_volume_range(scn, *_):
    if scn.name != "Prologue":
        return
    far = scn.frame_current <= P1_END
    vs, ve = (3.0, 1200.0) if far else (0.2, 250.0)
    ee = scn.eevee
    if abs(ee.volumetric_start - vs) > 1e-3:
        ee.volumetric_start = vs
    if abs(ee.volumetric_end - ve) > 1e-3:
        ee.volumetric_end = ve


bpy.app.handlers.frame_change_pre[:] = [h for h in bpy.app.handlers.frame_change_pre if getattr(h, "__name__", "") != "_pro_volume_range"]
bpy.app.handlers.frame_change_pre.append(_pro_volume_range)
print("s_pro_detail: cloud shadows, P1 dust sheets + 3 dust devils, P1 volumes to 1200 m")
