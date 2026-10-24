"""Actor toolkit for the rigged characters (Naiwa, Grandpa) on the film's global timeline. exec after b_common."""
import bpy, math, json
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler

FPS = 24
BAR_F = 80            # 72 BPM: one bar = 3.333 s = 80 frames


def bar(b, beat=0.0):
    return int(round(1 + b * BAR_F + beat * BAR_F / 4))


def fcurves_of(action):
    out = []
    try:
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    except AttributeError:
        out = list(action.fcurves)
    return out


DRIVEN = ("lid.L", "lid.R")     # rotation_euler is driven by the blink props: never touch their rotation mode


class Actor:
    def __init__(self, rig, mouth):
        self.rig = bpy.data.objects[rig]; self.pb = self.rig.pose.bones; self.arm = self.rig.data
        self.mouth = bpy.data.objects[mouth]
        # palm normals must be measured in the design pose: mute the action and the pose while measuring
        ad = self.rig.animation_data; act = ad.action if ad else None
        saved = {p.name: (p.location.copy(), p.rotation_quaternion.copy()) for p in self.pb}
        if ad: ad.action = None
        for p in self.pb:
            if p.name in DRIVEN:
                continue
            p.location = (0, 0, 0); p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = (1, 0, 0, 0)
        self.upd()
        self.palm_local = {"R": self._hand_n0("R"), "L": self._hand_n0("L")}
        for p in self.pb:
            p.location, p.rotation_quaternion = saved[p.name]
        if ad: ad.action = act
        self.upd()
        self._torso_profile()

    # ---------------------------------------------------------------- body clearance (no hands inside the belly)
    def _torso_profile(self, dz=0.02, dth=15):
        """max torso radius per (height, angle) in character space, from the rest mesh (spine/hips/head verts only)"""
        body = next(o for o in self.rig.children if o.type == 'MESH' and o.name.endswith("_Body"))
        names = {g.index: g.name for g in body.vertex_groups}
        rw = self.rig.matrix_world.to_3x3().normalized(); T = self.rig.matrix_world.translation
        inv = rw.inverted(); prof = {}
        for v in body.data.vertices:
            best = max(v.groups, key=lambda g: g.weight, default=None)
            if not best or not names[best.group].startswith(("spine", "hips", "head")):
                continue
            c = inv @ (body.matrix_world @ v.co - T)
            k = (int(c.z / dz), int((math.degrees(math.atan2(c.y, c.x)) % 360) / dth))
            r = math.hypot(c.x, c.y)
            if r > prof.get(k, 0.0):
                prof[k] = r
        self._prof, self._pdz, self._pdth = prof, dz, dth

    def torso_radius(self, z, theta_deg):
        kz = int(z / self._pdz); kt = int((theta_deg % 360) / self._pdth); n = 360 // self._pdth
        return max(self._prof.get((kz + i, (kt + j) % n), 0.0) for i in (-1, 0, 1) for j in (-1, 0, 1))

    def clear_body(self, world_point, clearance=0.07):
        """push a world point radially out of this character's torso (character space), keeping its height"""
        rw = self.rig.matrix_world.to_3x3().normalized(); T = self.rig.matrix_world.translation
        c = rw.inverted() @ (Vector(world_point) - T)
        r = math.hypot(c.x, c.y)
        R = self.torso_radius(c.z, math.degrees(math.atan2(c.y, c.x))) + clearance
        if r < R and r > 1e-6:
            c.x, c.y = c.x * R / r, c.y * R / r
        return T + rw @ c

    # ---------------------------------------------------------------- basics
    def upd(self):
        bpy.context.view_layer.update()

    def clear(self, keep_rest=None):
        for idb in (self.rig, self.mouth.data.shape_keys):
            if idb and idb.animation_data:
                idb.animation_data.action = None
        for p in self.pb:
            if p.name in DRIVEN:
                continue
            p.location = (0, 0, 0); p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = (1, 0, 0, 0)
        for kb in self.mouth.data.shape_keys.key_blocks[1:]:
            kb.value = 0.0
        if keep_rest:
            keep_rest(self)
        self.upd()

    def clear_range(self, f0, f1):
        for idb in (self.rig, self.mouth.data.shape_keys):
            ad = idb.animation_data if idb else None
            if not ad or not ad.action:
                continue
            for fc in fcurves_of(ad.action):
                for k in reversed(list(fc.keyframe_points)):
                    if f0 - 0.5 <= k.co[0] <= f1 + 0.5:
                        fc.keyframe_points.remove(k)

    def place(self, f, loc, yaw=0.0):
        self.rig.location = loc; self.rig.rotation_mode = 'XYZ'; self.rig.rotation_euler = (0, 0, math.radians(yaw))
        self.rig.keyframe_insert("location", frame=f); self.rig.keyframe_insert("rotation_euler", frame=f)

    def world(self, bone, tail=False):
        self.upd(); p = self.pb[bone]
        return self.rig.matrix_world @ (p.tail if tail else p.head)

    def key_bone(self, name, f):
        if name in DRIVEN:
            return
        p = self.pb[name]; p.rotation_mode = 'QUATERNION'
        p.keyframe_insert("location", frame=f); p.keyframe_insert("rotation_quaternion", frame=f)

    def ctrl(self, name, f, world=None, rot_world=None):
        p = self.pb[name]; self.upd()
        M = p.matrix.copy(); inv = self.rig.matrix_world.inverted()
        if world is not None:
            M.translation = inv @ Vector(world)
        if rot_world is not None:
            t = M.translation.copy(); M = (inv.to_3x3().normalized() @ rot_world.to_3x3()).to_4x4(); M.translation = t
        p.matrix = M; self.upd(); self.key_bone(name, f)

    def rest(self, name, f):
        p = self.pb[name]; p.location = (0, 0, 0); p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = (1, 0, 0, 0)
        self.key_bone(name, f)

    def turn(self, name, f, x=0.0, y=0.0, z=0.0, base=None):
        """rotate a bone about the CHARACTER's axes (deg; at yaw 0 these are world axes): x>0 nods down, z<0 turns to its right"""
        p = self.pb[name]; p.rotation_mode = 'QUATERNION'
        rw = self.rig.matrix_world.to_3x3().normalized()
        R = rw @ Euler((math.radians(x), math.radians(y), math.radians(z)), 'XYZ').to_matrix() @ rw.inverted()
        br = self.arm.bones[name].matrix_local.to_3x3()
        q = ((rw @ br).inverted() @ R @ (rw @ br)).to_quaternion()
        if base is not None:
            q = q @ base
        p.rotation_quaternion = q; p.keyframe_insert("rotation_quaternion", frame=f)

    def prop(self, name, v, f):
        self.rig[name] = v; self.rig.keyframe_insert(f'["{name}"]', frame=f)

    def blink(self, f, dur=5, rest=0.0):
        for s in ("L", "R"):
            self.prop(f"blink.{s}", rest, f); self.prop(f"blink.{s}", 1.0, f + 2); self.prop(f"blink.{s}", rest, f + dur)

    def lids(self, f, v):
        for s in ("L", "R"):
            self.prop(f"blink.{s}", v, f)

    def look(self, f, world_point):
        self.ctrl("eyes_look", f, world=world_point)

    # ---------------------------------------------------------------- gaze (eyes lead, head follows)
    def glance(self, f, world_point, dur=3):
        """a saccade: hold the current gaze until f-dur, land on world_point at f (eyes move in 2-4 frames)"""
        sc = bpy.context.scene
        sc.frame_set(f - dur); self.upd()
        p = self.pb["eyes_look"]; p.keyframe_insert("location", frame=f - dur)
        self.ctrl("eyes_look", f, world=world_point)

    def eyes_mid(self):
        return (self.world("eye.L") + self.world("eye.R")) / 2

    def aim(self, world_point, at_frame=None):
        """(yaw_left, pitch_up) in degrees of a world point seen from between the eyes, in character axes"""
        if at_frame is not None:
            bpy.context.scene.frame_set(at_frame)
        self.upd()
        rw = self.rig.matrix_world.to_3x3().normalized()
        v = rw.inverted() @ (Vector(world_point) - self.eyes_mid())
        return math.degrees(math.atan2(v.x, -v.y)), math.degrees(math.atan2(v.z, math.hypot(v.x, v.y)))

    def face(self, f, world_point, share=0.55, x_add=0.0, z_add=0.0, zmax=45.0, xmax=20.0,
             spine_share=0.0, spine_x=0.0, budget=(22.0, 26.0), pitch_split=0.5, yaw_cap=36.0):
        """turn toward a point: head (and some spine) take at least `share` of the angle, the eyes the rest (`budget`).
        Pitch is split between spine and head (`pitch_split` to the spine): on these pear bodies the head region is the
        whole upper half, and pitching it alone folds a crease into the belly."""
        yaw, pitch = self.aim(world_point, at_frame=f)
        sgn = lambda v: 1.0 if v >= 0 else -1.0
        wz = sgn(yaw) * max(abs(yaw) * share, abs(yaw) - budget[0])
        wx = sgn(pitch) * max(abs(pitch) * share, abs(pitch) - budget[1])
        hx_tot = max(-xmax, min(xmax, -wx)) + x_add
        # yaw: total body turn capped (yaw_cap, default 36 deg), spread spine 40 % / head 60 % so no single joint shears the belly
        wz = max(-yaw_cap, min(yaw_cap, wz))
        sz = wz * 0.4
        sx = spine_x + hx_tot * pitch_split
        self.turn("spine", f, x=sx, z=sz)
        hz = wz - sz + z_add
        hx = hx_tot * (1.0 - pitch_split)
        self.turn("head", f, x=hx, z=hz)
        return yaw, pitch

    def eye_objs(self):
        return [o for o in self.rig.children if o.parent_type == 'BONE' and o.parent_bone in ("eye.L", "eye.R")]

    def pupil(self, f, v):
        for o in self.eye_objs():
            o["pupil"] = v; o.keyframe_insert('["pupil"]', frame=f)

    def micro_saccades(self, f0, f1, seed=0, deg=0.9, gap=(16, 34)):
        """fill long fixations with tiny saccades (a living eye never holds perfectly still)"""
        import random as _r
        rnd = _r.Random(seed)
        act = self.rig.animation_data.action
        fcs = sorted([fc for fc in fcurves_of(act) if fc.data_path == 'pose.bones["eyes_look"].location'], key=lambda c: c.array_index)
        if len(fcs) != 3:
            return 0
        frames = sorted({round(k.co[0]) for fc in fcs for k in fc.keyframe_points if f0 <= k.co[0] <= f1})
        rest_look = self.arm.bones["eyes_look"].head_local; rest_eye = (self.arm.bones["eye.L"].head_local + self.arm.bones["eye.R"].head_local) / 2
        n = 0
        for a, b in zip(frames, frames[1:]):
            va = [fc.evaluate(a) for fc in fcs]; vb = [fc.evaluate(b) for fc in fcs]
            if b - a < 2 * gap[0] or max(abs(x - y) for x, y in zip(va, vb)) > 1e-5:
                continue
            Rb = self.arm.bones["eyes_look"].matrix_local.to_3x3()
            d = ((rest_look + Rb @ Vector(va)) - rest_eye).length
            amp = d * math.tan(math.radians(deg))
            t = a + rnd.randint(*gap) // 2
            cur = list(va)
            while t < b - gap[0] // 2 - 3:
                off = Vector((rnd.gauss(0, 1), rnd.gauss(0, 0.6), rnd.gauss(0, 1))); off = off.normalized() * amp * rnd.uniform(0.5, 1.0)
                new = [va[i] + off[i] for i in range(3)]
                for i, fc in enumerate(fcs):
                    fc.keyframe_points.insert(t, cur[i], options={'FAST'}); fc.keyframe_points.insert(t + 2, new[i], options={'FAST'})
                cur = new; n += 1
                t += rnd.randint(*gap)
            for i, fc in enumerate(fcs):                       # back on target just before the next planned move
                fc.keyframe_points.insert(b - 3, cur[i], options={'FAST'}); fc.keyframe_points.insert(b - 1, va[i], options={'FAST'})
        for fc in fcs:
            fc.update()
        return n

    def shape(self, key, v, f):
        kb = self.mouth.data.shape_keys.key_blocks[key]; kb.value = v; kb.keyframe_insert("value", frame=f)

    def lipsync(self, wav, f0, gain=1.6, key="open", key2="oh"):
        """mouth opening follows the voice envelope (per frame), with a little 'oh' on louder syllables"""
        envs = json.load(open("~/Movies/NAIWA_BEYOND/vo/envelopes.json"))
        key_ = wav if wav in envs else next(k for k in envs if k in wav)
        env = np.array(envs[key_], dtype=float)
        env = np.convolve(env, [0.25, 0.5, 0.25], mode='same')
        self.shape(key, 0.0, f0 - 2); self.shape(key2, 0.0, f0 - 2)
        for i, e in enumerate(env):
            v = float(np.clip((e - 0.12) * gain, 0, 0.75))
            self.shape(key, v, f0 + i)
            if i % 2 == 0:
                self.shape(key2, float(np.clip((e - 0.5) * 0.8, 0, 0.35)), f0 + i)
        self.shape(key, 0.0, f0 + len(env) + 2); self.shape(key2, 0.0, f0 + len(env) + 2)
        return len(env)

    # ---------------------------------------------------------------- hands
    def _hand_n0(self, side):
        """palm normal in the hand bone frame, from the design pose where the palms face the body (R: +x, L: -x)"""
        self.upd()
        hw, ht = self.world(f"hand.{side}"), self.world(f"hand.{side}", tail=True)
        u = (ht - hw).normalized()
        n0 = self.rig.matrix_world.to_3x3().normalized() @ Vector((1.0 if side == "R" else -1.0, 0.0, 0.0))
        n = (n0 - n0.dot(u) * u).normalized()
        Rh = (self.rig.matrix_world @ self.pb[f"hand.{side}"].matrix).to_3x3().normalized()
        return Rh.inverted() @ n

    def palm(self, side):
        hw, ht = self.world(f"hand.{side}"), self.world(f"hand.{side}", tail=True)
        u = (ht - hw).normalized()
        Rh = (self.rig.matrix_world @ self.pb[f"hand.{side}"].matrix).to_3x3().normalized()
        return hw, u, (Rh @ self.palm_local[side]).normalized()

    def cw(self, v):
        """character-space point (m, origin at the feet, facing -Y) -> world"""
        rw = self.rig.matrix_world.to_3x3().normalized()
        return self.rig.matrix_world.translation + rw @ Vector(v)

    def cd(self, v):
        return (self.rig.matrix_world.to_3x3().normalized() @ Vector(v)).normalized()

    def hand(self, side, f, wrist_world, finger_dir, palm_dir, elbow_world=None, curl=None):
        """place a hand: wrist position, finger direction and palm normal in world space (kept clear of the torso)"""
        self.upd()
        wrist_world = self.clear_body(wrist_world, clearance=0.07 + (0.04 if (curl or 0) >= 45 else 0.0))
        hw, u, n = self.palm(side)
        u_d = Vector(finger_dir).normalized(); n_d = Vector(palm_dir); n_d = (n_d - n_d.dot(u_d) * u_d).normalized()
        Fc = Matrix((u, n.cross(u), n)).transposed(); Fd = Matrix((u_d, n_d.cross(u_d), n_d)).transposed()
        R = Fd @ Fc.inverted()
        cur = (self.rig.matrix_world @ self.pb[f"hand_ik.{side}"].matrix).to_3x3().normalized()
        self.ctrl(f"hand_ik.{side}", f, world=wrist_world, rot_world=(R @ cur).to_4x4())
        if elbow_world is not None:
            self.ctrl(f"elbow_pole.{side}", f, world=elbow_world)
        if curl is not None:
            self.fingers(side, f, curl)

    def hand_R(self, f, wrist_world, finger_dir, palm_dir, elbow_world=None, curl=None):
        self.hand("R", f, wrist_world, finger_dir, palm_dir, elbow_world, curl)

    def palm_R(self):
        return self.palm("R")

    def palm_frame(self, side):
        """measured at the current pose: (palm surface point, palm normal, finger direction), all world space.
        The normal is where the fingertips move when the fingers curl (cannot be flipped by rig conventions);
        the surface point is the outermost hand vertex along that normal near the middle of the hand."""
        self.upd()
        hw, ht = self.world(f"hand.{side}"), self.world(f"hand.{side}", tail=True)
        u = (ht - hw).normalized(); c = (hw + ht) / 2; L_ = (ht - hw).length
        fns = ("f_index", "f_middle", "f_ring")
        saved = {fn: self.pb[f"{fn}.{side}"].rotation_quaternion.copy() for fn in fns}
        tip0 = sum((self.world(f"{fn}.{side}", tail=True) for fn in fns), Vector()) / 3
        for fn in fns:
            p = self.pb[f"{fn}.{side}"]; p.rotation_quaternion = saved[fn] @ Quaternion(Vector((1, 0, 0)), math.radians(-30))
        self.upd()
        tip1 = sum((self.world(f"{fn}.{side}", tail=True) for fn in fns), Vector()) / 3
        for fn in fns:
            self.pb[f"{fn}.{side}"].rotation_quaternion = saved[fn]
        self.upd()
        n = tip1 - tip0; n = (n - u * n.dot(u)).normalized()
        body = next(o for o in self.rig.children if o.type == 'MESH' and o.name.endswith("_Body"))
        names = {g.index: g.name for g in body.vertex_groups}
        subs = [m for m in body.modifiers if m.type == 'SUBSURF']; was = [m.show_viewport for m in subs]
        for m in subs:
            m.show_viewport = False
        dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh(); h = -1.0
        for v in me.vertices:
            src = body.data.vertices[v.index] if v.index < len(body.data.vertices) else None
            if src is None or not src.groups or names[max(src.groups, key=lambda g: g.weight).group] != f"hand.{side}":
                continue
            w = body.matrix_world @ v.co; d = w - c
            if abs(d.dot(u)) < 0.35 * L_:
                h = max(h, d.dot(n))
        ev.to_mesh_clear()
        for m, w_ in zip(subs, was):
            m.show_viewport = w_
        self.upd()
        return c + n * h, n, u

    def fingers(self, side, f, curl):
        for fn, k in (("f_index", 1.0), ("f_middle", 1.05), ("f_ring", 0.95), ("f_thumb", 0.6)):
            p = self.pb[f"{fn}.{side}"]; p.rotation_mode = 'QUATERNION'
            p.rotation_quaternion = Quaternion(Vector((1, 0, 0)), math.radians(-curl * k))
            p.keyframe_insert("rotation_quaternion", frame=f)

    def hold_all(self, f):
        """key every animated channel at f (a clean hold before the next action); eye targets are rig set-up, never keyed"""
        for p in self.pb:
            if p.name.startswith("eye_target"):
                continue
            self.key_bone(p.name, f)


def attach(obj, rig, bone):
    """bone-parent obj keeping its current world transform"""
    bpy.context.view_layer.update()
    mw = obj.matrix_world.copy()
    obj.parent, obj.parent_type, obj.parent_bone = rig, 'BONE', bone
    bpy.context.view_layer.update()
    obj.matrix_world = mw


def key_obj(o, f, loc=None, rot=None, scale=None, hide=None):
    if loc is not None:
        o.location = loc; o.keyframe_insert("location", frame=f)
    if rot is not None:
        o.rotation_mode = 'XYZ'; o.rotation_euler = rot; o.keyframe_insert("rotation_euler", frame=f)
    if scale is not None:
        o.scale = scale; o.keyframe_insert("scale", frame=f)
    if hide is not None:
        o.hide_render = hide; o.hide_viewport = hide
        o.keyframe_insert("hide_render", frame=f); o.keyframe_insert("hide_viewport", frame=f)


def cam_key(cam, f, loc, tgt, lens=None, roll=0.0):
    cam.location = loc
    d = Vector(tgt) - Vector(loc)
    q = d.to_track_quat('-Z', 'Y')
    if roll:
        q = q @ Quaternion(Vector((0, 0, 1)), math.radians(roll))
    cam.rotation_mode = 'XYZ'; cam.rotation_euler = q.to_euler()
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
    if lens:
        cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f)


def node_key(tree, node, f, v):
    n = tree.nodes[node]; n.outputs[0].default_value = v; n.outputs[0].keyframe_insert("default_value", frame=f)


def interp(idb, kind='BEZIER', easing='AUTO'):
    ad = idb.animation_data if idb else None
    if ad and ad.action:
        for fc in fcurves_of(ad.action):
            for k in fc.keyframe_points:
                k.interpolation = kind; k.easing = easing


def bind_cam(sc, f, cam):
    m = sc.timeline_markers.get(f"cam_{f}") or sc.timeline_markers.new(f"cam_{f}", frame=f)
    m.camera = cam
