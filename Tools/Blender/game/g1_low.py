"""sculpt -> light parts with one shared UV set per map, then colour, normal, roughness and metal baked from the sculpt.  blender -b sculpt.blend -P g1_low.py -- Name low.blend texdir [shape]"""
import bpy,sys,os,math,time,numpy as np; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); from g0_cast import *
a=sys.argv[sys.argv.index('--')+1:]; NAME,OUT,TEX=a[:3]; SHAPE='shape' in a; C=CAST[NAME]; D=bpy.data; sc=bpy.context.scene; vl=bpy.context.view_layer; T0=time.time(); say=lambda *x:print('OB',NAME,round(time.time()-T0),*x,flush=True)
HI=D.collections.new('HI'); LO=D.collections.new('LO'); sc.collection.children.link(HI); sc.collection.children.link(LO); dg=bpy.context.evaluated_depsgraph_get()
def co(m): v=np.empty(len(m.vertices)*3,'f'); m.vertices.foreach_get('co',v); return v.reshape(-1,3)
def mesh(o):
    m=D.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg); m.transform(o.matrix_world); return m
need=set()
made={v[1] for v in SPLIT.get(NAME,{}).values()}
for k,p in C['parts'].items():
  if k not in made: need|={k}|set(p[2].split() if len(p)>2 else ())
hi={k:D.objects.new('HI_'+k,mesh(D.objects[k])) for k in need}; [HI.objects.link(o) for o in hi.values()]
for o in list(D.objects):
    if not o.name.startswith('HI_'): D.objects.remove(o)
for k,(mt,new) in SPLIT.get(NAME,{}).items():               # a see-through lid becomes its own part
    import bmesh; o=hi[k]; ix=[i for i,x in enumerate(o.data.materials) if x and x.name.startswith(mt)]; n=D.objects.new('HI_'+new,o.data.copy()); HI.objects.link(n); hi[new]=n
    for ob,keep in((o,False),(n,True)):
        bm=bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.delete(bm,geom=[f for f in bm.faces if (f.material_index in ix)!=keep],context='FACES'); bm.to_mesh(ob.data); bm.free()
def seen(m,keep=.004,cell=.0018):
    """vertices that can be seen from somewhere outside"""
    v=co(m); v=v-v.mean(0); ok=np.zeros(len(v),bool); n=90; i=np.arange(n)+.5; ph=np.arccos(1-2*i/n); th=np.pi*(1+5**.5)*i
    for x,y,z in zip(np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)):
        d=np.array([x,y,z]); u=np.cross(d,[0,0,1.] if abs(z)<.9 else [1.,0,0]); u/=np.linalg.norm(u); w=np.cross(d,u); a_=np.floor(v@u/cell).astype(int); b_=np.floor(v@w/cell).astype(int); a_-=a_.min(); b_-=b_.min(); g=a_*(b_.max()+1)+b_; dep=-(v@d); mn=np.full(g.max()+1,9.); np.minimum.at(mn,g,dep); ok|=dep<mn[g]+keep
    return ok
def cull(m,ok):
    import bmesh; bm=bmesh.new(); bm.from_mesh(m); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[f for f in bm.faces if not any(ok[v.index] for v in f.verts)],context='FACES'); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); bm.to_mesh(m); bm.free()
def tris(m): m.calc_loop_triangles(); return len(m.loop_triangles)
lo={}
for k,p in C['parts'].items():
    m=hi[k].data.copy(); m.shape_keys and None; o=D.objects.new(k,m); LO.objects.link(o); vl.objects.active=o; n0=tris(m)
    if k=='Moustache':     # thousands of strands: one skin around them first
        r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=.0022; s=o.modifiers.new('s','SMOOTH'); s.iterations=3; s.factor=.5; bpy.ops.object.modifier_apply(modifier='r'); bpy.ops.object.modifier_apply(modifier='s'); m=o.data; n0=tris(m)
    if k in('Hair_Locks','Hair_Shell','Hair_Line','Hair_Under'): cull(m,seen(m)); n0=tris(m)
    lin=[i for i,x in enumerate(o.data.materials) if x and x.name.endswith('_In')]
    if lin and p[0]=='Cloth':          # cloth is one skin in the game (drawn from both sides); a lining a millimetre away would poke through
        import bmesh; bm=bmesh.new(); bm.from_mesh(m); bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in lin],context='FACES'); bm.to_mesh(m); bm.free(); n0=tris(m)
    if p[1]<n0:
        d=o.modifiers.new('d','DECIMATE'); d.ratio=p[1]/n0; d.use_collapse_triangulate=True
        if k=='Body' and p[0]=='Skin':
            v=co(m); f=np.clip((v[:,2]-(C['eye']-.135))/.02,0,1)*np.clip((.05-v[:,1])/.05,0,1); hand=0; g=o.vertex_groups.new(name='less'); w=1-.80*f
            for q in np.unique(np.round(w,1)): g.add(np.nonzero(np.round(w,1)==q)[0].tolist(),float(q),'REPLACE')
            d.vertex_group='less'; d.vertex_group_factor=1.
        bpy.ops.object.modifier_apply(modifier='d'); m=o.data
    o.vertex_groups.clear(); m.polygons.foreach_set('use_smooth',[True]*len(m.polygons)); 
    for l in list(m.uv_layers): m.uv_layers.remove(l)
    for at in list(m.color_attributes): m.color_attributes.remove(at)
    m.materials.clear(); m.uv_layers.new(name='UV'); lo[k]=o
    if m.validate(): say('repaired',k)
    if 'sharp_edge' in m.attributes: m.attributes.remove(m.attributes['sharp_edge'])
say('light parts',{k:tris(o.data) for k,o in lo.items()}); G={}
for k,p in C['parts'].items(): G.setdefault(p[0],[]).append(k)
say('triangles',{g:sum(tris(lo[k].data) for k in v) for g,v in G.items()},sum(tris(o.data) for o in lo.values()))
# ---------------------------------------------------------------- UVs: one sheet per map
for g,ks in G.items():
    if g=='Glass': continue
    bpy.ops.object.select_all(action='DESELECT'); [lo[k].select_set(True) for k in ks]; vl.objects.active=lo[ks[0]]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(72),island_margin=0,area_weight=.2,correct_aspect=True,scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    for k in ks:                                                   # the face and small worn things get more pixels
        m=lo[k].data; u=np.empty(len(m.loops)*2,'f'); m.uv_layers[0].data.foreach_get('uv',u); u=u.reshape(-1,2); s=np.ones(len(u))
        if k in('Body','Head_Sculpt'):
            li=np.empty(len(m.loops),int); m.loops.foreach_get('vertex_index',li); fz=np.repeat([p.center[2] for p in m.polygons],3); fy=np.repeat([p.center[1] for p in m.polygons],3)
            # a whole island is scaled together
            import collections; par=np.arange(len(m.polygons)); key=collections.defaultdict(list); q=np.round(u,5)
            for i in range(len(u)): key[(li[i],q[i,0],q[i,1])].append(i//3)
            def fd(x):
                while par[x]!=x: par[x]=par[par[x]]; x=par[x]
                return x
            for f in key.values():
                r=fd(f[0]); 
                for j in f[1:]: par[fd(j)]=r
            isl=np.array([fd(i) for i in range(len(par))]); cz=np.bincount(isl,fz[::3],len(par))/np.maximum(np.bincount(isl,minlength=len(par)),1); cy=np.bincount(isl,fy[::3],len(par))/np.maximum(np.bincount(isl,minlength=len(par)),1); s=np.repeat(np.where((cz[isl]>C['eye']-.12)&(cy[isl]<.02),2.1,np.where(cz[isl]>C['eye']-.16,1.2,1.)),3)
        elif k.startswith('Eye_'): s=s*1.6
        elif k in('Helmet','Bandana','Watch','Ring','Glasses','Cigarette','Clips','Studs','Phone_Screen','Phone_Case','WatchBody','WatchGlass','Pen','PocketNotes','Moustache'): s=s*1.5
        m.uv_layers[0].data.foreach_set('uv',(u*s[:,None]).astype('f').ravel())
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM',rotate=True,rotate_method='ANY',scale=True,margin_method='FRACTION',margin=.0022,shape_method='CONCAVE' if sum(len(lo[k].data.polygons) for k in ks)<6000 else 'AABB'); bpy.ops.object.mode_set(mode='OBJECT')
    tot=0; big=0
    for k in ks: m=lo[k].data; u=np.empty(len(m.loops)*2,'f'); m.uv_layers[0].data.foreach_get('uv',u); u=u.reshape(-1,3,2); tot+=.5*np.abs(np.cross(np.c_[u[:,1]-u[:,0],np.zeros(len(u))],np.c_[u[:,2]-u[:,0],np.zeros(len(u))])[:,2]).sum(); big=max(big,u.max())
    say('sheet',g,'filled',round(float(tot),2),'max',round(float(big),3))
if SHAPE: 
    for o in hi.values(): D.objects.remove(o)
    bpy.ops.wm.save_as_mainfile(filepath=OUT); sys.exit()
# ---------------------------------------------------------------- bakes
sc.render.engine='CYCLES'; P=bpy.context.preferences.addons['cycles'].preferences
try: P.compute_device_type='METAL'; P.get_devices(); [setattr(d,'use',d.type=='METAL') for d in P.devices]; sc.cycles.device='GPU'
except Exception as e: say('cpu',e)
sc.cycles.use_denoising=False; sc.cycles.use_adaptive_sampling=False; b=sc.render.bake; b.use_selected_to_active=True; b.use_clear=False; b.margin=6; b.margin_type='EXTEND'; sc.view_settings.view_transform='Standard'
mats=[m for m in D.materials if m.use_nodes and m.node_tree]; flat={}
def shader(m): return [n for n in m.node_tree.nodes if n.type in('BSDF_PRINCIPLED',)]
def route(ch):
    """every sculpt material glows with one of its own channels"""
    for m in {x for o in hi.values() for x in o.data.materials if x}:
        t=m.node_tree
        gn=next((n for n in t.nodes if n.type=='GROUP' and any(x.type=='BSDF_PRINCIPLED' for x in n.node_tree.nodes)),None)
        if gn:                                   # a shared node group: work inside a copy of it
            if not gn.node_tree.name.startswith('own_'): gn.node_tree=gn.node_tree.copy(); gn.node_tree.name='own_'+m.name
            t=gn.node_tree; s=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED'); ou=next(n for n in t.nodes if n.type=='GROUP_OUTPUT'); sk=next(i for i in ou.inputs if i.type=='SHADER')
            if ch is None: t.links.new(s.outputs[0],sk); continue
            e=t.nodes.get('BK') or t.nodes.new('ShaderNodeEmission'); e.name='BK'; i=s.inputs[ch]; q=e.inputs['Color']
            for l in list(q.links): t.links.remove(l)
            if i.is_linked: t.links.new(i.links[0].from_socket,q)
            else: v=i.default_value; q.default_value=tuple(v) if hasattr(v,'__len__') else (v,v,v,1)
            t.links.new(e.outputs[0],sk); continue
        if not m.use_nodes or not shader(m):
            if m.use_nodes and any(n.type=='EMISSION' for n in t.nodes): continue
            c=m.diffuse_color[:3]; ro=m.roughness; m.use_nodes=True; t=m.node_tree; t.nodes.clear(); s=t.nodes.new('ShaderNodeBsdfPrincipled'); s.inputs['Base Color'].default_value=(*c,1); s.inputs['Roughness'].default_value=ro; ou=t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(s.outputs[0],ou.inputs[0])
        s=shader(m)[0]; ou=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output); 
        if ch is None: t.links.new(s.outputs[0],ou.inputs['Surface']); continue
        e=t.nodes.get('BK') or t.nodes.new('ShaderNodeEmission'); e.name='BK'; i=s.inputs[ch]; q=e.inputs['Color']
        for l in list(q.links): t.links.remove(l)
        if i.is_linked: t.links.new(i.links[0].from_socket,q)
        else: v=i.default_value; q.default_value=tuple(v) if hasattr(v,'__len__') else (v,v,v,1)
        t.links.new(e.outputs[0],ou.inputs['Surface'])
os.makedirs(TEX,exist_ok=True)
for ch,suf,smp in(('Base Color','',12),('Roughness','_R',2),('Metallic','_M',1),(None,'_N',2)):
    route(ch); sc.cycles.samples=smp
    for g,ks in G.items():
        if g=='Glass': continue
        n=SIZE[g] if suf in('','_N') else SIZE[g]//2; im=D.images.new(f'T_{g}{suf}',n,n,alpha=False,is_data=suf!=''); im.generated_color=(1,0,1,1)
        mt=D.materials.new(f'low_{g}{suf}'); mt.use_nodes=True; tn=mt.node_tree.nodes.new('ShaderNodeTexImage'); tn.image=im; mt.node_tree.nodes.active=tn
        for k in ks:
            o=lo[k]; o.data.materials.clear(); o.data.materials.append(mt); src=[k]+(C['parts'][k][2].split() if len(C['parts'][k])>2 else [])
            for h in hi.values(): h.hide_render=True
            for l in lo.values(): l.hide_render=True
            bpy.ops.object.select_all(action='DESELECT'); 
            for q in src: hi[q].hide_render=False; hi[q].select_set(True)
            o.hide_render=False; o.select_set(True); vl.objects.active=o
            small=max(o.dimensions)<.12; b.cage_extrusion=.0035 if small else .0065; b.max_ray_distance=.012 if small else .022
            if k in('Body','Head_Sculpt','Limbs'): b.cage_extrusion=.0022; b.max_ray_distance=.008
            if k=='Moustache': b.cage_extrusion=.012; b.max_ray_distance=.03
            if k in('Body','Head_Sculpt','Limbs'):          # a far look first, then a close one over it: no holes, and nostrils never show their inside
                b.cage_extrusion=.0065; b.max_ray_distance=.022
                bpy.ops.object.bake(type='EMIT' if ch else 'NORMAL',use_clear=False,use_selected_to_active=True,cage_extrusion=b.cage_extrusion,max_ray_distance=b.max_ray_distance,margin=6)
                b.cage_extrusion=.0022; b.max_ray_distance=.008
            bpy.ops.object.bake(type='EMIT' if ch else 'NORMAL',use_clear=False,use_selected_to_active=True,cage_extrusion=b.cage_extrusion,max_ray_distance=b.max_ray_distance,margin=6)
        im.filepath_raw=f'{TEX}/T_{g}{suf}.png'; im.file_format='PNG'; im.save(); 
    say('baked',ch or 'Normal')
for o in hi.values(): D.objects.remove(o)
for o in lo.values(): o.hide_render=False
for g,ks in G.items():
    if g=='Glass': continue
    mt=D.materials.new(C['pre']+g); mt.use_nodes=True; [lo[k].data.materials.clear() or lo[k].data.materials.append(mt) for k in ks]
for m in list(D.materials):
    if not m.name.startswith(C['pre']): D.materials.remove(m)
for i in list(D.images): D.images.remove(i)
for x in list(D.collections): 
    if x.name not in('LO',): D.collections.remove(x)
D.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=OUT); say('saved')
