"""Lookdev for Naiwa + Grandpa (film file): eyes that live, skin with real surface detail.
- rig: lid bones in Euler mode (their drivers write rotation_euler), parallel gaze (each eye tracks its own target,
  offset from eyes_look by the eye spacing), eye swing clamped
- eye shader: parallax iris under a clear cornea, radial fibres, collarette, limbal ring, animatable pupil (object prop 'pupil')
- skin: shared node group NW_SkinDetail (pores, grain, mottling, freckles, crease tint, sheen fuzz, deeper SSS;
  age -> wrinkles + age spots; olive hands/feet -> tubercles; object props 'dust', 'wet', 'wetline' for scene states)
Textures use Generated (orco) coordinates so they stick to the skin while the rig deforms. Re-runnable."""
import bpy, math
from mathutils import Vector

RIGS = {"Naiwa_Rig": dict(body="Naiwa_Body", lids=("Naiwa_Lid.L", "Naiwa_Lid.R"), eyes=("Naiwa_Eye.L", "Naiwa_Eye.R"),
                          skin="Naiwa_Skin", eye_mat="Naiwa_Eye", age=0.0),
        "Grandpa_Rig": dict(body="Grandpa_Body", lids=("Grandpa_Lid", "Grandpa_Lid.001"), eyes=("Grandpa_Eye", "Grandpa_Eye.001"),
                            skin="Grandpa_Skin", eye_mat="Naiwa_Eye.001", age=1.0)}


# ------------------------------------------------------------------ tiny node DSL
class NB:
    def __init__(self, nt):
        self.nt = nt; self.x = -1600; self.y = 0

    def node(self, t, **kw):
        n = self.nt.nodes.new(t); n.location = (self.x, self.y); self.y -= 170
        if self.y < -2600:
            self.y = 0; self.x += 220
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        else:
            sock.default_value = v

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.put(n.inputs[0], a); self.put(n.inputs[1], b); self.put(n.inputs[2], c)
        return n.outputs[0]

    def vm(self, op, a, b=None, s=None):
        n = self.node("ShaderNodeVectorMath", operation=op)
        self.put(n.inputs[0], a); self.put(n.inputs[1], b)
        if s is not None:
            self.put(n.inputs["Scale"], s)
        return n.outputs[1] if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else n.outputs[0]

    def smooth(self, v, lo, hi, tlo=0.0, thi=1.0):
        n = self.node("ShaderNodeMapRange", interpolation_type='SMOOTHSTEP', clamp=True)
        self.put(n.inputs["Value"], v); self.put(n.inputs["From Min"], lo); self.put(n.inputs["From Max"], hi)
        self.put(n.inputs["To Min"], tlo); self.put(n.inputs["To Max"], thi)
        return n.outputs[0]

    def mix(self, fac, a, b, blend='MIX'):
        n = self.node("ShaderNodeMix", data_type='RGBA', blend_type=blend, clamp_result=True)
        self.put(n.inputs[0], fac); self.put(n.inputs[6], a); self.put(n.inputs[7], b)
        return n.outputs[2]

    def mixf(self, fac, a, b):
        n = self.node("ShaderNodeMix", data_type='FLOAT')
        self.put(n.inputs[0], fac); self.put(n.inputs[2], a); self.put(n.inputs[3], b)
        return n.outputs[0]

    def sep(self, v):
        n = self.node("ShaderNodeSeparateXYZ"); self.put(n.inputs[0], v); return n.outputs

    def comb(self, x, y, z):
        n = self.node("ShaderNodeCombineXYZ"); self.put(n.inputs[0], x); self.put(n.inputs[1], y); self.put(n.inputs[2], z)
        return n.outputs[0]

    def noise(self, v, scale, detail=2.0, rough=0.5, dist=0.0):
        n = self.node("ShaderNodeTexNoise", noise_dimensions='3D')
        self.put(n.inputs["Vector"], v); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough; n.inputs["Distortion"].default_value = dist
        return n.outputs["Fac"]

    def voronoi(self, v, scale, feature='F1', rnd=1.0):
        n = self.node("ShaderNodeTexVoronoi", voronoi_dimensions='3D', feature=feature)
        self.put(n.inputs["Vector"], v); n.inputs["Scale"].default_value = scale
        if "Randomness" in n.inputs:
            n.inputs["Randomness"].default_value = rnd
        return n

    def attr(self, name, kind='OBJECT'):
        return self.node("ShaderNodeAttribute", attribute_type=kind, attribute_name=name)


# ------------------------------------------------------------------ skin detail group
def build_skin_group():
    ng = bpy.data.node_groups.get("NW_SkinDetail")       # rebuild in place: materials keep their group nodes
    if ng:
        ng.nodes.clear(); ng.interface.clear()
    else:
        ng = bpy.data.node_groups.new("NW_SkinDetail", "ShaderNodeTree")
    I = ng.interface
    for nm, t, d in (("Color", "NodeSocketColor", (0.8, 0.5, 0.1, 1)), ("Roughness", "NodeSocketFloat", 0.47),
                     ("SSS", "NodeSocketFloat", 0.05), ("Belly", "NodeSocketFloat", 0.0), ("Olive", "NodeSocketFloat", 0.0),
                     ("Age", "NodeSocketFloat", 0.0)):
        s = I.new_socket(nm, in_out='INPUT', socket_type=t); s.default_value = d
    for nm, t in (("Color", "NodeSocketColor"), ("Roughness", "NodeSocketFloat"), ("SSS", "NodeSocketFloat"),
                  ("Normal", "NodeSocketVector"), ("Sheen", "NodeSocketFloat"), ("Coat", "NodeSocketFloat"),
                  ("CoatRough", "NodeSocketFloat")):
        I.new_socket(nm, in_out='OUTPUT', socket_type=t)
    b = NB(ng)
    gi = b.node("NodeGroupInput"); go = b.node("NodeGroupOutput"); go.location = (2600, 0)
    C, Rg, SSS, Belly, Olive, Age = (gi.outputs[k] for k in ("Color", "Roughness", "SSS", "Belly", "Olive", "Age"))
    # object-level state (custom props; missing -> 0)
    dims = b.attr("orco_dims").outputs["Vector"]
    dust = b.attr("dust").outputs["Fac"]; wet = b.attr("wet").outputs["Fac"]; wline = b.attr("wetline").outputs["Fac"]
    tc = b.node("ShaderNodeTexCoord")
    P = b.vm("MULTIPLY", tc.outputs["Generated"], dims)                     # metres, rest-pose (sticks to skin)
    geo = b.node("ShaderNodeNewGeometry")
    cam = b.node("ShaderNodeCameraData")
    # detail fades with distance (keeps wide shots calm: no sub-pixel sparkle)
    fade = b.smooth(cam.outputs["View Distance"], 2.0, 9.0, 1.0, 0.25)
    notbelly = b.math("SUBTRACT", 1.0, Belly)
    skinmask = b.math("SUBTRACT", 1.0, Olive, clamp=True)

    # --- height field
    pv = b.voronoi(P, 1 / 0.0019)                                           # pores ~1.9 mm
    pore = b.math("POWER", b.smooth(pv.outputs["Distance"], 0.0, 0.38, 1.0, 0.0), 2.0)
    grain = b.math("SUBTRACT", b.noise(P, 1 / 0.0007, 1.0), 0.5)             # micro grain
    und = b.math("SUBTRACT", b.noise(P, 1 / 0.03, 3.0, 0.55), 0.5)           # soft undulation, breaks the CG-perfect sheen
    Pq = b.vm("MULTIPLY", P, (1.0, 1.0, 2.6))                                 # squash: lines run mostly across the body
    wv = b.voronoi(Pq, 1 / 0.0045, 'DISTANCE_TO_EDGE')                        # fine crossing lines (Grandpa)
    wr = b.smooth(wv.outputs["Distance"], 0.0, 0.035, 1.0, 0.0)
    wr2 = b.math("MULTIPLY", wr, b.smooth(b.noise(P, 1 / 0.04, 2.0), 0.48, 0.70))
    tv = b.voronoi(P, 1 / 0.0034)                                            # tubercles on hands/feet
    tub = b.smooth(tv.outputs["Distance"], 0.0, 0.48, 1.0, 0.0)
    h = b.math("MULTIPLY", pore, b.math("MULTIPLY_ADD", notbelly, -0.45, -0.35))            # pores sink (fewer on the belly)
    h = b.math("MULTIPLY_ADD", grain, 0.22, h)
    h = b.math("MULTIPLY_ADD", und, 1.6, h)
    h = b.math("MULTIPLY_ADD", b.math("MULTIPLY", wr2, Age), -0.45, h)
    h = b.math("MULTIPLY_ADD", b.math("MULTIPLY", tub, Olive), 0.9, h)
    bump = b.node("ShaderNodeBump")
    b.put(bump.inputs["Height"], h); b.put(bump.inputs["Strength"], b.math("MULTIPLY", fade, 0.55))
    bump.inputs["Distance"].default_value = 0.0006

    # --- colour
    mot = b.noise(P, 1 / 0.085, 2.0, 0.5)
    mot2 = b.noise(P, 1 / 0.022, 2.0, 0.5)
    m = b.math("ADD", b.math("SUBTRACT", mot, 0.5), b.math("MULTIPLY", b.math("SUBTRACT", mot2, 0.5), 0.5))
    mamt = b.math("MULTIPLY", b.math("MULTIPLY_ADD", notbelly, 0.6, 0.4), 1.0)
    col = b.mix(b.math("MULTIPLY", b.smooth(m, -0.25, 0.0, 0.18, 0.0), mamt), C, (0.80, 0.30, 0.02, 1), 'MIX')     # deeper orange patches
    col = b.mix(b.math("MULTIPLY", b.smooth(m, 0.0, 0.25, 0.0, 0.14), mamt), col, (1.0, 0.70, 0.18, 1), 'MIX')     # lighter, warmer patches
    # freckles: sparse 4 mm dots on the dorsal skin, more + bigger with age
    fv = b.voronoi(P, 1 / 0.004)
    frk = b.math("MULTIPLY", b.math("GREATER_THAN", b.sep(fv.outputs["Color"])[0], b.math("MULTIPLY_ADD", Age, -0.07, 0.978)),
                 b.smooth(fv.outputs["Distance"], 0.12, 0.34, 1.0, 0.0))
    frk = b.math("MULTIPLY", frk, b.math("MULTIPLY", notbelly, skinmask))
    col = b.mix(b.math("MULTIPLY", frk, b.math("MULTIPLY_ADD", Age, 0.12, 0.16)), col, (0.50, 0.22, 0.03, 1), 'MIX')
    av = b.voronoi(P, 1 / 0.022)                                                                 # age spots
    asp = b.math("MULTIPLY", b.math("GREATER_THAN", b.sep(av.outputs["Color"])[1], 0.86),
                 b.smooth(b.math("ADD", av.outputs["Distance"], b.math("MULTIPLY", b.math("SUBTRACT", mot2, 0.5), 0.5)), 0.15, 0.45, 1.0, 0.0))
    asp = b.math("MULTIPLY", b.math("MULTIPLY", asp, Age), b.math("MULTIPLY", notbelly, skinmask))
    col = b.mix(b.math("MULTIPLY", asp, 0.22), col, (0.40, 0.21, 0.06, 1), 'MIX')
    # creases: AO -> warm, slightly darker, rougher (blood-rich folds read as real skin)
    ao = b.node("ShaderNodeAmbientOcclusion", samples=8)
    ao.inputs["Distance"].default_value = 0.05
    cav = b.math("SUBTRACT", 1.0, ao.outputs["AO"], clamp=True)
    cavw = b.math("MULTIPLY", b.smooth(cav, 0.08, 0.6), 0.6)
    col = b.mix(cavw, col, b.mix(0.5, col, (0.55, 0.18, 0.06, 1), 'MULTIPLY'), 'MIX')
    # pores and wrinkle lines a touch darker
    col = b.mix(b.math("MULTIPLY", b.math("ADD", b.math("MULTIPLY", pore, 0.08), b.math("MULTIPLY", wr2, b.math("MULTIPLY", Age, 0.22))), fade),
                col, b.mix(1.0, col, (0.6, 0.45, 0.35, 1), 'MULTIPLY'), 'MIX')
    # dust: feet and shins, creases, upward faces
    z_m = b.sep(P)[2]
    up = b.sep(geo.outputs["Normal"])[2]
    dn = b.noise(P, 1 / 0.04, 3.0, 0.6)
    dmask = b.math("ADD", b.smooth(z_m, 0.04, 0.32, 1.0, 0.0), b.math("MULTIPLY", cav, 0.6))
    dmask = b.math("ADD", dmask, b.math("MULTIPLY", b.smooth(up, 0.55, 0.95), 0.35))
    dmask = b.math("MULTIPLY", b.math("MULTIPLY", dmask, b.smooth(dn, 0.35, 0.62)), dust, clamp=True)
    col = b.mix(b.math("MULTIPLY", dmask, 0.75), col, (0.47, 0.37, 0.27, 1), 'MIX')
    # wet below the waterline (world z): darker, saturated; droplets above
    wz = b.sep(geo.outputs["Position"])[2]
    below = b.math("LESS_THAN", wz, wline)
    wmask = b.math("MULTIPLY", wet, b.math("MAXIMUM", below, b.math("MULTIPLY", b.smooth(b.math("SUBTRACT", wz, wline), 0.0, 0.10, 1.0, 0.0), 0.6)))
    col = b.mix(b.math("MULTIPLY", wmask, 0.55), col, b.mix(1.0, col, (0.62, 0.55, 0.45, 1), 'MULTIPLY'), 'MIX')
    dv = b.voronoi(P, 1 / 0.006)
    drop = b.math("MULTIPLY", b.math("GREATER_THAN", b.sep(dv.outputs["Color"])[2], 0.78), b.smooth(dv.outputs["Distance"], 0.16, 0.30, 1.0, 0.0))
    drop = b.math("MULTIPLY", drop, b.math("MULTIPLY", wet, b.math("SUBTRACT", 1.0, below)))
    bump2 = b.node("ShaderNodeBump")
    b.put(bump2.inputs["Height"], drop); bump2.inputs["Strength"].default_value = 0.6; bump2.inputs["Distance"].default_value = 0.002
    b.put(bump2.inputs["Normal"], bump.outputs["Normal"])

    # --- roughness / sss / sheen / coat
    r = b.math("MULTIPLY_ADD", m, 0.06, Rg)
    r = b.math("MULTIPLY_ADD", pore, 0.03, r)
    r = b.math("MULTIPLY_ADD", Age, 0.07, r)
    r = b.math("MULTIPLY_ADD", cav, 0.06, r)
    r = b.mixf(dmask, r, 0.88)
    r = b.mixf(b.math("MAXIMUM", wmask, drop), r, 0.14)
    r = b.math("MAXIMUM", r, 0.08)
    sss = b.math("MULTIPLY", b.math("ADD", SSS, b.math("MULTIPLY_ADD", Age, -0.05, 0.13)), b.math("MULTIPLY_ADD", Olive, -0.6, 1.0))
    sss = b.mixf(dmask, sss, 0.0)
    sheen = b.math("MULTIPLY_ADD", Age, 0.10, 0.16)
    sheen = b.mixf(dmask, sheen, 0.45)
    sheen = b.mixf(wmask, sheen, 0.0)
    coat = b.mixf(b.math("MAXIMUM", wmask, drop), 0.035, 0.55)
    coat = b.mixf(dmask, coat, 0.0)
    crough = b.mixf(b.math("MAXIMUM", wmask, drop), 0.38, 0.06)
    for k, v in (("Color", col), ("Roughness", r), ("SSS", sss), ("Normal", bump2.outputs["Normal"]), ("Sheen", sheen),
                 ("Coat", coat), ("CoatRough", crough)):
        ng.links.new(v, go.inputs[k])
    # drop helper nodes that ended up unused
    for n in [n for n in ng.nodes if n.type not in ('GROUP_INPUT', 'GROUP_OUTPUT') and not any(o.is_linked for o in n.outputs)]:
        ng.nodes.remove(n)
    return ng


def hook_skin(mat_name, age):
    m = bpy.data.materials[mat_name]; nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    old = [n for n in nt.nodes if n.type == 'GROUP']
    # the original colour / roughness / SSS networks (named nodes from the character build)
    src = {"Base Color": nt.nodes["Mix.001"].outputs[2], "Roughness": nt.nodes["Math.001"].outputs[0],
           "Subsurface Weight": nt.nodes["Math.003"].outputs[0]}
    for n in old:
        nt.nodes.remove(n)
    g = nt.nodes.new("ShaderNodeGroup"); g.node_tree = bpy.data.node_groups["NW_SkinDetail"]; g.location = (bs.location.x - 300, bs.location.y - 500)
    nt.links.new(src["Base Color"], g.inputs["Color"]); nt.links.new(src["Roughness"], g.inputs["Roughness"])
    nt.links.new(src["Subsurface Weight"], g.inputs["SSS"]); g.inputs["Age"].default_value = age
    attrs = {n.attribute_name: n for n in nt.nodes if n.type == "ATTRIBUTE"}
    nt.links.new(attrs["belly"].outputs["Fac"], g.inputs["Belly"]); nt.links.new(attrs["olive"].outputs["Fac"], g.inputs["Olive"])
    for a, k in (("Color", "Base Color"), ("Roughness", "Roughness"), ("SSS", "Subsurface Weight"), ("Normal", "Normal"),
                 ("Sheen", "Sheen Weight"), ("Coat", "Coat Weight"), ("CoatRough", "Coat Roughness")):
        nt.links.new(g.outputs[a], bs.inputs[k])
    bs.inputs["Sheen Roughness"].default_value = 0.42
    bs.inputs["Sheen Tint"].default_value = (1.0, 0.86, 0.68, 1.0)
    bs.inputs["Subsurface Radius"].default_value = (1.0, 0.42, 0.18)
    bs.inputs["Subsurface Scale"].default_value = 0.010
    if "subsurface_method" in bs.bl_rna.properties:
        bs.subsurface_method = 'RANDOM_WALK'


# ------------------------------------------------------------------ eye shader
def build_eye(mat_name, iris_a, iris_b, iris_c, limbus, age=0.0):
    m = bpy.data.materials[mat_name]; nt = m.node_tree
    nt.nodes.clear()
    b = NB(nt)
    out = b.node("ShaderNodeOutputMaterial"); out.location = (1400, 0)
    bs = b.node("ShaderNodeBsdfPrincipled"); bs.location = (1100, 0)
    nt.links.new(bs.outputs[0], out.inputs[0])
    tc = b.node("ShaderNodeTexCoord")
    Pn = b.vm("NORMALIZE", tc.outputs["Object"])
    geo = b.node("ShaderNodeNewGeometry")
    vt = b.node("ShaderNodeVectorTransform", vector_type='VECTOR', convert_from='WORLD', convert_to='OBJECT')
    nt.links.new(geo.outputs["Incoming"], vt.inputs[0])
    Iv = b.vm("NORMALIZE", vt.outputs[0])
    pz = b.sep(Pn)[2]; iz = b.sep(Iv)[2]
    Z0 = 0.60                                                            # iris plane under the cornea
    t = b.math("DIVIDE", b.math("SUBTRACT", pz, Z0), b.math("MAXIMUM", iz, 0.25))
    t = b.math("MINIMUM", b.math("MAXIMUM", t, 0.0), 0.45)
    Q = b.vm("SUBTRACT", Pn, b.vm("SCALE", Iv, s=t))                     # where the view ray meets the iris (parallax depth)
    q = b.sep(Q)
    r = b.vm("LENGTH", b.comb(q[0], q[1], 0.0))
    pup = b.attr("pupil").outputs["Fac"]
    rp = b.math("MULTIPLY_ADD", pup, 0.15, 0.43)                          # pupil radius (dilates with prop 'pupil')
    # polar fibre coordinates (seam-free): (cos a, sin a) * K, r
    rr = b.math("MAXIMUM", r, 1e-4)
    cx = b.math("DIVIDE", q[0], rr); cy = b.math("DIVIDE", q[1], rr)
    fib = b.noise(b.comb(b.math("MULTIPLY", cx, 26.0), b.math("MULTIPLY", cy, 26.0), b.math("MULTIPLY", r, 3.0)), 1.0, 4.0, 0.62)
    fib2 = b.noise(b.comb(b.math("MULTIPLY", cx, 60.0), b.math("MULTIPLY", cy, 60.0), b.math("MULTIPLY", r, 5.0)), 1.0, 2.0, 0.5)
    crypt = b.voronoi(b.comb(b.math("MULTIPLY", cx, 7.0), b.math("MULTIPLY", cy, 7.0), b.math("MULTIPLY", r, 9.0)), 1.0)
    # radial position within the iris 0 (pupil edge) .. 1 (limbus)
    RL = 0.88
    u = b.math("DIVIDE", b.math("SUBTRACT", r, rp), b.math("SUBTRACT", RL, rp), clamp=True)
    base = b.mix(b.smooth(u, 0.05, 0.55), iris_a, iris_b)                 # bright collarette -> mid green
    base = b.mix(b.smooth(u, 0.55, 1.0), base, iris_c)
    base = b.mix(b.math("MULTIPLY", b.math("SUBTRACT", fib, 0.5), 1.4), base, b.mix(1.0, base, (0.55, 0.62, 0.45, 1), 'MULTIPLY'), 'MIX')
    base = b.mix(b.math("MULTIPLY", b.smooth(fib2, 0.55, 0.75), 0.35), base, (min(1, iris_a[0] * 1.5), min(1, iris_a[1] * 1.3), iris_a[2], 1))
    base = b.mix(b.math("MULTIPLY", b.smooth(crypt.outputs["Distance"], 0.0, 0.25, 1.0, 0.0), 0.45), base, b.mix(1.0, base, (0.35, 0.4, 0.3, 1), 'MULTIPLY'))
    # golden flecks near the pupil (frog eyes)
    fl = b.voronoi(b.comb(b.math("MULTIPLY", cx, 14.0), b.math("MULTIPLY", cy, 14.0), b.math("MULTIPLY", r, 18.0)), 1.0)
    flm = b.math("MULTIPLY", b.math("MULTIPLY", b.math("GREATER_THAN", b.sep(fl.outputs["Color"])[0], 0.72),
                                     b.smooth(fl.outputs["Distance"], 0.12, 0.28, 1.0, 0.0)), b.smooth(u, 0.1, 0.45, 1.0, 0.0))
    base = b.mix(b.math("MULTIPLY", flm, 0.55), base, (0.72, 0.62, 0.18, 1))
    # limbal ring
    lim = b.math("MULTIPLY", b.smooth(r, RL - 0.07, RL), b.smooth(r, RL + 0.02, RL + 0.10, 1.0, 0.0))
    base = b.mix(b.math("MULTIPLY", lim, 0.6), base, limbus)
    if age > 0:                                                           # arcus: a pale ring at the limbus with age
        arc = b.math("MULTIPLY", b.smooth(r, RL - 0.05, RL - 0.01), b.smooth(r, RL + 0.0, RL + 0.05, 1.0, 0.0))
        base = b.mix(b.math("MULTIPLY", arc, 0.35 * age), base, (0.55, 0.58, 0.5, 1))
    # outside the iris: dark olive eyeball (as designed)
    outside = b.smooth(r, RL + 0.03, RL + 0.10)
    behind = b.math("LESS_THAN", pz, 0.0)
    base = b.mix(b.math("MAXIMUM", outside, behind), base, (0.075, 0.19, 0.045, 1))
    # pupil: soft-edged black with a faint deep-green reflex
    pm = b.smooth(r, rp, b.math("ADD", rp, 0.025), 1.0, 0.0)
    pm = b.math("MULTIPLY", pm, b.math("SUBTRACT", 1.0, behind))
    base = b.mix(pm, base, (0.004, 0.006, 0.004, 1))
    nt.links.new(base, bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.38
    bs.inputs["Specular IOR Level"].default_value = 0.2
    bs.inputs["Coat Weight"].default_value = 1.0
    bs.inputs["Coat Roughness"].default_value = 0.012
    bs.inputs["Coat IOR"].default_value = 1.376
    bs.inputs["Coat Tint"].default_value = (1, 1, 1, 1)
    bs.inputs["Subsurface Weight"].default_value = 0.0
    return m


# ------------------------------------------------------------------ apply
build_skin_group()
for rn, d in RIGS.items():
    r = bpy.data.objects[rn]
    # lids: their drivers write rotation_euler
    for s in ("L", "R"):
        r.pose.bones[f"lid.{s}"].rotation_mode = 'XYZ'
    # gaze: each eye tracks its own target; swing clamped to what an eye in a socket can do
    for s in ("L", "R"):
        pb = r.pose.bones[f"eye.{s}"]
        dt = next(c for c in pb.constraints if c.type == 'DAMPED_TRACK')
        # conjugate (parallel) gaze: each eye aims at its own target, offset from eyes_look by exactly the eye spacing
        # (converging both eyes on a point 0.6 m away crosses them by ~18 deg and reads as cross-eyed)
        dt.subtarget = f"eye_target.{s}"; dt.head_tail = 0.0
        act = r.animation_data.action if r.animation_data else None          # eye targets must not be keyed
        if act:
            for layer in act.layers:
                for strip in layer.strips:
                    for cb in strip.channelbags:
                        for fc in [fc for fc in cb.fcurves if f'"eye_target.{s}"' in fc.data_path]:
                            cb.fcurves.remove(fc)
        tb = r.data.bones[f"eye_target.{s}"]; eb = r.data.bones[f"eye.{s}"]; lb = r.data.bones["eyes_look"]
        want = lb.head_local + (eb.head_local - (r.data.bones["eye.L"].head_local + r.data.bones["eye.R"].head_local) / 2)
        delta_arm = want - tb.head_local                                  # armature space
        r.pose.bones[f"eye_target.{s}"].location = tb.matrix_local.to_3x3().inverted() @ delta_arm
        lr = pb.constraints.get("EyeLimit") or pb.constraints.new('LIMIT_ROTATION'); lr.name = "EyeLimit"
        lr.owner_space = 'LOCAL'
        lr.use_limit_x = lr.use_limit_z = True; lr.use_limit_y = False
        lr.min_x, lr.max_x = math.radians(-46), math.radians(28)      # eyes look down further than up
        lr.min_z, lr.max_z = math.radians(-55), math.radians(55)
        if hasattr(lr, "use_legacy_behavior"):
            lr.use_legacy_behavior = False
    # skin: lids share the body material of their own character
    for ln in d["lids"]:
        bpy.data.objects[ln].material_slots[0].material = bpy.data.materials[d["skin"]]
    hook_skin(d["skin"], d["age"])
    # rest-space size of each skin object's texture space, in metres (for Generated coords)
    for on in (d["body"],) + d["lids"]:
        o = bpy.data.objects[on]; me = o.data
        ws = o.matrix_world.to_scale()
        o["orco_dims"] = [2 * me.texspace_size[i] * ws[i] for i in range(3)]
        for k in ("dust", "wet", "wetline"):
            if k not in o.keys():
                o[k] = 0.0
    for en in d["eyes"]:
        o = bpy.data.objects[en]
        if "pupil" not in o.keys():
            o["pupil"] = 0.0

build_eye("Naiwa_Eye", iris_a=(0.55, 0.82, 0.30, 1), iris_b=(0.34, 0.66, 0.20, 1), iris_c=(0.22, 0.50, 0.13, 1), limbus=(0.06, 0.16, 0.04, 1))
build_eye("Naiwa_Eye.001", iris_a=(0.48, 0.66, 0.28, 1), iris_b=(0.30, 0.52, 0.17, 1), iris_c=(0.19, 0.38, 0.11, 1), limbus=(0.05, 0.12, 0.04, 1), age=1.0)

# eyes collection for catchlight linking
ec = bpy.data.collections.get("EYES") or bpy.data.collections.new("EYES")
for d in RIGS.values():
    for en in d["eyes"]:
        o = bpy.data.objects[en]
        if o.name not in ec.objects:
            ec.objects.link(o)
print("lookdev v2 applied")
