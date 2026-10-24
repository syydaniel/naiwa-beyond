"""ResolveFX Deflicker on the shots of the moon, in compositions that persist. A composition built only through the API can
render black and does not survive a restart of Resolve.
So the same recipe as the photo wall (credits_wall.py): build it in the item's own composition, write it to a .comp file,
import that file as a new composition and make it the active one; the API-built one stays behind, unused (Resolve will not
delete the active composition). Then the project is saved.
    exec(open("~/Movies/NAIWA_BEYOND/src/resolve/build_timeline_v2.py").read())
    exec(open("~/Movies/NAIWA_BEYOND/src/resolve/deflicker_v2.py").read()); result = deflicker(DEFLICKER[:10])"""
DFDIR = f"{R}/resolve/deflicker_v2"; os.makedirs(DFDIR, exist_ok=True)


def _has_df(c):
    return c is not None and c.FindTool("Deflicker1") is not None


def deflicker(ids=None, save=True):
    tl = _tl(); T0 = tl.GetStartFrame(); out = {}
    for i in tl.GetItemListInTrack("video", 1):
        if i.GetType() != "video": continue
        k = key_of(i.GetStart() - T0)
        if k not in (ids or DEFLICKER): continue
        nms = list(i.GetFusionCompNameList() or [])
        if any(nm.startswith("deflicker_") for nm in nms):
            out[k] = "had"; continue
        comp = i.GetFusionCompByIndex(1) if nms else i.AddFusionComp()
        if not _has_df(comp):
            comp.Lock(); mi = comp.FindToolByID("MediaIn"); mo = comp.FindToolByID("MediaOut")
            df = comp.AddTool("ofx.com.blackmagicdesign.resolvefx.Deflicker", -32768, -32768); df.SetAttrs({"TOOLS_Name": "Deflicker1"})
            df.ConnectInput("Source", mi); mo.ConnectInput("Input", df); comp.Unlock()
        path = f"{DFDIR}/deflicker_{k}.comp"; ok_e = bool(i.ExportFusionComp(path, 1)); ok_i = bool(i.ImportFusionComp(path))
        nms = list(i.GetFusionCompNameList() or []); new = [nm for nm in nms if nm.startswith("deflicker_")] or nms[-1:]
        ok_l = bool(new and i.LoadFusionCompByName(new[-1]))
        out[k] = dict(exp=ok_e, imp=ok_i, load=ok_l, comps=list(i.GetFusionCompNameList() or []), df=_has_df(i.GetFusionCompByName(new[-1]) if new else None))
    if save:
        out["_saved"] = bool(resolve.GetProjectManager().SaveProject())
    return out
