"""pictures of a game model: blender -b Name_GAME.blend -P g4_see.py -- Name tag px 'Clip:frame:turn[:shape]' ..."""
import bpy,sys,os,math; from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; H=os.path.dirname(os.path.abspath(__file__)); n,tag,PX=a[0],a[1],int(a[2]); D=bpy.data; sc=bpy.context.scene; T=f'{H}/tex/{n}'; OT=f'{H}/../../../Assets/Revolusyon/Art/{n}/Textures'
ARGS=a; sys.argv=[sys.argv[0],'--',T,'x','','8','1.6']; exec(open(f'{H}/pv1.py').read().split("ms=[o for")[0])
for m in D.materials:
    g=m.name.split('_',1)[1]
    if g.startswith('Old') or g in('Glow','PhoneScreen'):
        f=f"{OT}/T_{ {'PhoneScreen':'Screen'}.get(g,g) }.png"; t=m.node_tree; t.nodes.clear(); s=t.nodes.new('ShaderNodeBsdfPrincipled'); o=t.nodes.new('ShaderNodeOutputMaterial'); i=t.nodes.new('ShaderNodeTexImage'); i.image=D.images.load(f); t.links.new(i.outputs[0],s.inputs['Base Color']); t.links.new(i.outputs[0],s.inputs['Emission Color']); s.inputs['Emission Strength'].default_value=.34 if g.startswith('Old') else 1; t.links.new(s.outputs[0],o.inputs[0])
        if g=='OldGlass': s.inputs['Alpha'].default_value=.35
a=ARGS; n,tag,PX=a[0],a[1],int(a[2]); arm=D.objects[n]; sh=[o for o in D.objects if o.type=='MESH' and o.data.shape_keys]; c=D.cameras.new('c'); co=D.objects.new('c',c); sc.collection.objects.link(co); sc.camera=co; c.lens=60; sc.render.resolution_x=sc.render.resolution_y=PX; bpy.ops.mesh.primitive_plane_add(size=30); fl=bpy.context.object; fm=D.materials.new('fl'); fm.use_nodes=True; fm.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.10,.11,.15,1); fl.data.materials.append(fm)
for k,q in enumerate(a[3:]):
    p=q.split(':'); act=D.actions[p[0]]; arm.animation_data.action=act; fr=float(p[1]); fr=fr*(act.frame_end) if '.' in p[1] else fr; sc.frame_set(int(fr)); an=math.radians(float(p[2]))
    for o in sh:
        for kb in o.data.shape_keys.key_blocks: kb.value=1. if len(p)>3 and kb.name==p[3] else 0.
    hp=arm.pose.bones['mixamorig:Head'].head; hi=arm.pose.bones['mixamorig:Hips'].head
    if len(p)>3 and p[3]: tg=hp+Vector((0,-.03,.09)); d=.95
    else: tg=Vector((hi.x*.6,hi.y*.6-float(os.environ.get('AHEAD','0')),.95)); d=4.6*float(os.environ.get('FAR','1'))*(1.45 if n=='LolaVolta' else 1)
    co.location=tg+Vector((math.sin(an)*d,-math.cos(an)*d,.10*d)); co.rotation_euler=(tg-co.location).to_track_quat('-Z','Y').to_euler(); sc.render.filepath=f'{H}/prev/{n}_{tag}_{k:02d}.png'; bpy.ops.render.render(write_still=True)
print('OB',n,'pictures',len(a)-3)
