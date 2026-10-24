"""Cloth simulation (run once): the old fishing net (GPT 87 cut-out) dropped over the stranded boat's gunwale, half inside,
half slumped onto the cracked mud. Simulated in a temporary scene against the evaluated hull and pond bed, then frozen into
a mesh BR2_Net in collection BROLL_A1_SIM (broll_v2.py never clears that collection)."""
import bpy, bmesh, math
from mathutils import Vector, Matrix
R_ = "~/Movies/NAIWA_BEYOND"
dust = bpy.data.scenes["Dust"]
simcol = bpy.data.collections.get("BROLL_A1_SIM") or bpy.data.collections.new("BROLL_A1_SIM")
if simcol.name not in [c.name for c in dust.collection.children]:
    dust.collection.children.link(simcol)
for o in list(simcol.objects):
    if o.name.startswith("BR2_Net"):
        bpy.data.objects.remove(o, do_unlink=True)
boat = bpy.data.objects["BR_Boat"]; bed = bpy.data.objects["BR_PondBed"]
tmp = bpy.data.scenes.get("SIM_NET") or bpy.data.scenes.new("SIM_NET")
for o in (boat, bed):
    if o.name not in tmp.collection.objects:
        tmp.collection.objects.link(o)
    if not any(m.type == 'COLLISION' for m in o.modifiers):
        o.modifiers.new("sim_col", 'COLLISION')
    o.collision.thickness_outer = 0.006; o.collision.cloth_friction = 12.0
# the net: its top edge lies along the near gunwale (hull loft formula of broll_act1.hull: L 3.2, B 1.05, sheer 0.12 (2t-1)^2,
# 3 cm planking outward), pinned there; the rest hangs down the hull side and slumps onto the mud
bm_ = boat.matrix_world; bdir = (bm_.to_3x3() @ Vector((1, 0, 0))).normalized(); bside = (bm_.to_3x3() @ Vector((0, 1, 0))).normalized()
L_, B_ = 3.2, 1.05
def gunwale(x):
    t = x / L_ + 0.5; w = B_ / 2 * (math.sin(math.pi * t) ** 0.55); return bm_ @ Vector((x, -(w + 0.035), 0.12 * (2 * t - 1) ** 2 + 0.015))
NX, NY = 60, 40; X0, X1 = -0.95, 0.55; DROP = 1.05
me = bpy.data.meshes.new("BR2_Net"); bm = bmesh.new(); uv = bm.loops.layers.uv.verify(); grid = []
outw = -(bm_.to_3x3() @ Vector((0, 1, 0))).normalized()           # away from the boat, toward the camera side
for j in range(NY + 1):
    row = []
    for i in range(NX + 1):
        x = X0 + (X1 - X0) * i / NX; top = gunwale(x)
        d = DROP * j / NY
        p_ = top + outw * (0.35 * d) + Vector((0, 0, -0.9 * d))             # hangs outward at ~20 deg at first
        row.append(bm.verts.new(p_))
    grid.append(row)
for j in range(NY):
    for i in range(NX):
        f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
        for l, (ii, jj) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
            l[uv].uv = (ii / NX * 1.4, 1 - jj / NY * 1.0)
bm.to_mesh(me); bm.free()
net = bpy.data.objects.new("BR2_Net", me); tmp.collection.objects.link(net)
pin = net.vertex_groups.new(name="pin")
pin.add([j * (NX + 1) + i for j in range(2) for i in range(NX + 1)], 1.0, 'REPLACE')
cl = net.modifiers.new("cloth", 'CLOTH'); s = cl.settings
s.quality = 8; s.mass = 0.08; s.air_damping = 2.0; s.tension_stiffness = 6; s.compression_stiffness = 6
s.shear_stiffness = 1.0; s.bending_stiffness = 0.02
s.vertex_group_mass = "pin"; s.pin_stiffness = 1.0
cs = cl.collision_settings; cs.collision_quality = 4; cs.distance_min = 0.006; cs.use_self_collision = False
cl.point_cache.frame_start = 1; cl.point_cache.frame_end = 90
tmp.frame_start, tmp.frame_end = 1, 90
win = bpy.context.window; prev = win.scene; win.scene = tmp
for f in range(1, 91):
    tmp.frame_set(f)
dg = bpy.context.evaluated_depsgraph_get(); ev = net.evaluated_get(dg)
final = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
final.name = "BR2_NetMesh"
win.scene = prev
res = bpy.data.objects.new("BR2_Net_final", final); simcol.objects.link(res); res.matrix_world = net.matrix_world.copy()
# clean up the temporary set-up
bpy.data.objects.remove(net, do_unlink=True)
for o in (boat, bed):
    for m in [m for m in o.modifiers if m.name == "sim_col"]:
        o.modifiers.remove(m)
    if o.name in tmp.collection.objects:
        tmp.collection.objects.unlink(o)
bpy.data.scenes.remove(tmp)
res.name = "BR2_Net"
sol = res.modifiers.new("thick", 'SOLIDIFY'); sol.thickness = 0.004
# material: the GPT net cut-out (RGBA), double-sided, alpha-clipped knots and cords
m = bpy.data.materials.get("BR2_Net") or bpy.data.materials.new("BR2_Net")
m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f"{R_}/tex/gpt5/87_net.png", check_existing=True)
br = N.new("ShaderNodeBrightContrast"); br.inputs["Bright"].default_value = 0.12; L(t.outputs["Color"], br.inputs["Color"])
L(br.outputs[0], bs.inputs["Base Color"]); L(t.outputs["Alpha"], bs.inputs["Alpha"])          # sun-bleached hemp
bs.inputs["Roughness"].default_value = 0.92
res.data.materials.append(m)
print("net simulated:", len(res.data.vertices), "verts")
