"""look at a light model as Unity will draw it: base .8 + glow .34, normal map, one warm key, one rim, flat ambient, no film curve"""
import bpy,sys,os,math; from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; TEX,OUT,VIEWS,PX=a[0],a[1],a[2].split(','),int(a[3]); D=bpy.data; sc=bpy.context.scene; sc.render.engine='BLENDER_EEVEE'; sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.render.film_transparent=False
def mat(m,g):
    t=m.node_tree or (setattr(m,'use_nodes',True) or m.node_tree); t.nodes.clear(); N=t.nodes.new; L=t.links.new; ou=N('ShaderNodeOutputMaterial'); s=N('ShaderNodeBsdfPrincipled'); L(s.outputs[0],ou.inputs[0]); s.inputs['Roughness'].default_value=.88
    if not os.path.exists(f'{TEX}/T_{g}.png'): s.inputs['Base Color'].default_value=(.3,.3,.3,1); s.inputs['Alpha'].default_value=.25; return
    i=N('ShaderNodeTexImage'); i.image=D.images.load(f'{TEX}/T_{g}.png'); k=N('ShaderNodeVectorMath'); k.operation='SCALE'; k.inputs['Scale'].default_value=.8; L(i.outputs[0],k.inputs[0]); L(k.outputs[0],s.inputs['Base Color']); L(i.outputs[0],s.inputs['Emission Color']); s.inputs['Emission Strength'].default_value=.34
    if os.path.exists(f'{TEX}/T_{g}_N.png'):
        n=N('ShaderNodeTexImage'); n.image=D.images.load(f'{TEX}/T_{g}_N.png'); n.image.colorspace_settings.name='Non-Color'; q=N('ShaderNodeNormalMap'); L(n.outputs[0],q.inputs[1]); L(q.outputs[0],s.inputs['Normal'])
[setattr(o,'hide_render',False) for o in D.objects]
for m in list(D.materials): mat(m,m.name.split('_',1)[-1].split('.')[0])
w=D.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.16,.18,.25,1); w.node_tree.nodes['Background'].inputs[1].default_value=1
def sun(c,e,rx,rz): l=D.lights.new('s','SUN'); l.color=c; l.energy=e*math.pi; l.angle=.05; o=D.objects.new('s',l); sc.collection.objects.link(o); o.rotation_euler=(math.radians(rx),0,math.radians(rz))
sun((1,.9,.78),1.15,48,-32); sun((1,.78,.48),.45,60,155)
ms=[o for o in D.objects if o.type=='MESH' and not o.hide_render]; lo_=Vector((min((o.matrix_world@Vector(c))[i] for o in ms for c in o.bound_box) for i in range(3))); hi_=Vector((max((o.matrix_world@Vector(c))[i] for o in ms for c in o.bound_box) for i in range(3))); eye=float(a[4])
c=D.cameras.new('c'); co=D.objects.new('c',c); sc.collection.objects.link(co); sc.camera=co; c.lens=85
for v in VIEWS:
    n,ang=v.split(':'); ang=math.radians(float(ang)); 
    if n=='full': tg=Vector((0,0,hi_.z/2)); d=5.1*hi_.z/1.7*(1.15 if hi_.z<1.6 else 1)
    elif n=='face': tg=Vector((0,-.04,eye-.01)); d=1.05
    else: tg=Vector((0,0,eye-.35)); d=2.3
    co.location=tg+Vector((math.sin(ang)*d,-math.cos(ang)*d,.05*d)); co.rotation_euler=(tg-co.location).to_track_quat('-Z','Y').to_euler(); sc.render.resolution_x=int(PX*(.72 if n=='full' else 1)); sc.render.resolution_y=PX; sc.render.filepath=f'{OUT}_{v.replace(":","")}.png'; bpy.ops.render.render(write_still=True)
