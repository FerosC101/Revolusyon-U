"""the game model: light parts + bones + weights + face shapes + every clip -> one blend and one FBX.  blender -b low/Name.blend -P g3_build.py -- Name outdir"""
import bpy,sys,os,pickle,time,numpy as np; from mathutils import Matrix
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); from g0_cast import CAST; from g2_cast import RIG
a=sys.argv[sys.argv.index('--')+1:]; n,OUTD=a[:2]; C=CAST[n]; pre=C['pre']; D=bpy.data; sc=bpy.context.scene; T0=time.time(); say=lambda *x:print('OB',n,round(time.time()-T0,1),*x,flush=True)
if n=='LolaVolta':
    C=dict(C,parts={**C['parts'],**CAST['LolaMech']['parts']})
    with D.libraries.load(f'{H}/low/LolaMech.blend') as (x,y): y.objects=[o for o in x.objects if o in CAST['LolaMech']['parts']]
    [sc.collection.objects.link(o) for o in y.objects]
R=pickle.load(open(f'{H}/wt/{n}.pkl','rb')); N,par=R['names'],R['par']; nb=len(N); sc.render.fps=60; sc.name=n
# ------------------------------------------------------------ face landmarks, measured on the front view (metres from the eye line): mouth corners left/right x,z, brow height
FACE={'BoyBakal':((-.030,-.080),(.030,-.080),.022),'SugaRoll':((-.028,-.068),(.028,-.068),.018),'Marites':((-.030,-.063),(.030,-.063),.020),'Promptita':((-.0385,-.063),(.043,-.055),.024),'TomasTagay':((-.032,-.071),(.032,-.071),.022),'Hoardencia':((-.037,-.065),(.0417,-.056),.022),'MayorCashiano':((-.060,-.063),(.060,-.063),.028),'LolaVolta':((-.030,-.078),(.027,-.078),.026)}
def shapes(part,v,eyes,rad):
    """each face as a smooth push of the same soft spots, so skin, brows, lashes and moustache move together"""
    (lx,lz),(rx,rz),hb=FACE[n]; ez=(eyes[0][2]+eyes[1][2])/2; fy=min(e[1] for e in eyes); x,y,z=v[:,0],v[:,1],v[:,2]-ez; front=np.clip((fy+.055-y)/.03,0,1); g=lambda cx,cz,sx,sz:np.exp(-((x-cx)/sx)**2-((z-cz)/sz)**2)*front
    out={}; Z=np.zeros_like(v); e1=lambda dx,dy,dz:np.stack([dx*np.ones(len(v)),dy*np.ones(len(v)),dz*np.ones(len(v))],1)
    def brow(inn,out_,pinch,k=(1,1)):
        d=Z.copy()
        for s,q in((1,k[0]),(-1,k[1])): d[:,2]+=q*(inn*g(s*.016,hb,.016,.017)+out_*g(s*.047,hb+.003,.020,.017)); d[:,0]-=s*pinch*g(s*.018,hb,.013,.018)
        d[:,2]*=np.clip((z-.004)/.010,0,1); return d
    def corner(up,wide,l=1,r=1):
        d=Z.copy()
        for (cx,cz),s,q in(((lx,lz),-1,l),((rx,rz),1,r)): w=g(cx,cz,.017,.019); d[:,2]+=q*up*w; d[:,0]+=q*s*wide*w; d[:,1]+=q*.25*wide*w; d[:,2]+=q*up*.35*g(cx*1.15,cz+.030,.020,.020)
        return d
    cz=(lz+rz)/2; cx=(lx+rx)/2; wm=(rx-lx)/2
    def jaw(dn): w=np.exp(-((x-cx)/(wm*1.5))**2)*np.clip((cz-.002-z)/.010,0,1)*np.clip((z-(cz-.10))/.03,0,1)*front; d=Z.copy(); d[:,2]-=dn*w; d[:,1]+=dn*.15*w; return d
    def lids(up,dn):
        """close (1) or widen (<0) the lids by turning them round the eyeball"""
        d=Z.copy()
        for c,r in zip(eyes,rad):
            q=v-c; rr=np.linalg.norm(q[:,1:],axis=1); th=np.arctan2(q[:,2],-q[:,1]); near=(np.abs(q[:,0])<r*1.25)&(q[:,1]<0)&(rr<r*1.75); m=near&(rr<r*1.22)&(np.abs(q[:,0])<r*.8)
            if part in('Eye_L','Eye_R') or not near.any(): continue
            tu,tl=LID[tuple(np.round(c,4))]; mid=tl+.25*(tu-tl); side=np.sqrt(np.clip(1-(q[:,0]/(r*1.25))**2,0,1)); fall=1-np.clip((rr-r*1.15)/(r*.6),0,1)
            U=th>(tu+tl)/2 if part!='LashLine' else np.ones(len(v),bool); ku=np.clip(1-(th-tu)/.75,0,1); kl=np.clip(1-(tl-th)/.6,0,1); t2=np.where(U,th-up*(tu-mid)*np.minimum(ku,1)*side*fall,th+dn*(mid-tl)*np.minimum(kl,1)*side*fall); r2=np.maximum(rr,np.where(np.abs(q[:,0])<r,np.sqrt(np.clip((r*1.035)**2-q[:,0]**2,0,None)),0)); r2=rr+(r2-rr)*min(1,abs(up)+abs(dn)); 
            p=np.stack([v[:,0],c[1]-np.cos(t2)*r2,c[2]+np.sin(t2)*r2],1); d[near]+=(p-v)[near]
        return d
    out['Blink']=lids(1.,1.); 
    out['Grin_Confident']=corner(.0085,.006,.75,1.15)+brow(-.001,.005,.0,(1.25,.1))+lids(.12,.35)
    out['Grin_Desperate']=corner(.004,.010)+brow(.009,-.002,.003)+lids(-.30,-.1)
    out['Shock']=brow(.010,.009,0)+lids(-.38,-.18)+jaw(.010)+corner(-.002,-.006)
    out['Pain']=brow(-.008,-.004,.006)+lids(.80,.85)+corner(-.003,.009)+jaw(.004)
    out['Rage']=brow(-.0095,.003,.006)+lids(.20,.30)+corner(-.0045,.006)
    out['Mouth_Open']=jaw(.013)
    return out
# ------------------------------------------------------------ materials and meshes
def mat(nm):
    m=D.materials.get(pre+nm) or D.materials.new(pre+nm); m.use_nodes=True; return m
eyes=[D.objects[k] for k in('Eye_L','Eye_R')]; co=lambda k:np.asarray(R['parts'][k]['v']); ec=[(co(k).max(0)+co(k).min(0))/2 for k in('Eye_L','Eye_R')]; er=[(co(k).max(0)-co(k).min(0)).max()/2 for k in('Eye_L','Eye_R')]; LID={}
hd=co('Head_Sculpt' if n=='SugaRoll' else 'Body')
for c,r in zip(ec,er):           # where the lids stop now: first skin met going up / down from the middle of the opening
    q=hd-c; rr=np.linalg.norm(q[:,1:],axis=1); m=(np.abs(q[:,0])<r*.35)&(q[:,1]<0)&(rr<r*1.3); th=np.sort(np.arctan2(q[m,2],-q[m,1])); gp=np.diff(th); k=np.argmax(np.where(np.abs((th[1:]+th[:-1])/2)<.6,gp,0)); LID[tuple(np.round(c,4))]=(float(th[k+1]),float(th[k]))
say('lids open (deg)',{k[0]:(round(np.degrees(u)),round(np.degrees(l))) for k,(u,l) in LID.items()})
ob=D.objects; root=D.armatures.new(n); arm=ob.new(n,root); sc.collection.objects.link(arm); vl=bpy.context.view_layer; vl.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT')
rest=R['rest']; 
for i,x in enumerate(N): b=root.edit_bones.new(x); L=max(.012,float(np.linalg.norm(R['tail'][i]-rest[i,:3,3]))); b.head=(0,0,0); b.tail=(0,L,0); b.matrix=Matrix(rest[i].tolist())
for i,x in enumerate(N):
    if par[i]>=0: root.edit_bones[x].parent=root.edit_bones[N[par[i]]]
bpy.ops.object.mode_set(mode='OBJECT'); rest=np.array([np.array(root.bones[x].matrix_local) for x in N])
groups={}
for part,q in R['parts'].items(): groups.setdefault(C['parts'][part.split('@')[0]][0],[]).append(part)
made=[]
def mesh(nm,v,t,uv,w,mats,mi,sh=None,nor=None):
    m=D.meshes.new(nm); m.vertices.add(len(v)); m.vertices.foreach_set('co',v.astype('f').ravel()); m.loops.add(len(t)*3); m.loops.foreach_set('vertex_index',t.astype('i').ravel()); m.polygons.add(len(t)); m.polygons.foreach_set('loop_start',np.arange(len(t),dtype='i')*3); m.update(calc_edges=True)
    u=m.uv_layers.new(name='UV'); u.data.foreach_set('uv',uv.astype('f').ravel()); [m.materials.append(x) for x in mats]; m.polygons.foreach_set('material_index',mi.astype('i')); m.polygons.foreach_set('use_smooth',[True]*len(t)); 
    if nor is not None: m.normals_split_custom_set(nor.reshape(-1,3).tolist())
    o=ob.new(nm,m); sc.collection.objects.link(o); used=np.nonzero(w.max(0)>0)[0]
    for i in used:
        g=o.vertex_groups.new(name=N[i]); k=np.nonzero(w[:,i]>0)[0]; r=np.round(w[k,i],3)
        for val in np.unique(r): g.add(k[r==val].tolist(),float(val),'REPLACE')
    if sh:
        o.shape_key_add(name='Basis')
        for s,d in sh.items(): kb=o.shape_key_add(name=s); kb.data.foreach_set('co',(v+d).astype('f').ravel()); kb.value=0
    o.parent=arm; md=o.modifiers.new('Armature','ARMATURE'); md.object=arm; made.append(o); return o
# ------------------------------------------------------------ what clothes always hide is left out, so nothing pokes through when the body bends
from mathutils.bvhtree import BVHTree; from mathutils import Vector; from mathutils.kdtree import KDTree
UNDER={'SugaRoll':{'Limbs':'Hoodie Shorts Tee Cuff_L Cuff_R HemBand Hood','Head_Sculpt':'Hoodie Tee Hood','Tee':'Hoodie Hood HemBand Shorts','Shorts':'Hoodie HemBand Tee'},'BoyBakal':{'Body':'Tank Vest Pants Gloves Boot_L Boot_R','Tank':'Vest Pants','Pants':'Vest Boot_L Boot_R'},'Marites':{'Body':'Dress','Dress':'Towel'},'Promptita':{'Body':'Dress'},'TomasTagay':{'Body':'Jersey Pants Clogs Cuffs','Pants':'Jersey','Jersey':'Towel'},'Hoardencia':{'Body':'Tee Leg Socks Shoes','Leg':'Tee','Socks':'Shoes Leg'},'MayorCashiano':{'Body':'Barong Sleeves Trousers Collar Loafers Cuffs','Barong':'Collar','Trousers':'Barong','Sleeves':'Barong Cuffs'},'LolaVolta':{'Body':'Blouse Pants Sleeves Socks','Sleeves':'Blouse','Pants':'Blouse','Socks':'Slides'}}
def topo(p): m=ob[p].data; t=np.empty(len(m.loops),'i'); m.loops.foreach_get('vertex_index',t); return t.reshape(-1,3)
KEEPF={}
for p,over in UNDER.get(n,{}).items():
    v=co(p); t=topo(p); fn=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); vn=np.zeros_like(v); [np.add.at(vn,t[:,k],fn) for k in range(3)]; vn/=np.maximum(np.linalg.norm(vn,axis=1),1e-12)[:,None]; cov=np.zeros(len(v),bool); lim=.045 if 'Dress' in over else .07
    for q in over.split():
        T=BVHTree.FromPolygons(co(q).tolist(),topo(q).tolist())
        for i in np.nonzero(~cov)[0]:
            h=T.ray_cast(Vector(v[i]-vn[i]*.004),Vector(vn[i]),lim)
            if h[0] is None and C['parts'][p][0]!='Skin': h=T.ray_cast(Vector(v[i]+vn[i]*.004),Vector(-vn[i]),lim)      # the inner face of a doubled cloth
            if h[0] is not None: cov[i]=True
    un=np.nonzero(~cov)[0]; kd=KDTree(max(1,len(un))); [kd.insert(Vector(v[i]),int(i)) for i in un]; kd.balance(); far=np.array([bool(cov[i]) and (not len(un) or kd.find(Vector(v[i]))[2]>(.008 if (n,p)==('MayorCashiano','Trousers') else .020)) for i in range(len(v))]); KEEPF[p]=~far[t].all(1)
say('left out under clothes',{p:int((~k).sum()) for p,k in KEEPF.items()})
tot={}
for g,ps in groups.items():
    V,T_,U,W,S,Nn=[],[],[],[],{},[]; b=0; face=g=='Skin' or 'Moustache' in ps
    for p in ps:
        o=ob[p.split('@')[0]]; m=o.data; v=co(p); t=np.empty(len(m.loops),'i'); m.loops.foreach_get('vertex_index',t); uv=np.empty(len(m.loops)*2,'f'); m.uv_layers[0].data.foreach_get('uv',uv); no=np.empty(len(m.loops)*3,'f'); m.corner_normals.foreach_get('vector',no); no=no.reshape(-1,3)
        if 'turn' in R['parts'][p]:
            lv=t.copy()
            for q_,r_ in R['parts'][p]['turn']: k_=q_[lv]; no[k_]=no[k_]@r_.T
        elif p in {q for x,_,_ in RIG[n].get('prop',[]) for q in x}:         # props were turned into place: turn their normals too
            old=np.empty(len(m.vertices)*3,'f'); m.vertices.foreach_get('co',old); old=old.reshape(-1,3); A,Bv=old-old.mean(0),v-v.mean(0); X,_,Y=np.linalg.svd(Bv.T@A); no=no@(X@np.diag([1,1,np.sign(np.linalg.det(X@Y))])@Y).T
        uv=uv.reshape(-1,2); uv=np.full_like(uv,.5) if g=='Glass' else uv
        if p in KEEPF: k=np.repeat(KEEPF[p],3); t,uv,no=t[k],uv[k],no[k]
        V.append(v); T_.append(t.reshape(-1,3)+b); U.append(uv); W.append(R['parts'][p]['w']); Nn.append(no); b+=len(v)
        if face:
            sh=shapes(p,v,ec,er) if p in('Body','Head_Sculpt','LashLine','Moustache','Teeth') and p!='Teeth' else {}
            for s in('Blink','Grin_Confident','Grin_Desperate','Shock','Pain','Rage','Mouth_Open'): S.setdefault(s,[]).append(sh.get(s,np.zeros_like(v)))
    t=np.concatenate(T_); us,iv=np.unique(t,return_inverse=True); t=iv.reshape(-1,3); S={x:np.concatenate(d)[us] for x,d in S.items()}; mesh(pre+g,np.concatenate(V)[us],t,np.concatenate(U),np.concatenate(W)[us],[mat(g)],np.zeros(len(t)),S if face else None,np.concatenate(Nn)); tot[g]=len(t)
keepmats=set()
for k,q in R['keep'].items():
    nm=[(x.split('_',1)[1]) for x in q['mat']]; nm=[{'Props':'OldProps','Gear':'OldGear','Glass':'OldGlass','Bike':'OldBike'}.get(x,x) for x in nm]; keepmats|=set(nm); mesh(pre+k,q['v'],q['t'],q['uv'].reshape(-1,2),q['w'],[mat(x) for x in nm],q['mi']); tot[k]=len(q['t'])
for o in list(ob):
    if o not in made and o!=arm: ob.remove(o)
say('triangles',tot,'fighter',sum(v for k,v in tot.items() if k in groups),'bones',nb,'old paints',sorted(keepmats))
# ------------------------------------------------------------ clips
def quat(M):
    m=M; q=np.empty(m.shape[:-2]+(4,)); t=m[...,0,0]+m[...,1,1]+m[...,2,2]; K=np.empty(m.shape[:-2]+(4,4)); a,b,c,d,e,f,g_,h,i=[m[...,x,y] for x in range(3) for y in range(3)]
    K[...,0,:]=np.stack([a-e-i,b+d,c+g_,h-f],-1); K[...,1,:]=np.stack([b+d,e-a-i,f+h,c-g_],-1); K[...,2,:]=np.stack([c+g_,f+h,i-a-e,d-b],-1); K[...,3,:]=np.stack([h-f,c-g_,d-b,a+e+i],-1); w,v=np.linalg.eigh(K/3); v=v[...,-1]; return np.stack([v[...,3],v[...,0],v[...,1],v[...,2]],-1)
RL=np.array([np.linalg.inv(rest[par[i]])@rest[i] if par[i]>=0 else rest[i] for i in range(nb)]); RLi=np.linalg.inv(RL); used=set(); [setattr(b,'rotation_mode','QUATERNION') for b in arm.pose.bones]; arm.animation_data_create(); worst=0; slips=[]
BAS={}
for nm,M in R['clips'].items():
    M=M.astype(float); f=len(M)
    for i,x in enumerate(N):
        A=M[:,i]
        if par[i]>=0:
            P=M[:,par[i]].copy(); s=np.linalg.norm(P[:,:3,:3],axis=1); small=s<1e-4; 
            if small.any(): P[:,:3,:3]=np.where(small.any(1)[:,None,None],np.eye(3)*1e-4,P[:,:3,:3])
            A=np.linalg.inv(P)@A
        B=RLi[i]@A; s=np.linalg.norm(B[:,:3,:3],axis=1); neg=np.linalg.det(B[:,:3,:3])<0; s=np.clip(s,0,50); Q=B[:,:3,:3]/np.maximum(s,1e-9)[:,None,:]; Q[neg]*=-1; s[neg]*=-1; bad=np.abs(s).min(1)<1e-6; Q[bad]=np.eye(3); q=quat(Q); 
        for k in range(1,f): 
            if q[k]@q[k-1]<0: q[k]=-q[k]
        for prop,dat,rd in(('location',B[:,:3,3],0.),('rotation_quaternion',q,None),('scale',s,1.)):
            BAS[nm,i,prop]=dat
            if rd is None or np.abs(dat-rd).max()>=1e-5: used.add((i,prop))
# a channel that moves in one clip is written in all of them, so nothing is left over from the clip before
for nm,M in R['clips'].items():
    M=M.astype(float); f=len(M); act=D.actions.new(nm); act.use_fake_user=True; arm.animation_data.action=act
    for i,x in enumerate(N):
        pth=f'pose.bones["{x}"].'
        for prop in('location','rotation_quaternion','scale'):
            if (i,prop) not in used: continue
            dat=BAS[nm,i,prop]
            for c in range(dat.shape[1]):
                fc=act.fcurve_ensure_for_datablock(arm,pth+prop,index=c); y=dat[:,c]; const=np.ptp(y)<1e-6; y=y[:1] if const else y; fc.keyframe_points.add(len(y)); fc.keyframe_points.foreach_set('co',np.stack([np.arange(len(y)),y],1).astype('f').ravel()); fc.keyframe_points.foreach_set('interpolation',[1]*len(y)); fc.update()
    act.frame_range; act.use_frame_range=True; act.frame_start,act.frame_end=0,f-1
    sc.frame_set(f//2); vl.update(); e=np.array([np.array(b.matrix) for b in arm.pose.bones]); idx=[N.index(b.name) for b in arm.pose.bones]; dl=np.abs(e[:,:3,3]-M[f//2][idx][:,:3,3]).max(1); big=np.linalg.norm(M[f//2][idx][:,:3,:3],axis=1).max(1)>.01; dl=dl*big; worst=max(worst,float(dl.max())); dl.max()>.003 and slips.append((nm,arm.pose.bones[int(dl.argmax())].name,round(float(dl.max()),3)))
say('clips',len(R['clips']),'largest slip after writing (m)',round(worst,5),slips[:8])
arm.animation_data.action=D.actions['Idle']; sc.frame_start,sc.frame_end=0,60; sc.frame_set(0)
for x in [m for m in D.materials if not m.users]: D.materials.remove(x)
os.makedirs(OUTD,exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=f'{OUTD}/{n}_GAME.blend'); say('blend saved')
if 'fbx' in a:
    bpy.ops.object.select_all(action='SELECT'); vl.objects.active=arm; bpy.ops.export_scene.fbx(filepath=f'{OUTD}/{n}.fbx',use_selection=True,object_types={'ARMATURE','MESH'},apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Z',axis_up='Y',add_leaf_bones=False,use_armature_deform_only=False,mesh_smooth_type='OFF',use_mesh_modifiers=False,use_tspace=False,bake_anim=True,bake_anim_use_all_actions=True,bake_anim_use_nla_strips=False,bake_anim_force_startend_keying=True,bake_anim_simplify_factor=0.0,path_mode='STRIP'); say('fbx',os.path.getsize(f'{OUTD}/{n}.fbx')//1000000,'MB')
