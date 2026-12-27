"""Builds SUGA-ROLL's placeholder fight clips and exports the Unity FBX.
Blender -b --factory-startup -P export_sugaroll.py -- <suga-roll folder> <output folder> [preview.png]
Attack clips are 30 frames: wind-up 0-12, strike 12-18, recovery 18-30. The game retimes those three parts to each move's data."""
import sys, os, math, tempfile
args = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = args[0], args[1]; PREVIEW = args[2] if len(args) > 2 else None
sys.path.insert(0, SRC + '/source')
import bpy, rig
from mathutils import Vector, Matrix
from lib import K

bpy.ops.wm.open_mainfile(filepath=SRC + '/SUGA-ROLL.blend')
A = bpy.data.objects['SugaRoll_Armature']; sc = bpy.context.scene; mx = 'mixamorig:'
rig.F = 1.72 / 1.7363; U = K * rig.F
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

# --- posing. He faces -Y; +X is his left. Distances in drawing pixels (936 = full height).
def hands():
    for f, g in (('Index', (8, 64, 52)), ('Middle', (6, 68, 54)), ('Ring', (8, 68, 54)), ('Pinky', (0, 38, 34)), ('Thumb', (16, 26, 22))): rig.curl(A, 'Right', f, g, rig.palm('Right'))
    pl = rig.palm('Left')
    for f in ('Index', 'Middle', 'Ring', 'Pinky'): rig.curl(A, 'Left', f, (78, 92, 62), pl)
    P = A.pose.bones; lh = P[mx + 'LeftHand']; ld = (lh.tail - lh.head).normalized(); nn = pl(A).normalized(); ac = (P[mx + 'LeftHandPinky1'].head - P[mx + 'LeftHandIndex1'].head).normalized()
    for i, (a, b, d) in enumerate(((.75, .75, -.05), (.45, .60, .65), (.05, .15, 1))): rig.aim(A, mx + f'LeftHandThumb{i+1}', ld * a + nn * b + ac * d)

def foot(S, yaw, pitch):
    for b in ('Foot', 'ToeBase'):
        p = A.pose.bones[mx + S + b]; rig.upd(); h = p.head.copy()
        p.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(pitch), 4, 'X') @ p.bone.matrix_local.to_3x3().to_4x4(); rig.upd()

SOLE = bpy.data.objects['SR_Slippers']; LEFT = [v.co.x > 0 for v in SOLE.data.vertices]
def low(names):
    """lowest point of each side's slipper, or of whole objects, in the current pose"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); r = []
    for n in names:
        ev = bpy.data.objects[n].evaluated_get(dg); m = ev.to_mesh(); r.append([v.co.z for v in m.vertices]); ev.to_mesh_clear()
    return r

add = lambda v, *d: tuple(a + b for a, b in zip(v, d))
GUARD = dict(hip=(0, 10, -58), yaw=-34, tilt=0, spine=(.02, -.24, .97), twist=0, head=(0, -.10, 1), look=30,
             lf=(62, -135, 62), rf=(-78, 165, 66), lfy=-6, rfy=-48, lfp=0, rfp=10,
             la=(.34, -.52, -.78), lb=(-.20, -.72, .66), ra=(-.42, -.30, -.86), rb=(.20, -.62, .76), legs=None)
def pose(tries=3, **kw):
    p = dict(GUARD, **kw); rig.clear(A); hp = A.pose.bones[mx + 'Hips']; h = hp.head.copy()
    R = Matrix.Rotation(math.radians(p['yaw']), 4, 'Z') @ Matrix.Rotation(math.radians(p['tilt']), 4, 'X')
    hp.matrix = Matrix.Translation(h + Vector(p['hip']) * U) @ R @ Matrix.Translation(-h) @ hp.matrix; rig.upd()
    for b in ('Spine', 'Spine1', 'Spine2'):
        rig.aim(A, mx + b, p['spine'], 0, .8)
        if p['twist']: rig.rot(A, mx + b, p['spine'], p['twist'] / 3)
    rig.aim(A, mx + 'Neck', p['head'], 0, .8); rig.aim(A, mx + 'Head', p['head'])
    if p['look']: rig.rot(A, mx + 'Head', p['head'], p['look'] - p['twist'] * .8)
    for S, k in (('Left', 'l'), ('Right', 'r')):
        s = 1 if S == 'Left' else -1
        if p['legs']:
            up, lo = p['legs'][0 if s > 0 else 1]; rig.aim(A, mx + S + 'UpLeg', up); rig.aim(A, mx + S + 'Leg', lo)
        else: rig.ik(A, mx + S + 'UpLeg', mx + S + 'Leg', Vector(p[k + 'f']) * U, (.35 * s, -1, .1)); foot(S, p[k + 'fy'], p[k + 'fp'])
        d = Vector(p[k + 'a']); f = Vector(p[k + 'b']); rig.aim(A, mx + S + 'Shoulder', (s * .95, d.y * .35, max(.0, d.z) * .5 + .08)); rig.aim(A, mx + S + 'Arm', d); rig.aim(A, mx + S + 'ForeArm', f); rig.aim(A, mx + S + 'Hand', f)
    # keep the soles (or, lying down, the whole body) on or above the floor
    if tries:
        if p['legs']: z = min(min(q) for q in low(('SR_Slippers', 'SR_Hoodie', 'SR_Head', 'SR_Body', 'SR_Shorts'))); fix = dict(hip=add(p['hip'], 0, 0, -z / U)) if z < -.002 else {}
        else:
            q = low(('SR_Slippers',))[0]; zl = min(z for z, l in zip(q, LEFT) if l); zr = min(z for z, l in zip(q, LEFT) if not l)
            fix = {k: add(p[k], 0, 0, -z / U) for k, z in (('lf', zl), ('rf', zr)) if z < -.002}
        if fix: return pose(**dict(kw, tries=tries - 1, **fix)) if not set(fix) & set(kw) else pose(**{**kw, **fix, 'tries': tries - 1})
    hands(); rig.rot(A, 'Hood', (1, 0, 0), -4)

FRAMES = {}
def clip(name, keys, loop=False):
    act = bpy.data.actions.new(name); act.use_fake_user = True; A.animation_data_create(); A.animation_data.action = act
    last = {}
    for fr, kw in keys:
        pose(**kw)
        for b in A.pose.bones:
            b.rotation_mode = 'QUATERNION'; q = b.rotation_quaternion.copy()
            if b.name in last and last[b.name].dot(q) < 0: b.rotation_quaternion = -q
            last[b.name] = b.rotation_quaternion.copy(); b.keyframe_insert('rotation_quaternion', frame=fr)
            if b.name == mx + 'Hips': b.keyframe_insert('location', frame=fr)
    FRAMES[name] = keys[-1][0]
    if act.slots and not A.animation_data.action_slot: A.animation_data.action_slot = act.slots[0]
    # frames between two poses can still dip into the floor: lift the hips there
    hp = A.pose.bones[mx + 'Hips']; L = []
    for f in range(FRAMES[name] + 1):
        sc.frame_set(f); z = min(min(q) for q in low(('SR_Slippers', 'SR_Hoodie', 'SR_Head', 'SR_Shorts'))); hp.matrix = Matrix.Translation((0, 0, max(0, -z))) @ hp.matrix; L.append((hp.location.copy(), z))
    if min(z for _, z in L) < -.004:
        for f, (v, _) in enumerate(L): hp.location = v; hp.keyframe_insert('location', frame=f)

lf, rf = GUARD['lf'], GUARD['rf']
clip('Idle', [(0, {}), (24, dict(hip=(0, 10, -68), spine=(.02, -.27, .96), la=(.34, -.50, -.80), ra=(-.42, -.28, -.87))), (48, {})])
walk = [(0, {}), (6, dict(lf=add(lf, 0, -45, 28), lfp=-12, hip=(0, -6, -54))), (12, dict(lf=add(lf, 0, -70, 0), rf=add(rf, 0, 10, 0), hip=(0, -22, -66))), (18, dict(lf=add(lf, 0, -35, 0), rf=add(rf, 0, -20, 24), rfp=22, hip=(0, 0, -54))), (24, {})]
clip('WalkForward', walk); clip('WalkBack', [(24 - f, k) for f, k in walk][::-1])
crouch = dict(hip=(0, 30, -235), spine=(.02, -.46, .89), lf=add(lf, 22, 20, 0), rf=add(rf, -10, -20, 12), rfp=28, la=(.40, -.66, -.64), ra=(-.44, -.50, -.74))
clip('Crouch', [(0, crouch), (24, dict(crouch, hip=(0, 30, -242))), (48, crouch)])
tuck = dict(hip=(0, 0, 10), spine=(0, -.30, .95), lf=(55, -80, 270), rf=(-55, 95, 190), lfp=25, rfp=45, la=(.62, -.35, -.70), ra=(-.65, -.10, -.75))
clip('Jump', [(0, dict(hip=(0, 0, -10), lf=(50, -40, 80), rf=(-55, 90, 80), lfp=35, rfp=40, la=(.5, -.5, .3), ra=(-.55, -.4, .2))), (15, tuck), (30, dict(hip=(0, 0, -25), lf=(58, -90, 90), rf=(-65, 110, 90), lfp=20, rfp=25))])
guard = dict(hip=(0, 34, -80), spine=(0, -.08, 1), head=(0, -.26, .97), la=(.20, -.80, -.42), lb=(-.42, -.30, .86), ra=(-.24, -.82, -.40), rb=(.42, -.34, .84))
clip('Block', [(0, guard), (24, guard)]); clip('BlockCrouch', [(0, dict(crouch, **{k: guard[k] for k in ('la', 'lb', 'ra', 'rb', 'head')})), (24, dict(crouch, **{k: guard[k] for k in ('la', 'lb', 'ra', 'rb', 'head')}))])
clip('Light', [(0, {}), (6, dict(twist=22, la=(.52, .10, -.85), lb=(-.05, -.80, .55))), (12, dict(hip=(0, -34, -70), twist=-30, spine=(.02, -.32, .94), la=(.06, -.99, .06), lb=(-.05, -1, .05), lf=add(lf, 0, -35, 0))), (18, dict(hip=(0, -34, -70), twist=-30, spine=(.02, -.32, .94), la=(.06, -.99, .04), lb=(-.05, -1, .02), lf=add(lf, 0, -35, 0))), (30, {})])
kick = dict(hip=(0, -6, 0), yaw=30, spine=(.10, .34, .93), head=(0, .05, 1), look=-20, lf=(30, -20, 62), lfy=60, rf=(-10, -395, 560), rfp=-70, rfy=0, la=(.75, -.15, -.62), lb=(.25, -.70, .60), ra=(-.62, .45, -.62), rb=(-.40, .20, -.85))
clip('Heavy', [(0, {}), (7, dict(hip=(0, -10, -24), yaw=-6, spine=(.05, .06, 1), look=5, lf=(30, -20, 62), lfy=30, rf=(-60, -120, 330), rfp=10, la=(.6, -.4, -.7))), (12, kick), (18, kick), (24, dict(hip=(0, -4, -30), yaw=-4, look=5, lf=(40, -40, 62), lfy=20, rf=(-60, -90, 260), rfp=15)), (30, {})])
sweep = dict(crouch, hip=(0, 40, -262), spine=(.02, -.22, .97), lf=(28, -345, 70), lfp=-34, la=(.6, .1, -.79), lb=(.2, -.7, .68))
clip('CrouchLight', [(0, crouch), (6, dict(crouch, lf=add(lf, 10, 40, 40))), (12, sweep), (18, sweep), (30, crouch)])
air = dict(tuck, spine=(0, -.55, .83), twist=30, lf=(45, 60, 250), lfp=55, rf=(-40, -250, 170), rfp=-15, ra=(-.12, -.82, -.55), rb=(0, -.85, -.52), la=(.75, .35, -.40), lb=(.45, -.10, -.88))
clip('Air', [(0, tuck), (8, dict(tuck, twist=-20, ra=(-.6, .35, .65), rb=(-.1, -.2, .97))), (12, air), (18, air), (30, tuck)])
thrust = dict(hip=(0, -95, -165), yaw=38, spine=(0, -.62, .78), twist=24, head=(0, -.22, .97), look=-34, lf=(75, 235, 72), lfy=52, lfp=14, rf=(-55, -255, 62), rfy=-4, rfp=0, ra=(-.10, -.98, .10), rb=(.02, -1, .12), la=(.55, .78, .02), lb=(.30, .92, -.22))
wind = dict(hip=(0, 60, -120), yaw=-52, spine=(0, .06, 1), twist=-26, look=62, ra=(-.60, .70, -.10), rb=(-.35, .10, .93), la=(.20, -.92, .05), lb=(-.05, -.95, .30))
clip('Special', [(0, {}), (9, wind), (12, thrust), (18, thrust), (30, {})])
hit = dict(hip=(0, 62, -70), spine=(.08, .34, .93), twist=20, head=(.05, .42, .90), look=10, rf=add(rf, 0, 40, 0), la=(.70, -.42, -.52), lb=(.30, -.80, .40), ra=(-.72, -.30, -.58), rb=(-.25, -.70, -.40))
clip('Hit', [(0, hit), (12, dict(hit, hip=(0, 40, -78), spine=(.05, .06, 1), head=(0, .10, 1))), (30, {})])
fall = dict(hip=(0, 150, -200), yaw=-10, tilt=-42, spine=(0, .75, .66), head=(0, .6, .8), look=0, legs=(((.12, -.86, -.30), (.05, -.60, -.80)), ((-.14, -.75, -.45), (-.05, -.50, -.86))), la=(.80, -.35, .45), lb=(.45, -.60, .60), ra=(-.80, -.30, .40), rb=(-.45, -.60, .60))
down = dict(hip=(0, 180, -418), yaw=0, tilt=-88, spine=(0, 1, .02), head=(0, 1, .10), look=0, legs=(((.20, -.93, .30), (.10, -.90, -.42)), ((-.22, -.97, .0), (-.08, -1, -.03))), la=(.88, .30, -.10), lb=(.75, .62, -.06), ra=(-.90, .10, -.10), rb=(-.92, -.35, -.06))
clip('KnockedOut', [(0, hit), (12, fall), (24, down), (28, dict(down, hip=(0, 180, -408))), (36, down)])
win = dict(hip=(0, 0, -14), yaw=0, spine=(0, -.02, 1), head=(0, .10, 1), look=0, lf=(66, -6, 62), rf=(-66, 6, 62), lfy=14, rfy=-14, rfp=0, ra=(-.42, -.18, .90), rb=(-.10, -.20, .97), la=(.62, .05, -.78), lb=(-.35, -.62, -.60))
clip('Victory', [(0, win), (20, dict(win, hip=(0, 0, -26), rb=(-.02, -.28, .96))), (40, win)])

# --- pictures to check before Unity ever sees it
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
