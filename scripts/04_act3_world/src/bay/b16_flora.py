"""彼岸谷 flora: real botaniq plants placed by the terrain's own data, with an alien palette and scale (strange,
Avatar-like trees that still read as real). Each layer = a carrier object with a Geometry Nodes scatter that reads
BAY_Terrain (Object Info), computes a density field from its attributes (slope, wet, curv, depth) + height + clumping
noise, distributes points, and instances a collection of appended botaniq assets with random scale / yaw.
Layers (hero zone): mangroves at the lagoon edge; giant horsetail groves (x9, Carboniferous Calamites scale) and weeping
willows on wet flats and river banks; ferns + giant bird of paradise along streams; ghost gums, kapok giants, umbrella
acacias on the valley floor; ponytail palms and pencil cactus on lower slopes; basalt boulders on scree; meadow grasses
(blue fescue + copper sedge patches) only near BAY_ShotCam (culled: distance + view cone).
Re-runnable: rebuilds BAY_Flora_* carriers; appended assets are kept in the hidden collection BAY_FLORA_SRC."""
import bpy, math, os
R = "~/Movies/NAIWA_BEYOND"; BQ = "~/polygoniq_asset_packs/botaniq_full/blends/models"
sc = bpy.data.scenes["BAY"]
if bpy.context.window:
    bpy.context.window.scene = sc
SRC = bpy.data.collections.get("BAY_FLORA_SRC") or bpy.data.collections.new("BAY_FLORA_SRC")
if SRC.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(SRC)
FL = bpy.data.collections.get("BAY_FLORA") or bpy.data.collections.new("BAY_FLORA")
if FL.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(FL)
lc = bpy.context.view_layer.layer_collection.children.get(SRC.name)
if lc:
    lc.exclude = False
SRC.hide_render = True; SRC.hide_viewport = True


def assets(group, files):
    """append botaniq objects into a sub-collection of BAY_FLORA_SRC (once) and return it"""
    cn = f"BAY_SRC_{group}"
    c = bpy.data.collections.get(cn)
    if c is None:
        c = bpy.data.collections.new(cn); SRC.children.link(c)
    have = {o.name for o in c.objects}
    for rel in files:
        name = os.path.splitext(os.path.basename(rel))[0]
        if name in have or bpy.data.objects.get(name):
            if name not in have and bpy.data.objects.get(name):
                c.objects.link(bpy.data.objects[name])
            continue
        with bpy.data.libraries.load(f"{BQ}/{rel}", link=False) as (src, dst):
            dst.objects = [n for n in src.objects]
        for o in dst.objects:
            if o is None or o.name in c.objects:
                continue
            c.objects.link(o); o.location = (0, 0, 0)
    keep = {os.path.splitext(os.path.basename(r))[0] for r in files}
    for o in list(c.objects):                                        # drop assets no longer listed for this group
        if o.name not in keep and o.parent is None:
            c.objects.unlink(o)
    return c


GROUPS = {
    "mangrove": ["tropical/bq_Tree_Rhizophora-mangle_A_summer.blend", "tropical/bq_Tree_Rhizophora-mangle_B_summer.blend", "tropical/bq_Tree_Rhizophora-mangle_C_summer.blend"],
    "horsetail": [f"plants/bq_Plant_Equisetum-arvense_{k}_summer.blend" for k in "ABCDEF"],
    "willow": ["deciduous/bq_Tree_Salix-babylonica_A_summer.blend"],
    "fern": [f"plants/bq_Plant_Dryopteris-carthusiana_{k}_spring-summer-autumn.blend" for k in "ABC"],
    "strelitzia": [f"plants/bq_Plant_Strelitzia-nicolai_{k}_spring-summer-autumn.blend" for k in "ABC"],
    "ghostgum": [f"deciduous/bq_Tree_Corymbia-aparrerinja_{k}_summer.blend" for k in "ABC"],
    "kapok": ["deciduous/bq_Tree_Ceiba-pentandra_A_summer.blend", "deciduous/bq_Tree_Ceiba-pentandra_C_summer.blend"],
    "acacia": ["deciduous/bq_Tree_Vachellia-tortilis_A_summer.blend"],
    "ponytail": [f"tropical/bq_Tree_Beaucarnea-recurvata_{k}_summer.blend" for k in "ABC"],
    "euphorbia": [f"succulents/bq_Succulent_Euphorbia-tirucalli_{k}_spring-summer-autumn.blend" for k in "ABCD"],
    "boulder": [f"rocks/bq_Rock_Basalt-Photoscan_{k}_spring-summer-autumn.blend" for k in "ABCD"],
    "grass": ["grass/bq_Grass_Poa-trivialis_A_spring-summer.blend"] + [f"grass/bq_Grass_Carex-pensylvanica_{k}_spring.blend" for k in "ABCD"]
             + ["grass/bq_Grass-Dry_Lolium-perenne_A_spring-summer.blend", "grass/bq_Grass-Dry_Lolium-perenne_D_spring-summer.blend"],
    "sward": [f"grass/bq_Grass-Strands_Lolium-perenne_{k}_spring-summer.blend" for k in "ABC"],
    "swarddry": [f"grass/bq_Grass-Strands-Dry_Lolium-perenne_{k}_spring-summer.blend" for k in "ABC"],
    "weed": ["weed/bq_Weed_Trifolium-repens_A_spring-summer.blend", "weed/bq_Weed_Trifolium-pratense_B_spring-summer.blend",
             "weed/bq_Weed_Taraxacum-officinale_A_spring-summer.blend", "weed/bq_Weed_Taraxacum-officinale_D_spring-summer.blend",
             "weed/bq_Weed_Capsella-bursa-pastoris_A_spring-summer.blend", "weed/bq_Weed_Capsella-bursa-pastoris_B_spring-summer.blend"],
    "moss": [f"mosses-and-lichens/bq_Moss_Rhytidiadelphus-squarrosus_{k}_spring-summer-autumn.blend" for k in "ACEG"]
            + [f"mosses-and-lichens/bq_Moss_Tortula-ruralis_{k}_spring-summer-autumn.blend" for k in "AC"],
    "litter": [f"misc/bq_Leaf_Fagus-sylvatica_{k}_spring-summer-autumn-winter.blend" for k in "ABC"]
              + ["misc/bq_Leaf_Quercus-robur_A_autumn.blend", "misc/bq_Leaf_Quercus-robur_B_autumn.blend",
                 "misc/bq_Twig_Quercus-robur_A_spring-summer-autumn.blend", "misc/bq_Twig_Tilia-europaea_A_spring-summer-autumn.blend",
                 "misc/bq_Twig_Populus-tremuloides_A_spring-summer-autumn.blend", "misc/bq_Twig_Populus-tremuloides_B_spring-summer-autumn.blend"],
    "snag": ["deciduous/bq_Tree_Betula-pendula_A_winter.blend", "deciduous/bq_Tree_Betula-pendula_C_winter.blend",
             "deciduous/bq_Tree_Alnus-glutinosa_A_winter.blend", "deciduous/bq_Tree_Fraxinus-excelsior_B_winter.blend"],
    "bluegrass": ["grass/bq_Grass_Festuca_glauca_A_spring-summer.blend", "grass/bq_Grass_Festuca_glauca_B_spring-summer.blend"],
    "sedge": ["grass/bq_Grass_Carex-testacea_A_spring-summer-autumn.blend", "grass/bq_Grass_Carex-testacea_B_spring-summer-autumn.blend"],
    "pebble": [f"rocks/bq_Rock_Pebble_{k}_spring-summer-autumn.blend" for k in "ABCDE"],
    "stone": [f"rocks/bq_Rock_Basalt_{k}_spring-summer-autumn.blend" for k in "ABCD"],
    "rush": ["grass/bq_Grass_Juncus-acutus_A_spring-summer.blend", "grass/bq_Grass_Juncus-acutus_B_spring-summer.blend"],
}


def existing(rel):
    p = f"{BQ}/{rel}"
    if os.path.exists(p):
        return rel
    d, fn = os.path.split(p); stem = fn.split("_")[1] + "_" + fn.split("_")[2] if fn.count("_") > 2 else fn
    cand = sorted(f for f in os.listdir(d) if f.startswith("_".join(fn.split("_")[:3])))
    return os.path.join(os.path.dirname(rel), cand[0]) if cand else None


srcs = {}
for g, files in GROUPS.items():
    files = list(dict.fromkeys(f for f in (existing(r) for r in files) if f))      # resolved + de-duplicated
    srcs[g] = assets(g, files)
    print("assets", g, [o.name for o in srcs[g].objects])

exec(open(f"{R}/src/bay/flora_lib.py").read())


lay = []
A = lambda h: h.attr
lay.append(build("Mangrove", srcs["mangrove"], D(lambda h: h.mul(h.ramp(h.z(), -0.35, 0.1), h.ramp(h.z(), 1.8, 1.0), h.ramp(h.attr("slope"), 32, 20),
                                                                     h.noise(1 / 50, 1.0, 0.4, 0.55), 0.012)), scale=(1.3, 2.0), seed=11, zoff=-0.15))
lay.append(build("Horsetail", srcs["horsetail"], D(lambda h: h.mul(h.ramp(h.attr("flow"), 2.5, 3.1), h.ramp(h.attr("slope"), 22, 10), h.ramp(h.z(), 0.3, 1.0),
                                                                       h.ramp(h.z(), 90, 50), h.noise(1 / 40, 2.0, 0.42, 0.56), 0.06)), scale=(6.5, 11.0), seed=21, tilt=0.06))
lay.append(build("Willow", srcs["willow"], D(lambda h: h.mul(h.ramp(h.attr("flow"), 2.8, 3.4), h.ramp(h.attr("slope"), 20, 8), h.ramp(h.z(), 0.6, 1.5),
                                                                 h.ramp(h.z(), 70, 35), h.noise(1 / 80, 3.0, 0.45, 0.6), 0.004)), scale=(0.8, 1.2), seed=31))
lay.append(build("Fern", srcs["fern"], D(lambda h: h.mul(h.ramp(h.attr("flow"), 2.0, 2.6), h.ramp(h.attr("slope"), 38, 20), h.ramp(h.z(), 0.8, 1.6),
                                                             h.ramp(h.z(), 160, 110), h.noise(1 / 18, 4.0, 0.42, 0.58), 0.45)), scale=(1.0, 1.8), seed=41, align_normal=True, cull=(220, 0.35)))
lay.append(build("Strelitzia", srcs["strelitzia"], D(lambda h: h.mul(h.ramp(h.attr("flow"), 2.6, 3.2), h.ramp(h.attr("slope"), 24, 12), h.ramp(h.z(), 0.8, 1.5),
                                                                         h.ramp(h.z(), 70, 40), h.noise(1 / 30, 5.0, 0.5, 0.62), 0.03)), scale=(1.4, 2.2), seed=51))
lay.append(build("GhostGum", srcs["ghostgum"], D(lambda h: h.mul(h.ramp(h.attr("slope"), 26, 14), h.ramp(h.z(), 2.0, 5.0), h.ramp(h.z(), 150, 100),
                                                                     h.noise(1 / 130, 6.0, 0.44, 0.58), 0.0035)), scale=(0.8, 1.3), seed=61))
lay.append(build("Kapok", srcs["kapok"], D(lambda h: h.mul(h.ramp(h.attr("slope"), 18, 8), h.ramp(h.z(), 2.0, 5.0), h.ramp(h.z(), 70, 40),
                                                               h.noise(1 / 260, 7.0, 0.58, 0.68), 0.0008)), scale=(0.7, 1.0), seed=71))
lay.append(build("Acacia", srcs["acacia"], D(lambda h: h.mul(h.ramp(h.attr("curv"), 0.02, -0.06), h.ramp(h.attr("slope"), 24, 12), h.ramp(h.z(), 6.0, 12.0),
                                                                 h.ramp(h.z(), 170, 120), h.noise(1 / 180, 8.0, 0.48, 0.6), 0.0015)), scale=(0.8, 1.2), seed=81))
lay.append(build("Ponytail", srcs["ponytail"], D(lambda h: h.mul(h.ramp(h.attr("slope"), 14, 20), h.ramp(h.attr("slope"), 36, 28), h.ramp(h.z(), 10, 20),
                                                                     h.ramp(h.z(), 180, 130), h.noise(1 / 70, 9.0, 0.5, 0.62), 0.006)), scale=(1.2, 2.2), seed=91))
lay.append(build("Euphorbia", srcs["euphorbia"], D(lambda h: h.mul(h.ramp(h.attr("slope"), 12, 18), h.ramp(h.attr("slope"), 34, 26), h.ramp(h.z(), 8, 15),
                                                                       h.ramp(h.z(), 150, 100), h.noise(1 / 55, 10.0, 0.54, 0.66), 0.012)), scale=(1.5, 3.0), seed=101))
lay.append(build("Boulder", srcs["boulder"], D(lambda h: h.mul(h.ramp(h.attr("talus"), 0.1, 0.5), h.noise(1 / 25, 11.0, 0.4, 0.6), 0.025)),
                 scale=(0.5, 2.0), seed=111, align_normal=True, tilt=0.4, zoff=-0.25))
# ---- ground layer: never one even carpet. Two-scale clumping (patches of patches), fresh and dry mixed by a field,
# taller and denser in wet hollows, short and sparse on dry convex ground (grazed / wind-cut), bare gaps between.
lay.append(build("Sward", srcs["sward"], D(lambda h: h.mul(h.ramp(h.attr("slope"), 44, 30), h.ramp(h.z(), 0.6, 1.2),
                                                           h.noise(1 / 6, 31.0, 0.32, 0.5), h.noise(1 / 1.5, 32.0, 0.25, 0.55), 70.0)),
                 scale=(0.7, 1.6), seed=125, align_normal=True, tilt=0.25, cull=(38, 0.45),
                 scale_fn=lambda h: h.add(0.75, h.mul(h.ramp(h.attr("wet"), 0.05, 0.6), 0.6), h.mul(h.ramp(h.attr("curv"), -0.02, 0.04), 0.35))))
lay.append(build("SwardDry", srcs["swarddry"], D(lambda h: h.mul(h.ramp(h.attr("slope"), 44, 30), h.ramp(h.z(), 0.6, 1.2), h.ramp(h.attr("wet"), 0.5, 0.1),
                                                                 h.noise(1 / 9, 33.0, 0.5, 0.68), h.noise(1 / 2, 34.0, 0.3, 0.6), 45.0)),
                 scale=(0.8, 1.5), seed=126, align_normal=True, tilt=0.35, cull=(38, 0.45)))
lay.append(build("Grass", srcs["grass"], D(lambda h: h.mul(h.ramp(h.attr("slope"), 40, 26), h.ramp(h.z(), 0.6, 1.2),
                                                           h.noise(1 / 14, 35.0, 0.45, 0.62), h.noise(1 / 3, 36.0, 0.35, 0.6), 7.0)),
                 scale=(0.5, 1.5), seed=121, align_normal=True, tilt=0.2, cull=(110, 0.45),
                 scale_fn=lambda h: h.add(0.7, h.mul(h.ramp(h.attr("wet"), 0.05, 0.7), 0.7))))
lay.append(build("Weed", srcs["weed"], D(lambda h: h.mul(h.ramp(h.attr("slope"), 30, 15), h.ramp(h.z(), 1.0, 2.0),
                                                         h.noise(1 / 18, 37.0, 0.55, 0.68), h.noise(1 / 2.5, 38.0, 0.4, 0.6), 6.0)),
                 scale=(0.6, 1.3), seed=127, align_normal=True, tilt=0.15, cull=(45, 0.45)))
lay.append(build("Moss", srcs["moss"], D(lambda h: h.mul(h.ramp(h.attr("wet"), 0.25, 0.7), h.ramp(h.z(), 0.5, 1.0),
                                                         h.noise(1 / 7, 39.0, 0.45, 0.62), 9.0)),
                 scale=(0.6, 2.2), seed=128, align_normal=True, tilt=0.1, cull=(60, 0.45), zoff=-0.01))
lay.append(build("BlueGrass", srcs["bluegrass"], D(lambda h: h.mul(h.ramp(h.attr("slope"), 32, 18), h.ramp(h.z(), 1.0, 2.0),
                                                                   h.noise(1 / 30, 12.0, 0.55, 0.68), h.noise(1 / 4, 40.0, 0.4, 0.62), 5.0)),
                 scale=(0.6, 1.6), seed=131, align_normal=True, tilt=0.1, cull=(120, 0.45)))
lay.append(build("Sedge", srcs["sedge"], D(lambda h: h.mul(h.ramp(h.attr("slope"), 32, 18), h.ramp(h.z(), 1.0, 2.0), h.ramp(h.attr("wet"), 0.1, 0.4),
                                                           h.noise(1 / 40, 13.0, 0.58, 0.7), h.noise(1 / 5, 41.0, 0.4, 0.62), 3.0)),
                 scale=(0.5, 1.5), seed=141, align_normal=True, tilt=0.1, cull=(120, 0.45)))
# stones in the turf: many small, few big (power law), in loose clusters, half buried
lay.append(build("Pebble2", srcs["pebble"], D(lambda h: h.mul(h.ramp(h.z(), 0.8, 1.5), h.noise(1 / 10, 42.0, 0.55, 0.7), h.noise(1 / 2, 43.0, 0.45, 0.65), 1.2)),
                 scale=(0.15, 0.6), seed=181, align_normal=True, tilt=0.8, zoff=-0.04, cull=(40, 0.45)))
lay.append(build("Stone2", srcs["stone"], D(lambda h: h.mul(h.ramp(h.z(), 0.8, 1.5), h.noise(1 / 25, 44.0, 0.56, 0.7), h.noise(1 / 4, 45.0, 0.45, 0.65), 0.12)),
                 scale=(0.3, 1.6), seed=191, align_normal=True, tilt=0.6, zoff=-0.12, cull=(140, 0.4)))
lay.append(build("Rush", srcs["rush"], D(lambda h: h.mul(h.ramp(h.attr("flow"), 2.4, 3.0), h.ramp(h.z(), 0.1, 0.4), h.ramp(h.z(), 3.0, 1.5), 5.0)),
                 scale=(0.9, 1.5), seed=151, align_normal=True, tilt=0.12, cull=(150, 0.4)))
lay.append(build("CascadeRock", srcs["boulder"], D(lambda h: h.mul(h.ramp(h.attr("stream"), 0.02, 0.5), h.ramp(h.attr("slope"), 16, 28), h.noise(1 / 4, 50.0, 0.3, 0.55), 0.9)),
                 scale=(0.35, 1.3), seed=158, align_normal=True, tilt=0.5, zoff=-0.15))
lay.append(build("PondRush", srcs["rush"], D(lambda h: h.mul(h.ramp(h.attr("shore"), 0.25, 0.7), h.noise(1 / 3, 48.0, 0.35, 0.6), 9.0)),
                 scale=(0.6, 1.3), seed=155, align_normal=True, tilt=0.15))
lay.append(build("PondSedge", srcs["sedge"], D(lambda h: h.mul(h.ramp(h.attr("shore"), 0.15, 0.5), h.noise(1 / 4, 49.0, 0.45, 0.65), 2.5)),
                 scale=(0.5, 1.1), seed=156, align_normal=True, tilt=0.1))
lay.append(build("Pebble", srcs["pebble"], D(lambda h: h.mul(h.ramp(h.z(), -0.5, -0.1), h.ramp(h.z(), 0.9, 0.3), h.noise(1 / 6, 14.0, 0.35, 0.55), 2.5)),
                 scale=(0.25, 0.9), seed=161, align_normal=True, tilt=0.6, zoff=-0.03, cull=(120, 0.4)))
lay.append(build("Stone", srcs["stone"], D(lambda h: h.mul(h.ramp(h.z(), -0.8, -0.2), h.ramp(h.z(), 1.6, 0.8), h.noise(1 / 12, 15.0, 0.45, 0.6), 0.08)),
                 scale=(0.15, 0.6), seed=171, align_normal=True, tilt=0.5, zoff=-0.08))
# litter and twigs under the canopy (distance to the tree instances), dead snags among the living trees
lay.append(build("Litter", srcs["litter"], D(lambda h: h.mul(h.near_trees(("GhostGum", "Acacia", "Kapok", "Willow", "Mangrove"), 9.0, 2.0),
                                                             h.noise(1 / 3, 46.0, 0.35, 0.6), 18.0)),
                 scale=(0.7, 1.4), seed=201, align_normal=True, tilt=0.5, zoff=0.005, cull=(35, 0.45)))
lay.append(build("Snag", srcs["snag"], D(lambda h: h.mul(h.ramp(h.attr("slope"), 26, 14), h.ramp(h.z(), 2.0, 5.0), h.ramp(h.z(), 150, 100),
                                                         h.noise(1 / 160, 47.0, 0.5, 0.62), 0.0006)),
                 scale=(0.6, 1.1), seed=211, tilt=0.12))
print("flora layers:", [o.name for o in lay])
bpy.ops.wm.save_mainfile()
