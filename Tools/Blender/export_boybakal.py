"""Builds BOY BAKAL's fight clips and exports the Unity FBX.
Blender -b --factory-startup -P export_boybakal.py -- <boy-bakal folder> <output folder> [clip,clip,...]
Attacks strike between 40% and 60% of their length; the game retimes the three parts to each move's data. Naming clips builds only those and saves a .blend for viewing."""
import sys, os, math
args = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = args[0], args[1]; ONLY = args[2].split(',') if len(args) > 2 else None
sys.path[:0] = [SRC + '/source', SRC + '/../suga-roll/source']
import bpy, bmesh, rig, numpy as np
from mathutils import Vector, Matrix, Quaternion
from lib import K, curve
bpy.ops.wm.open_mainfile(filepath=SRC + '/BOY-BAKAL.blend')
A = bpy.data.objects['BoyBakal_Armature']; sc = bpy.context.scene; mx = 'mixamorig:'; U = K; P = A.pose.bones; MESH = [o for o in bpy.data.objects if o.type == 'MESH']
rig.F = 1.0; rig.refine.FLAPS[:] = []; HELP = {n for n, _, _ in rig.refine.helpers()}; PROPS = ('Pipe', 'Bottle', 'CigPack', 'Cigarette')

# --- the inked outline has no business inside the armpit and elbow creases, where it would show as black specks
o = bpy.data.objects['BB_Ink_Body']; bm = bmesh.new(); bm.from_mesh(o.data); J = {S + b: A.data.bones[mx + S + b].head_local / U for S in ('Left', 'Right') for b in ('Arm', 'ForeArm')}; bad = []
for f in bm.faces:
    c = f.calc_center_median() / U; S = 'Left' if c.x > 0 else 'Right'; a = c - J[S + 'Arm']; e = c - J[S + 'ForeArm']
    if (a.length < 95 and a.z < 0 and abs(c.x) < abs(J[S + 'Arm'].x) + 14) or (e.length < 34 and e.y < -6): bad.append(f)
bmesh.ops.delete(bm, geom=bad, context='FACES'); bm.to_mesh(o.data); bm.free()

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
    rig.upd(); out = []
    for V, W, G in sk:
        z = np.zeros(len(V))
        for j, g in enumerate(G): z += W[:, j] * (V @ np.array(P[g].matrix @ P[g].bone.matrix_local.inverted())[2])
        out.append(z)
    return out
SOLE = skin(('BB_Soles',)); LEFT = SOLE[0][0][:, 0] > 0; WHOLE = skin(('BB_Soles', 'BB_Boots', 'BB_Vest', 'BB_Helmet', 'BB_Body', 'BB_Pants', 'BB_Gloves')); ROLL = WHOLE + skin(('BB_Prop_Pipe',))
for o in MESH: o.hide_viewport = True    # keeps posing fast

# --- posing. He faces -Y; +X is his left. Distances in drawing pixels (936 = 1.72 m).
add = lambda v, *d: tuple(a + b for a, b in zip(v, d)); unit = lambda v: Vector(v).normalized()
# lh, rh: wrists measured from the middle of the shoulders. le/re, lk/rk: where elbows and knees point. lp: where the left palm faces.
# pd: where the pipe points. lg: left hand on the pipe (0..1), lo: how far along it, ls: 1 = same grip as the right hand, -1 = facing it.
# fly/pp/spin/ps: thrown pipe, its place, its turn, its size. cs: cigarette's size. bh/bd: bottle in the left hand and where its cap points. lc/rc: how closed the hands are. roll: whole body.
GUARD = dict(hip=(0, 4, -50), yaw=-36, tilt=0, spine=(.02, -.22, .97), twist=0, head=(0, -.12, 1), face=-10,
             lf=(68, -112, 74), rf=(-88, 118, 80), lfy=-6, rfy=-48, lfp=0, rfp=10, lff=0, rff=0, lk=(.30, -1, .1), rk=(-.60, -.85, .1),
             lh=(44, -152, -34), rh=(-104, -92, -118), le=(.62, .15, -1), re=(-.75, .45, -.7), lp=(-.85, .35, -.2), pd=(-.06, -.62, .78), lg=0, lo=-60, ls=1,
             fly=0, pp=(0, 0, 0), spin=0, ps=1, bh=0, bd=(0, 0, 1), lc=1, rc=1, cs=1, roll=0, legs=None)
MID = [P[mx + S + 'Arm'].bone.head_local.copy() for S in ('Left', 'Right')]; MID = (MID[0] + MID[1]) / 2; G_ = A.data['grip']; GC, GA, GN = Vector(G_[0:3]), Vector(G_[3:6]), Vector(G_[6:9])
ease = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))
FLIP = Matrix.Diagonal((-1, 1, 1))
def basis(d, flex): y = unit(d); f = Vector(flex); f = (f - y * f.dot(y)).normalized(); return Matrix((y, f, y.cross(f))).transposed()
def place(n, d, flex, rest):
    """point a bone along d with its inner side facing flex: full control, so sleeves and knees never twist at random"""
    pb = P[n]; rig.upd(); b = pb.bone; R = basis(d, flex) @ basis(b.tail_local - b.head_local, rest).transposed(); pb.matrix = Matrix.Translation(pb.head) @ (R @ b.matrix_local.to_3x3()).to_4x4(); rig.upd(); return R
def limb(a, c, tgt, pole, rest, most):
    """two-bone reach. The limb eases into its longest reach instead of snapping straight"""
    rig.upd(); h = P[a].head.copy(); l1 = (P[a].bone.tail_local - P[a].bone.head_local).length; l2 = P[c].bone.length; D = Vector(tgt) - h; L = D.length; D.normalize(); top = (l1 + l2) * most; soft = top * .94
    if L > soft: L = soft + (top - soft) * (1 - math.exp(-(L - soft) / (top - soft)))
    L = max(L, abs(l1 - l2) * 1.05 + .02); ca = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L); an = math.acos(max(-1, min(1, ca))); p = Vector(pole); p = (p - D * p.dot(D)).normalized(); up = D * math.cos(an) + p * math.sin(an); lo = (D * L - up * l1).normalized(); hinge = up.cross(lo)
    place(a, up, hinge.cross(up), rest); return lo, place(c, lo, hinge.cross(lo), rest)
def turned(n): b = P[n]; return (b.matrix @ b.bone.matrix_local.inverted())
REST = {}
for S in ('Left', 'Right'):
    rig.clear(A); b = P[mx + S + 'Hand'].bone; h = (b.tail_local - b.head_local).normalized(); n = rig.palm(S)(A).normalized(); n = (n - h * n.dot(h)).normalized(); REST[S] = Matrix((h, n, h.cross(n))).transposed()
def frame(S, h, n): h = unit(h); n = Vector(n); n = (n - h * n.dot(h)).normalized(); return Matrix((h, n, h.cross(n))).transposed() @ REST[S].transposed()
def open_hand(S, d, palm): return frame(S, d, palm)
def gripping(S, d, a, hint):
    """hand round a bar that points along a (thumb side): the bar may lean in the fist, the wrist bends for the rest"""
    a = unit(a); th = math.asin(max(-1, min(1, d.dot(a)))); lean = max(-.45, min(1.0, th * .75)); q = d + Vector(hint).normalized() * .06; perp = (q - a * q.dot(a)).normalized(); h = perp * math.cos(lean) + a * math.sin(lean); ac = (a - h * a.dot(h)).normalized(); return frame(S, h, ac.cross(h) if S == 'Right' else h.cross(ac))
def slerp(A_, B_, t): q, r = A_.to_quaternion(), B_.to_quaternion(); return q.slerp(r if q.dot(r) >= 0 else -r, t).to_matrix()
def reach(S, t, pole, ori):
    """arm to a wrist position; ori(forearm direction) says how the hand is turned. The forearm carries most of the twist"""
    rig.upd(); chest = turned(mx + 'Spine2'); sh = P[mx + S + 'Shoulder']; sh.matrix_basis = Matrix(); b = sh.bone; ab = P[mx + S + 'Arm'].bone; full = ab.length + P[mx + S + 'ForeArm'].bone.length; D = t - chest @ ab.head_local; k = .10 + .50 * ease(.70, 1.15, D.length / full)
    rig.aim(A, mx + S + 'Shoulder', (chest.to_3x3() @ (b.tail_local - b.head_local)).normalized() + D.normalized() * k); d, Rf = limb(mx + S + 'Arm', mx + S + 'ForeArm', t, pole, (0, -1, 0), .997); R = ori(d); n0 = rig.palm(S)(A).normalized(); rest_n = REST[S].col[1]; cur = Rf @ rest_n; want = R @ rest_n
    cur = cur - d * cur.dot(d); want = want - d * want.dot(d); a = math.degrees(math.atan2(d.dot(cur.cross(want)), cur.dot(want))) if want.length > .05 else 0; rig.rot(A, mx + S + 'ForeArm', d, max(-125, min(125, a)) * .72); hb = P[mx + S + 'Hand']; hb.matrix = Matrix.Translation(hb.head) @ (R @ hb.bone.matrix_local.to_3x3()).to_4x4(); rig.upd(); return R
def palm_at(S, R, dist=45, off=16): w = P[mx + S + 'Hand'].head; return w + (R @ REST[S].col[0]) * dist * U + (R @ REST[S].col[1]) * off * U
def put(n, c, a, side, c0, a0, s0, size=1.):
    """a prop: its rest centre, axis and side go to c, a, side"""
    f = lambda a, s: (lambda a, s: Matrix((a, s, a.cross(s))).transposed())(unit(a), (Vector(s) - unit(a) * Vector(s).dot(unit(a))).normalized())
    R = f(a, side) @ f(a0, s0).transposed(); b = P[n]; M = Matrix.Translation(c) @ R.to_4x4() @ Matrix.Scale(max(size, .001), 4) @ Matrix.Translation(-c0); b.matrix = M @ b.bone.matrix_local; rig.upd()
def foot(S, yaw, pitch):
    for b in ('Foot', 'ToeBase'): p = P[mx + S + b]; rig.upd(); h = p.head.copy(); p.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(pitch), 4, 'X') @ p.bone.matrix_local.to_3x3().to_4x4(); rig.upd()
def fingers(S, k, bar):
    c = (56, 74, 50) if bar else (68, 84, 52); pl = rig.palm(S)
    for i, f in enumerate(('Index', 'Middle', 'Ring', 'Pinky')): rig.curl(A, S, f, [q * k + (1 - k) * (4 + 3 * i) for q in c], pl)
    hb = P[mx + S + 'Hand']; ld = (hb.tail - hb.head).normalized(); nn = pl(A).normalized(); ac = (P[mx + S + 'HandPinky1'].head - P[mx + S + 'HandIndex1'].head).normalized()
    for i, (a, b, d) in enumerate(((.75, .75, -.05), (.45, .60, .65), (.05, .15, 1))) if k > .3 else (): rig.aim(A, mx + f'{S}HandThumb{i+1}', ld * a + nn * b + ac * d, 0, min(1, (k - .3) / .5))
BC = P['Bottle'].bone.head_local.copy(); BA = (P['Bottle'].bone.tail_local - BC).normalized()
def pose(tries=3, **kw):
    p = dict(GUARD, **kw); rig.clear(A); hp = P[mx + 'Hips']; h = hp.head.copy(); R = Matrix.Rotation(math.radians(p['yaw']), 4, 'Z') @ Matrix.Rotation(math.radians(p['tilt']), 4, 'X'); hp.matrix = Matrix.Translation(h + Vector(p['hip']) * U) @ R @ Matrix.Translation(-h) @ hp.matrix; rig.upd()
    for b in ('Spine', 'Spine1', 'Spine2'):
        rig.aim(A, mx + b, p['spine'], 0, .8)
        if p['twist']: rig.rot(A, mx + b, p['spine'], p['twist'] / 3)
    turn = max(-80, min(80, p['face'] - p['yaw'] - p['twist'])); rig.aim(A, mx + 'Neck', p['head'], 0, .8); rig.rot(A, mx + 'Neck', p['head'], turn * .4); rig.aim(A, mx + 'Head', p['head']); rig.rot(A, mx + 'Head', p['head'], turn * .6)
    for S, k in (('Left', 'l'), ('Right', 'r')):
        if p['legs']: up, lo = p['legs'][0 if S == 'Left' else 1]; rig.aim(A, mx + S + 'UpLeg', up); rig.aim(A, mx + S + 'Leg', lo); continue
        _, R = limb(mx + S + 'UpLeg', mx + S + 'Leg', Vector(p[k + 'f']) * U, p[k + 'k'], (0, 1, 0), .99); foot(S, p[k + 'fy'], p[k + 'fp'])
        if p[k + 'ff'] > .001:      # a lifted foot belongs to its shin, not to the floor
            q = P[mx + S + 'Foot']; m = (R @ Matrix.Rotation(math.radians(p[k + 'fp']), 3, 'X') @ q.bone.matrix_local.to_3x3()).to_quaternion(); now = q.matrix.to_quaternion(); q.matrix = Matrix.Translation(q.head) @ now.slerp(m if now.dot(m) > 0 else -m, min(1, p[k + 'ff'])).to_matrix().to_4x4(); rig.upd(); P[mx + S + 'ToeBase'].matrix_basis = Matrix()
    # right hand and pipe; the pipe never goes through the floor
    pd = unit(p['pd']); C = turned(mx + 'Spine2') @ MID
    for _ in range(3):
        R = reach('Right', C + Vector(p['rh']) * U, p['re'], lambda d: gripping('Right', d, pd, (0, -1, .3))); c = palm_at('Right', R)
        if p['roll'] or p['legs']: break
        lo_, hi_ = (15 * U - c.z) / (292 * U), (c.z - 15 * U) / (100 * U); z = max(lo_, min(max(hi_, lo_), pd.z))
        if abs(z - pd.z) < .003 or abs(z) >= 1: break
        f = Vector((pd.x, pd.y, 0)); f = f.normalized() if f.length > .01 else Vector((0, -1, 0)); pd = f * math.sqrt(1 - z * z) + Vector((0, 0, z))
    side = R @ REST['Right'].col[1]; a = pd
    if p['fly'] > .001: s = math.radians(p['spin']); a = pd.lerp(Vector((0, -math.cos(s), math.sin(s))), min(1, p['fly'])).normalized(); c = c.lerp(Vector(p['pp']) * U, min(1, p['fly'])); side = Vector((1, 0, .01))
    put('Pipe', c, a, side, GC * U, GA, GN, p['ps']); P['Cigarette'].scale = [max(p['cs'], .001)] * 3
    # left hand: free, on the pipe, or round the bottle
    bar = max(p['lg'], p['bh']); free = C + Vector(p['lh']) * U; ax = pd * (1 if p['ls'] > 0 else -1) if p['lg'] > p['bh'] else unit(p['bd']); Rl = None
    def ori(d): f = open_hand('Left', d, p['lp']); return f if bar < .001 else slerp(f, gripping('Left', d, ax, (0, -1, .3)), min(1, bar))
    for i in range(4 if p['lg'] > .001 else 1):
        t = free
        if p['lg'] > .001: Rg = Rl or gripping('Left', unit(c + a * p['lo'] * U - P[mx + 'LeftArm'].head), ax, (0, -1, .3)); t = free.lerp(c + a * p['lo'] * U - (Rg @ REST['Left'].col[0]) * 45 * U - (Rg @ REST['Left'].col[1]) * 16 * U, min(1, p['lg']))
        Rl = reach('Left', t, p['le'], ori)
    if p['bh'] > .001:
        M = turned(mx + 'Hips'); bc = M @ BC; ba = M.to_3x3() @ BA; g = min(1, p['bh']); hc = palm_at('Left', Rl, 45, 23); put('Bottle', bc.lerp(hc, g), ba.lerp(unit(p['bd']), g), (M.to_3x3() @ Vector((1, 0, 0))).lerp(-(Rl @ REST['Left'].col[1]), g), BC, BA, Vector((1, 0, 0)))
    if tries and not p['roll']:      # keep the soles (or, lying down, the whole body) on or above the floor
        if p['legs']: z = min(min(q) for q in heights(WHOLE)); fix = dict(hip=add(p['hip'], 0, 0, -z / U)) if z < -.002 else {}
        else: q = heights(SOLE)[0]; zl = q[LEFT].min(); zr = q[~LEFT].min(); fix = {k: add(p[k], 0, 0, -z / U) for k, z in (('lf', zl), ('rf', zr)) if z < -.002}
        if fix: return pose(**{**kw, **fix, 'tries': tries - 1})
    fingers('Right', p['rc'], True); fingers('Left', p['lc'], bar > .4); rig.upd()
    if p['roll']:      # the whole curled body goes over, always touching the floor
        c = turned(mx + 'Spine1') @ P[mx + 'Spine1'].bone.head_local; w = ease(0, 40, p['roll']) * (1 - ease(320, 360, p['roll'])); hp.matrix = Matrix.Translation(c) @ Matrix.Rotation(math.radians(p['roll']), 4, 'X') @ Matrix.Translation(-c) @ hp.matrix; z = min(q.min() for q in heights(ROLL)); hp.matrix = Matrix.Translation((0, 0, -z if z < 0 else -z * w)) @ hp.matrix; rig.upd()

FRAMES = {}; NUM = [k for k, v in GUARD.items() if v is not None]
SOFT = {'BandanaL': (.10, 46, .30), 'BandanaR': (.11, 46, .30), 'Rosary': (.12, 26, .45), 'Rope': (.12, 30, .55), 'VestL': (.13, 24, .28), 'VestR': (.13, 24, .28), 'VestBack': (.13, 22, .28)}   # stiffness per frame, most degrees of swing, how much it hangs straight down
def params(keys, loop, lag):
    """every pose value on a smooth curve through the keys; hands, head and chest trail the hips a little"""
    end = keys[-1][0]; C = {}
    for k in NUM:
        rows = [(f, *np.atleast_1d(np.array(dict(GUARD, **kw)[k], float))) for f, kw in keys]
        if loop: rows = [(f - end, *r) for f, *r in rows[:-1]] + rows + [(f + end, *r) for f, *r in rows[1:]]
        C[k] = rows
    def at(f):
        r = {}
        for k in NUM: v = np.atleast_1d(curve(C[k], np.array([f - lag.get(k, 0)], float)).reshape(-1)); r[k] = float(v[0]) if len(v) == 1 else tuple(float(x) for x in v)
        return r
    return at
def limp(end, loop):
    """loose cloth: each tip is a damped spring pulled towards where the body wants it"""
    fr = list(range(end + 1)); tgt = {n: [] for n in SOFT}
    for f in fr:
        sc.frame_set(f)
        for n in SOFT: b = P[n]; rest = b.parent.matrix @ b.parent.bone.matrix_local.inverted() @ b.bone.matrix_local; d = (rest.to_3x3() @ Vector((0, 1, 0))).normalized(); tgt[n].append((rest, rest.translation.copy(), d.lerp(Vector((0, 0, -1)), SOFT[n][2]).normalized(), d))
    for n, (k, most, _) in SOFT.items():
        L = P[n].bone.length; tip = tgt[n][0][1] + tgt[n][0][2] * L; v = Vector(); prev = None
        for lap in range(3 if loop else 1):
            for f in fr:
                rest, h, d, own = tgt[n][f]; v += (h + d * L - tip) * k; v *= .74; tip = tip + v; e = (tip - h).normalized(); a = math.degrees(own.angle(e)) if e.length else 0
                if a > most: e = own.slerp(e, most / a); tip = h + e * L
                if lap < (2 if loop else 0): continue
                q0 = rest.to_3x3().to_quaternion(); q = q0.inverted() @ own.rotation_difference(e) @ q0; q = -q if prev and prev.dot(q) < 0 else q; prev = q; P[n].rotation_mode = 'QUATERNION'; P[n].rotation_quaternion = q; P[n].keyframe_insert('rotation_quaternion', frame=f)
def key(last, f):
    for b in P:
        if b.name in HELP or b.name in SOFT: continue
        b.rotation_mode = 'QUATERNION'; q = b.rotation_quaternion.copy()
        if b.name in last and last[b.name].dot(q) < 0: b.rotation_quaternion = -q
        last[b.name] = b.rotation_quaternion.copy(); b.keyframe_insert('rotation_quaternion', frame=f)
        if b.name in PROPS or b.name == mx + 'Hips': b.keyframe_insert('location', frame=f)
        if b.name in ('Pipe', 'Cigarette'): b.keyframe_insert('scale', frame=f)
LAG = dict(head=.8, face=.8); SWAY = dict(lh=3, rh=4, head=4, face=4, spine=2, pd=5)
def glide(end):
    """rolling over knees, back and helmet changes height in jumps: ease the hips' path, then lift smoothly whatever dips into the floor"""
    hp = P[mx + 'Hips']; L = []; t = np.arange(end + 1)
    def soft(v, s): w = np.exp(-.5 * ((t[:, None] - t[None]) / s) ** 2); out = (w @ v) / w.sum(1)[:, None]; k = np.clip(np.minimum(t, end - t) / 4, 0, 1)[:, None]; return v * (1 - k) + out * k
    for f in t: sc.frame_set(int(f)); L.append(hp.matrix.translation[:])
    L = soft(np.array(L), 1.8)
    def write():
        for f in t: sc.frame_set(int(f)); m = hp.matrix.copy(); m.translation = Vector(L[f]); hp.matrix = m; hp.keyframe_insert('location', frame=int(f))
    write()
    for _ in range(3):
        dip = []
        for f in t: sc.frame_set(int(f)); dip.append(max(0, -min(q.min() for q in heights(ROLL))))
        if max(dip) < .002: break
        near = np.array([max(dip[max(0, f - 2):f + 3]) for f in t])[:, None]; L[:, 2] += soft(near, 1.2)[:, 0]; write()
def clip(name, keys, loop=False, lag=LAG):
    if ONLY and name not in ONLY: return
    act = bpy.data.actions.new(name); act.use_fake_user = True; A.animation_data_create(); A.animation_data.action = act; last = {}; end = FRAMES[name] = keys[-1][0]
    if any(kw.get('legs') for _, kw in keys):      # falling: blend whole poses, then lift anything that dips into the floor
        for f, kw in keys: pose(**kw); key(last, f)
        hp = P[mx + 'Hips']; L = []
        for f in range(end + 1): sc.frame_set(f); z = min(q.min() for q in heights(WHOLE)); hp.matrix = Matrix.Translation((0, 0, max(0, -z))) @ hp.matrix; L.append(hp.location.copy())
        for f, v in enumerate(L): hp.location = v; hp.keyframe_insert('location', frame=f)
    else:
        at = params(keys, loop, lag)
        for f in range(end + 1): pose(**at(f)); key(last, f)
        if any(kw.get('roll') for _, kw in keys): glide(end)
    limp(end, loop)
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'boybakal_moves.py')).read(), 'boybakal_moves.py', 'exec'))
for o in MESH: o.hide_viewport = False
if ONLY: bpy.ops.wm.save_as_mainfile(filepath=OUT + '/view.blend'); print('OB saved', list(FRAMES)); sys.exit()

# --- nothing may sink into the floor
for a in bpy.data.actions:
    A.animation_data.action = a; A.animation_data.action_slot = a.slots[0]; z = 9
    for f in range(0, FRAMES[a.name] + 1): sc.frame_set(f); z = min(z, min(q.min() for q in heights(WHOLE)))
    print('OB clip', a.name, 'frames', FRAMES[a.name], 'lowest point %.3f m' % z)
A.animation_data.action = None; rig.clear(A); A.name = 'BoyBakal'; os.makedirs(OUT, exist_ok=True); sc.render.fps = 60; sc.frame_start = 0; sc.frame_end = 60
bpy.ops.object.select_all(action='DESELECT'); A.select_set(True); [o.select_set(True) for o in MESH]; bpy.context.view_layer.objects.active = A
bpy.ops.export_scene.fbx(filepath=OUT + '/BoyBakal.fbx', use_selection=True, object_types={'ARMATURE', 'MESH'}, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', add_leaf_bones=False, use_armature_deform_only=False,
    mesh_smooth_type='OFF', use_mesh_modifiers=False, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0, path_mode='STRIP')
print('OB fbx MB', round(os.path.getsize(OUT + '/BoyBakal.fbx') / 1e6, 2), 'meshes', len(MESH), 'clips', len(FRAMES))
