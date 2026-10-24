"""Act 1 / Prologue ground flicker (crawling crack detail at grazing angles): every ground-ish material's Bump strength
fades with camera distance (full within 4 m, 15 % beyond 30 m); render pixel filter 2.0 px (Blender's default is 1.5)
in Dust and Prologue. Materials: those used by DU_Ground, DU_GroundFar, PRO_Bed and the B-roll pond bed / mud flakes.
Re-runnable (GF_ nodes)."""
import bpy
objs = ["DU_Ground", "DU_GroundFar", "PRO_Bed", "BR_PondBed", "BR2_FlakesFG", "BR2_FlakesMid"]
mats = {s.material for n in objs if bpy.data.objects.get(n) for s in bpy.data.objects[n].material_slots if s.material}
done = []
for m in mats:
    nt = m.node_tree; N, L = nt.nodes, nt.links.new
    for n in [n for n in N if n.name.startswith("GF_")]: N.remove(n)
    for b in [n for n in N if n.type == 'BUMP']:
        s0 = b.inputs["Strength"].default_value if not b.inputs["Strength"].is_linked else None
        if s0 is None: continue
        cam = N.new("ShaderNodeCameraData"); cam.name = "GF_cam"
        mr = N.new("ShaderNodeMapRange"); mr.name = "GF_fade"; mr.interpolation_type = 'SMOOTHSTEP'
        L(cam.outputs["View Distance"], mr.inputs["Value"]); mr.inputs["From Min"].default_value = 4.0; mr.inputs["From Max"].default_value = 30.0
        mr.inputs["To Min"].default_value = s0; mr.inputs["To Max"].default_value = s0 * 0.15
        L(mr.outputs["Result"], b.inputs["Strength"]); done.append((m.name, b.name, round(s0, 2)))
    # drop the dead 'Separate Color' nodes left by previous runs
    for n in [n for n in N if n.type == 'SEPARATE_COLOR' and not any(o.is_linked for o in n.outputs)]: N.remove(n)
# the 'glinting crystals' (4 mm Voronoi cells with low roughness) twinkle when they are sub-pixel: keep them close only
for m in mats:
    nt = m.node_tree; N, L = nt.nodes, nt.links.new
    rm = N.get("GL_rmix")
    if not rm: continue
    fac = rm.inputs["Factor"]; src = N["GL_thr"].outputs[0] if N.get("GL_thr") else (fac.links[0].from_socket if fac.links else None)
    if src is None: continue
    cam = N.new("ShaderNodeCameraData"); cam.name = "GF_gcam"
    fd = N.new("ShaderNodeMapRange"); fd.name = "GF_gfade"; fd.interpolation_type = 'SMOOTHSTEP'; L(cam.outputs["View Distance"], fd.inputs["Value"])
    fd.inputs["From Min"].default_value = 1.5; fd.inputs["From Max"].default_value = 3.0; fd.inputs["To Min"].default_value = 1.0; fd.inputs["To Max"].default_value = 0.0
    mul = N.new("ShaderNodeMath"); mul.name = "GF_glintmul"; mul.operation = 'MULTIPLY'; L(src, mul.inputs[0]); L(fd.outputs["Result"], mul.inputs[1]); L(mul.outputs[0], fac)
    done.append((m.name, "glints near only"))
for sn in ("Dust", "Prologue"):
    bpy.data.scenes[sn].render.filter_size = 2.0
print("ground flicker fix:", done)
