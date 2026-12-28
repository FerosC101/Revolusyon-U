"""Builds TOMAS TAGAY's fight clips and exports the Unity FBX.
Blender -b --factory-startup -P export_tomas.py -- <tomas folder> <output folder> [clip,clip,...]
Attacks strike between 40% and 60% of their length; the game retimes the three parts to each move's data. Naming clips builds only those and saves a .blend for viewing; +keep builds everything and saves that .blend too."""
import sys, os, math, subprocess, tempfile
args = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = args[0], args[1]; ONLY = args[2].split(',') if len(args) > 2 and args[2][0] not in '@+' else None; KEEP = '+keep' in args; PART = args[2][1:] if len(args) > 2 and args[2].startswith('@') else None      # @k/n:file = helper process that works out every n-th clip
sys.path[:0] = [SRC + '/source', SRC + '/../suga-roll/source']
import bpy, bmesh, rig, numpy as np
from mathutils import Vector, Matrix, Quaternion
from lib import K, curve
bpy.ops.wm.open_mainfile(filepath=SRC + '/TOMAS_TAGAY.blend')
A = bpy.data.objects['Tomas_Armature']; sc = bpy.context.scene; mx = 'mixamorig:'; U = K; P = A.pose.bones; MESH = [o for o in bpy.data.objects if o.type == 'MESH']
rig.F = 1.0; rig.refine.FLAPS[:] = []; HELP = {n for n, _, _ in rig.refine.helpers()}; WAVES = [f'Wave{i + 1}' for i in range(4)]; NOTES = [f'Note{i + 1}' for i in range(6)]; FOAM = [f'Foam{i:02d}' for i in range(16)]; STACK = [f'Stack{i + 1}' for i in range(4)]; WHIP = [f'Whip{i + 1}' for i in range(7)]
MOVED = {'Chair', 'Straw', 'TowelC', 'TowelS', 'TowelA', 'Mic', 'Whip1', 'Splash', *WAVES, *NOTES, *FOAM, *STACK}      # bones that also change place or size
BONE = [b.name for b in P if b.name not in HELP and 'HeadTop' not in b.name]

# --- the inked outline has no business inside the armpit and elbow creases, where it would show as black specks
o = bpy.data.objects['TT_Ink_Body']; bm = bmesh.new(); bm.from_mesh(o.data); J = {S + b: A.data.bones[mx + S + b].head_local / U for S in ('Left', 'Right') for b in ('Arm', 'ForeArm')}; bad = []
for f in bm.faces:
    c = f.calc_center_median() / U; S = 'Left' if c.x > 0 else 'Right'; a = c - J[S + 'Arm']; e = c - J[S + 'ForeArm']
    if (a.length < 100 and a.z < 0 and abs(c.x) < abs(J[S + 'Arm'].x) + 14) or (e.length < 36 and e.y < -6): bad.append(f)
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
SOLE = skin(('TT_Soles',)); LEFT = SOLE[0][0][:, 0] > 0; WHOLE = skin(('TT_Soles', 'TT_Clogs', 'TT_Jeans', 'TT_Body', 'TT_Scalp', 'TT_Jersey'))
for o in MESH: o.hide_viewport = True    # keeps posing fast

# --- posing. He faces -Y; +X is his left. Distances in drawing pixels (936 = 1.72 m).
add = lambda v, *d: tuple(a + b for a, b in zip(v, d)); unit = lambda v: Vector(v).normalized()
# lh, rh: wrists measured from the middle of the shoulders. le/re, lk/rk: where elbows and knees point. lp/rp: where the palms face. ld/rd: what is added to the forearm's direction to bend the hand. lc/rc: how closed a free hand is.
# The chair: ch 0 = hanging from his right hand by the top of its back .. 1 = by itself, its floor point at cp. ca where its top points, cf where its front points, cg which way round he grips it, cs its size.
# The bottle stays in his left hand: bu where its neck points. st the straw's size. dr: brings the straw (or the neck, when there is no straw) to his mouth.
# tw: the towel on his shoulder; wh the towel as a whip in his right hand, from direction wd at the fist to we at the tip. mi: microphone in his right hand, mu where its head points.
# wv/wt/wz the song's rings of sound (size, time, direction); no/nt notes; sp/sd beer splash at the bottle's mouth; f*: foam and dust (fo size, ft time, fm 0 at the bottle .. 1 at fc, fd which way, fw how wide, fg fall).
# sk the pile of chairs at kp, kx how far it has burst apart. spin: whole body about the vertical.
GUARD = dict(hip=(0, 6, -34), yaw=-36, tilt=0, spine=(-.02, -.12, .99), twist=0, head=(0, -.16, .99), face=-14,
             lf=(84, -96, 80), rf=(-98, 104, 84), lfy=-4, rfy=-52, lfp=0, rfp=5, lff=0, rff=0, lk=(.30, -1, .1), rk=(-.6, -.9, .1),
             lh=(104, -172, -84), rh=(-168, 158, -150), le=(1, .35, -.8), re=(-1, .45, -.2), lp=(-.30, -.85, -.25), ld=(0, -.1, .25), rp=(.6, -.3, -.5), rd=(0, 0, -.2), lc=.2, rc=.25,
             ch=0, ca=(-.05, -.24, 1), cf=(-1, -.12, 0), cp=(-305, 150, 0), cg=1, cs=1, bu=(0, -.16, 1), st=1, dr=0, tw=1, wh=0, wd=(0, -1, 0), we=(0, -1, 0), mi=0, mu=(0, .3, 1),
             wv=0, wt=0, wz=(0, -1, .05), no=0, nt=0, sp=0, sd=(0, -1, .1), fo=0, ft=0, fm=0, fc=(0, -300, 40), fd=(0, -330, 60), fw=(60, 60, 60), fg=160, sk=0, kp=(-20, -330, 0), kx=0, spin=0, legs=None)
MID = [P[mx + S + 'Arm'].bone.head_local.copy() for S in ('Left', 'Right')]; MID = (MID[0] + MID[1]) / 2; q_ = A.data['bottle']; BC, BA, BN = Vector(q_[0:3]) * U, Vector(q_[3:6]), Vector(q_[6:9]); q_ = A.data['rest']; CHC, MIC, WHC, WVC, SPC, NPC, FPC, STC = (Vector(q_[i:i + 3]) * U for i in range(0, 24, 3)); TWC = P['TowelC'].bone.head_local.copy()
GEN = np.random.default_rng(8); SPOT = GEN.uniform(-1, 1, (16, 3)); WHEN = np.arange(16) / 16; BIG = GEN.uniform(.55, 1.3, 16); RAIL = Vector((0, 150, 398)); LEGS_ = [Vector(v) for v in ((128, -130, 0), (-128, -130, 0), (120, 132, 0), (-120, 132, 0), (127, -128, 300), (-127, -128, 300), (90, 150, 405), (-90, 150, 405))]; MOUTH = Vector((0, -70, 895)) * U; UP, FW = Vector((0, 0, 1)), Vector((0, -1, 0))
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
GRIP = dict(open=None, rail=((70, 84, 50), ((.50, .80, -.25), (.78, .52, .35), (.70, .05, .72))), bottle=((36, 50, 40), ((.45, .75, -.45), (.45, .88, .05), (.30, .80, .55))), stick=((72, 88, 56), ((.50, .80, -.25), (.78, .52, .35), (.70, .05, .72))))
def fingers(S, k, kind, w):
    """a free hand closes by k; w (0..1) blends that into the grip of what it holds"""
    g = GRIP[kind] or ((0, 0, 0), None); pl = rig.palm(S)
    for i, f in enumerate(('Index', 'Middle', 'Ring', 'Pinky')): rig.curl(A, S, f, [(a * k + (1 - k) * (4 + 4 * i)) * (1 - w) + b * w for a, b in zip((68, 84, 52), g[0])], pl)
    hb = P[mx + S + 'Hand']; ld = (hb.tail - hb.head).normalized(); nn = pl(A).normalized(); ac = (P[mx + S + 'HandPinky1'].head - P[mx + S + 'HandIndex1'].head).normalized(); fist = min(1, max(0, (k - .3) / .5)); t = max(w, fist)
    if t > 0:
        for i, c in enumerate(((.75, .75, -.05), (.45, .60, .65), (.05, .15, 1))): a, b, d = (x * w + y * (1 - w) for x, y in zip((g[1] or [c] * 3)[i], c)); rig.aim(A, mx + f'{S}HandThumb{i + 1}', ld * a + nn * b + ac * d, 0, t)
def triad(z, f):
    """columns: a thing's own x, y and z in the world, from where its top and its front point"""
    z = unit(z); f = Vector(f); f = (f - z * f.dot(z)).normalized(); return Matrix((f.cross(z) * -1, f * -1, z)).transposed()
def on_rail(d, X, g):
    """how a right hand coming along d takes the chair's top rail: thumb along the rail, palm down on it or pressed against one face"""
    x, y, z = (X.col[i] for i in range(3)); a = x * g; o = y * -g; t = math.degrees(math.atan2(-d.dot(z), d.dot(o))); t = t + 360 if t < -140 else t; t = math.radians(min(84, max(4, t))); h = o * math.cos(t) - z * math.sin(t); return h, a.cross(h)
def bezier(u, *p): return sum((Vector(q) * c for q, c in zip(p, ((1 - u) ** 2, 2 * u * (1 - u), u * u))), Vector())
def extras(p):
    """everything that is neither on him nor in his fists"""
    tip = P['Bottle'].matrix @ P['Bottle'].bone.matrix_local.inverted() @ (BC + BA * 78 * U); mouth = turned(mx + 'Head') @ MOUTH; f = unit(p['sd']); put('Splash', tip, f, UP if abs(f.z) < .9 else FW, SPC, UP, FW, p['sp'])
    d = unit(p['wz'])
    for i, n in enumerate(WAVES): u = p['wt'] - i * .24; on = 0 < u < 1; put(n, mouth + d * (50 + 950 * max(0, u)) * U, UP, (-.62, -.78, 0), WVC, UP, FW, p['wv'] * (.40 + 4.2 * max(0, u)) if on else 0, False)
    for i, n in enumerate(NOTES): t = p['nt'] + i / 6; u = t - math.floor(t); a = 2.4 * i + 5 * u; q = Vector((-50 + 46 * math.sin(a), -90 - 520 * u, 60 + 190 * u + 60 * math.cos(a * 1.3) - 40 * (i % 3))); put(n, mouth + q * U, Vector((0, .25 * math.sin(a * 2), 1)), (-.92, -.38, 0), NPC, UP, FW, p['no'] * 1.6 * math.sin(math.pi * u) ** .6, False)
    org = tip.lerp(Vector(p['fc']) * U, ease(0, 1, p['fm']))
    for i, n in enumerate(FOAM):
        t = p['ft'] + WHEN[i]; j = math.floor(t); u = t - j; q = SPOT[(i * 5 + j * 3) % 16]; k = .55 + .45 * abs(q[0]); v = Vector([a_ * k * u + b_ * c_ * (.15 + u) for a_, b_, c_ in zip(p['fd'], p['fw'], q)]); v.z -= p['fg'] * u * u; c = org + v * U; c.z = max(c.z, 8 * U); put(n, c, (q[0], q[1], 1.2), (q[2], -1, .2), FPC, UP, FW, max(0, p['fo']) * BIG[i] * min(1, u * 6 + .15) * min(1, (1 - u) * 2.6), False)
    k = p['sk']; t = max(0, p['kx'])
    for i, n in enumerate(STACK):      # the pile drops in from above, and bursts when somebody goes through it
        w = [(-150, -330, 330), (120, -250, 520), (-40, -420, 640), (170, -60, 700)][i]; z = 46 * i + 620 * (1 - ease(0, 1, min(1, k * 1.0))) ; q = Vector((p['kp'][0] + w[0] * t, p['kp'][1] + w[1] * t, z + w[2] * t - 620 * t * t)); a = [70, -95, 110, -80][i] * min(t, 1.15); q.z = max(q.z, 100 * ease(0, .3, t)); R = Matrix.Rotation(math.radians(a), 3, Vector([(1, .2, .3), (.3, 1, .2), (1, -.5, 0), (.4, .8, .5)][i]).normalized()); mid = Vector((0, 0, 200)); put(n, (q + mid - R @ mid) * U, R @ UP, R @ Vector((-.55, -.83, 0)).normalized(), STC + Vector((100 * i, 0, 0)) * U, UP, FW, min(1, k * 4) if k > .01 else 0, False)
    rig.upd()
def pose(tries=4, **kw):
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
    C = turned(mx + 'Spine2') @ MID; X = triad(p['ca'], p['cf']); ch = ease(0, 1, p['ch']); mi = ease(0, .5, p['mi']); H = {}
    def ori(d, S, k):
        h = unit(d + Vector(p[k + 'd'])); a = math.degrees(d.angle(h)); h = d.slerp(h, 74 / a) if a > 74 else h
        if S == 'Left': a = Vector(p['bu']); a = (a - h * a.dot(h)).normalized(); return frame(S, h, h.cross(a))      # the bottle's neck comes out on the thumb's side
        M = open_hand(S, h, p['rp'])
        if mi > 0: a = Vector(p['mu']); a = (a - h * a.dot(h)).normalized(); M = slerp(M, frame(S, h, a.cross(h)), mi)
        return slerp(frame(S, *on_rail(d, X, p['cg'])), M, ch) if ch < 1 else M
    H['Right'] = reach('Right', C + Vector(p['rh']) * U, p['re'], lambda d: ori(d, 'Right', 'r'))
    t = C + Vector(p['lh']) * U; tip = lambda R: R @ (BC + BA * (78 + 40 * ease(.2, .8, p['st'])) * U - P[mx + 'LeftHand'].bone.head_local); R = reach('Left', t, p['le'], lambda d: ori(d, 'Left', 'l')); dr = ease(0, 1, p['dr'])
    if dr > 0:
        for _ in range(3): R = reach('Left', t.lerp(turned(mx + 'Head') @ MOUTH - tip(R), dr), p['le'], lambda d: ori(d, 'Left', 'l'))
    P['Straw'].scale = [max(.001, p['st'])] * 3
    rail = palm_at('Right', H['Right'], 54, 15); org = (rail - X @ RAIL * U).lerp(Vector(p['cp']) * U, ch); low = min((org + X @ q * U).z for q in LEGS_) / U
    if tries:      # keep the soles (or, lying down, the whole body) and the chair on or above the floor
        if p['legs']: z = min(min(q) for q in heights(WHOLE)); fix = dict(hip=add(p['hip'], 0, 0, -z / U)) if z < -.002 else {}
        else: q = heights(SOLE)[0]; zl = q[LEFT].min(); zr = q[~LEFT].min(); fix = {k: add(p[k], 0, 0, -z / U) for k, z in (('lf', zl), ('rf', zr)) if z < -.002}
        if p['tilt'] > 24 and not p['legs']:      # lying on his belly: nothing of him under the floor
            z = min(min(q) for q in heights(WHOLE))
            if z < -.004: fix = dict(hip=add(p['hip'], 0, 0, -z / U * .8), lf=add(p['lf'], 0, 0, -z / U), rf=add(p['rf'], 0, 0, -z / U))
        if low < -1.5 and p['cs'] > .5: fix.update(dict(cp=add(p['cp'], 0, 0, -low)) if ch > .5 else {}, **(dict(rh=add(p['rh'], 0, 0, -low)) if ch < .98 else {}))
        if fix: return pose(**{**kw, **fix, 'tries': tries - 1})
    put('Chair', org, X.col[2], X.col[1] * -1, CHC, UP, FW, p['cs'])
    held = 1 - ease(.0, .45, p['ch']); st_ = max(mi, ease(0, .3, p['wh'])); fingers('Right', p['rc'], 'rail' if held >= st_ else 'stick', max(held, st_)); fingers('Left', .2, 'bottle', 1.)
    for n in ('TowelC', 'TowelS', 'TowelA'): P[n].scale = [max(.001, p['tw'])] * 3
    R = H['Right']; h, n = R @ REST['Right'].col[0], R @ REST['Right'].col[1]; a = h.cross(n); c = palm_at('Right', R, 50, 20); put('Mic', c, a, h, MIC, UP, FW, p['mi']); s = p['wh']; d0, d1 = unit(p['wd']), unit(p['we']); put('Whip1', c, d0, a, WHC, UP, FW, s)
    if s > .01:
        for i, n in enumerate(WHIP[1:]): rig.aim(A, n, d0.slerp(d1, (i + 1) / 6) if d0.angle(d1) < 3.1 else d1)
    rig.upd(); extras(p)
    if p['spin']: hp.matrix = Matrix.Translation(Vector((0, hp.head.y, 0))) @ Matrix.Rotation(math.radians(p['spin']), 4, 'Z') @ Matrix.Translation(Vector((0, -hp.head.y, 0))) @ hp.matrix; rig.upd()

FRAMES = {}; NUM = [k for k, v in GUARD.items() if v is not None]
# hanging cloth, outer pieces last: stiffness per frame, most degrees of swing, how much it hangs straight down, damping
SOFT = [{'TowelF1': (.24, 40, .45, .84), 'TowelB1': (.24, 40, .45, .84), 'Cord1': (.24, 150, .92, .86)}, {'TowelF2': (.20, 55, .60, .86), 'TowelB2': (.20, 55, .60, .86), 'Cord2': (.20, 70, .8, .87)}, {'TowelF3': (.17, 65, .65, .87), 'TowelB3': (.17, 65, .65, .87)}]; LOOSE = {n for g in SOFT for n in g}
NS = 10; CLOTH = [[f'Hem{i:02d}_{k}' for k in range(2)] for i in range(NS)]; CL = {n for c in CLOTH for n in c}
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
def clear_(n, d, own):
    """a towel end may swing away from his chest or back, never into it"""
    if n[0] == 'T': i = (turned(mx + 'Spine2').to_3x3() @ Vector((0, 1 if 'F' in n else -1, 0))).normalized(); d = d - i * max(0, d.dot(i) - own.dot(i))
    return d.normalized()
def limp(end, loop):
    """towel ends: each tip is a damped spring pulled towards where the body wants it"""
    fr = list(range(end + 1))
    for group in SOFT:
        tgt = {n: [] for n in group}
        for f in fr:
            sc.frame_set(f)
            for n in group: b = P[n]; rest = b.parent.matrix.normalized() @ (b.parent.bone.matrix_local.inverted() @ b.bone.matrix_local); rest.translation = b.head.copy(); d = (rest.to_3x3() @ Vector((0, 1, 0))).normalized(); tgt[n].append((rest, rest.translation.copy(), clear_(n, d.lerp(Vector((0, 0, -1)), group[n][2]), d), d))
        for n, (k, most, _, damp) in group.items():
            L = P[n].bone.length; tip = tgt[n][0][1] + tgt[n][0][2] * L; v = Vector(); prev = None
            for lap in range(3 if loop else 1):
                for f in fr:
                    rest, h, d, own = tgt[n][f]; v += (h + d * L - tip) * k; v *= damp; tip = tip + v; e = (tip - h).normalized(); a = math.degrees(own.angle(e)) if e.length else 0
                    if a > most: e = own.slerp(e, most / a); tip = h + e * L
                    if n[0] == 'T': e = clear_(n, e, own); tip = h + e * L
                    if h.z + e.z * L < 3 * U and h.z > 3 * U: z = (3 * U - h.z) / L; w = Vector((e.x, e.y, 0)).normalized() * math.sqrt(max(0, 1 - z * z)); e = Vector((w.x, w.y, z)); tip = h + e * L      # not through the floor
                    if lap < (2 if loop else 0): continue
                    prev = bend(n, own, e, rest, prev, f)
# --- the loose half of the jersey: ten strips tied to each other, falling under gravity and pushed out by his thighs and seat
R0 = np.array([[np.array(P[n].bone.head_local) for n in c] + [np.array(P[c[1]].bone.tail_local)] for c in CLOTH]) / U; LEN = np.linalg.norm(np.diff(R0, axis=1), axis=2); SIDE = np.linalg.norm(np.roll(R0, -1, 0) - R0, axis=2); STIFF = np.array([0, .22, .10])[None, :, None]
LEGB = [(mx + S + b, r0, r1) for S in ('Left', 'Right') for b, r0, r1 in (('UpLeg', 66, 58), ('Leg', 56, 50))]
def solid(): return [(np.array(P[n].head) / U, np.array(P[n].tail) / U, r0, r1) for n, r0, r1 in LEGB] + [tuple(np.array(turned(mx + 'Hips') @ (Vector((x, -13, 484)) * U)) / U for x in (-36, 36)) + (84, 84)]
def push(X, legs, gap):
    """how far each point must move to clear the legs"""
    D = np.zeros_like(X)
    for a, b, r0, r1 in legs: ab = b - a; t = np.clip(((X - a) @ ab) / (ab @ ab), 0, 1); q = X + D - a - t[..., None] * ab; d = np.linalg.norm(q, axis=-1); w = np.maximum(r0 + (r1 - r0) * t + gap - d, 0); D += q / np.maximum(d, 1e-6)[..., None] * w[..., None]
    return D
def skirt(end, loop, sub=6):
    H, G = [], []
    for f in range(end + 1): sc.frame_set(f); H.append(np.array(turned(mx + 'Spine'))); G.append(solid())
    H = np.array(H); at = lambda M: R0 @ M[:3, :3].T + M[:3, 3] / U; X = at(H[0]); V_ = np.zeros_like(X); g = 5338 / (60 * sub) ** 2
    def tidy(X, legs, gap, it):
        for _ in range(it):
            D = push(X, legs, gap); X[:, 1:] += D[:, 1:]; D = push((X[:, 1:] + X[:, :-1]) / 2, legs, gap); X[:, 1:] += D; D = push((X + np.roll(X, -1, 0)) / 2, legs, gap); D[:, 0] = 0; X += D * .8; X += np.roll(D, 1, 0) * .8
            d = np.roll(X, -1, 0) - X; l = np.linalg.norm(d, axis=2, keepdims=True); c = d * (1 - np.clip(l, SIDE[..., None] * .75, SIDE[..., None] * 1.35) / np.maximum(l, 1e-6)) * .5; c[:, 0] = 0; X += c; X -= np.roll(c, 1, 0)
            for j in range(2): d = X[:, j + 1] - X[:, j]; X[:, j + 1] = X[:, j] + d * (LEN[:, j] / np.maximum(np.linalg.norm(d, axis=1), 1e-6))[:, None]
        X[..., 2] = np.maximum(X[..., 2], 3); return X
    def step(M, legs):
        nonlocal X, V_
        T = at(M); old = X.copy(); X = X + V_ * .94; X[..., 2] -= g; X[:, 0] = T[:, 0]; X += (T - X) * (1 - (1 - STIFF) ** (1. / sub)); d = X - T; l = np.linalg.norm(d, axis=2, keepdims=True); X = T + d * np.minimum(1, np.array([0, 13, 26])[None, :, None] / np.maximum(l, 1e-6)); X = tidy(X, legs, 5, 3); V_ = np.clip(X - old, -6, 6)
    legs = lambda f, u: [(a0 + (a1 - a0) * u, b0 + (b1 - b0) * u, r0, r1) for (a0, b0, r0, r1), (a1, b1, _, _) in zip(G[f], G[min(f + 1, end)])]
    for i in range(150): step(H[0], G[0])
    for lap in range(3 if loop else 1):
        run = [X.copy()]
        for f in range(end):
            for s in range(sub): u = (s + 1) / sub; step(H[f] + (H[f + 1] - H[f]) * u, legs(f, u))
            run.append(X.copy())
    run = np.array(run)
    if loop: run = run + (run[0] - run[-1])[None] * (np.linspace(0, 1, end + 1) ** 2)[:, None, None, None]
    sg = 2.5 if loop else 1.5; n = 5; k = np.exp(-(np.arange(-n, n + 1) / sg) ** 2 / 2); k /= k.sum(); pad = np.concatenate([run[-1 - n:-1] if loop else np.repeat(run[:1], n, 0), run, run[1:1 + n] if loop else np.repeat(run[-1:], n, 0)]); run = sum(w * pad[i:i + end + 1] for i, w in enumerate(k)); prev = {}
    for f in range(end + 1): run[f][:, 0] = at(H[f])[:, 0]; run[f] = tidy(run[f], G[f], 5, 6)
    for f in range(end + 1):
        sc.frame_set(f); hm = turned(mx + 'Spine')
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
LAG = dict(head=.8, face=.8); SWAY = dict(lh=3, rh=4, head=4, face=4, spine=2, ca=6)
CLIPS = []
def clip(name, keys, loop=False, lag=LAG): CLIPS.append((name, keys, loop, lag))
def work_out(name, keys, loop, lag):
    act = bpy.data.actions.new(name); A.animation_data_create(); A.animation_data.action = act; last = {}; end = keys[-1][0]
    if any(kw.get('legs') for _, kw in keys):      # falling: blend whole poses, then lift anything that dips into the floor
        for f, kw in keys: pose(**kw); key(last, f)
        hp = P[mx + 'Hips']; L = []
        for f in range(end + 1): sc.frame_set(f); z = min(q.min() for q in heights(WHOLE)); hp.matrix = Matrix.Translation((0, 0, max(0, -z))) @ hp.matrix; L.append(hp.location.copy())
        for f, v in enumerate(L): hp.location = v; hp.keyframe_insert('location', frame=f)
    else:
        at = params(keys, loop, lag); L = [at(f) for f in range(end + 1)]
        for f, p in enumerate(L): pose(**p); key(last, f)
    limp(end, loop); skirt(end, loop); out = np.zeros((end + 1, len(BONE), 10)); prev = None; hp = P[mx + 'Hips']
    for f in range(end + 1):
        sc.frame_set(f)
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
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tomas_moves.py')).read(), 'tomas_moves.py', 'exec'))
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
A.animation_data.action = None; rig.clear(A); A.name = 'Tomas'; os.makedirs(OUT, exist_ok=True); sc.render.fps = 60; sc.frame_start = 0; sc.frame_end = 60
bpy.ops.object.select_all(action='DESELECT'); A.select_set(True); [o.select_set(True) for o in MESH]; bpy.context.view_layer.objects.active = A
bpy.ops.export_scene.fbx(filepath=OUT + '/Tomas.fbx', use_selection=True, object_types={'ARMATURE', 'MESH'}, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', add_leaf_bones=False, use_armature_deform_only=False,
    mesh_smooth_type='OFF', use_mesh_modifiers=False, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.02, path_mode='STRIP')
print('OB fbx MB', round(os.path.getsize(OUT + '/Tomas.fbx') / 1e6, 2), 'meshes', len(MESH), 'clips', len(FRAMES))
