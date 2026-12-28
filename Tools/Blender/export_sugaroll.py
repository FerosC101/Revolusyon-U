"""Builds SUGA-ROLL's placeholder fight clips and exports the Unity FBX.
Blender -b --factory-startup -P export_sugaroll.py -- <suga-roll folder> <output folder> [preview.png]
Attack clips are 30 frames: wind-up 0-12, strike 12-18, recovery 18-30. The game retimes those three parts to each move's data."""
import sys, os, math, tempfile
args = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = args[0], args[1]; PREVIEW = args[2] if len(args) > 2 else None
sys.path.insert(0, SRC + '/source')
import bpy, rig
from mathutils import Vector, Matrix
from lib import K, curve
import numpy as np
from mathutils import Quaternion

bpy.ops.wm.open_mainfile(filepath=SRC + '/SUGA-ROLL.blend')
A = bpy.data.objects['SugaRoll_Armature']; sc = bpy.context.scene; mx = 'mixamorig:'
rig.F = .98134; U = K * rig.F
A.animation_data_clear()
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
for n in list(bpy.data.objects):
    if n.type != 'ARMATURE' and not (n.type == 'MESH' and n.parent == A): bpy.data.objects.remove(n)
MESH = [o for o in bpy.data.objects if o.type == 'MESH']

# --- the phone sits in a closed right hand for good: move it (and its cable end) in the rest pose
rig.clear(A); pf = rig.palm('Right'); pb = A.pose.bones['Phone']; n = pf(A); c = (pb.head + pb.tail) / 2
hd = A.pose.bones[mx + 'RightHand']; hdir = (hd.tail - hd.head).normalized(); T = Matrix.Translation(c)
G = Matrix.Translation(hdir * 2 * U - n * 2.2 * U) @ T @ Matrix.Rotation(math.radians(-102), 4, n) @ T.inverted()
for o in MESH:
    g = o.vertex_groups.get('Phone')
    if not g: continue
    for v in o.data.vertices:
        w = sum(x.weight for x in v.groups if x.group == g.index)
        if w > 0: v.co = v.co.lerp(G @ v.co, w)
bpy.context.view_layer.objects.active = A; bpy.ops.object.mode_set(mode='EDIT'); e = A.data.edit_bones['Phone']; e.matrix = G @ e.matrix; bpy.ops.object.mode_set(mode='OBJECT')

# --- the inked outline has no business inside the armpit and elbow creases, where it would show as black specks
import bmesh
o = bpy.data.objects['SR_Ink_Hoodie']; bm = bmesh.new(); bm.from_mesh(o.data); J = {S + b: A.data.bones[mx + S + b].head_local / U for S in ('Left', 'Right') for b in ('Arm', 'ForeArm')}; bad = []
for f in bm.faces:
    c = f.calc_center_median() / U; S = 'Left' if c.x > 0 else 'Right'; a = c - J[S + 'Arm']; e = c - J[S + 'ForeArm']; inner = abs(c.x) - abs(J[S + 'Arm'].x)
    if (a.length < 105 and (a.z < 6 or inner < -6) and a.z < 34) or (e.length < 62 and (e.y < 4 or abs(c.x) < abs(J[S + 'ForeArm'].x))): bad.append(f)
bmesh.ops.delete(bm, geom=bad, context='FACES'); bm.to_mesh(o.data); bm.free()

# --- posing. He faces -Y; +X is his left. Distances in drawing pixels (936 = full height).
def hands():
    for f, g in (('Index', (8, 64, 52)), ('Middle', (6, 68, 54)), ('Ring', (8, 68, 54)), ('Pinky', (0, 38, 34)), ('Thumb', (16, 26, 22))): rig.curl(A, 'Right', f, g, rig.palm('Right'))
    pl = rig.palm('Left')
    for f in ('Index', 'Middle', 'Ring', 'Pinky'): rig.curl(A, 'Left', f, (68, 84, 52), pl)
    P = A.pose.bones; lh = P[mx + 'LeftHand']; ld = (lh.tail - lh.head).normalized(); nn = pl(A).normalized(); ac = (P[mx + 'LeftHandPinky1'].head - P[mx + 'LeftHandIndex1'].head).normalized()
    for i, (a, b, d) in enumerate(((.75, .75, -.05), (.45, .60, .65), (.05, .15, 1))): rig.aim(A, mx + f'LeftHandThumb{i+1}', ld * a + nn * b + ac * d)

def foot(S, yaw, pitch):
    for b in ('Foot', 'ToeBase'):
        p = A.pose.bones[mx + S + b]; rig.upd(); h = p.head.copy()
        p.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(pitch), 4, 'X') @ p.bone.matrix_local.to_3x3().to_4x4(); rig.upd()

def skin(names):
    """rest points and weights, so the lowest point of a pose can be worked out without drawing the mesh"""
    r = []
    for n in names:
        o = bpy.data.objects[n]; G = [g.name for g in o.vertex_groups]; W = np.zeros((len(o.data.vertices), len(G)))
        for v in o.data.vertices:
            for g in v.groups: W[v.index, g.group] = g.weight
        r.append((np.c_[np.array([v.co for v in o.data.vertices]), np.ones(len(W))], W, G))
    return r
def heights(sk):
    rig.upd(); P = A.pose.bones; out = []
    for V, W, G in sk:
        z = np.zeros(len(V))
        for j, g in enumerate(G): z += W[:, j] * (V @ np.array(P[g].matrix @ P[g].bone.matrix_local.inverted())[2])
        out.append(z)
    return out
SOLE = skin(('SR_Slippers',)); LEFT = SOLE[0][0][:, 0] > 0; WHOLE = skin(('SR_Slippers', 'SR_Hoodie', 'SR_Head', 'SR_Body', 'SR_Shorts'))
for o in MESH: o.hide_viewport = True    # keeps posing fast

add = lambda v, *d: tuple(a + b for a, b in zip(v, d))
# Fists (lh, rh) are wrist positions measured from the middle of the shoulders; le/re and lk/rk are where elbows and knees point; lp/rp is where a palm faces.
GUARD = dict(hip=(0, 6, -44), yaw=-34, tilt=0, spine=(.02, -.22, .97), twist=0, head=(0, -.10, 1), face=-8,
             lf=(58, -112, 62), rf=(-72, 128, 70), lfy=-8, rfy=-50, lfp=0, rfp=14, lff=0, rff=0, lk=(.22, -1, .1), rk=(-.55, -.85, .1),
             lh=(26, -196, 24), rh=(-52, -84, 0), le=(.42, .15, -1), re=(-.50, .25, -1), lp=(-.85, .40, -.15), rp=(.85, .40, 0), legs=None)
MID = [A.pose.bones[mx + S + 'Arm'].bone.head_local.copy() for S in ('Left', 'Right')]; MID = (MID[0] + MID[1]) / 2
ease = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))
def basis(d, flex):
    y = Vector(d).normalized(); f = Vector(flex); f = (f - y * f.dot(y)).normalized(); return Matrix((y, f, y.cross(f))).transposed()
def place(n, d, flex, rest):
    """point a bone along d with its inner side facing flex: full control, so sleeves and knees never twist at random"""
    pb = A.pose.bones[n]; rig.upd(); b = pb.bone; R = basis(d, flex) @ basis(b.tail_local - b.head_local, rest).transposed()
    pb.matrix = Matrix.Translation(pb.head) @ (R @ b.matrix_local.to_3x3()).to_4x4(); rig.upd(); return R
def limb(a, c, tgt, pole, rest, most):
    """two-bone reach. The limb eases into its longest reach instead of snapping straight"""
    P = A.pose.bones; rig.upd(); h = P[a].head.copy(); l1 = (P[a].bone.tail_local - P[a].bone.head_local).length; l2 = P[c].bone.length; D = Vector(tgt) - h; L = D.length; D.normalize()
    top = (l1 + l2) * most; soft = top * .94
    if L > soft: L = soft + (top - soft) * (1 - math.exp(-(L - soft) / (top - soft)))
    L = max(L, abs(l1 - l2) * 1.05 + .02); ca = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L); an = math.acos(max(-1, min(1, ca)))
    p = Vector(pole); p = (p - D * p.dot(D)).normalized(); up = D * math.cos(an) + p * math.sin(an); lo = (D * L - up * l1).normalized(); hinge = up.cross(lo)
    place(a, up, hinge.cross(up), rest); return lo, place(c, lo, hinge.cross(lo), rest)
def turned(n): b = A.pose.bones[n]; return (b.matrix @ b.bone.matrix_local.inverted())
def arm(S, tgt, pole, palm):
    s = 1 if S == 'Left' else -1; rig.upd(); chest = turned(mx + 'Spine2'); C = chest @ MID; t = C + Vector(tgt) * U
    sh = A.pose.bones[mx + S + 'Shoulder']; b = sh.bone; ab = A.pose.bones[mx + S + 'Arm'].bone; reach = ab.length + A.pose.bones[mx + S + 'ForeArm'].bone.length
    D = t - chest @ ab.head_local; k = .10 + .50 * ease(.70, 1.15, D.length / reach)      # the shoulder follows a long reach
    rig.aim(A, mx + S + 'Shoulder', (chest.to_3x3() @ (b.tail_local - b.head_local)).normalized() + D.normalized() * k)
    d, _ = limb(mx + S + 'Arm', mx + S + 'ForeArm', t, pole, (0, -1, 0), .997); rig.aim(A, mx + S + 'Hand', d)
    cur = rig.palm(S)(A); w = Vector(palm); w = w - d * w.dot(d); cur = cur - d * cur.dot(d); a = math.degrees(math.atan2(d.dot(cur.cross(w)), cur.dot(w))); a = max(-130, min(130, a))
    rig.rot(A, mx + S + 'ForeArm', d, a * .6); rig.rot(A, mx + S + 'Hand', d, a * .4)       # the forearm turns the fist, the wrist only finishes it
def pose(tries=3, **kw):
    p = dict(GUARD, **kw); rig.clear(A); hp = A.pose.bones[mx + 'Hips']; h = hp.head.copy()
    R = Matrix.Rotation(math.radians(p['yaw']), 4, 'Z') @ Matrix.Rotation(math.radians(p['tilt']), 4, 'X')
    hp.matrix = Matrix.Translation(h + Vector(p['hip']) * U) @ R @ Matrix.Translation(-h) @ hp.matrix; rig.upd()
    for b in ('Spine', 'Spine1', 'Spine2'):
        rig.aim(A, mx + b, p['spine'], 0, .8)
        if p['twist']: rig.rot(A, mx + b, p['spine'], p['twist'] / 3)
    turn = max(-80, min(80, p['face'] - p['yaw'] - p['twist'])); rig.aim(A, mx + 'Neck', p['head'], 0, .8); rig.rot(A, mx + 'Neck', p['head'], turn * .4); rig.aim(A, mx + 'Head', p['head']); rig.rot(A, mx + 'Head', p['head'], turn * .6)
    for S, k in (('Left', 'l'), ('Right', 'r')):
        s = 1 if S == 'Left' else -1
        if p['legs']:
            up, lo = p['legs'][0 if s > 0 else 1]; rig.aim(A, mx + S + 'UpLeg', up); rig.aim(A, mx + S + 'Leg', lo)
        else:
            _, R = limb(mx + S + 'UpLeg', mx + S + 'Leg', Vector(p[k + 'f']) * U, p[k + 'k'], (0, 1, 0), .99); foot(S, p[k + 'fy'], p[k + 'fp'])
            if p[k + 'ff'] > .001:      # a lifted foot belongs to its shin, not to the floor
                q = A.pose.bones[mx + S + 'Foot']; m = (R @ Matrix.Rotation(math.radians(p[k + 'fp']), 3, 'X') @ q.bone.matrix_local.to_3x3()).to_quaternion(); now = q.matrix.to_quaternion(); w = min(1, p[k + 'ff'])
                q.matrix = Matrix.Translation(q.head) @ now.slerp(m if now.dot(m) > 0 else -m, w).to_matrix().to_4x4(); rig.upd(); A.pose.bones[mx + S + 'ToeBase'].matrix_basis = Matrix()
        arm(S, p[k + 'h'], p[k + 'e'], p[k + 'p'])
    # keep the soles (or, lying down, the whole body) on or above the floor
    if tries:
        if p['legs']: z = min(min(q) for q in heights(WHOLE)); fix = dict(hip=add(p['hip'], 0, 0, -z / U)) if z < -.002 else {}
        else:
            q = heights(SOLE)[0]; zl = q[LEFT].min(); zr = q[~LEFT].min()
            fix = {k: add(p[k], 0, 0, -z / U) for k, z in (('lf', zl), ('rf', zr)) if z < -.002}
        if fix: return pose(**{**kw, **fix, 'tries': tries - 1})
    hands(); rig.upd()

FRAMES = {}; HELP = {n for n, _, _ in rig.refine.helpers()}
SOFT = {'Hood': (.10, 14), 'HemBack': (.12, 16), 'HemFront_L': (.10, 26), 'HemFront_R': (.10, 26), 'HairTop': (.16, 9), 'HairFront': (.16, 8), 'HairBack': (.16, 9), 'HairSide_L': (.16, 8), 'HairSide_R': (.16, 8), 'BeltBag': (.14, 12),
        'ShortsFront_L': (.16, 16), 'ShortsBack_L': (.14, 20), 'ShortsFront_R': (.16, 16), 'ShortsBack_R': (.14, 20)}   # stiffness per frame, most degrees of swing
NUM = [k for k, v in GUARD.items() if v is not None]
def params(keys, loop, lag):
    """every pose value on a smooth curve through the keys; hands, head and chest trail the hips a little"""
    end = keys[-1][0]; C = {}
    for k in NUM:
        rows = [(f, *np.atleast_1d(np.array(dict(GUARD, **kw)[k], float))) for f, kw in keys]
        if loop: rows = [(f - end, *r) for f, *r in rows[:-1]] + rows + [(f + end, *r) for f, *r in rows[1:]]
        C[k] = rows
    def at(f):
        r = {}
        for k in NUM:
            v = np.atleast_1d(curve(C[k], np.array([f - lag.get(k, 0)], float)).reshape(-1)); r[k] = float(v[0]) if len(v) == 1 else tuple(float(x) for x in v)
        return r
    return at
LAG = dict(head=.8, face=.8)
def limp(name, end, loop):
    """cloth, hair and bag: each tip is a damped spring pulled towards where the body wants it"""
    P = A.pose.bones; fr = list(range(end + 1)); tgt = {n: [] for n in SOFT}
    for f in fr:
        sc.frame_set(f); hips = P[mx + 'Hips']; fwd = (hips.matrix @ hips.bone.matrix_local.inverted()).to_3x3() @ Vector((0, -1, 0))
        for n in SOFT:
            b = P[n]; rest = b.parent.matrix @ b.parent.bone.matrix_local.inverted() @ b.bone.matrix_local; h = rest.translation.copy(); d = (rest.to_3x3() @ Vector((0, 1, 0))).normalized()
            if n.startswith('Shorts'):      # the free side of a trouser leg hangs down when the thigh lifts
                front = d.dot(fwd) > 0; k = .34 if front == ('Back' in n) else .07; d = d.lerp(Vector((0, 0, -1)), k).normalized()
            elif n.startswith('Hem'): d = d.lerp(Vector((0, 0, -1)), .25).normalized()
            tgt[n].append((rest, h, d))
    for n, (k, most) in SOFT.items():
        L = P[n].bone.length; tip = tgt[n][0][1] + tgt[n][0][2] * L; v = Vector(); prev = None
        for lap in range(3 if loop else 1):
            for f in fr:
                rest, h, d = tgt[n][f]; want = h + d * L; v += (want - tip) * k; v *= .74; tip = tip + v; e = (tip - h).normalized(); a = math.degrees(d.angle(e)) if e.length else 0
                if a > most: e = d.slerp(e, most / a); tip = h + e * L
                if lap < (2 if loop else 0): continue
                q0 = rest.to_3x3().to_quaternion(); q = q0.inverted() @ (rest.to_3x3() @ Vector((0, 1, 0))).normalized().rotation_difference(e) @ q0
                if prev and prev.dot(q) < 0: q = -q
                prev = q; P[n].rotation_mode = 'QUATERNION'; P[n].rotation_quaternion = q; P[n].keyframe_insert('rotation_quaternion', frame=f)
def begin(name):
    act = bpy.data.actions.new(name); act.use_fake_user = True; A.animation_data_create(); A.animation_data.action = act; return {}
def key(last, f):
    for b in A.pose.bones:
        if b.name in HELP or b.name in SOFT: continue
        b.rotation_mode = 'QUATERNION'; q = b.rotation_quaternion.copy()
        if b.name in last and last[b.name].dot(q) < 0: b.rotation_quaternion = -q
        last[b.name] = b.rotation_quaternion.copy(); b.keyframe_insert('rotation_quaternion', frame=f)
        if b.name == mx + 'Hips': b.keyframe_insert('location', frame=f)
def clip(name, keys, loop=False, lag=LAG):
    last = begin(name); end = FRAMES[name] = keys[-1][0]
    if any(kw.get('legs') for _, kw in keys):      # falling: blend whole poses, then lift anything that dips into the floor
        for f, kw in keys: pose(**kw); key(last, f)
        hp = A.pose.bones[mx + 'Hips']; L = []
        for f in range(end + 1):
            sc.frame_set(f); z = min(q.min() for q in heights(WHOLE)); hp.matrix = Matrix.Translation((0, 0, max(0, -z))) @ hp.matrix; L.append(hp.location.copy())
        for f, v in enumerate(L): hp.location = v; hp.keyframe_insert('location', frame=f)
    else:
        at = params(keys, loop, lag)
        for f in range(end + 1): pose(**at(f)); key(last, f)
    limp(name, end, loop)

lf, rf, lh, rh = (GUARD[k] for k in ('lf', 'rf', 'lh', 'rh'))
SWAY = dict(lh=3, rh=4, head=4, face=4, spine=2)
clip('Idle', [(0, {}), (12, dict(hip=(5, 0, -58), spine=(.03, -.25, .96), lh=add(lh, -4, -8, -7), rh=add(rh, 2, -4, -5))), (24, dict(hip=(2, -4, -46), yaw=-32, lh=add(lh, -8, 2, 5), rh=add(rh, 5, 4, 3))), (36, dict(hip=(-5, 6, -57), yaw=-36, spine=(.0, -.24, .97), lh=add(lh, 3, 8, -5), rh=add(rh, -2, 4, -6))), (48, {})], True, SWAY)
# shuffle step: planted feet slide back at the speed the fighter really travels, so they stay put on the ground
lw, rw = (58, -100, 62), (-70, 92, 72)
walk = [(0, dict(lf=add(lw, 0, 0, 34), lfp=-8, rf=add(rw, 0, -78, 0), rfp=8, hip=(0, -6, -44))), (5, dict(lf=add(lw, 0, -96, 10), lfp=-16, rf=add(rw, 0, 26, 2), rfp=18, hip=(2, -14, -50))), (7, dict(lf=add(lw, 0, -92, 0), rf=add(rw, 0, 66, 8), rfp=28, hip=(2, -14, -56))),
        (12, dict(lf=add(lw, 0, 14, 0), rf=add(rw, 0, 20, 44), rfp=34, hip=(0, 0, -52), lh=add(lh, 0, -6, -5), rh=add(rh, 0, -4, -5))), (16, dict(lf=add(lw, 0, 92, 4), lfp=12, rf=add(rw, 0, -70, 26), rfp=12, hip=(-2, 6, -42))), (20, dict(lf=add(lw, 0, 72, 34), lfp=14, rf=add(rw, 0, -108, 2), rfp=6, hip=(-2, 2, -40))), (24, None)]
walk[-1] = (24, walk[0][1]); STEP = dict(lh=1.5, rh=2, head=1.5, face=1.5, spine=1)
clip('WalkForward', walk, True, STEP); clip('WalkBack', [(24 - f, k) for f, k in walk][::-1], True, STEP)
crouch = dict(hip=(0, 30, -225), spine=(.02, -.42, .91), lf=add(lf, 18, 0, 0), rf=add(rf, -6, 10, 14), rfp=30, lk=(.45, -1, .1), rk=(-.8, -.75, .1), lh=(28, -178, 28), rh=(-50, -84, 4))
clip('Crouch', [(0, crouch), (24, dict(crouch, hip=(3, 30, -234), spine=(.02, -.45, .90), lh=(26, -183, 22), rh=(-48, -87, 0))), (48, crouch)], True, SWAY)
tuck = dict(hip=(0, 0, 10), spine=(0, -.28, .96), lf=(50, -85, 265), rf=(-55, 100, 190), lfp=25, rfp=45, lh=(75, -150, -30), rh=(-85, -95, -20), le=(.9, .2, -.7), re=(-.9, .3, -.7))
clip('Jump', [(0, dict(hip=(0, 0, -10), lf=(50, -40, 80), rf=(-55, 90, 80), lfp=35, rfp=40, lh=(95, -120, 60), rh=(-105, -90, 50), le=(.9, .2, -.7), re=(-.9, .3, -.7))), (15, tuck), (30, dict(hip=(0, 0, -25), lf=(58, -90, 90), rf=(-65, 110, 90), lfp=20, rfp=25, lh=(100, -110, -10), rh=(-115, -70, 0), le=(.9, .2, -.7), re=(-.9, .3, -.7)))])
wall = dict(lh=(26, -112, 88), rh=(-36, -104, 84), le=(.35, -.25, -1), re=(-.35, -.25, -1), lp=(-.3, 1, 0), rp=(.3, 1, 0), head=(0, -.26, .97))
guard = dict(wall, hip=(0, 30, -70), yaw=-24, spine=(0, -.10, 1))
clip('Block', [(0, guard), (24, guard)]); clip('BlockCrouch', [(0, dict(crouch, **wall)), (24, dict(crouch, **wall))])

# Jab: dip and coil, push off the back foot, hips then shoulder then fist, snap back along the same line
jab = dict(hip=(2, -72, -66), yaw=-54, twist=-28, spine=(.06, -.36, .93), head=(-.04, -.14, 1), lf=add(lf, 0, -66, 0), rf=add(rf, 4, -10, 10), rfp=38, rfy=-36, lh=(-4, -400, 26), le=(.95, .1, -.3), lp=(-.15, 0, -1), rh=(-78, -48, -22), re=(-.5, .4, -1))
clip('Light', [(0, {}), (4, dict(hip=(-6, 26, -66), yaw=-20, twist=14, spine=(-.02, -.14, .99), lh=(44, -138, 0), rh=add(rh, 0, 4, 8), lf=add(lf, 0, -10, 10), lfp=-6)), (8.5, dict(hip=(0, -30, -62), yaw=-46, twist=-6, spine=(.02, -.28, .96), lh=(22, -222, 22), le=(.55, .1, -.8), lp=(-.8, .1, -.6), rh=(-66, -62, -12), lf=add(lf, 0, -62, 5), rfp=28)), (12, jab), (14, dict(jab, hip=(2, -80, -69), twist=-33)), (18, dict(jab, hip=(2, -70, -65), twist=-20, lh=(2, -360, 26))),
    (22, dict(hip=(2, -40, -56), yaw=-42, twist=-2, lh=(22, -226, 24), le=(.5, .1, -.9), lp=(-.8, .2, -.5), lf=add(lf, 0, -48, 6), rfp=24)), (26, dict(hip=(0, 0, -50), yaw=-33, twist=2, lh=add(lh, 4, 10, -4), lf=add(lf, 0, -6, 4))), (30, {})])
# Roundhouse with the back leg: load, knee first, hips turn over the pivoting foot, shin whips out, leg folds before it lands
kick = dict(hip=(24, -80, -26), yaw=64, twist=-26, spine=(.10, .50, .86), head=(.02, .12, 1), lfy=84, lk=(.9, -.5, .1), rf=(-4, -470, 655), rk=(.55, -.1, .8), rff=1, rfp=42, lh=(16, -120, 40), rh=(-156, 22, -118), re=(-.8, .6, -.3), rp=(.7, -.3, .3))
clip('Heavy', [(0, {}), (4, dict(hip=(8, -18, -74), yaw=-46, twist=-6, spine=(.06, -.28, .96), lfy=8, rf=add(rf, 0, -4, 4), rfp=30, lh=(30, -176, 20), rh=(-50, -84, 0))),
    (8, dict(hip=(20, -46, -28), yaw=8, twist=-16, spine=(.08, .06, 1), lfy=40, lk=(.6, -.9, .1), rf=(-135, 10, 400), rk=(-.15, -1, .55), rff=.9, rfp=34, lh=(30, -140, 44), rh=(-128, -104, -30), re=(-.9, .3, -.6))),
    (10, dict(hip=(23, -66, -26), yaw=38, twist=-22, spine=(.10, .26, .96), lfy=66, lk=(.8, -.7, .1), rf=(-140, -190, 500), rk=(.25, -1, .8), rff=1, rfp=40, lh=(22, -128, 42), rh=(-158, -44, -74), re=(-.9, .4, -.5))), (12, kick), (14, dict(kick, yaw=72, twist=-24, rf=(20, -466, 662), rh=(-154, 34, -126))), (18, dict(kick, yaw=66, twist=-14, rf=(14, -430, 610), rh=(-156, 14, -110))),
    (21, dict(hip=(20, -54, -20), yaw=36, twist=-4, spine=(.08, .18, .98), lfy=58, lk=(.7, -.8, .1), rf=(-70, -200, 440), rk=(0, -.8, .9), rff=.9, rfp=34, lh=(28, -140, 40), rh=(-146, -58, -56), re=(-.9, .4, -.6))),
    (25, dict(hip=(10, -20, -42), yaw=-12, spine=(.04, -.10, .99), lfy=18, rf=(-84, 60, 170), rk=(-.4, -1, .3), rff=.3, rfp=26, lh=(32, -168, 36), rh=(-84, -92, -14))), (28, dict(hip=(2, 6, -54), yaw=-32)), (30, {})])
# Low slide kick with the front foot
sweep = dict(crouch, hip=(0, 34, -252), yaw=-46, spine=(.04, -.10, .99), lf=(26, -352, 76), lfp=-38, lfy=-20, lk=(.3, -.5, 1), rk=(-.9, -.6, .2), lh=(60, -120, 10), rh=(-70, 20, -40), re=(-.7, .5, -.6))
clip('CrouchLight', [(0, crouch), (5, dict(crouch, hip=(-4, 44, -236), yaw=-28, lf=(66, -92, 104), lfp=10, lk=(.4, -1, .5), rh=(-46, -70, 30))), (9, dict(crouch, hip=(-2, 38, -246), yaw=-38, lf=(46, -220, 104), lfp=-20, lk=(.3, -.8, .8), rh=(-62, -20, -10))), (12, sweep), (14, dict(sweep, lf=(24, -358, 78))), (18, dict(sweep, lf=(28, -338, 74))), (23, dict(crouch, hip=(0, 38, -240), lf=(50, -200, 92), lfp=-12, lk=(.4, -1, .6), rh=(-46, -60, 20))), (30, crouch)])
# Falling phone: overhead hammer with the phone hand
smash = dict(tuck, spine=(-.02, -.50, .86), yaw=2, twist=18, lf=(56, -40, 235), lfp=40, rf=(-62, 150, 235), rfp=60, rh=(-20, -235, -70), re=(-.8, -.1, .3), rp=(.4, .3, -1), lh=(120, 60, -50), le=(.7, .6, -.3))
clip('Air', [(0, tuck), (7, dict(tuck, yaw=-46, twist=-18, lf=(52, -100, 275), rf=(-55, 115, 215), spine=(0, .06, 1), rh=(-90, 40, 170), re=(-.9, .4, .3), rp=(.3, -1, 0), lh=(40, -180, 20))), (10, dict(tuck, yaw=-16, twist=0, lf=(54, -75, 258), rf=(-59, 135, 226), spine=(0, -.26, .96), rh=(-66, -150, 130), re=(-.9, -.1, .3), rp=(.4, -.6, -.7), lh=(90, -80, -10), le=(.8, .4, -.5))), (12, smash), (14, dict(smash, rh=(-14, -215, -100))), (18, dict(smash, rh=(-16, -205, -105))), (30, tuck)])
# All In: big wind-up, long lunge, phone fist driven through
thrust = dict(hip=(0, -104, -140), yaw=34, twist=30, spine=(.02, -.50, .86), head=(0, -.18, 1), lf=(70, -200, 62), lfy=6, rf=(-66, 235, 92), rfp=48, rfy=-14, rk=(-.2, -1, 0), rh=(-6, -350, 34), re=(-.75, .1, -.5), rp=(.2, 0, -1), lh=(112, 60, -70), le=(.6, 1, -.2), lp=(-.6, 0, .4))
wind = dict(hip=(-8, 66, -92), yaw=-62, twist=-30, spine=(-.04, .10, 1), rf=add(rf, -4, 10, 0), rfp=4, lf=add(lf, 0, 0, 26), lfp=-6, rh=(-120, 116, 30), re=(-.8, .6, .1), rp=(.6, -.5, -.3), lh=(16, -215, 40), le=(.6, .1, -.8), lp=(-.4, 0, -1))
clip('Special', [(0, {}), (4, dict(hip=(-6, 34, -78), yaw=-50, twist=-16, rh=(-92, 20, 26), re=(-.7, .5, -.6), lh=(26, -196, 40))), (8, wind), (10.3, dict(hip=(-2, -30, -122), yaw=-10, twist=-8, spine=(0, -.24, .97), lf=(66, -170, 82), lfp=-14, rf=add(rf, 0, 70, 12), rfp=34, rh=(-118, -46, 18), re=(-.9, .3, -.3), rp=(.7, .1, -.6), lh=(60, -130, 0))), (12, thrust), (14, dict(thrust, hip=(0, -112, -146), twist=34)), (18, dict(thrust, hip=(0, -104, -142), twist=26, rh=(-6, -336, 30))),
    (23, dict(hip=(0, -60, -96), yaw=-4, twist=8, lf=(66, -168, 70), rf=add(rf, 0, 50, 12), rfp=30, rh=(-40, -200, 20), re=(-.7, .2, -.8), lh=(66, -90, -10))), (27, dict(hip=(0, -8, -56), lf=add(lf, 0, -16, 8))), (30, {})])
hit = dict(hip=(0, 58, -64), yaw=-22, spine=(.08, .30, .95), twist=16, head=(.05, .40, .90), face=2, rf=add(rf, 0, 40, 0), lh=(86, -130, -30), rh=(-104, -60, -50), le=(.8, .4, -.6), re=(-.8, .5, -.5), lp=(-.6, -.3, -.6), rp=(.6, -.3, -.6))
clip('Hit', [(0, hit), (4, dict(hit, hip=(0, 66, -72), spine=(.09, .34, .94), head=(.05, .46, .88), lh=(96, -120, 0), rh=(-116, -56, -24))), (12, dict(hit, hip=(0, 40, -74), spine=(.05, .0, 1), head=(0, .0, 1), lh=(60, -150, -10), rh=(-66, -84, 0))), (30, {})])
fall = dict(hip=(0, 150, -200), yaw=-10, tilt=-42, spine=(0, .75, .66), head=(0, .6, .8), face=-10, legs=(((.12, -.86, -.30), (.05, -.60, -.80)), ((-.14, -.75, -.45), (-.05, -.50, -.86))), lh=(160, -120, 100), rh=(-160, -110, 100), le=(1, .5, -.3), re=(-1, .5, -.3), lp=(-.4, -.8, 0), rp=(.4, -.8, 0))
down = dict(hip=(0, 180, -418), yaw=0, tilt=-88, spine=(0, 1, .02), head=(0, 1, .10), face=0, legs=(((.20, -.93, .30), (.10, -.90, -.42)), ((-.22, -.97, .0), (-.08, -1, -.03))), lh=(240, 90, -14), rh=(-262, -20, -14), le=(.1, 1, 0), re=(-.1, 1, 0), lp=(0, 0, 1), rp=(0, 0, 1))
clip('KnockedOut', [(0, hit), (12, fall), (24, down), (28, dict(down, hip=(0, 180, -408))), (36, down)])
win = dict(hip=(0, 0, -14), yaw=0, spine=(0, -.02, 1), head=(0, .10, 1), face=0, lf=(66, -6, 62), rf=(-66, 6, 62), lfy=14, rfy=-14, rfp=0, rk=(-.22, -1, .1), rh=(-120, -60, 196), re=(-1, -.2, -.1), rp=(.3, -1, 0), lh=(100, -52, -196), le=(1, .45, 0), lp=(-.8, .2, 0))
clip('Victory', [(0, win), (20, dict(win, hip=(0, 0, -26), rh=(-112, -70, 212))), (40, win)], True, SWAY)

# --- pictures to check before Unity ever sees it
for o in MESH: o.hide_viewport = False
if PREVIEW:
    import preview, look
    look.lights(); look.eevee(6); A.hide_render = True; T_ = tempfile.mkdtemp(); L = []
    show = [('Idle', 0), ('WalkForward', 6), ('WalkForward', 18), ('Crouch', 0), ('Jump', 15), ('Block', 0), ('BlockCrouch', 0), ('Light', 12), ('Heavy', 7), ('Heavy', 12), ('CrouchLight', 12), ('Air', 12), ('Special', 9), ('Special', 12), ('Hit', 0), ('KnockedOut', 12), ('KnockedOut', 36), ('Victory', 0)]
    for i, (n_, f) in enumerate(show):
        A.animation_data.action = bpy.data.actions[n_]; A.animation_data.action_slot = bpy.data.actions[n_].slots[0]; sc.frame_set(f)
        p = f'{T_}/{i}.png'; preview.shot(p, (-70, 4), (0, 0, 480), 2.6, (400, 400)); L.append(p)
    preview.montage(L, PREVIEW, 6)
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA'): bpy.data.objects.remove(o)
    A.hide_render = False

# --- feet must stay on or above the floor in every grounded clip
dg = bpy.context.evaluated_depsgraph_get()
for a in bpy.data.actions:
    A.animation_data.action = a; A.animation_data.action_slot = a.slots[0]; z = 9
    for f in range(0, FRAMES[a.name] + 1, 3):
        sc.frame_set(f); dg.update()
        for n_ in ('SR_Slippers', 'SR_Hoodie', 'SR_Head'):
            ev = bpy.data.objects[n_].evaluated_get(dg); m = ev.to_mesh(); z = min(z, min(v.co.z for v in m.vertices)); ev.to_mesh_clear()
    print('OB clip', a.name, 'frames', FRAMES[a.name], 'lowest point %.3f m' % z)

A.animation_data.action = None; rig.clear(A); A.name = 'SugaRoll'; os.makedirs(OUT, exist_ok=True); sc.render.fps = 60; sc.frame_start = 0; sc.frame_end = 60
bpy.ops.object.select_all(action='DESELECT'); A.select_set(True); [o.select_set(True) for o in MESH]; bpy.context.view_layer.objects.active = A
bpy.ops.export_scene.fbx(filepath=OUT + '/SugaRoll.fbx', use_selection=True, object_types={'ARMATURE', 'MESH'}, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', add_leaf_bones=False, use_armature_deform_only=False,
    mesh_smooth_type='OFF', use_mesh_modifiers=False, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0, path_mode='STRIP')
print('OB fbx MB', round(os.path.getsize(OUT + '/SugaRoll.fbx') / 1e6, 2), 'meshes', len(MESH), 'clips', len(FRAMES))
