"""Builds HOARDENCIA's fight clips and exports the Unity FBX.
Blender -b --factory-startup -P export_hoardencia.py -- <hoardencia folder> <output folder> [clip,clip,...]
Attacks strike between 40% and 60% of their length; the game retimes the three parts to each move's data. Naming clips builds only those and saves a .blend for viewing; +keep builds everything and saves that .blend too."""
import sys, os, math, subprocess, tempfile
args = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = args[0], args[1]; ONLY = args[2].split(',') if len(args) > 2 and args[2][0] not in '@+' else None; KEEP = '+keep' in args; PART = args[2][1:] if len(args) > 2 and args[2].startswith('@') else None      # @k/n:file = helper process that works out every n-th clip
sys.path[:0] = [SRC + '/source', SRC + '/../suga-roll/source']
import bpy, bmesh, rig, numpy as np
from mathutils import Vector, Matrix, Quaternion
from lib import K, curve
bpy.ops.wm.open_mainfile(filepath=SRC + '/HOARDENCIA.blend')
A = bpy.data.objects['Hoardencia_Armature']; sc = bpy.context.scene; mx = 'mixamorig:'; U = K; P = A.pose.bones; MESH = [o for o in bpy.data.objects if o.type == 'MESH']
rig.F = 1.0; rig.refine.FLAPS[:] = []; HELP = {n for n, _, _ in rig.refine.helpers()}; CRUMB = [f'Crumb{i:02d}' for i in range(18)]; STREAK = [f'Streak{i + 1}' for i in range(3)]; PUFF = [f'Puff{i + 1}' for i in range(7)]; BOXES = [f'Box{i + 1}' for i in range(7)]; FALL = [f'Fall{i + 1}' for i in range(3)]; HELD = ('Card', 'Tag', 'Slice')
MOVED = {'Bag', 'CakeT', 'CakeR', 'DomeG', 'Cart', 'Shelf', *HELD, *CRUMB, *STREAK, *PUFF, *BOXES, *FALL}      # bones that also change place or size
BONE = [b.name for b in P if b.name not in HELP and 'HeadTop' not in b.name]

# --- the inked outline has no business inside the armpit and elbow creases, where it would show as black specks
o = bpy.data.objects['HD_Ink_Body']; bm = bmesh.new(); bm.from_mesh(o.data); J = {S + b: A.data.bones[mx + S + b].head_local / U for S in ('Left', 'Right') for b in ('Arm', 'ForeArm')}; bad = []
for f in bm.faces:
    c = f.calc_center_median() / U; S = 'Left' if c.x > 0 else 'Right'; a = c - J[S + 'Arm']; e = c - J[S + 'ForeArm']
    if (e.length < 36 and e.y < -6): bad.append(f)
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
SOLE = skin(('HD_Soles',)); LEFT = SOLE[0][0][:, 0] > 0; WHOLE = skin(('HD_Soles', 'HD_Shoes', 'HD_Leggings', 'HD_Body', 'HD_Head', 'HD_Hair', 'HD_Tee'))
for o in MESH: o.hide_viewport = True    # keeps posing fast

# --- posing. She faces -Y; +X is her left. Distances in drawing pixels (936 = 1.72 m).
add = lambda v, *d: tuple(a + b for a, b in zip(v, d)); unit = lambda v: Vector(v).normalized()
# lh, rh: wrists measured from the middle of the shoulders. le/re, lk/rk: where elbows and knees point. lp/rp: where the palms face. ld/rd: what is added to the forearm's direction to bend the hand. lc/rc: how closed a free hand is.
# The bag: bo 0 = in her right fist .. 1 = in the crook of that elbow; bg 1 = by itself, straps at bp. ba where its straps point, bs its size, bw how much it swings by itself.
# The big cake: ct size, cp where, ca its top, cf its front (label); cr 1 = on her right palm, cl 1 = on her left one, cb 1 = between both hands, co how far above them. rl the rolling cake's size, rw where, ra how far it has turned, rr 1 = on her right palm. dg the lid as a shield on her left hand, dn where it bulges.
# il: card, tag or slice in her left fingers, their sizes cd, tg, sl; iu and jf where top and front point. dr brings it to her mouth.
# The cart: kt size, kp where, ky turned, kn nose up; hk hands on its handle. The rack: sf size, sp where, sa how far it has fallen.
# bx boxes and giant cakes: size, bt time, by where they land. f*: crumbs (fo size, ft time, fc from where, fd which way, fw how wide, fg fall). sz/sq/sd brush strokes: size, where, which way they fly. pz/pt/pq dust.
GUARD = dict(hip=(0, 2, -30), yaw=-34, tilt=0, spine=(.02, -.10, .99), twist=0, head=(.02, -.10, .99), face=-12,
             lf=(76, -92, 66), rf=(-84, 96, 70), lfy=-2, rfy=-50, lfp=0, rfp=5, lff=0, rff=0, lk=(.25, -1, .1), rk=(-.55, -.95, .1),
             lh=(62, -158, -24), rh=(-150, 44, -186), le=(1, .3, -.8), re=(-1, .55, -.1), lp=(-.75, -.45, -.1), ld=(0, -.05, .3), rp=(.9, -.15, 0), rd=(0, 0, -.3), lc=.35, rc=.25,
             bo=0, bg=0, bp=(-200, 60, 290), ba=(0, 0, 1), bs=1, bw=1, ct=0, cp=(0, -300, 500), ca=(0, 0, 1), cf=(-1, -.3, 0), cr=0, cl=0, cb=0, co=0, rl=0, rr=0, rw=(0, -300, 60), ra=0, dg=0, dn=(0, -1, .1),
             cd=0, tg=0, sl=0, iu=(0, 0, 1), jf=(-.5, -1, 0), dr=0, kt=0, kp=(0, -330, 0), ky=0, kn=0, hk=0, sf=0, sp=(0, -330, 0), sa=0, bx=0, bt=0, by=(0, -700, 0),
             fo=0, ft=0, fc=(0, -300, 200), fd=(0, -120, 160), fw=(120, 120, 120), fg=260, sz=0, sq=(0, -300, 500), sd=(0, -1, 0), pz=0, pt=0, pq=(0, -300, 0), spin=0, legs=None)
MID = [P[mx + S + 'Arm'].bone.head_local.copy() for S in ('Left', 'Right')]; MID = (MID[0] + MID[1]) / 2; BGC = Vector(A.data['bag']) * U; ATC = {k[3:]: Vector(A.data[k]) * U for k in A.data.keys() if k.startswith('at_')}
GEN = np.random.default_rng(8); SPOT = GEN.uniform(-1, 1, (18, 3)); WHEN = np.arange(18) / 18; BIG = GEN.uniform(.7, 1.5, 18); MOUTH = Vector((0, -72, 838)) * U; UP, FW = Vector((0, 0, 1)), Vector((0, -1, 0)); HANDLE = Vector((0, 262, 528))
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
GRIP = dict(open=None, straps=((78, 90, 58), ((.50, .80, -.25), (.78, .52, .35), (.70, .05, .72))), handle=((66, 80, 46), ((.50, .80, -.25), (.78, .52, .35), (.70, .05, .72))), pinch=((44, 52, 26), ((.45, .85, -.35), (.70, .70, -.05), (.86, .48, .10))))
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
def bag(p):
    """the bag hangs from her fist or her elbow, or stands by itself"""
    R = turned(mx + 'RightHand').to_3x3(); h, n = R @ REST['Right'].col[0], R @ REST['Right'].col[1]; a = h.cross(n); el = P[mx + 'RightForeArm']; d = (el.tail - el.head).normalized(); bo = ease(0, 1, p['bo']); bg = ease(0, 1, p['bg']); up = unit(p['ba'])
    fl = lambda v: (v - up * v.dot(up)).normalized() if (v - up * v.dot(up)).length > .05 else Vector((0, 1, 0)); g0 = palm_at('Right', R, 52, 15); g1 = el.head + d * 30 * U + (UP - d * d.z) * 20 * U; x0, x1 = fl(a), fl(d.cross(UP)); x1 = x1 if x1.dot(x0) > 0 else -x1; sx = x0.lerp(x1, bo).lerp(Vector((0, 1, 0)) if x0.y > 0 else Vector((0, -1, 0)), bg); sx = sx if sx.length > .1 else Vector((0, 1, 0)); put('Bag', g0.lerp(g1, bo).lerp(Vector(p['bp']) * U, bg), up, sx, BGC, UP, Vector((1, 0, 0)), p['bs'])
def extras(p):
    """everything that is neither on her nor in her hands"""
    w = (Vector(p['rw']) * U).lerp(palm_at('Right', turned(mx + 'RightHand').to_3x3(), 52, 14) + UP * 46 * U * p['rl'], ease(0, 1, p['rr'])); a = math.radians(p['ra']); put('CakeR', w - Vector((-1, 0, 0)) * 24 * U * p['rl'], Vector((-1, 0, 0)), Vector((0, -math.cos(a), math.sin(a))), ATC['CakeR'], UP, FW, p['rl'], False)
    a, n = math.radians(p['ky']), math.radians(p['kn']); f = Vector((math.sin(a) * math.cos(n), -math.cos(a) * math.cos(n), math.sin(n))); u = Vector((-math.sin(a) * math.sin(n), math.cos(a) * math.sin(n), math.cos(n))); put('Cart', Vector(p['kp']) * U, u, f, ATC['Cart'], UP, FW, p['kt'], False)
    a = math.radians(p['sa']); u = Vector((0, -math.sin(a), math.cos(a))); f = Vector((0, -math.cos(a), -math.sin(a))); e = Vector(p['sp']) * U + FW * 112 * U * p['sf']; put('Shelf', e - f * 112 * U * p['sf'], u, f, ATC['Shelf'], UP, FW, p['sf'], False)      # it tips over its front feet
    t = p['bt']
    for i, n in enumerate(BOXES + FALL):      # thrown from the falling rack, bounce once, stay in a heap
        d = .035 * ((i * 3) % 10); s = max(0, t - d); land = .62; q = min(1, s / land); g = [(-150, -90), (110, 40), (-30, -330), (170, -210), (-190, 160), (40, -480), (-90, 260), (30, 120), (-60, -200), (120, -400)][i]; h = [70, 74, 66, 72, 68, 70, 74, 30, 34, 30][i]; big = 2.5 if n[0] == 'F' else 1.; b = max(0, min(1, (s - land) / .30)); z = h * (1 if big == 1 else .2) + (1000 + 60 * (i % 4) - h) * (1 - q * q) + 70 * math.sin(math.pi * b) * (b < 1)
        o = Vector(p['by']) + Vector((g[0], g[1] * .9, 0)); st = Vector((g[0] * .8, p['by'][1] + 130 - 45 * (i % 6), 0)); c = st.lerp(o, q); c.z = z; k = (1 - q) * (2.2 if big == 1 else .7) + .18 * (1 - b) * q; R = Matrix.Rotation(k * (1 if i % 2 else -1), 3, Vector((1, .4 * (-1) ** i, .3)).normalized()) @ Matrix.Rotation(.5 * i, 3, 'Z'); put(n, c * U, R @ UP, R @ FW, ATC[n] if big > 1 else ATC[n], UP, FW, p['bx'] * big if t > 0 else 0, False)
    org = Vector(p['fc']) * U
    for i, n in enumerate(CRUMB):
        t = p['ft'] + WHEN[i]; j = math.floor(t); u = t - j; q = SPOT[(i * 5 + j * 3) % 18]; k = .55 + .45 * abs(q[0]); v = Vector([a_ * k * u + b_ * c_ * (.15 + u) for a_, b_, c_ in zip(p['fd'], p['fw'], q)]); v.z -= p['fg'] * u * u; c = org + v * U; c.z = max(c.z, 8 * U); put(n, c, (q[0] * math.cos(5 * u), q[1], 1.2), (q[2], -1, .2 + u), ATC['Crumb'], UP, FW, max(0, p['fo']) * 1.5 * BIG[i] * min(1, u * 6 + .15) * min(1, (1 - u) * 2.6), False)
    d = unit(p['sd']); sd = Vector((0, 0, 1)) if abs(d.z) < .8 else Vector((0, 1, 0)); sd = (sd - d * sd.dot(d)).normalized()
    for i, n in enumerate(STREAK): put(n, Vector(p['sq']) * U + sd * (0, 62, -58)[i] * p['sz'] * U - d * (0, 60, 110)[i] * p['sz'] * U, sd, d, ATC['Streak'], UP, FW, p['sz'] * (.8, 1, .7)[i], False)
    for i, n in enumerate(PUFF):
        t = min(1, max(0, p['pt'])); a = 2 * math.pi * i / 7 + .4; s = p['pz'] * (.7 + .15 * (i % 3)) * min(1, t * 7) * (1 - t) ** .8; put(n, (Vector(p['pq']) + Vector((math.cos(a) * 130, math.sin(a) * 190, 0)) * p['pz'] * (.25 + .75 * t ** .5) + Vector((0, 0, 16 + 50 * t))) * U, Vector((.2 * math.cos(a), 0, 1)), Vector((math.sin(a), -math.cos(a), 0)), ATC['Puff'], UP, FW, s, False)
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
    C = turned(mx + 'Spine2') @ MID; H = {}; hk = ease(0, 1, p['hk']); ky, kn = math.radians(p['ky']), math.radians(p['kn']); KR = Matrix.Rotation(ky, 3, 'Z') @ Matrix.Rotation(-kn, 3, 'X')
    def ori(d, S, k):
        h = unit(d + Vector(p[k + 'd'])); a = math.degrees(d.angle(h)); h = d.slerp(h, 74 / a) if a > 74 else h; M = frame(S, h, p[k + 'p'])
        if hk > 0: s = 1 if S == 'Left' else -1; h2 = d - KR.col[0] * d.dot(KR.col[0]); h2 = (h2.normalized() + KR @ Vector((0, -.5, -.1))).normalized(); M = slerp(M, frame(S, h2, KR.col[0].cross(h2) * (1 if KR.col[0].cross(h2).z < 0 else -1)), hk)      # over the cart's handle
        return M
    for S, k, s in (('Right', 'r', -1), ('Left', 'l', 1)):
        t = C + Vector(p[k + 'h']) * U; R = None
        if hk > 0:
            g = (Vector(p['kp']) + KR @ (HANDLE + Vector((s * 72, 0, 0))) * max(.3, p['kt'])) * U
            for _ in range(3): q = g if R is None else g - palm_at(S, R, 40, 20) + P[mx + S + 'Hand'].head; R = reach(S, t.lerp(q, hk), p[k + 'e'], lambda d: ori(d, S, k))
        else: R = reach(S, t, p[k + 'e'], lambda d: ori(d, S, k))
        if S == 'Left' and p['dr'] > 0:
            dr = ease(0, 1, p['dr'])
            for _ in range(3): R = reach('Left', t.lerp(turned(mx + 'Head') @ MOUTH - (palm_at('Left', R, 62, 12) + UP * 26 * U - P[mx + 'LeftHand'].head), dr), p['le'], lambda d: ori(d, 'Left', 'l'))
        H[S] = R
    if tries:      # keep the soles (or, lying down, the whole body) on or above the floor
        if p['legs']: z = min(min(q) for q in heights(WHOLE)); fix = dict(hip=add(p['hip'], 0, 0, -z / U)) if z < -.002 else {}
        else: q = heights(SOLE)[0]; zl = q[LEFT].min(); zr = q[~LEFT].min(); fix = {k: add(p[k], 0, 0, -z / U) for k, z in (('lf', zl), ('rf', zr)) if z < -.002}
        if abs(p['tilt']) > 24 and not p['legs']:
            z = min(min(q) for q in heights(WHOLE))
            if z < -.004: fix = dict(hip=add(p['hip'], 0, 0, -z / U * .8), lf=add(p['lf'], 0, 0, -z / U), rf=add(p['rf'], 0, 0, -z / U))
        if fix: return pose(**{**kw, **fix, 'tries': tries - 1})
    held = max(cd := p['cd'], p['tg'], p['sl']); pin = ease(.1, .8, held); inbag = (1 - ease(.1, .5, p['bo'])) * (1 - ease(0, .3, p['bg'])) * (1 - hk); fingers('Right', p['rc'], 'handle' if hk > .5 else 'straps', max(hk, inbag)); fingers('Left', p['lc'], 'handle' if hk > .5 else 'pinch', max(hk, pin))
    bag(p); rig.upd()
    pr, pl = palm_at('Right', H['Right'], 52, 14), palm_at('Left', H['Left'], 52, 14); ca = unit(p['ca']); c = (Vector(p['cp']) * U).lerp(pl, ease(0, 1, p['cl'])).lerp(pr, ease(0, 1, p['cr'])).lerp((pr + pl) / 2, ease(0, 1, p['cb'])) + ca * p['co'] * U; put('CakeT', c, ca, p['cf'], ATC['CakeT'], UP, FW, p['ct'])
    dn = unit(p['dn']); put('DomeG', palm_at('Left', H['Left'], 50, 22) - dn * 57 * U * p['dg'], dn, UP if abs(dn.z) < .9 else FW, ATC['DomeG'], UP, FW, p['dg'])
    c = palm_at('Left', H['Left'], 62, 28); iu, jf = unit(p['iu']), Vector(p['jf'])
    for n, s, lift in (('Card', p['cd'], 12), ('Tag', p['tg'], 12), ('Slice', p['sl'], 0)): put(n, (palm_at('Left', H['Left'], 62, 12) if n == 'Slice' else c) + iu * lift * U * s, iu, jf, ATC[n], UP, FW, s)
    rig.upd(); extras(p)
    if p['spin']: hp.matrix = Matrix.Translation(Vector((0, hp.head.y, 0))) @ Matrix.Rotation(math.radians(p['spin']), 4, 'Z') @ Matrix.Translation(Vector((0, -hp.head.y, 0))) @ hp.matrix; rig.upd()

FRAMES = {}; NUM = [k for k, v in GUARD.items() if v is not None]
# the lower half of the bag: stiffness per frame, most degrees of swing, how much it hangs straight down, damping
SOFT = [{'BagLow': (.30, 13, .35, .80)}]; LOOSE = {'BagLow'}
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
def clear_(n, d, own): return d.normalized()
def limp(end, loop):
    """each tip is a damped spring pulled towards where the body wants it"""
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
def dangle(L, loop):
    """the bag is a pendulum: it lags behind the hand that carries it and swings on after a stop"""
    end = len(L) - 1; b = P['Bag']; F = []; ln = 190 * U
    for f in range(end + 1): sc.frame_set(f); m = b.matrix.copy(); F.append((m, m.translation.copy(), -unit(L[f]['ba']), L[f]['bw'] * (1 - L[f]['bg'])))
    tip = F[0][1] + F[0][2] * ln; v = Vector(); out = [None] * (end + 1)
    for lap in range(3 if loop else 1):
        for f in range(end + 1):
            m, h, d, w = F[f]; v += (h + d * ln - tip) * .055; v *= .90; tip = tip + v; e = (tip - h).normalized(); a = math.degrees(d.angle(e)); e = d.slerp(e, min(1, 42 / max(a, .01)) * w); tip = h + e * ln; out[f] = (d, e)
    prev = None
    for f, (d, e) in enumerate(out):
        sc.frame_set(f); m = F[f][0]; b.matrix = Matrix.Translation(m.translation) @ d.rotation_difference(e).to_matrix().to_4x4() @ Matrix.Translation(-m.translation) @ m; q = b.rotation_quaternion.copy(); b.rotation_quaternion = -q if prev and prev.dot(q) < 0 else q; prev = b.rotation_quaternion.copy(); b.keyframe_insert('rotation_quaternion', frame=f); b.keyframe_insert('location', frame=f)
def key(last, f):
    for b in P:
        if b.name in HELP or b.name in LOOSE: continue
        b.rotation_mode = 'QUATERNION'; q = b.rotation_quaternion.copy()
        if b.name in last and last[b.name].dot(q) < 0: b.rotation_quaternion = -q
        last[b.name] = b.rotation_quaternion.copy(); b.keyframe_insert('rotation_quaternion', frame=f)
        if b.name in MOVED or b.name == mx + 'Hips': b.keyframe_insert('location', frame=f)
        if b.name in MOVED: b.keyframe_insert('scale', frame=f)
LAG = dict(head=.8, face=.8); SWAY = dict(lh=3, rh=4, head=4, face=4, spine=2)
CLIPS = []
def clip(name, keys, loop=False, lag=LAG): CLIPS.append((name, keys, loop, lag))
def work_out(name, keys, loop, lag):
    act = bpy.data.actions.new(name); A.animation_data_create(); A.animation_data.action = act; last = {}; end = keys[-1][0]
    if any(kw.get('legs') for _, kw in keys):      # falling: blend whole poses, then lift anything that dips into the floor
        for f, kw in keys: pose(**kw); key(last, f)
        hp = P[mx + 'Hips']; L = []
        for f in range(end + 1): sc.frame_set(f); z = min(q.min() for q in heights(WHOLE)); hp.matrix = Matrix.Translation((0, 0, max(0, -z))) @ hp.matrix; L.append(hp.location.copy())
        for f, v in enumerate(L): hp.location = v; hp.keyframe_insert('location', frame=f)
        at = params(keys, loop, {}); b = P['Bag']; q0 = None
        for f in range(end + 1):
            sc.frame_set(f); bag(at(f)); q = b.rotation_quaternion.copy(); q = -q if q0 and q0.dot(q) < 0 else q; b.rotation_quaternion = q0 = q; b.keyframe_insert('rotation_quaternion', frame=f); b.keyframe_insert('location', frame=f)
    else:
        at = params(keys, loop, lag); L = [at(f) for f in range(end + 1)]
        for f, p in enumerate(L): pose(**p); key(last, f)
        dangle(L, loop)
    limp(end, loop); out = np.zeros((end + 1, len(BONE), 10)); prev = None; hp = P[mx + 'Hips']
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
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hoardencia_moves.py')).read(), 'hoardencia_moves.py', 'exec'))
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
A.animation_data.action = None; rig.clear(A); A.name = 'Hoardencia'; os.makedirs(OUT, exist_ok=True); sc.render.fps = 60; sc.frame_start = 0; sc.frame_end = 60
bpy.ops.object.select_all(action='DESELECT'); A.select_set(True); [o.select_set(True) for o in MESH]; bpy.context.view_layer.objects.active = A
bpy.ops.export_scene.fbx(filepath=OUT + '/Hoardencia.fbx', use_selection=True, object_types={'ARMATURE', 'MESH'}, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', add_leaf_bones=False, use_armature_deform_only=False,
    mesh_smooth_type='OFF', use_mesh_modifiers=False, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.02, path_mode='STRIP')
print('OB fbx MB', round(os.path.getsize(OUT + '/Hoardencia.fbx') / 1e6, 2), 'meshes', len(MESH), 'clips', len(FRAMES))
