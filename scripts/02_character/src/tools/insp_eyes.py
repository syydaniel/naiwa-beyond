import bpy
for cn in ("NAIWA","GRANDPA"):
    c=bpy.data.collections.get(cn)
    if not c: continue
    print("==",cn)
    for o in c.all_objects:
        mats=[s.material.name if s.material else None for s in o.material_slots] if hasattr(o,'material_slots') else []
        print(f"  {o.name:28s} {o.type:9s} parent={o.parent.name if o.parent else None}/{o.parent_bone} mats={mats} dims={tuple(round(d,3) for d in o.dimensions)}")
for m in bpy.data.materials:
    if any(k in m.name.lower() for k in ("eye","iris","pupil","cornea","skin","body","belly","naiwa","grand")):
        nt=m.node_tree
        print("MAT",m.name, "users",m.users)
        if nt:
            for n in nt.nodes:
                vals=""
                if n.type=="BSDF_PRINCIPLED":
                    vals={i.name:(tuple(round(x,3) for x in i.default_value) if hasattr(i.default_value,'__len__') else round(i.default_value,3)) for i in n.inputs if not i.is_linked and i.name in ("Base Color","Roughness","IOR","Subsurface Weight","Subsurface Radius","Subsurface Scale","Coat Weight","Coat Roughness","Specular IOR Level","Normal","Transmission Weight","Emission Strength")}
                print("   ",n.type,n.name,n.label,vals, [ (l.from_node.name,l.to_socket.name) for l in nt.links if l.to_node==n])
