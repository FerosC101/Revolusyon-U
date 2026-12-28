"""Builds LOLA VOLTA's fight clips and exports the Unity FBX.
Blender -b --factory-startup -P export_lolavolta.py -- <lola-volta folder> <output folder> [clip,clip,...]
Attacks strike between 40% and 60% of their length; the game retimes the three parts to each move's data. Naming clips builds only those and saves a .blend for viewing; +keep builds everything and saves that .blend too.
How the bike, the robot and Lola are posed is in <lola-volta folder>/source/ride.py; the moves themselves are in lolavolta_moves.py."""
import sys, os, math, subprocess, tempfile
args = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = args[0], args[1]; ONLY = args[2].split(',') if len(args) > 2 and args[2][0] not in '@+' else None; KEEP = '+keep' in args; PART = args[2][1:] if len(args) > 2 and args[2].startswith('@') else None      # @k/n:file = helper process that works out every n-th clip
sys.path[:0] = [SRC + '/source', SRC + '/../suga-roll/source']
import bpy, numpy as np, rig, ride
from ride import *
from lib import curve
HERE_ = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.open_mainfile(filepath=SRC + '/LOLA-VOLTA.blend')
A = bpy.data.objects['LolaVolta_Armature']; sc = bpy.context.scene; MESH = [o for o in bpy.data.objects if o.type == 'MESH']; setup(A); P = A.pose.bones; HELP = {n for n, _, _ in rig.refine.helpers()}; BONE = [b.name for b in P if b.name not in HELP and 'HeadTop' not in b.name]
for o in MESH: o.hide_viewport = True    # keeps posing fast
sc.frame_set(0); CLIPS = []; FRAMES = {}
def clip(name, keys, loop=False, lag={}, spin={}, veg=None): CLIPS.append((name, keys, loop, lag, spin, veg))
exec(compile(open(HERE_ + '/lolavolta_moves.py').read(), 'lolavolta_moves.py', 'exec'))

def params(keys, loop, lag):
    """every pose value on a smooth curve through the keys; hands, head and back may trail a little"""
    end = keys[-1][0]; C = {}
    for k in NUM:
        rows = [(f, *np.atleast_1d(np.array(dict(GUARD, **kw)[k], float))) for f, kw in keys]
        if loop: rows = [(f - end, *r) for f, *r in rows[:-1]] + rows + [(f + end, *r) for f, *r in rows[1:]]
        C[k] = rows
    def at(f):
        r = {}
        for k in NUM: v = np.atleast_1d(curve(C[k], np.array([f - lag.get(k, 0)], float)).reshape(-1)); r[k] = float(v[0]) if len(np.atleast_1d(GUARD[k])) == 1 else tuple(float(x) for x in v)
        return r
    return at
ONE = ('ml', 'mt', 'ma', 'mb', 'mw', 'plug', 'lg', 'rg', 'lc', 'rc', 'off', 'legs', 'flight', 'sl', 'sr')
def solve_clip(c):
    """the whole clip as local bone transforms: frames x bones x (place, quaternion, size)"""
    name, keys, loop, lag, spin, veg = c; end = keys[-1][0]; at = params(keys, loop, lag); L = [at(f) for f in range(end + 1)]
    # the wheels turn by exactly as far as the bike travels, and its springs answer to every push
    pos = np.array([p['pos'] for p in L]); yaw = np.radians([p['yaw'] for p in L]); fwd = np.stack([np.sin(yaw), -np.cos(yaw)], 1); go = np.r_[0, np.cumsum((np.diff(pos[:, :2], axis=0) * (fwd[1:] + fwd[:-1]) / 2).sum(1))]; acc = np.gradient(np.gradient((pos[:, :2] * 1.).cumsum(0)[:, 1] * 0 + go)); turn = np.gradient(yaw) * 57.3; tip = sway = vt = vs = 0.; out = np.zeros((end + 1, len(BONE), 8)); last = None
    for lap in range(2 if loop else 1):
        for f, p in enumerate(L):
            vt += (acc[f] * -.16 - tip) * .10; vt *= .82; tip += vt; vs += (turn[f] * .55 - sway) * .10; vs *= .82; sway += vs
            if lap == (1 if loop else 0): p['tip'] += max(-7, min(7, -tip * 3)); p['sway'] += max(-7, min(7, sway))
    for f, p in enumerate(L):
        for k in ONE: p[k] = min(1, max(0, p[k]))
        p['roll'] += go[f] * 180 / math.pi / 118
        for k, v in spin.items(): p[k] += v * f / end
        p['veg'] = f - veg if veg is not None and f >= veg else -1; pose(**p)
        for i, n in enumerate(BONE):
            l, q, s = P[n].matrix_basis.decompose(); q = -q if last is not None and np.dot(last[i], q) < 0 else q; out[f, i] = (*l, *q, max(.001, (s[0] + s[1] + s[2]) / 3))
        last = out[f, :, 3:7].copy()
    return out
def store(name, X):
    act = bpy.data.actions.new(name); act.use_fake_user = True; A.animation_data_create(); A.animation_data.action = act; n = len(X); FRAMES[name] = n - 1; fr = np.arange(n, dtype=float); sl = act.slots.new('OBJECT', A.name) if not act.slots else act.slots[0]; A.animation_data.action_slot = sl; bag = act.layers.new('l').strips.new(type='KEYFRAME').channelbag(sl, ensure=True)
    for i, b in enumerate(BONE):
        P[b].rotation_mode = 'QUATERNION'; hard = not b.startswith(mx)
        for path, a, k, on in (('location', 0, 3, hard or b == mx + 'Hips'), ('rotation_quaternion', 3, 4, True), ('scale', 7, 3, hard)):
            if not on: continue
            for j in range(k):
                c = bag.fcurves.new(f'pose.bones["{b}"].{path}', index=j); c.keyframe_points.add(n); c.keyframe_points.foreach_set('co', np.stack([fr, X[:, i, a + (j if path != 'scale' else 0)]], 1).astype('f').ravel()); c.keyframe_points.foreach_set('interpolation', np.ones(n, 'i')); c.update()
if PART:
    kn, file = PART.split(':', 1); k, n = map(int, kn.split('/')); order = sorted(CLIPS, key=lambda c: -c[1][-1][0]); np.savez(file, **{c[0]: solve_clip(c) for c in order[k::n]}); sys.exit()
work = [c for c in CLIPS if not ONLY or c[0] in ONLY]; done = {}
if len(work) > 3:      # share the work between a few copies of Blender
    n = min(6, len(work)); td = tempfile.mkdtemp(dir=OUT); run = [subprocess.Popen([bpy.app.binary_path, '-b', '--factory-startup', '-P', os.path.abspath(__file__), '--', SRC, OUT, f'@{k}/{n}:{td}/{k}.npz'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for k in range(n)]
    for k, r in enumerate(run):
        log = r.communicate()[0].decode()
        if not os.path.exists(f'{td}/{k}.npz'): print('OB helper failed', log[-1500:]); sys.exit(1)
        done.update(np.load(f'{td}/{k}.npz')); os.remove(f'{td}/{k}.npz')
    os.rmdir(td)
else: done = {c[0]: solve_clip(c) for c in work}
rig.clear(A); [store(c[0], done[c[0]]) for c in work]
for o in MESH: o.hide_viewport = False
if KEEP: bpy.ops.wm.save_as_mainfile(filepath=OUT + '/view.blend')
if ONLY: bpy.ops.wm.save_as_mainfile(filepath=OUT + '/view.blend'); print('OB saved', FRAMES); sys.exit()

# --- nothing may sink into the floor
def points(names):
    r = []
    for n in names:
        o = bpy.data.objects[n]; G = [g.name for g in o.vertex_groups]; W = np.zeros((len(o.data.vertices), len(G))); X = np.array([(*v.co, 1.) for v in o.data.vertices])
        for v in o.data.vertices:
            for g in v.groups: W[v.index, g.group] = g.weight
        r.append((X, W, G))
    return r
SK = points(('LV_Soles', 'LV_Straps', 'LV_Body', 'LV_Hair', 'LV_Pants', 'LV_Blouse', 'LV_Visor'))
for a in list(bpy.data.actions):
    A.animation_data.action = a; A.animation_data.action_slot = a.slots[0]; zb = zl = zm = 9.
    for f in range(0, FRAMES[a.name] + 1, 2):
        sc.frame_set(f); zb = min(zb, low([n for n in ride.SOLID if not n.startswith('Mech') and n not in VEGS])); zm = min(zm, low([n for n in ride.SOLID if n.startswith('Mech')])); zl = min(zl, min(float(sum(W[:, j] * (X @ np.array(turned(g))[2]) for j, g in enumerate(G)).min()) for X, W, G in SK))
    X = done[a.name]; gap = np.abs(X[-1] - X[0])[:, :3].max() * 1000; print('OB clip', a.name, 'frames', FRAMES[a.name], 'lowest: bike %.3f  robot %s  Lola %.3f m' % (zb, '%.3f' % zm if zm < 8 else '-', zl), 'end-start %.0f mm' % gap)
A.animation_data.action = None; rig.clear(A); A.name = 'LolaVolta'; os.makedirs(OUT, exist_ok=True); sc.render.fps = 60; sc.frame_start = 0; sc.frame_end = 60
bpy.ops.object.select_all(action='DESELECT'); A.select_set(True); [o.select_set(True) for o in MESH]; bpy.context.view_layer.objects.active = A
bpy.ops.export_scene.fbx(filepath=OUT + '/LolaVolta.fbx', use_selection=True, object_types={'ARMATURE', 'MESH'}, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', add_leaf_bones=False, use_armature_deform_only=False,
    mesh_smooth_type='OFF', use_mesh_modifiers=False, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.02, path_mode='STRIP')
print('OB fbx MB', round(os.path.getsize(OUT + '/LolaVolta.fbx') / 1e6, 2), 'meshes', len(MESH), 'clips', len(FRAMES))
