"""Builds MAYOR CASHIANO BULSA's fight clips and exports the Unity FBX.
Blender -b --factory-startup -P export_cashiano.py -- <mayor folder> <output folder> [clip,clip,...]
Attacks strike between 40% and 60% of their length; the game retimes the three parts to each move's data. Naming clips builds only those and saves a .blend for viewing; +keep builds everything and saves that .blend too."""
import sys, os, math, subprocess, tempfile
args = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = args[0], args[1]; ONLY = args[2].split(',') if len(args) > 2 and args[2][0] not in '@+' else None; KEEP = '+keep' in args; PART = args[2][1:] if len(args) > 2 and args[2].startswith('@') else None      # @k/n:file = helper process that works out every n-th clip
sys.path[:0] = [SRC + '/source', SRC + '/../suga-roll/source']
import bpy, bmesh, rig, numpy as np
from mathutils import Vector, Matrix, Quaternion
from lib import K, curve
bpy.ops.wm.open_mainfile(filepath=SRC + '/MAYOR_CASHIANO.blend')
A = bpy.data.objects['Cashiano_Armature']; sc = bpy.context.scene; mx = 'mixamorig:'; U = K; P = A.pose.bones; MESH = [o for o in bpy.data.objects if o.type == 'MESH']
rig.F = 1.0; rig.refine.FLAPS[:] = []; HELP = {n for n, _, _ in rig.refine.helpers()}; BILL = [f'Bill{i:02d}' for i in range(10)]; COIN = [f'Coin{i:02d}' for i in range(10)]; INK = [f'Ink{i:02d}' for i in range(16)]; PUFF = [f'Puff{i + 1}' for i in range(7)]; FLASH = [f'Flash{i + 1}' for i in range(4)]; STREAK = [f'Streak{i + 1}' for i in range(3)]
MOVED = {'Stamp', 'Case', 'Env', 'Wad', 'Roll', 'Strip', 'SciA', 'SciB', 'Doc', 'Scroll', 'ScrollB', 'Siren', 'Guard', 'Mark', 'Beam1', 'Beam2', *BILL, *COIN, *INK, *PUFF, *FLASH, *STREAK}      # bones that also change place or size
BONE = [b.name for b in P if b.name not in HELP and 'HeadTop' not in b.name]

# --- the inked outline has no business inside the armpit and elbow creases, where it would show as black specks
J = {S + b: A.data.bones[mx + S + b].head_local / U for S in ('Left', 'Right') for b in ('Arm', 'ForeArm')}
for n_ in ('MC_Ink_Body', 'MC_Ink_Shirt'):
    o = bpy.data.objects[n_]; bm = bmesh.new(); bm.from_mesh(o.data); bad = []
    for f in bm.faces:
        c = f.calc_center_median() / U; S = 'Left' if c.x > 0 else 'Right'; a = c - J[S + 'Arm']; e = c - J[S + 'ForeArm']
        if n_ == 'MC_Ink_Shirt' and a.length < 200 and a.z < 20 and abs(c.x) < 262 or (a.length < 100 and a.z < 0 and abs(c.x) < abs(J[S + 'Arm'].x) + 24) or (e.length < 36 and e.y < -6): bad.append(f)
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
SOLE = skin(('MC_Soles',)); LEFT = SOLE[0][0][:, 0] > 0; WHOLE = skin(('MC_Soles', 'MC_Shoes', 'MC_Pants', 'MC_Body', 'MC_Scalp', 'MC_Hair', 'MC_Shirt'))
for o in MESH: o.hide_viewport = True    # keeps posing fast

# --- posing. He faces -Y; +X is his left. Distances in drawing pixels (936 = 1.72 m).
add = lambda v, *d: tuple(a + b for a, b in zip(v, d)); unit = lambda v: Vector(v).normalized()
# lh, rh: wrists measured from the middle of the shoulders. le/re, lk/rk: where elbows and knees point. lp/rp: where the palms face. ld/rd: what is added to the forearm's direction to bend the hand. lc/rc: how closed a free hand is.
# Things that both hands can hold (hl, hr: how much each hand is on it): the stamp (st size, sg the middle of its neck, sa where its ball points, sf where its front looks), the scissors (sc size, sq pivot, sx where they point, sn the normal of their blades, so how far open), the scroll (sw size, sv its top rod, su how far unrolled, sz where the writing looks).
# The briefcase: cs size, cl 1 = hangs by its handle from his left fist, 0 = by itself at cp; cu where the handle points, cx its long side, co how far open.
# In the right hand: ev envelope (er 1 held .. 0 free at ep, ea where its notes point), ro roll of red tape (rg 1 held .. 0 free at rz; the tape runs back to his fist when tl is 1). In the left: wa cash, dc paper.
# si siren on his head, ba/bt its two beams, flashing in turn; gs bodyguard at gp, gy yaw, gu lean; ma the red mark at mp, mk degrees tipped up towards the camera.
# mo/mt money in the air from mc along md, mw how wide, mg how fast it falls, cn how much of it is coins; io/it a burst of ink at ic, iw how far; po/pt a ring of dust at pc; fa/ft camera flashes; ka a stroke of light round kc from kd in the plane with normal kn, radius kr. spin: whole body about the vertical.
GUARD = dict(hip=(0, 6, -20), yaw=-36, tilt=0, spine=(-.02, .03, 1), twist=0, head=(0, -.10, 1), face=-20,
             lf=(104, -86, 62), rf=(-112, 84, 62), lfy=-6, rfy=-50, lfp=0, rfp=0, lff=0, rff=0, lk=(.30, -1, .1), rk=(-.6, -.9, .1),
             lh=(70, -296, -56), rh=(-236, -70, -120), le=(1, -.1, -.7), re=(-1, .5, -.4), lp=(-.5, -.2, .85), ld=(-.1, 0, .35), rp=(.6, .5, -.3), rd=(.3, -.2, 0), lc=.25, rc=.25,
             hl=0, hr=0, st=0, sg=(0, -330, 420), sa=(0, 0, 1), sf=(-1, 0, 0), sc=0, sq=(0, -400, 600), sx=(0, -1, 0), sn=(0, 0, 1), so=20, sw=0, sv=(-40, -300, 800), su=0, sz=(-.6, .8, 0),
             cs=0, cl=1, cp=(0, -330, 0), cu=(0, 0, 1), cx=(0, -1, 0), co=0, ev=0, er=1, ep=(0, -400, 600), ea=(0, 0, 1), ro=0, rg=1, rz=(0, -600, 640), tl=0, wa=0, dc=0, si=0, ba=0, bt=0,
             gs=0, gp=(0, -300, 0), gy=0, gu=0, ma=0, mk=0, mp=(0, -420, 0), mo=0, mt=0, mc=(0, -200, 600), md=(0, 0, 160), mw=(120, 120, 60), mg=260, cn=1, io=0, it=0, ic=(0, -400, 10), iw=1, po=0, pt=0, pc=(0, 0, 0), fa=0, ft=0, ka=0, kc=(0, -60, 560), kd=(0, -1, 0), kn=(-1, 0, 0), kr=300, spin=0, legs=None)
MID = [P[mx + S + 'Arm'].bone.head_local.copy() for S in ('Left', 'Right')]; MID = (MID[0] + MID[1]) / 2; q_ = A.data['rest']; AT = {n: Vector(q_[3 * i:3 * i + 3]) * U for i, n in enumerate(('Stamp', 'Case', 'Env', 'Wad', 'Roll', 'Strip', 'Scissors', 'Doc', 'Scroll', 'Siren', 'Guard', 'Mark', 'Bills', 'Coins', 'Ink', 'Puffs', 'Flash', 'Streaks'))}
GEN = np.random.default_rng(8); SPOT = GEN.uniform(-1, 1, (16, 3)); WHEN = np.arange(16) / 16; BIG = GEN.uniform(.7, 1.3, 16); UP, FW = Vector((0, 0, 1)), Vector((0, -1, 0)); CROWN = Vector((-4, -20, 934)) * U; NECK = 266.
SHIRT = [(280, -48, 240, 201), (362, -56, 231, 207), (481, -65, 226, 213), (541, -65, 221, 209), (601, -58, 210, 196), (661, -42, 190, 168), (705, -30, 166, 138), (738, -25, 134, 116)]
def outside(t, m=40):
    """a free wrist stays out of his own belly"""
    M = turned(mx + 'Spine1'); q = (M.inverted() @ t) / U; cy, rx, ry = (float(np.interp(q.z, [r[0] for r in SHIRT], [r[k] for r in SHIRT])) for k in (1, 2, 3)); e = math.hypot(q.x / (rx + m), (q.y - cy) / (ry + m))
    if e >= 1 or q.z > 738 or e < .05: return t
    k = 1 + (1 / e - 1) * ease(738, 690, q.z); return M @ (Vector((q.x * k, cy + (q.y - cy) * k, q.z)) * U)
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
def put(n, c, a, side, at, size=1., now=True, scale=None):
    """a prop: its own spot goes to c, its top points along a, its front looks along side; scale: x, y, z each by itself"""
    c0, a0, s0 = AT[at], UP, FW
    f = lambda a, s: (lambda a, s: Matrix((a, s, a.cross(s))).transposed())(unit(a), (Vector(s) - unit(a) * Vector(s).dot(unit(a))).normalized())
    R = f(a, side) @ f(a0, s0).transposed(); b = P[n]; M = Matrix.Translation(c) @ R.to_4x4() @ (Matrix.Diagonal([max(q, .001) for q in scale] + [1]) if scale else Matrix.Scale(max(size, .001), 4)) @ Matrix.Translation(-c0); b.matrix = M @ b.bone.matrix_local
    if now: rig.upd()
def foot(S, yaw, pitch):
    for b in ('Foot', 'ToeBase'): p = P[mx + S + b]; rig.upd(); h = p.head.copy(); p.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(pitch), 4, 'X') @ p.bone.matrix_local.to_3x3().to_4x4(); rig.upd()
GRIP = dict(open=None, stem=((44, 62, 44), ((.50, .80, -.25), (.62, .72, .25), (.45, .55, .62))), pinch=((34, 52, 26), ((.45, .85, -.20), (.70, .66, .05), (.85, .45, .20))), rail=((70, 84, 50), ((.50, .80, -.25), (.78, .52, .35), (.70, .05, .72))), bottle=((36, 50, 40), ((.45, .75, -.45), (.45, .88, .05), (.30, .80, .55))), stick=((72, 88, 56), ((.50, .80, -.25), (.78, .52, .35), (.70, .05, .72))))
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
def fist(S, d, a):
    """a fist round a rod: thumb along a, the fingers as far as they can along the forearm"""
    a = unit(a); h = d - a * d.dot(a); h = h.normalized() if h.length > .05 else a.orthogonal().normalized(); return frame(S, h, a.cross(h) if S == 'Right' else h.cross(a))
def swarm(names, at, p, size, k0, amt):
    for i, n in enumerate(names):
        t = p['mt'] + WHEN[(i * 3 + k0) % 16]; j = math.floor(t); u = t - j; q = SPOT[(i * 5 + j * 3 + k0) % 16]; w = Vector([a * (.4 + .6 * abs(q[0])) * u + b * c * (.25 + u) for a, b, c in zip(p['md'], p['mw'], q)]); w.z -= p['mg'] * u * u; c = Vector(p['mc']) * U + w * U; low = c.z < 6 * U; c.z = max(c.z, 6 * U); s = 5 * u + i
        put(n, c, (math.sin(s), .6 * math.cos(s * 1.3), .7 + .5 * math.cos(s)), (-1, .8 * math.sin(s * .8), .5 * math.cos(s)), at, max(0, p['mo'] * amt) * size * min(1, u * 7) * min(1, (1 - u) * 5), False)
def extras(p):
    """everything that is neither on him nor in his fists"""
    swarm(BILL, 'Bills', p, 1.15, 0, 1); swarm(COIN, 'Coins', p, 1.25, 7, p['cn'])
    c = Vector(p['ic']) * U; t = p['it']; e = 1 - (1 - min(1, max(0, t))) ** 2
    for i, n in enumerate(INK):
        a = 2.4 * i + SPOT[i][0]; el = .25 + .75 * abs(SPOT[i][1]); d = Vector((math.cos(a), math.sin(a), el)); r = (120 + 260 * abs(SPOT[i][2])) * p['iw']; q = c + (d * (70 * p['iw'] + r * e) + Vector((0, 0, -170 * p['iw'] * t * t))) * U; q.z = max(q.z, 5 * U); put(n, q, d + Vector((0, 0, -.9 * t)), (-1, .1, 0), 'Ink', max(0, p['io']) * BIG[i] * 1.3 * min(1, t * 8) * (1 - ease(.55, 1, t)) if 0 < t < 1 else 0, False)
    t = p['pt']
    for i, n in enumerate(PUFF): a = 2 * math.pi * i / 7 + .4; put(n, (Vector(p['pc']) + Vector((math.cos(a), math.sin(a), 0)) * (90 + 260 * t) * max(.4, p['po']) + Vector((0, 0, 20 + 46 * t))) * U, UP, (SPOT[i][0], -1, 0), 'Puffs', max(0, p['po']) * BIG[i] * math.sin(math.pi * min(1, max(0, t)) ** .55) if 0 < t < 1 else 0, False)
    for i, n in enumerate(FLASH): u = (p['ft'] + i * .29) % 1; j = math.floor(p['ft'] + i * .29); q = SPOT[(i * 3 + j * 5) % 16]; put(n, Vector((-330, -330 + 200 * q[1], 700 + 190 * q[2])) * U, (.15 * q[0], 0, 1), FW, 'Flash', p['fa'] * BIG[i] * max(0, math.sin(math.pi * min(1, u * 2.6))) ** .7, False)
    M = turned(mx + 'Head'); c = M @ CROWN; z = M.to_3x3() @ UP; put('Siren', c, z, M.to_3x3() @ Vector((-1, 0, 0)), 'Siren', p['si'], False)
    for i, s in ((0, 1), (1, -1)): a = .5 + .5 * math.sin(p['bt'] * 4 * math.pi + math.pi * i); y = M.to_3x3() @ Vector((1, 0, 0)) * s; put(f'Beam{i + 1}', c + (y * 34 + z * 16) * p['si'] * U, (-1, 0, 0), y * (.55 + .25 * a) + z, 'Flash', p['ba'] * p['si'] * 1.1 * a, False)
    put('Guard', Vector(p['gp']) * U, UP, Matrix.Rotation(math.radians(p['gy']), 3, 'Z') @ FW, 'Guard', p['gs'], False); g = P['GuardUp']; g.rotation_mode = 'QUATERNION'; g.rotation_quaternion = Quaternion(g.bone.matrix_local.to_3x3().inverted() @ Vector((1, 0, 0)), math.radians(p['gu']))
    k = math.radians(p['mk']); put('Mark', Vector(p['mp']) * U + Vector((0, 0, .8 + 52 * p['ma'] * math.sin(k))) * U, (-math.sin(k), 0, math.cos(k)), (-math.cos(k), 0, -math.sin(k)), 'Mark', p['ma'], False)
    kn, kd = unit(p['kn']), Vector(p['kd'])
    for i, n in enumerate(STREAK): r = p['kr'] / 150 * (.86, 1., 1.13)[i]; s = r if p['ka'] > (.15, .05, .3)[i] else 0; d = (Matrix.Rotation(math.radians((-10, 0, 8)[i]), 3, kn) @ kd).normalized(); put(n, Vector(p['kc']) * U + d * 150 * r * U, d, kn.cross(d), 'Streaks', s, False)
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
    C = turned(mx + 'Spine2') @ MID
    # what both hands may be holding: a point, the rod's direction with the thumb, how far the rod is from the palm
    hold = {}; T_ = max(('st', 'sc', 'sw'), key=lambda k: p[k])
    if p[T_] > .01:
        if T_ == 'st':
            X = triad(p['sa'], p['sf']); g = Vector(p['sg']); org = g - X.col[2] * NECK * p['st']; low = min((org + X @ Vector(q) * p['st']).z for q in ((156, 106, 0), (-156, 106, 0), (156, -106, 0), (-156, -106, 0), (60, 0, 430), (-60, 0, 430)))
            if low < 0: g.z -= low; org.z -= low
            hold = dict(Right=((org + X.col[2] * 302 * p['st']) * U, X.col[2], 42, 'stem'), Left=((org + X.col[2] * 232 * p['st']) * U, X.col[2], 42, 'stem'))
        elif T_ == 'sc':
            z = unit(p['sx']); X = triad(z, p['sn']); g = Vector(p['sq'])
            for S, s in (('Right', 1), ('Left', -1)): m = Matrix.Rotation(math.radians(p['so'] / 2 * s), 3, X.col[1]) @ X; hold[S] = ((g + m @ Vector((-s * 33, 0, -150)) * p['sc']) * U, Vector(p['sn']), 22, 'rail')
        else:
            X = triad((0, 0, 1), p['sz']); g = Vector(p['sv'])
            for S in ('Right', 'Left'): e = X.col[0] * (1 if (X.col[0].dot(P[mx + S + 'Arm'].head - C) > 0) else -1); hold[S] = ((g + e * 72 * p['sw']) * U, -e, 24, 'rail')
    H = {}
    def ori(d, S, k):
        h = unit(d + Vector(p[k + 'd'])); a = math.degrees(d.angle(h)); h = d.slerp(h, 74 / a) if a > 74 else h; M = open_hand(S, h, p[k + 'p'])
        if S == 'Left' and p['cs'] > .01 and p['cl'] > 0: M = slerp(M, fist(S, d, Vector(p['cx'])), ease(0, 1, p['cl']))
        return M
    for S, k in (('Right', 'r'), ('Left', 'l')):
        w = ease(0, 1, p['h' + k]) if S in hold else 0; t0 = C + Vector(p[k + 'h']) * U; t0 = outside(t0)
        if w > 0:
            G, a, off, _ = hold[S]; d = (G - P[mx + S + 'Arm'].head).normalized()
            for _ in range(3): F = fist(S, d, a); t1 = G - (F @ REST[S].col[0] * 60 + F @ REST[S].col[1] * off) * U; R = reach(S, t0.lerp(t1, w), p[k + 'e'], lambda d: slerp(ori(d, S, k), fist(S, d, a), w)); b = P[mx + S + 'ForeArm']; d = (P[mx + S + 'Hand'].head - b.head).normalized()
        else: R = reach(S, t0, p[k + 'e'], lambda d: ori(d, S, k))
        H[S] = R
    if tries:      # keep the soles (or, lying down, the whole body) on or above the floor
        if p['legs']: z = min(min(q) for q in heights(WHOLE)); fix = dict(hip=add(p['hip'], 0, 0, -z / U)) if z < -.002 else {}
        else: q = heights(SOLE)[0]; zl = q[LEFT].min(); zr = q[~LEFT].min(); fix = {k: add(p[k], 0, 0, -z / U) for k, z in (('lf', zl), ('rf', zr)) if z < -.002}
        if p['tilt'] > 24 and not p['legs']:      # lying on his belly: nothing of him under the floor
            z = min(min(q) for q in heights(WHOLE))
            if z < -.004: fix = dict(hip=add(p['hip'], 0, 0, -z / U * .8), lf=add(p['lf'], 0, 0, -z / U), rf=add(p['rf'], 0, 0, -z / U))
        if fix: return pose(**{**kw, **fix, 'tries': tries - 1})
    z0 = Vector((0, 0, 1)); w = {S: ease(.3, 1, p['h' + k]) if S in hold else 0 for S, k in (('Right', 'r'), ('Left', 'l'))}
    if T_ == 'st' and hold: put('Stamp', org * U, p['sa'], p['sf'], 'Stamp', p['st'])
    else: put('Stamp', AT['Stamp'], UP, FW, 'Stamp', 0)
    for S, s, n in (('Right', 1, 'SciA'), ('Left', -1, 'SciB')): z = unit(p['sx']); sn = unit(p['sn']); put(n, Vector(p['sq']) * U, Matrix.Rotation(math.radians(p['so'] / 2 * s), 3, triad(z, sn).col[1]) @ z, sn, 'Scissors', p['sc'])
    put('Scroll', Vector(p['sv']) * U, UP, p['sz'], 'Scroll', p['sw']); b = P['ScrollB']; b.matrix = P['Scroll'].matrix @ P['Scroll'].bone.matrix_local.inverted() @ Matrix.Translation((0, 0, 300 * U * (1 - max(.04, p['su'])))) @ b.bone.matrix_local; rig.upd()
    # the briefcase
    R = H['Left']; X = Matrix((unit(p['cx']), -unit(p['cu']), unit(p['cx']).cross(-unit(p['cu'])))).transposed(); c = palm_at('Left', R, 58, 24) - X @ Vector((0, -92, 36)) * p['cs'] * U; k = ease(0, 1, p['cl']); put('Case', c.lerp(Vector(p['cp']) * U, 1 - k), X.col[2], -X.col[1], 'Case', p['cs']); b = P['Lid']; b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = Quaternion(b.bone.matrix_local.to_3x3().inverted() @ Vector((1, 0, 0)), math.radians(-p['co']))
    # small things in one hand
    h, n = R @ REST['Left'].col[0], R @ REST['Left'].col[1]; up = h.cross(n) * -1; put('Wad', palm_at('Left', R, 92, 24), h * .5 + up, n, 'Wad', p['wa']); put('Doc', palm_at('Left', R, 128, 20), h + up * .25, n, 'Doc', p['dc'])
    R = H['Right']; h, n = R @ REST['Right'].col[0], R @ REST['Right'].col[1]; up = h.cross(n); k = ease(0, 1, p['er']); q = (h + up * .35).normalized(); put('Env', palm_at('Right', R, 118, 22).lerp(Vector(p['ep']) * U, 1 - k), q.slerp(unit(p['ea']), 1 - k) if q.angle(unit(p['ea'])) < 3.1 else q, n.lerp(Vector((-1, .1, .1)), 1 - k), 'Env', p['ev'])
    k = ease(0, 1, p['rg']); g = palm_at('Right', R, 66, 40); c = g.lerp(Vector(p['rz']) * U, 1 - k); put('Roll', c, UP, up.lerp(Vector((0, -1, 0)), 1 - k) if False else FW, 'Roll', p['ro']); d = g - c; L = d.length / U; put('Strip', c - Vector((0, 0, 38 * p['ro'])) * U * (1 if L > 1 else 0), UP if L < 1 else Vector((1, 0, 0)).cross(d), d if L > 1 else FW, 'Strip', scale=(p['ro'], L / 100, 1) if p['tl'] > .5 and p['ro'] > .01 else (0, 0, 0))
    held = max(p['ev'] * p['er'], 0); r_ = min(1, p['ro']) * p['rg']; kind = hold['Right'][3] if w['Right'] >= max(held, r_) and hold else ('pinch' if held >= r_ else 'stem'); fingers('Right', p['rc'], kind, min(1, max(w['Right'], held, r_)))
    held = max(p['wa'], p['dc']); c_ = min(1, p['cs']) * p['cl']; kind = hold['Left'][3] if w['Left'] >= max(held, c_) and hold else ('pinch' if held >= c_ else 'rail'); fingers('Left', p['lc'], kind, min(1, max(w['Left'], held, c_)))
    rig.upd(); extras(p)
    if p['spin']: hp.matrix = Matrix.Translation(Vector((0, hp.head.y, 0))) @ Matrix.Rotation(math.radians(p['spin']), 4, 'Z') @ Matrix.Translation(Vector((0, -hp.head.y, 0))) @ hp.matrix; rig.upd()

FRAMES = {}; NUM = [k for k, v in GUARD.items() if v is not None]
# what swings by itself: stiffness per frame, most degrees of swing, how much it hangs straight down, damping
SOFT = [{'Belly': (.26, 9, .06, .80)}]; LOOSE = {n for g in SOFT for n in g}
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
def limp(end, loop):
    """his belly: its tip is a damped spring pulled towards where the body wants it"""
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
# --- the loose hem of his barong: ten strips tied to each other, falling under gravity and pushed out by his thighs and seat
R0 = np.array([[np.array(P[n].bone.head_local) for n in c] + [np.array(P[c[1]].bone.tail_local)] for c in CLOTH]) / U; LEN = np.linalg.norm(np.diff(R0, axis=1), axis=2); SIDE = np.linalg.norm(np.roll(R0, -1, 0) - R0, axis=2); STIFF = np.array([0, .22, .10])[None, :, None]
LEGB = [(mx + S + b, r0, r1) for S in ('Left', 'Right') for b, r0, r1 in (('UpLeg', 128, 112), ('Leg', 94, 78))]
def solid(): return [(np.array(P[n].head) / U, np.array(P[n].tail) / U, r0, r1) for n, r0, r1 in LEGB] + [tuple(np.array(turned(mx + 'Hips') @ (Vector((x, -52, 356)) * U)) / U for x in (-74, 74)) + (148, 148)]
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
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cashiano_moves.py')).read(), 'cashiano_moves.py', 'exec'))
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
A.animation_data.action = None; rig.clear(A); A.name = 'MayorCashiano'; os.makedirs(OUT, exist_ok=True); sc.render.fps = 60; sc.frame_start = 0; sc.frame_end = 60
bpy.ops.object.select_all(action='DESELECT'); A.select_set(True); [o.select_set(True) for o in MESH]; bpy.context.view_layer.objects.active = A
bpy.ops.export_scene.fbx(filepath=OUT + '/MayorCashiano.fbx', use_selection=True, object_types={'ARMATURE', 'MESH'}, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', add_leaf_bones=False, use_armature_deform_only=False,
    mesh_smooth_type='OFF', use_mesh_modifiers=False, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.02, path_mode='STRIP')
print('OB fbx MB', round(os.path.getsize(OUT + '/MayorCashiano.fbx') / 1e6, 2), 'meshes', len(MESH), 'clips', len(FRAMES))
