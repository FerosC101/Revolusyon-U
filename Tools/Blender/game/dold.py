"""old game FBX -> npz: rest bones, meshes with weights, face shapes, and every clip as world matrices per frame"""
import bpy,sys,os,numpy as np,pickle
f,out=sys.argv[-2:]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f,automatic_bone_orientation=False,use_anim=True); D=bpy.data; sc=bpy.context.scene
A=next(o for o in D.objects if o.type=='ARMATURE'); names=[b.name for b in A.data.bones]; MW=np.array(A.matrix_world)
print('OB',os.path.basename(f),'arm matrix',np.round(MW,3).tolist())
rest=np.array([MW@np.array(b.matrix_local) for b in A.data.bones]); par=[names.index(b.parent.name) if b.parent else -1 for b in A.data.bones]; tail=np.array([MW[:3,:3]@np.array(b.tail_local)+MW[:3,3] for b in A.data.bones])
me={}
for o in D.objects:
    if o.type!='MESH' or '_Ink_' in o.name: continue
    m=o.data; W=np.array(o.matrix_world); v=np.empty(len(m.vertices)*3); m.vertices.foreach_get('co',v); v=v.reshape(-1,3)@W[:3,:3].T+W[:3,3]; m.calc_loop_triangles(); t=np.empty(len(m.loop_triangles)*3,int); m.loop_triangles.foreach_get('vertices',t); tl=np.empty(len(t),int); m.loop_triangles.foreach_get('loops',tl)
    uv=np.empty(len(m.loops)*2); m.uv_layers[0].data.foreach_get('uv',uv); w=np.zeros((len(v),len(names)),'f'); gi=[names.index(g.name) for g in o.vertex_groups]
    for x in m.vertices:
        for g in x.groups: w[x.index,gi[g.group]]=g.weight
    mi=np.empty(len(m.loop_triangles),int); m.loop_triangles.foreach_get('material_index',mi); sk={}
    if m.shape_keys:
        for k in m.shape_keys.key_blocks[1:]: q=np.empty(len(v)*3); k.data.foreach_get('co',q); sk[k.name]=q.reshape(-1,3)@W[:3,:3].T+W[:3,3]-v
    me[o.name]=dict(v=v,t=t.reshape(-1,3),uv=uv.reshape(-1,2)[tl].reshape(-1,3,2),w=w,mat=[x.name for x in m.materials],mi=mi,shapes=sk)
clips={}; seen={}
for a in D.actions:
    n=a.name.split('|')[-1]
    if A.name in a.name.split('|')[0] or n not in seen: seen[n]=a
for o in D.objects:
    if o!=A: o.hide_viewport=True
A.animation_data_create()
for n,a in seen.items():
    A.animation_data.action=a
    if len(a.slots): A.animation_data.action_slot=a.slots[0]
    f0,f1=map(round,a.frame_range); M=np.empty((f1-f0+1,len(names),4,4),'f')
    for i in range(f1-f0+1):
        sc.frame_set(f0+i); W=np.array(A.matrix_world)
        for j,p in enumerate(A.pose.bones): M[i,j]=W@np.array(p.matrix)
    clips[n]=M
pickle.dump(dict(names=names,par=par,rest=rest,tail=tail,mesh=me,clips=clips),open(out,'wb'),4); print('OB',len(clips),'clips',len(me),'meshes shapes',{k:list(v['shapes']) for k,v in me.items() if v['shapes']})
