# b_build deletes every object whose name starts with "Naiwa"; protect the appended A version (".001" names)
import bpy
SCR = "~/naiwa_model_work"
colA = bpy.data.collections.get("Naiwa_A_表格版")
keep = {}
if colA:
    for o in colA.objects:
        keep[o.name] = o.name
        o.name = "KEEP_" + o.name
src = open(f"{SCR}/b_build.py").read()
colB = bpy.data.collections.get("Naiwa_B_建议版")
if colB:
    colB.name = "Naiwa"
exec(compile(src, "b_build.py", "exec"), {"__name__": "__main__"})
if colA:
    for o in list(colA.objects):
        if o.name.startswith("KEEP_"):
            o.name = keep[o.name[5:]] if o.name[5:] in keep else o.name[5:]
