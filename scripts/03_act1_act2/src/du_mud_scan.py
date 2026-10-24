"""The Act 1 ground (DU_Mud on DU_Ground / DU_GroundFar) in real scans: Poly Haven photoscans at their true size,
mud_cracked_dry_03 (1.5 m tile) for colour and its normal map for the relief (faded with distance, as in
ground_flicker_fix; the scan's height is wired to the bump node but its strength is 0, since a derivative bump crawls),
and patches of dry_mud_field_001 (3 m, crumbly silt without cracks) mixed in by a large noise so the tile never repeats
visibly. Glints / roughness / haze nodes untouched. Re-runnable."""
import bpy
R_ = "~/Movies/NAIWA_BEYOND"; T = f"{R_}/assets/ph_tex"
def img(p, nonc):
    im = bpy.data.images.load(p, check_existing=True)
    if nonc: im.colorspace_settings.name = 'Non-Color'
    return im
m = bpy.data.materials["DU_Mud"]; nt = m.node_tree; N, L = nt.nodes, nt.links.new
for n in [n for n in N if n.name.startswith("SC_")]: N.remove(n)
base = N["Image Texture"]; vec = N["Vector Math"]                      # Position * 0.667 (1.5 m tile)
base.image = img(f"{T}/mud_cracked_dry_03/diff.jpg", False)
def tex(name, path, nonc, vsock):
    t = N.new("ShaderNodeTexImage"); t.name = name; t.image = img(path, nonc); L(vsock, t.inputs["Vector"]); return t
geo = N["Geometry"]
v2 = N.new("ShaderNodeVectorMath"); v2.name = "SC_v2"; v2.operation = 'SCALE'; v2.inputs["Scale"].default_value = 1 / 3.0; L(geo.outputs["Position"], v2.inputs[0])
disp = tex("SC_disp", f"{T}/mud_cracked_dry_03/disp.jpg", True, vec.outputs[0])
nor = tex("SC_nor", f"{T}/mud_cracked_dry_03/nor.jpg", True, vec.outputs[0])
fdif = tex("SC_fdiff", f"{T}/dry_mud_field_001/diff.jpg", False, v2.outputs[0])
fdis = tex("SC_fdisp", f"{T}/dry_mud_field_001/disp.jpg", True, v2.outputs[0])
mk = N.new("ShaderNodeTexNoise"); mk.name = "SC_masknz"; mk.inputs["Scale"].default_value = 0.11; mk.inputs["Detail"].default_value = 4.0
mk.noise_dimensions = "4D"; L(geo.outputs["Position"], mk.inputs["Vector"]); mk.inputs["W"].default_value = 3.3
mr = N.new("ShaderNodeMapRange"); mr.name = "SC_mask"; L(mk.outputs["Fac"], mr.inputs["Value"])
mr.inputs["From Min"].default_value = 0.5; mr.inputs["From Max"].default_value = 0.64; mr.inputs["To Max"].default_value = 0.85
fmix = N.new("ShaderNodeMix"); fmix.name = "SC_fmix"; fmix.data_type = 'RGBA'; L(mr.outputs[0], fmix.inputs[0])
L(base.outputs["Color"], fmix.inputs[6]); L(fdif.outputs["Color"], fmix.inputs[7])
L(fmix.outputs[2], N["Mix"].inputs[6])                                 # into the existing dark-patch mix
hmix = N.new("ShaderNodeMix"); hmix.name = "SC_hmix"; hmix.data_type = 'FLOAT'; L(mr.outputs[0], hmix.inputs[0])
L(disp.outputs["Color"], hmix.inputs[2]); L(fdis.outputs["Color"], hmix.inputs[3])
bump = N["Bump"]; L(hmix.outputs[0], bump.inputs["Height"]); bump.inputs["Distance"].default_value = 0.008
for l_ in list(bump.inputs["Strength"].links): nt.links.remove(l_)
bump.inputs["Strength"].default_value = 0.0                             # height bump off (derivative bump crawls)
nm = N.new("ShaderNodeNormalMap"); nm.name = "SC_nmap"; L(nor.outputs["Color"], nm.inputs["Color"])
nmul = N.new("ShaderNodeMath"); nmul.name = "SC_nstr"; nmul.operation = 'MULTIPLY'; L(N["GF_fade"].outputs[0], nmul.inputs[0]); nmul.inputs[1].default_value = 0.9
L(nmul.outputs[0], nm.inputs["Strength"]); L(nm.outputs[0], bump.inputs["Normal"])
if N.get("RGB to BW"): N.remove(N["RGB to BW"])
N["Hue/Saturation/Value"].inputs["Saturation"].default_value = 0.92            # into the haze
print("DU_Mud: scanned cracked mud + dry silt patches")
# --- anti-crawl (ground flicker in moving shots): the crack detail fades to a pre-blurred copy of the same scan with
# distance (3 -> 12 m), and the scan normal fades out by ~14 m (AC_nfade replaces GF_fade on SC_nstr)
for n in [n for n in N if n.name.startswith("AC_")]: N.remove(n)
cam = N.new("ShaderNodeCameraData"); cam.name = "AC_cam"
fd = N.new("ShaderNodeMapRange"); fd.name = "AC_fade"; L(cam.outputs["View Distance"], fd.inputs["Value"]); fd.inputs["From Min"].default_value = 3.0; fd.inputs["From Max"].default_value = 12.0
bl1 = N.new("ShaderNodeTexImage"); bl1.name = "AC_blur1"; bl1.image = img(f"{T}/mud_cracked_dry_03/diff_blur.jpg", False); L(vec.outputs[0], bl1.inputs["Vector"])
bl2 = N.new("ShaderNodeTexImage"); bl2.name = "AC_blur2"; bl2.image = img(f"{T}/dry_mud_field_001/diff_blur.jpg", False); L(N["SC_v2"].outputs[0], bl2.inputs["Vector"])
m1 = N.new("ShaderNodeMix"); m1.name = "AC_m1"; m1.data_type = 'RGBA'; L(fd.outputs[0], m1.inputs[0]); L(base.outputs["Color"], m1.inputs[6]); L(bl1.outputs["Color"], m1.inputs[7])
m2 = N.new("ShaderNodeMix"); m2.name = "AC_m2"; m2.data_type = 'RGBA'; L(fd.outputs[0], m2.inputs[0]); L(fdif.outputs["Color"], m2.inputs[6]); L(bl2.outputs["Color"], m2.inputs[7])
L(m1.outputs[2], fmix.inputs[6]); L(m2.outputs[2], fmix.inputs[7])
nf = N.new("ShaderNodeMapRange"); nf.name = "AC_nfade"; L(cam.outputs["View Distance"], nf.inputs["Value"]); nf.inputs["From Min"].default_value = 3.0; nf.inputs["From Max"].default_value = 14.0
nf.inputs["To Min"].default_value = 1.0; nf.inputs["To Max"].default_value = 0.0
L(nf.outputs[0], N["SC_nstr"].inputs[0])
print("DU_Mud: distance fade to blurred scan + normal fade")
