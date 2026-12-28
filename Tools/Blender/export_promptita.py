"""Builds PROMPTITA's fight clips and exports the Unity FBX.
Blender -b --factory-startup -P export_promptita.py -- <promptita folder> <output folder> [clip,clip,...]
Attacks strike between 40% and 60% of their length; the game retimes the three parts to each move's data. Naming clips builds only those and saves a .blend for viewing; +keep builds everything and saves that .blend too."""
import sys, os, math, subprocess, tempfile
args = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = args[0], args[1]; ONLY = args[2].split(',') if len(args) > 2 and args[2][0] not in '@+' else None; KEEP = '+keep' in args; PART = args[2][1:] if len(args) > 2 and args[2].startswith('@') else None      # @k/n:file = helper process that works out every n-th clip
sys.path[:0] = [SRC + '/source', SRC + '/../suga-roll/source']
import bpy, bmesh, rig, numpy as np
from mathutils import Vector, Matrix, Quaternion
from lib import K, curve
bpy.ops.wm.open_mainfile(filepath=SRC + '/PROMPTITA.blend')
A = bpy.data.objects['Promptita_Armature']; sc = bpy.context.scene; mx = 'mixamorig:'; U = K; P = A.pose.bones; MESH = [o for o in bpy.data.objects if o.type == 'MESH']
rig.F = 1.0; rig.refine.FLAPS[:] = []; HELP = {n for n, _, _ in rig.refine.helpers()}; PIX = [f'Pix{i:02d}' for i in range(20)]; WALL = [f'Wall{i + 1}' for i in range(6)]; WORLD = ['Cat', 'Sun', 'Loader', 'Flash', 'Ghost', *WALL, *PIX]; MOVED = {'Phone', 'LeftArmSleeve', 'RightArmSleeve', *WORLD}      # bones that also change place or size
BONE = [b.name for b in P if b.name not in HELP and 'HeadTop' not in b.name]

# --- the inked outline has no business inside the armpit and elbow creases, where it would show as black specks
o = bpy.data.objects['PR_Ink_Body']; bm = bmesh.new(); bm.from_mesh(o.data); J = {S + b: A.data.bones[mx + S + b].head_local / U for S in ('Left', 'Right') for b in ('Arm', 'ForeArm')}; bad = []
for f in bm.faces:
    c = f.calc_center_median() / U; S = 'Left' if c.x > 0 else 'Right'; a = c - J[S + 'Arm']; e = c - J[S + 'ForeArm']
    if (a.length < 80 and a.z < 0 and abs(c.x) < abs(J[S + 'Arm'].x) + 14) or (e.length < 30 and e.y < -6): bad.append(f)
bmesh.ops.delete(bm, geom=bad, context='FACES'); bm.to_mesh(o.data); bm.free()

def skin(names, above=-1):
    """rest points and weights, so the lowest point of a pose can be worked out without drawing the mesh"""
    r = []
    for n in names:
        o = bpy.data.objects[n]; G = [g.name for g in o.vertex_groups]; W = np.zeros((len(o.data.vertices), len(G))); X = np.array([v.co for v in o.data.vertices]); k = X[:, 2] > above * U
        for v in o.data.vertices:
            for g in v.groups: W[v.index, g.group] = g.weight
        r.append((np.c_[X, np.ones(len(W))][k], W[k], G))
    return r
def heights(sk):
    rig.upd(); out = []
    for V, W, G in sk:
        z = np.zeros(len(V))
        for j, g in enumerate(G): z += W[:, j] * (V @ np.array(P[g].matrix @ P[g].bone.matrix_local.inverted())[2])
        out.append(z)
    return out
SOLE = skin(('PR_Soles',)); LEFT = SOLE[0][0][:, 0] > 0; WHOLE = skin(('PR_Soles', 'PR_Straps', 'PR_Legs', 'PR_Body', 'PR_Hair')) + skin(('PR_Dress',), 480)
for o in MESH: o.hide_viewport = True    # keeps posing fast

# --- posing. She faces -Y; +X is her left. Distances in drawing pixels (936 = 1.72 m).
add = lambda v, *d: tuple(a + b for a, b in zip(v, d)); unit = lambda v: Vector(v).normalized()
# lh, rh: wrists measured from the middle of the shoulders. le/re, lk/rk: where elbows and knees point. lp/rp: where the palms face. ld/rd: what is added to the forearm's direction to bend the hand.
# ph: the phone in her right (0) or left (1) hand; pu: where its top points, as far as the palm lets it; po: how far its middle lies beyond the palm that way. The screen always looks away from the palm.
# lc/rc: how closed a free hand is. sl: sleeves open like wings. spin: whole body about the vertical. bs: size of her whole body (she breaks into pixels when it goes to 0).
# Things made of light, all in place on the floor: c* the cat (cs size, ce 0 at the phone .. 1 at ct, cd where it flies, cw wing beats, cu roll); s* the sun (ss size, so from the phone, sf facing, sn turn); lo/la the loading wheel;
# fs the flash at the phone; g* her pixel copy (gs size, gp place, gy turn, ga arm, gx lean); wl courses of the wall, wy its distance; p* loose pixels (px size, pc middle, pr spread, pt flicker, pw drift).
GUARD = dict(hip=(0, 4, -34), yaw=-36, tilt=0, spine=(.02, -.14, .99), twist=0, head=(0, -.10, 1), face=-14,
             lf=(60, -92, 58), rf=(-76, 98, 64), lfy=-6, rfy=-50, lfp=0, rfp=10, lff=0, rff=0, lk=(.25, -1, .1), rk=(-.5, -.9, .1),
             lh=(72, -142, -36), rh=(-96, -112, -52), le=(.75, .25, -1), re=(-.8, .55, -.8), lp=(-.30, -.85, -.25), ld=(0, .1, .75), rp=(-.55, -.80, .05), rd=(.05, .05, .85),
             ph=0, pu=(0, .08, 1), po=12, lc=.16, rc=.16, sl=0, spin=0, bs=1, legs=None,
             cs=0, ce=0, ct=(0, -300, 600), cd=(0, -1, .1), cw=0, cu=0, ss=0, so=(0, -70, 0), sf=(-.55, -.83, .06), sn=0, lo=0, la=0, fs=0, gs=0, gp=(0, 0, 0), gy=0, ga=0, gx=0, wl=0, wy=-235,
             px=0, pc=(0, 0, 560), pr=(90, 60, 300), pt=0, pw=(0, 0, 0))
MID = [P[mx + S + 'Arm'].bone.head_local.copy() for S in ('Left', 'Right')]; MID = (MID[0] + MID[1]) / 2; q_ = A.data['phone']; FC, FA, FN = Vector(q_[0:3]), Vector(q_[3:6]), Vector(q_[6:9]); q_ = A.data['rest']; CC, SC, LC, FL, GC, PXC, WC = (Vector(q_[i:i + 3]) for i in range(0, 21, 3)); GEN = np.random.default_rng(6); SPOT = GEN.uniform(-1, 1, (20, 3)); WHEN = GEN.uniform(0, 1, 20); BIG = GEN.uniform(.55, 1.25, 20)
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
def slerp(A_, B_, t): q, r = A_.to_quaternion(), B_.to_quaternion(); return q.slerp(r if q.dot(r) >= 0 else -r, t).to_matrix()
def reach(S, t, pole, ori):
    """arm to a wrist position; ori(forearm direction) says how the hand is turned. The forearm carries most of the twist"""
    rig.upd(); chest = turned(mx + 'Spine2'); sh = P[mx + S + 'Shoulder']; sh.matrix_basis = Matrix(); b = sh.bone; ab = P[mx + S + 'Arm'].bone; full = ab.length + P[mx + S + 'ForeArm'].bone.length; D = t - chest @ ab.head_local; k = .10 + .50 * ease(.70, 1.15, D.length / full)
    rig.aim(A, mx + S + 'Shoulder', (chest.to_3x3() @ (b.tail_local - b.head_local)).normalized() + D.normalized() * k); d, Rf = limb(mx + S + 'Arm', mx + S + 'ForeArm', t, pole, (0, -1, 0), .997); R = ori(d); n0 = rig.palm(S)(A).normalized(); rest_n = REST[S].col[1]; cur = Rf @ rest_n; want = R @ rest_n
    cur = cur - d * cur.dot(d); want = want - d * want.dot(d); a = math.degrees(math.atan2(d.dot(cur.cross(want)), cur.dot(want))) if want.length > .05 else 0; rig.rot(A, mx + S + 'ForeArm', d, max(-125, min(125, a)) * .72); hb = P[mx + S + 'Hand']; hb.matrix = Matrix.Translation(hb.head) @ (R @ hb.bone.matrix_local.to_3x3()).to_4x4(); rig.upd(); return R
def palm_at(S, R, dist=45, off=16): w = P[mx + S + 'Hand'].head; return w + (R @ REST[S].col[0]) * dist * U + (R @ REST[S].col[1]) * off * U
def put(n, c, a, side, c0, a0, s0, size=1., now=True):
    """a prop: its rest centre, axis and side go to c, a, side"""
    f = lambda a, s: (lambda a, s: Matrix((a, s, a.cross(s))).transposed())(unit(a), (Vector(s) - unit(a) * Vector(s).dot(unit(a))).normalized())
    R = f(a, side) @ f(a0, s0).transposed(); b = P[n]; M = Matrix.Translation(c) @ R.to_4x4() @ Matrix.Scale(max(size, .001), 4) @ Matrix.Translation(-c0); b.matrix = M @ b.bone.matrix_local
    if now: rig.upd()
def foot(S, yaw, pitch):
    for b in ('Foot', 'ToeBase'): p = P[mx + S + b]; rig.upd(); h = p.head.copy(); p.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(pitch), 4, 'X') @ p.bone.matrix_local.to_3x3().to_4x4(); rig.upd()
def fingers(S, k, hold, pa=0, at=None):
    """free hand: k = how closed. Holding the phone: straight behind it, tips round its far edge, thumb over the near one"""
    pl = rig.palm(S); c2 = math.cos(math.radians(pa)) ** 2; g_ = [a + (b - a) * c2 for a, b in ((2, 5), (5, 26), (6, 42))]
    for i, f in enumerate(('Index', 'Middle', 'Ring', 'Pinky')): rig.curl(A, S, f, [(q * k + (1 - k) * (4 + 4 * i)) * (1 - hold) + g * hold for q, g in zip((68, 84, 52), g_)], pl)
    hb = P[mx + S + 'Hand']; ld = (hb.tail - hb.head).normalized(); nn = pl(A).normalized(); ac = (P[mx + S + 'HandPinky1'].head - P[mx + S + 'HandIndex1'].head).normalized(); t = max(hold, min(1, max(0, (k - .3) / .5)))
    q_ = lambda v: ((v - at[0]).dot(at[1].cross(at[2])) / U, (v - at[0]).dot(at[1]) / U, (v - at[0]).dot(at[2]) / U); over = lambda v: max(abs(q_(v)[0]) - 31, abs(q_(v)[1]) - 56)       # over < 0: in front of or behind the phone, not beside it
    lie = 0.
    if hold > .5:      # nothing may go through the phone: open a finger until it lies behind it, and lay the thumb flat when it starts behind the phone
        for f in ('Index', 'Middle', 'Ring', 'Pinky'):
            for _ in range(24):
                rig.upd(); B = [P[mx + f'{S}Hand{f}{i}'] for i in (1, 2, 3)]
                if all(over(v) > 3 or q_(v)[2] < -11.5 for b in B for v in (b.head.lerp(b.tail, .5), b.tail)): break
                rig.curl(A, S, f, [-2.5, -2.5, -2.], pl)
        rig.upd(); lie = (1 - ease(-15, -8, over(P[mx + S + 'HandThumb2'].head))) * ease(.5, .8, hold)
    if t > 0:
        for i, (g, c) in enumerate(zip(((.45, .80, -.40), (.70, .60, .15), (.75, .15, .55)), ((.75, .75, -.05), (.45, .60, .65), (.05, .15, 1)))): a, b, d = ((x * (1 - lie) + z * lie) * hold + y * (1 - hold) for x, y, z in zip(g, c, (.93, -.02 - .10 * (i == 0), -.36))); rig.aim(A, mx + f'{S}HandThumb{i+1}', ld * a + nn * b + ac * d, 0, t)
def in_hand(S, R, p):
    """middle, top and screen of the phone lying in this hand"""
    h, n = R @ REST[S].col[0], R @ REST[S].col[1]; a = h.cross(n) if S == 'Right' else n.cross(h); top = Vector(p['pu']); top = top - n * top.dot(n) + a * .02; top.normalize(); p['pa'] = math.degrees(math.atan2(-top.dot(h), top.dot(a))); return palm_at(S, R, 44, 15) + top * p['po'] * U, top, n
def lights(p, pc, spin):
    """everything that is not held by her"""
    up, fw = Vector((0, 0, 1)), Vector((0, -1, 0)); s = max(p['cs'], .001); d = unit(p['cd']); c = pc.lerp(Vector(p['ct']) * U, ease(0, 1, p['ce'])); side = Matrix.Rotation(math.radians(p['cu']), 3, d) @ (up if abs(d.z) < .95 else Vector((0, 1, 0))); put('Cat', c, d, side, CC * U, fw, up, s)
    if s > .01:
        w = 2 * math.pi * p['cw']; nose = d
        for q, k in (('L', 1), ('R', -1)): rig.rot(A, f'CatWing{q}1', nose, k * -(38 - 48 * math.cos(w))); rig.rot(A, f'CatWing{q}2', nose, k * -(8 - 34 * math.cos(w - .9)))
        x = d.cross(up).normalized(); rig.rot(A, 'CatTail1', x, 14 * math.sin(w)); rig.rot(A, 'CatTail2', x, 20 * math.sin(w - 1))
    f = unit(p['sf']); a = up - f * up.dot(f); put('Sun', pc + Vector(p['so']) * U, Matrix.Rotation(math.radians(p['sn']), 3, f) @ a.normalized(), f, SC * U, up, fw, p['ss'])
    hd = P[mx + 'Head']; f = Vector((-1, -.45, 0)).normalized(); put('Loader', hd.head + Vector((0, 0, 178 * U)), Matrix.Rotation(-math.radians(math.floor(p['la'] / 36 + .01) * 36), 3, f) @ up, f, LC * U, up, fw, p['lo'])
    put('Flash', pc + Vector((-.5, -.8, 0)) * 26 * U, Matrix.Rotation(math.radians(20 * p['fs']), 3, f) @ up, f, FL * U, up, fw, p['fs'])
    a = math.radians(p['gx']); y = math.radians(p['gy']); f = Vector((math.sin(y), -math.cos(y), 0)); put('Ghost', Vector(p['gp']) * U, f * math.sin(a) + up * math.cos(a), f * math.cos(a) - up * math.sin(a), GC * U, up, fw, p['gs'])
    if p['ga'] and p['gs'] > .01: rig.rot(A, 'GhostArm', f.cross(up).normalized(), p['ga'])
    f = Vector((-.42, -.91, 0))
    for i, n in enumerate(WALL): k = ease(0, 1, p['wl'] - i); put(n, Vector((0, p['wy'], 90 * i + 150 * (1 - k) ** 2)) * U, up, f, WC * U + up * 90 * i * U, up, fw, k, False)
    for i, n in enumerate(PIX):      # each pixel sits still for a moment, goes out, and turns up somewhere else
        t = p['pt'] + WHEN[i]; j = math.floor(t); u = t - j; j %= 4; q = SPOT[(i * 7 + j * 3) % 20]; r = SPOT[(i * 3 + j * 11) % 20]; on = min(1, u * 5) * min(1, (1 - u) * 3); put(n, Vector([m + s_ * (a_ * .8 + b_ * .3) + w * u for m, s_, a_, b_, w in zip(p['pc'], p['pr'], q, r, p['pw'])]) * U, up, (-.6, -.8, 0), PXC * U, up, fw, max(0, p['px']) * BIG[i] * on, False)
    rig.upd()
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
    C = turned(mx + 'Spine2') @ MID; ph = ease(0, 1, p['ph']); H = {}
    for S, k in (('Right', 'r'), ('Left', 'l')):
        def ori(d, S=S, k=k):
            h = unit(d + Vector(p[k + 'd'])); a = math.degrees(d.angle(h)); return open_hand(S, d.slerp(h, 74 / a) if a > 74 else h, p[k + 'p'])
        R = reach(S, C + Vector(p[k + 'h']) * U, p[k + 'e'], ori); H[S] = in_hand(S, R, p); f = 1 + .75 * max(0, p['sl']); P[S + 'ArmSleeve'].scale = (f, 1 + .22 * max(0, p['sl']), f)
    (c0, a0, n0), (c1, a1, n1) = H['Right'], H['Left']
    if ph <= 0: put('Phone', c0, a0, n0, FC * U, FA, FN)
    elif ph >= 1: put('Phone', c1, a1, n1, FC * U, FA, FN)
    else: put('Phone', c0.lerp(c1, ph), a0.lerp(a1, ph), n0.lerp(n1, ph), FC * U, FA, FN)
    if tries:      # keep the soles (or, lying down, the whole body) on or above the floor
        if p['legs']: z = min(min(q) for q in heights(WHOLE)); fix = dict(hip=add(p['hip'], 0, 0, -z / U)) if z < -.002 else {}
        else: q = heights(SOLE)[0]; zl = q[LEFT].min(); zr = q[~LEFT].min(); fix = {k: add(p[k], 0, 0, -z / U) for k, z in (('lf', zl), ('rf', zr)) if z < -.002}
        if fix: return pose(**{**kw, **fix, 'tries': tries - 1})
    fingers('Right', p['rc'], ease(.65, .35, ph) if ph > .35 else 1., p['pa'], H['Right']); fingers('Left', p['lc'], ease(.35, .65, ph), p['pa'], H['Left']); rig.upd()
    if p['spin']: hp.matrix = Matrix.Translation(Vector((0, hp.head.y, 0))) @ Matrix.Rotation(math.radians(p['spin']), 4, 'Z') @ Matrix.Translation(Vector((0, -hp.head.y, 0))) @ hp.matrix; rig.upd()
    q = P['Phone']; lights(p, q.head.copy(), p['spin'])

FRAMES = {}; NUM = [k for k, v in GUARD.items() if v is not None]
# hanging cloth, outer pieces last: stiffness per frame, most degrees of swing, how much it hangs straight down, damping
SOFT = [{'Lanyard1': (.20, 130, .94, .88)}, {'Lanyard2': (.18, 60, .80, .88)}]; LOOSE = {n for g in SOFT for n in g}
NS = 12; CLOTH = [[f'Skirt{i:02d}_{k}' for k in range(3)] for i in range(NS)]; CL = {n for c in CLOTH for n in c}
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
def bend(n, own, e, rest, prev, f):
    q0 = rest.to_3x3().to_quaternion(); q = q0.inverted() @ own.rotation_difference(e) @ q0; q = -q if prev and prev.dot(q) < 0 else q; P[n].rotation_mode = 'QUATERNION'; P[n].rotation_quaternion = q; P[n].keyframe_insert('rotation_quaternion', frame=f); return q
def limp(end, loop):
    """towel ends: each tip is a damped spring pulled towards where the body wants it"""
    fr = list(range(end + 1))
    for group in SOFT:
        tgt = {n: [] for n in group}
        for f in fr:
            sc.frame_set(f)
            for n in group: b = P[n]; rest = b.parent.matrix.normalized() @ (b.parent.bone.matrix_local.inverted() @ b.bone.matrix_local); rest.translation = b.head.copy(); d = (rest.to_3x3() @ Vector((0, 1, 0))).normalized(); tgt[n].append((rest, rest.translation.copy(), d.lerp(Vector((0, 0, -1)), group[n][2]).normalized(), d))
        for n, (k, most, _, damp) in group.items():
            L = P[n].bone.length; tip = tgt[n][0][1] + tgt[n][0][2] * L; v = Vector(); prev = None
            for lap in range(3 if loop else 1):
                for f in fr:
                    rest, h, d, own = tgt[n][f]; v += (h + d * L - tip) * k; v *= damp; tip = tip + v; e = (tip - h).normalized(); a = math.degrees(own.angle(e)) if e.length else 0
                    if a > most: e = own.slerp(e, most / a); tip = h + e * L
                    if h.z + e.z * L < 3 * U and h.z > 3 * U: z = (3 * U - h.z) / L; w = Vector((e.x, e.y, 0)).normalized() * math.sqrt(max(0, 1 - z * z)); e = Vector((w.x, w.y, z)); tip = h + e * L      # not through the floor
                    if lap < (2 if loop else 0): continue
                    prev = bend(n, own, e, rest, prev, f)
# --- the skirt: twelve strips of cloth tied to each other, falling under gravity and pushed out by her legs
R0 = np.array([[np.array(P[n].bone.head_local) for n in c] + [np.array(P[c[2]].bone.tail_local)] for c in CLOTH]) / U; LEN = np.linalg.norm(np.diff(R0, axis=1), axis=2); SIDE = np.linalg.norm(np.roll(R0, -1, 0) - R0, axis=2); STIFF = np.array([0, .10, .045, .022])[None, :, None]
LEGB = [(mx + S + b, r0, r1) for S in ('Left', 'Right') for b, r0, r1 in (('UpLeg', 58, 42), ('Leg', 42, 27))]
def push(X, legs, gap):
    """how far each point must move to clear the legs"""
    D = np.zeros_like(X)
    for a, b, r0, r1 in legs: ab = b - a; t = np.clip(((X - a) @ ab) / (ab @ ab), 0, 1); q = X + D - a - t[..., None] * ab; d = np.linalg.norm(q, axis=-1); w = np.maximum(r0 + (r1 - r0) * t + gap - d, 0); D += q / np.maximum(d, 1e-6)[..., None] * w[..., None]
    return D
def skirt(end, loop, sub=6):
    H, G = [], []
    for f in range(end + 1): sc.frame_set(f); H.append(np.array(turned(mx + 'Hips'))); G.append([(np.array(P[n].head) / U, np.array(P[n].tail) / U, r0, r1) for n, r0, r1 in LEGB])
    L0 = [(np.array(P[n].bone.head_local) / U, np.array(P[n].bone.tail_local) / U, r0, r1) for n, r0, r1 in LEGB]; H = np.array(H); at = lambda M: R0 @ M[:3, :3].T + M[:3, 3] / U; X = R0.copy(); V_ = np.zeros_like(X); g = 5338 / (60 * sub) ** 2; run = []
    def step(M, legs):
        nonlocal X, V_
        T = at(M); old = X.copy(); hit = np.zeros(X.shape[:2]); X = X + V_ * .955; X[..., 2] -= g; X[:, 0] = T[:, 0]; X += (T - X) * (1 - (1 - STIFF) ** (1. / sub))
        for _ in range(5):
            d = np.diff(X, axis=1); l = np.linalg.norm(d, axis=2, keepdims=True); c = d * (1 - LEN[..., None] / np.maximum(l, 1e-6)); w = np.array([0, .5, .5])[None, :, None]; X[:, :-1] += c * w; X[:, 1:] -= c * (1 - w)
            for k in (0, 1):      # cloth this thick does not fold up like an accordion
                d = X[:, k + 2] - X[:, k]; l = np.linalg.norm(d, axis=1, keepdims=True); short = np.maximum((LEN[:, k] + LEN[:, k + 1])[:, None] * .80 - l, 0) * d / np.maximum(l, 1e-6); X[:, k + 2] += short * (1. if k == 0 else .5); X[:, k] -= short * (0 if k == 0 else .5)
            d = np.roll(X, -1, 0) - X; l = np.linalg.norm(d, axis=2, keepdims=True); want = np.clip(l, SIDE[..., None] * .72, SIDE[..., None] * np.array([1.1, 1.35, 1.6, 1.7])[None, :, None]); c = d * (1 - want / np.maximum(l, 1e-6)) * .5; c[:, 0] = 0; X += c; X -= np.roll(c, 1, 0)
            D = push(X, legs, 13); X[:, 1:] += D[:, 1:]; hit[:, 1:] += np.linalg.norm(D[:, 1:], axis=2); m = (X[:, 1:] + X[:, :-1]) / 2; D = push(m, legs, 13); X[:, 1:] += D; m = (X + np.roll(X, -1, 0)) / 2; D = push(m, legs, 12); D[:, 0] = 0; X += D * .8; X += np.roll(D, 1, 0) * .8; X[:, 0] = T[:, 0]; X[..., 2] = np.maximum(X[..., 2], 5)
        V_ = np.clip(X - old, -6, 6) * np.where(hit > .02, .45, 1.)[..., None]; still = np.linalg.norm(V_, axis=2, keepdims=True); V_ *= np.clip((still - .06) / .10, 0, 1)      # cloth resting on a leg sticks to it, and settles instead of trembling
        carry(legs, T, .30)
    def carry(legs, T, k):
        """a leg that swings up takes the cloth along: the strips on its side lie over the thigh and hang down left and right of it"""
        mid = T[:, 0].mean(0); out_ = T[:, 0] - mid; out_[:, 2] = 0; out_ /= np.linalg.norm(out_, axis=1)[:, None]
        for (a, b, ra, rb), (c, e, rc, rd) in (legs[0:2], legs[2:4]):
            d = (b - a) / np.linalg.norm(b - a); d2 = (e - c) / np.linalg.norm(e - c); r = float(np.clip((d[2] + .50) / .60, 0, 1)); r = r * r * (3 - 2 * r); h = np.array([d[0], d[1], 0]); n = np.linalg.norm(h)
            if r < .01 or n < .05: continue
            h /= n; s = np.array([-h[1], h[0], 0]); u = np.array([0, 0, 1.]) - d * d[2]; u /= np.linalg.norm(u); fi = np.arctan2(out_ @ s, out_ @ h); w = np.clip((np.cos(fi) - .05) / .55, 0, 1); w = w * w * (3 - 2 * w) * r; L1 = np.linalg.norm(b - a); ro = np.cos(fi * 1.25)[:, None] * u + np.sin(fi * 1.25)[:, None] * s
            for j, t in ((1, 74), (2, 152), (3, 228)): q = a + d * min(t, L1) + d2 * max(0, t - L1); rr = ra + (rb - ra) * min(1, t / L1) if t < L1 else rc + (rd - rc) * (t - L1) / L1; tg = q + ro * (rr + 15) - np.array([0, 0, 1.]) * (np.abs(np.sin(fi * 1.25)) * 26)[:, None]; X[:, j] += (tg - X[:, j]) * (w * k)[:, None]
    legs = lambda f, u: [(a0 + (a1 - a0) * u, b0 + (b1 - b0) * u, r0, r1) for (a0, b0, r0, r1), (a1, b1, _, _) in zip(G[f], G[min(f + 1, end)])]
    for i in range(200): u = min(1, i / 130); step(np.eye(4) + (H[0] - np.eye(4)) * u, [(a0 + (a1 - a0) * u, b0 + (b1 - b0) * u, r0, r1) for (a0, b0, r0, r1), (a1, b1, _, _) in zip(L0, G[0])])      # she starts standing inside the skirt and moves into the first pose
    for lap in range(3 if loop else 1):
        run = [X.copy()]
        for f in range(end):
            for s in range(sub): u = (s + 1) / sub; step(H[f] + (H[f + 1] - H[f]) * u, legs(f, u))
            run.append(X.copy())
    run = np.array(run)
    if loop: run = run + (run[0] - run[-1])[None] * (np.linspace(0, 1, end + 1) ** 2)[:, None, None, None]
    sg = min(6, end / 10) if loop else 1.7; n = min(end - 1, int(sg * 2.6)); k = np.exp(-(np.arange(-n, n + 1) / sg) ** 2 / 2); k /= k.sum(); pad = np.concatenate([run[-1 - n:-1] if loop else np.repeat(run[:1], n, 0), run, run[1:1 + n] if loop else np.repeat(run[-1:], n, 0)]); run = sum(w * pad[i:i + end + 1] for i, w in enumerate(k)); prev = {}
    for gap in (19, 18, 12):      # smoothing may have drawn the cloth back into a leg: clear it, soften that, and clear it once more
        for f in range(end + 1):
            X = run[f]; carry(G[f], at(H[f]), .5)
            for _ in range(6):
                D = push(X, G[f], gap); X[:, 1:] += D[:, 1:]; D = push((X[:, 1:] + X[:, :-1]) / 2, G[f], gap); X[:, 1:] += D; D = push((X + np.roll(X, -1, 0)) / 2, G[f], gap); D[:, 0] = 0; X += D * .8; X += np.roll(D, 1, 0) * .8
                for j in range(3): d = X[:, j + 1] - X[:, j]; X[:, j + 1] = X[:, j] + d * (LEN[:, j] / np.maximum(np.linalg.norm(d, axis=1), 1e-6))[:, None]
        if gap > 12: pad = np.concatenate([run[-2:-1] if loop else run[:1], run, run[1:2] if loop else run[-1:]]); run = pad[:-2] * .25 + pad[1:-1] * .5 + pad[2:] * .25
    for f in range(end + 1):
        sc.frame_set(f); hm = turned(mx + 'Hips')
        for i, c in enumerate(CLOTH):
            M = hm
            for j, n in enumerate(c): rest = M @ P[n].bone.matrix_local; own = (rest.to_3x3() @ Vector((0, 1, 0))).normalized(); e = Vector(run[f, i, j + 1] * U) - rest.translation; e.normalize(); q = own.rotation_difference(e); prev[n] = bend(n, own, e, rest, prev.get(n), f); M = Matrix.Translation(rest.translation) @ q.to_matrix().to_4x4() @ Matrix.Translation(-rest.translation) @ M
def key(last, f):
    for b in P:
        if b.name in HELP or b.name in LOOSE or b.name in CL: continue
        b.rotation_mode = 'QUATERNION'; q = b.rotation_quaternion.copy()
        if b.name in last and last[b.name].dot(q) < 0: b.rotation_quaternion = -q
        last[b.name] = b.rotation_quaternion.copy(); b.keyframe_insert('rotation_quaternion', frame=f)
        if b.name in MOVED or b.name == mx + 'Hips': b.keyframe_insert('location', frame=f)
        if b.name in MOVED: b.keyframe_insert('scale', frame=f)
LAG = dict(head=.8, face=.8); SWAY = dict(lh=3, rh=4, head=4, face=4, spine=2, rp=4, lp=3)
CLIPS = []
def clip(name, keys, loop=False, lag=LAG): CLIPS.append((name, keys, loop, lag))
def work_out(name, keys, loop, lag):
    act = bpy.data.actions.new(name); A.animation_data_create(); A.animation_data.action = act; last = {}; end = keys[-1][0]
    if any(kw.get('legs') for _, kw in keys):      # falling: blend whole poses, then lift anything that dips into the floor
        for f, kw in keys: pose(**kw); key(last, f)
        hp = P[mx + 'Hips']; L = []
        for f in range(end + 1): sc.frame_set(f); z = min(q.min() for q in heights(WHOLE)); hp.matrix = Matrix.Translation((0, 0, max(0, -z))) @ hp.matrix; L.append(hp.location.copy())
        for f, v in enumerate(L): hp.location = v; hp.keyframe_insert('location', frame=f)
        size = [1.] * (end + 1)
    else:
        at = params(keys, loop, lag); L = [at(f) for f in range(end + 1)]; size = [min(1, max(.001, p['bs'])) for p in L]
        for f, p in enumerate(L): pose(**p); key(last, f)
    limp(end, loop); skirt(end, loop); out = np.zeros((end + 1, len(BONE), 10)); prev = None; hp = P[mx + 'Hips']
    for f in range(end + 1):
        sc.frame_set(f)
        if size[f] < .999:      # she shrinks, what is made of light does not
            keep = {n: P[n].matrix.copy() for n in WORLD}; hp.scale = [size[f]] * 3; rig.upd()
            for n, m in keep.items(): P[n].matrix = m
            rig.upd()
        for i, n in enumerate(BONE):
            l, q, z = P[n].matrix_basis.decompose(); q = -q if prev is not None and np.dot(prev[i], q) < 0 else q; out[f, i] = (*l, *q, *(max(.001, x) for x in z))
        prev = out[f, :, 3:7].copy(); hp.scale = (1, 1, 1)
    A.animation_data.action = None; bpy.data.actions.remove(act); return out
def store(name, X):
    act = bpy.data.actions.new(name); act.use_fake_user = True; A.animation_data_create(); A.animation_data.action = act; n = len(X); FRAMES[name] = n - 1; fr = np.arange(n, dtype=float); sl = act.slots.new('OBJECT', A.name) if not act.slots else act.slots[0]; A.animation_data.action_slot = sl; bag = act.layers.new('l').strips.new(type='KEYFRAME').channelbag(sl, ensure=True)
    for i, b in enumerate(BONE):
        P[b].rotation_mode = 'QUATERNION'; hips = b == mx + 'Hips'
        for path, a, k, on in (('location', 0, 3, hips or b in MOVED), ('rotation_quaternion', 3, 4, True), ('scale', 7, 3, hips or b in MOVED)):
            for j in range(k if on else 0): c = bag.fcurves.new(f'pose.bones["{b}"].{path}', index=j); c.keyframe_points.add(n); c.keyframe_points.foreach_set('co', np.stack([fr, X[:, i, a + j]], 1).astype('f').ravel()); c.keyframe_points.foreach_set('interpolation', np.ones(n, 'i')); c.update()
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'promptita_moves.py')).read(), 'promptita_moves.py', 'exec'))
if PART:
    kn, file = PART.split(':', 1); k, n = map(int, kn.split('/')); order = sorted([c for c in CLIPS if not (len(args) > 3) or c[0] in args[3].split(',')], key=lambda c: -c[1][-1][0]); np.savez(file, **{c[0]: work_out(*c) for c in order[k::n]}); sys.exit()
todo = [c for c in CLIPS if not ONLY or c[0] in ONLY]; done = {}; os.makedirs(OUT, exist_ok=True)
if len(todo) > 2:      # share the work between a few copies of Blender
    n = min(6, len(todo)); td = tempfile.mkdtemp(dir=OUT); run = [subprocess.Popen([bpy.app.binary_path, '-b', '--factory-startup', '-P', os.path.abspath(__file__), '--', SRC, OUT, f'@{k}/{n}:{td}/{k}.npz', ','.join(c[0] for c in todo)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for k in range(n)]
    logs = [r_.communicate()[0].decode() for r_ in run]
    for k in range(n):
        if not os.path.exists(f'{td}/{k}.npz'): print('OB helper failed', logs[k][-1500:]); sys.exit(1)
        done.update(np.load(f'{td}/{k}.npz')); os.remove(f'{td}/{k}.npz')
    os.rmdir(td)
else: done = {c[0]: work_out(*c) for c in todo}
rig.clear(A); [store(c[0], done[c[0]]) for c in todo]
for o in MESH: o.hide_viewport = False
if KEEP: bpy.ops.wm.save_as_mainfile(filepath=OUT + '/view.blend')
if ONLY: bpy.ops.wm.save_as_mainfile(filepath=OUT + '/view.blend'); print('OB saved', list(FRAMES)); sys.exit()

# --- nothing may sink into the floor
for a in bpy.data.actions:
    A.animation_data.action = a; A.animation_data.action_slot = a.slots[0]; z = 9
    for f in range(0, FRAMES[a.name] + 1): sc.frame_set(f); z = min(z, min(q.min() for q in heights(WHOLE)))
    X = done[a.name]; gap = np.abs(X[-1] - X[0])[:, :3][[n in MOVED or 'Hips' in n for n in BONE]].max() * 1000; print('OB clip', a.name, 'frames', FRAMES[a.name], 'lowest point %.3f m' % z, 'end-start %.0f mm' % gap)
A.animation_data.action = None; rig.clear(A); A.name = 'Promptita'; os.makedirs(OUT, exist_ok=True); sc.render.fps = 60; sc.frame_start = 0; sc.frame_end = 60
bpy.ops.object.select_all(action='DESELECT'); A.select_set(True); [o.select_set(True) for o in MESH]; bpy.context.view_layer.objects.active = A
bpy.ops.export_scene.fbx(filepath=OUT + '/Promptita.fbx', use_selection=True, object_types={'ARMATURE', 'MESH'}, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', add_leaf_bones=False, use_armature_deform_only=False,
    mesh_smooth_type='OFF', use_mesh_modifiers=False, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.02, path_mode='STRIP')
print('OB fbx MB', round(os.path.getsize(OUT + '/Promptita.fbx') / 1e6, 2), 'meshes', len(MESH), 'clips', len(FRAMES))
