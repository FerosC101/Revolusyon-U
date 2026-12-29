"""draws a recorded fight:  blender -b -P g7_fight.py -- NameA NameB rows.txt outdir first last [px]"""
import bpy,sys,os,math; from mathutils import Vector,Matrix
a=sys.argv[sys.argv.index('--')+1:]; H=os.path.dirname(os.path.abspath(__file__)); names=a[:2]; ROWS=[[q.split(',',9) for q in l.strip().split('|')] for l in open(a[2])]; OUT=a[3]; i0,i1=int(a[4]),int(a[5]); PX=int(a[6]) if len(a)>6 else 960
bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data; sc=bpy.context.scene; F=[]
for n in names:
    with D.libraries.load(f'{H}/out/{n}_LOOK.blend') as (s,d): d.objects=list(s.objects); d.actions=list(s.actions); an=list(s.actions)
    for o in d.objects:
        if o is not None: sc.collection.objects.link(o)
    arm=[o for o in d.objects if o and o.type=='ARMATURE'][0]; arm.animation_data_clear(); piv=D.objects.new('piv_'+n,None); sc.collection.objects.link(piv); arm.parent=piv
    for o in d.objects:
        if o and o.type=='MESH' and o.parent is None: o.parent=piv
    F.append(dict(arm=arm,piv=piv,acts=dict(zip(an,d.actions)),keys=[o for o in d.objects if o and o.type=='MESH' and o.data.shape_keys],clip=None,blend=1.))
r=sc.render; r.engine='BLENDER_EEVEE'; sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; r.resolution_x=PX; r.resolution_y=PX*9//16; r.image_settings.file_format='JPEG'; r.image_settings.quality=93
try: sc.eevee.taa_render_samples=12
except Exception: pass
w=D.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.16,.18,.25,1)
def sun(c,e,rx,rz): l=D.lights.new('s','SUN'); l.color=c; l.energy=e*math.pi; l.angle=.05; o=D.objects.new('s',l); sc.collection.objects.link(o); o.rotation_euler=(math.radians(rx),0,math.radians(rz))
sun((1,.9,.78),1.15,48,-72); sun((1,.78,.48),.45,60,115)       # the preview lights, turned to where the game's camera stands
bpy.ops.mesh.primitive_plane_add(size=60); fl=bpy.context.object; fm=D.materials.new('fl'); fm.use_nodes=True; fm.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.10,.11,.15,1); fm.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0; fl.data.materials.append(fm)
c=D.cameras.new('c'); co=D.objects.new('c',c); sc.collection.objects.link(co); sc.camera=co; c.sensor_fit='VERTICAL'; c.angle=math.radians(34); at=None; DT=1/30
for i in range(max(0,i0-20),i1):                                 # a run-up, so the camera and blends are where they would be
    row=ROWS[i]; P=[]
    for f,q in zip(F,row):
        x,y,face=int(q[0])/1000,int(q[1])/1000,int(q[2]); P.append((x,y)); f['piv'].location=(0,-x,y); f['piv'].scale=(1,face,1); act=f['acts'][q[3]]; pb=f['arm'].pose.bones
        if q[3]!=f['clip']:
            if f['clip'] is not None: f['old']=[b.matrix_basis.decompose() for b in pb]; f['blend']=0.
            f['clip']=q[3]
        s0,s1=act.frame_range; f['arm'].pose.apply_pose_from_action(act,evaluation_time=s0+(s1-s0)*float(q[4]))
        if f['blend']<1:
            f['blend']=min(1.,f['blend']+DT/.07)
            if f['blend']<1:
                for b,(l,ro,sa) in zip(pb,f['old']): L,R_,S=b.matrix_basis.decompose(); b.matrix_basis=Matrix.LocRotScale(l.lerp(L,f['blend']),ro.slerp(R_,f['blend']),S)
        for o in f['keys']:
            for kb in o.data.shape_keys.key_blocks[1:]: kb.value=1. if q[5] and kb.name.endswith(q[5]) else 0.
    gap=abs(P[0][0]-P[1][0]); up=max(P[0][1],P[1][1]); d=min(12,max(5.6,gap*1.15+2.6))+up*.5; want=Vector((min(3.4,max(-3.4,(P[0][0]+P[1][0])/2)),1.15+up*.42+(d-5.6)*.06,d)); at=want if at is None else at.lerp(want,1-math.exp(-9*DT))
    co.location=(-at.z,-at.x,at.y); co.rotation_euler=(math.radians(88),0,math.radians(-90))
    if i>=i0: r.filepath=f'{OUT}/{i:04d}.jpg'; bpy.ops.render.render(write_still=True)
print('OB pictures',i1-i0)
