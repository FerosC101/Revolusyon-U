"""bones, weights and every clip for the light model, from the old fighter's.  python g2_rig.py Name"""
import pickle,sys,itertools,time,numpy as np; from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix
from g2_cast import RIG; from g0_cast import CAST
n=sys.argv[1]; T0=time.time(); say=lambda *x:print('OB',n,round(time.time()-T0,1),*x,flush=True); C=RIG[n]; m_='mixamorig:'
O=pickle.load(open(f'old/{n}.pkl','rb')); L=pickle.load(open(f'low/{n}.pkl','rb')); F=pickle.load(open('fit.pkl','rb'))[n]; N=O['names']; par=O['par']; pre=CAST[n]['pre']; ID=np.eye(4); ix=lambda x:N.index(m_+x) if m_+x in N else N.index(x); nb=len(N)
RO=O['rest'].copy(); ROR=RO.copy(); LV=n=='LolaVolta'; J,T=F['J'].copy(),F['T'].copy(); OT=np.array(O['tail'],float).copy(); old={k[len(pre):]:v for k,v in O['mesh'].items()}
ss=lambda a,b,v:(lambda t:t*t*(3-2*t))(np.clip((v-a)/(b-a),0,1))
def rmin(a,b):
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); v=np.cross(a,b); c=a@b
    if c<-.9999: return np.eye(3)
    X=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+X+X@X/(1+c)
def tr(M,v): return v@M[:3,:3].T+M[:3,3]
# ------------------------------------------------------------ new rest pose
MOVED=set(); DROP=.078; SIT=np.array([0,.02,-.035]); MIR=np.array([0,.0,-.14])
if LV:            # the robot is bound in the pose it was sculpted in, which is the old robot's idle
    import lvseg; P=lvseg.P; M0=O['clips']['MechaIdle'][0].astype(float)
    for i,x in enumerate(N):
        if x.startswith(('Mech','Mirror')) or x in('Bike','Chassis','Steer','WheelF','WheelL','WheelR','Basket','BokChoy','Eggplant','Pumpkin','Cabbage','Carrot','Squash'): OT[i]=tr(M0[i]@np.linalg.inv(ROR[i]),OT[i][None])[0]; RO[i]=M0[i]; J[i]=M0[i,:3,3]; T[i]=OT[i]
    def joint(x,a,b): i=N.index(x); J[i]=a; T[i]=b; MOVED.add(i)
    for S in 'LR': joint('MechArm'+S,P['sho'+S],P['elb'+S]); joint('MechThigh'+S,P['hip'+S],P['kne'+S]); joint('MechShin'+S,P['kne'+S],P['ank'+S]); i=N.index('MechFoot'+S); d=OT[i]-RO[i,:3,3]; joint('MechFoot'+S,P['ank'+S],P['ank'+S]+d)
    joint('MechForeArmL',P['elbL'],P['wriL']); joint('MechForeArmR',P['elbR'],P['hub']); joint('MechHandL',P['wriL'],P['finL']); joint('MechFingersL',P['finL'],P['finL']+np.array([0,-.05,-.07]))
    ce=lambda o,x:(lambda p:(p.max(0)+p.min(0))/2)(lvseg.L[o]['v'][lvseg.BONE[o]==x]); 
    for x,o in(('WheelL','Leg_L'),('WheelR','Leg_R'),('MechWheel','Wheel_Arm')): i=N.index(x); d=OT[i]-RO[i,:3,3]; J[i]=ce(o,x); T[i]=J[i]+d
    # the scooter stands 17 degrees askew in the sculpt: straight here, the handlebar turns it
    f=np.array([-.292,-.957]); f/=np.linalg.norm(f); E_=np.eye(4); E_[:2,:2]=[[-f[1],f[0]],[-f[0],-f[1]]]; hub=np.array([-.237,-.575,.47]); c0=E_[:3,:3]@hub; E_[0,3]=-c0[0]; NHUB=tr(E_,hub[None])[0]; i=N.index('WheelF'); d=OT[i]-RO[i,:3,3]; J[i]=NHUB; T[i]=NHUB+d
    g=np.array([[.095,-.42,1.119],[-.427,-.268,1.119]]); GRIP=tr(E_,g); GRIP=np.array([[(GRIP[0,0]-GRIP[1,0])/2*s_,GRIP[:,1].mean(),1.119] for s_ in(1,-1)]); say('new grips',GRIP.round(3).tolist(),'front hub',NHUB.round(3))
MAIN=[i for i,x in enumerate(N) if x.startswith(m_)]; par_n=[N[p] if p>=0 else '' for p in par]
props={b for _,_,b in C['prop']}; hipprop=set()
def under(i,names):
    while i>=0:
        if N[i] in names: return True
        i=par[i]
    return False
DEF=set(MAIN)|{i for i,x in enumerate(N) if x.endswith(('Half','Swing')) or x.startswith(('Skirt','Hem','Vest','Hair','Hood','Shorts','Belly','Towel','Bandana','Rosary','Rope','BeltBag','LeftArmSleeve','RightArmSleeve','Cigarette','CigPack'))}
RN=np.array([ID]*nb)
def dirs(i,P,Tl):
    d=Tl[i]-P[i]; return d if np.linalg.norm(d)>1e-6 else np.array([0,0,1.])
src={}
for i,x in enumerate(N):
    for S in('Left','Right'):
        for a,b in(('ArmHalf','Arm'),('ArmSwing','Arm'),('ForeArmHalf','ForeArm'),('ForeArmSwing','ForeArm'),('HandHalf','Hand'),('UpLegHalf','UpLeg'),('UpLegSwing','UpLeg'),('LegHalf','Leg'),('FootHalf','Foot'),('ArmSleeve','Arm')):
            if x==S+a: src[i]=ix(S+b)
DEF|=MOVED; NORM=RO[:,:3,:3]/np.linalg.norm(RO[:,:3,:3],axis=1,keepdims=True)
Rm=[rmin(dirs(i,RO[:,:3,3],OT),dirs(i,J,T)) if i in DEF else np.eye(3) for i in range(nb)]
for i,j in src.items(): Rm[i]=Rm[j]
for i in range(nb):
    if i in DEF: RN[i,:3,:3]=Rm[i]@RO[i,:3,:3]; RN[i,:3,3]=J[i]
    else:                         # props ride along with whatever holds them
        if LV: RN[i]=RO[i]; RN[i,:3,:3]=NORM[i]; RN[i,:3,3]=J[i] if N[i] not in('Shield',) and RO[i] is not None and (N[i].startswith(('Mech','Mirror','Wheel')) or N[i] in('Bike','Chassis','Steer','Basket')) else RO[i,:3,3]; continue
        p=par[i]; D=RN[p]@np.linalg.inv(RO[p]) if p>=0 and N[p]!=m_+'Hips' else ID; RN[i]=D@RO[i]
# ------------------------------------------------------------ parts: weights
seg0=J; seg1=T; 
def oldset(names):
    vs,ts,ws=[],[],[]; b=0
    for q in names.split():
        f=q[-1] if q[-1] in '~^' else ''; m=old[q.rstrip('~^')]; t=m['t']; w=m['w'].astype(float).copy(); w/=np.maximum(w.sum(1,keepdims=True),1e-9)
        if f: arm=w[:,[i for i in range(nb) if any(z in N[i] for z in('Arm','Hand')) ]].sum(1); k=arm>.35 if f=='^' else arm<.9; t=t[k[t].all(1)]
        vs.append(m['v']); ts.append(t+b); ws.append(w); b+=len(m['v'])
    return np.concatenate(vs),np.concatenate(ts),np.concatenate(ws)
def weights(part,names):
    v=L[part]['v']; ov,ot,ow=oldset(names); used=ow[np.unique(ot)].max(0)>.3
    B=set()
    for i in np.nonzero(used)[0]:
        i=src.get(i,i)
        while i not in MAIN: i=par[i]
        B.add(i)
    B=[i for i in B if 'Hand' not in N[i] or N[i].endswith('Hand') or part in('Body','Limbs','Gloves','Ring')]
    if part=='Sleeves' or part.startswith(('Cuff','Watch')) and n!='TomasTagay': B=[i for i in B if 'Arm' in N[i] or N[i].endswith(('Hand','Shoulder'))]
    if part=='Limbs': B=[i for i in B if not any(z in N[i] for z in('Head','Neck','Spine'))]
    if part=='Head_Sculpt': B=[i for i in B if any(z in N[i] for z in('Head','Neck','Spine','Shoulder')) and 'Hand' not in N[i]]
    wt=[]; q=[]
    for i in B:
        a,b=seg0[i],seg1[i]; ab=b-a; l1=np.linalg.norm(ab); l0=np.linalg.norm(OT[i]-RO[i,:3,3]); t=np.clip((v-a)@ab/max(ab@ab,1e-9),0,1); d=np.linalg.norm(v-a-t[:,None]*ab,axis=1)
        if 'Spine' in N[i] or 'Hips' in N[i]: d=np.maximum(d-.06,0)
        s=v[:,0]*np.sign(a[0]); d=d+np.where((abs(a[0])>.03)&(s<-.004),.25,0)      # a left bone never pulls the right side
        wt.append(1/(d*d+.0003)**3); loc=(v-a)@RN[i,:3,:3]; ax=RN[i,:3,:3].T@(ab/max(l1,1e-9)); loc=loc+(loc@ax)[:,None]*ax*(l0/max(l1,1e-9)-1); q.append(loc@RO[i,:3,:3].T+RO[i,:3,3])
    wt=np.array(wt); wt/=wt.sum(0); p=np.einsum('bi,bij->ij',wt,np.array(q))
    # sample the old skin
    A,Bv,Cv=ov[ot[:,0]],ov[ot[:,1]],ov[ot[:,2]]; bc=np.array([(1,0,0),(0,1,0),(0,0,1),(1/3,)*3,(.5,.5,0),(0,.5,.5),(.5,0,.5)]); P=np.einsum('kc,cij->kij',bc,np.array([A,Bv,Cv])).reshape(-1,3); W=np.einsum('kc,cij->kij',bc,np.array([ow[ot[:,0]],ow[ot[:,1]],ow[ot[:,2]]])).reshape(-1,nb)
    d,k=cKDTree(P).query(p,k=6); wk=1/(d+.002)**2; wk/=wk.sum(1,keepdims=True); w=np.einsum('ij,ijb->ib',wk,W[k]); 
    t=L[part]['t']; e=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); e=np.r_[e,e[:,::-1]]; key=np.round(v,5); _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); nu=inv.max()+1; G=coo_matrix((np.ones(len(e)),(inv[e[:,0]],inv[e[:,1]])),(nu,nu)).tocsr(); G.data[:]=1; dg=np.maximum(np.asarray(G.sum(1)).ravel(),1)
    wu=np.zeros((nu,nb)); cnt=np.bincount(inv,minlength=nu)
    np.add.at(wu,inv,w); wu/=cnt[:,None]; 
    for _ in range({'Body':5,'Limbs':5,'Gloves':4,'Head_Sculpt':5}.get(part,9)): wu=.5*wu+.5*(G@wu)/dg[:,None]
    w=wu[inv]; return lim(w),float(np.median(d[:,0])),float(np.percentile(d[:,0],98))
def lim(w):
    k=np.argsort(-w,1)[:,4:]; w=w.copy(); np.put_along_axis(w,k,0,1); w[w<.01]=0; return w/np.maximum(w.sum(1,keepdims=True),1e-9)
OUT={}; far=[]
for part,s in C['w'].items():
    v=L[part]['v']
    if s[0]=='>': continue
    if s[0]=='=': w=np.zeros((len(v),nb)); w[:,N.index(s[1:])]=1
    else:
        w,a,b=weights(part,s); 
        if b>.05: far.append((part,round(a*100,1),round(b*100,1)))
    OUT[part]=dict(v=v,w=w)
for part,s in C['w'].items():         # sewn-on things move exactly with the cloth under them
    if s[0]!='>': continue
    v=L[part]['v']; h=OUT[s[1:]]; d,k=cKDTree(h['v']).query(v,k=4); wk=1/(d+.003)**2; wk/=wk.sum(1,keepdims=True); w=np.einsum('ij,ijb->ib',wk,h['w'][k]); 
    if part in('Pen','Safety_Pin','PocketEnvelope','PocketNotes','Buckle') or part.startswith(('CordTip','ZipPull')): w[:]=w.mean(0)
    OUT[part]=dict(v=v,w=lim(w))
for part,q in OUT.items():          # nobody may be moved by a bone that is nowhere near
    if C['w'][part][0] in '=>': continue
    b=q['w'].argmax(1); b=np.array([src.get(i,i) for i in range(nb)])[b]; ab=T[b]-J[b]; t_=np.clip(((q['v']-J[b])*ab).sum(1)/np.maximum((ab*ab).sum(1),1e-9),0,1); d=np.linalg.norm(q['v']-J[b]-t_[:,None]*ab,axis=1); 
    if (d>.30).any(): say('FAR FROM ITS BONE',part,int((d>.30).sum()),round(float(d.max()),2),{N[i] for i in b[d>.30]})
say('weights done; parts whose worst 2% lie far from the old skin (cm)',far)
# ------------------------------------------------------------ props: lay the new one exactly where the old one was
def fitprop(new,oldv):
    """similarity that carries the new prop onto the old: try every axis order, then settle"""
    rng=np.random.default_rng(1); a=new[rng.choice(len(new),min(1500,len(new)),False)]; b=oldv[rng.choice(len(oldv),min(3000,len(oldv)),False)]; ca,cb=(new.max(0)+new.min(0))/2,None
    def ax(p): c=p.mean(0); u,s,vt=np.linalg.svd(p-c,full_matrices=False); q=(p-c)@vt.T; return c,vt,(q.max(0)-q.min(0)),(q.max(0)+q.min(0))/2
    c1,V1,e1,o1=ax(a); c2,V2,e2,o2=ax(b); best=None; tb=cKDTree(b); s0=e2.max()/e1.max()
    for perm in itertools.permutations(range(3)):
        for sg in itertools.product((1,-1),repeat=3):
            Q=np.zeros((3,3)); 
            for i,j in enumerate(perm): Q[j,i]=sg[i]
            R=V2.T@Q@V1
            if np.linalg.det(R)<0 or np.abs(e2-(np.abs(Q)@e1)*s0).max()>.35*e2.max(): continue
            t=(c2+V2.T@o2)-s0*R@(c1+V1.T@o1); R_,t_,s_=R,t,s0
            for _ in range(14):
                p=a@R_.T*s_+t_; d,k=tb.query(p); g=d<np.quantile(d,.85); x,y=a[g],b[k[g]]; mx,my=x.mean(0),y.mean(0); U,S,Vt=np.linalg.svd((y-my).T@(x-mx)); D=np.diag([1,1,np.sign(np.linalg.det(U@Vt))]); R_=U@D@Vt; t_=my-s_*R_@mx
            p=a@R_.T*s_+t_; e=tb.query(p)[0].mean()+cKDTree(p).query(b)[0].mean()
            if best is None or e<best[0]: best=(e,R_,t_,s_)
    return best
PROPV={}
for ps,_,_ in C['prop']:
    for p in ps:
        if '@' in p: L[p]=L[p.split('@')[0]]
for parts,om,bone in C['prop']:
    nm,_,lim_=om.partition('/'); m=old[nm]; ov=m['v']; i=N.index(bone)
    if lim_: ov=ov[m['w'][:,i]>.5]
    if bone=='Case':            # the sculpt's case stands open: shut the lid, lay the envelopes flat, and hang it from the old handle
        v=L['Briefcase']['v'].astype(float).copy(); t_=L['Briefcase']['t']; k=np.unique(np.round(v,5),axis=0,return_inverse=True)[1].ravel(); e_=np.concatenate([t_[:,[0,1]],t_[:,[1,2]]]); from scipy.sparse.csgraph import connected_components as cc_; l=cc_(coo_matrix((np.ones(len(e_)),(k[e_[:,0]],k[e_[:,1]])),(k.max()+1,)*2))[1][k]; lidm=np.zeros(len(v),bool); a_=np.radians(106); Rl=np.array([[1,0,0],[0,np.cos(a_),-np.sin(a_)],[0,np.sin(a_),np.cos(a_)]]); h=np.array([0,.158,.175])
        for c in range(l.max()+1):
            q=l==c; z=v[q]; ce=(z.max(0)+z.min(0))/2
            if ce[1]>.155 and z[:,2].max()>.18: lidm|=q
            elif z[:,2].max()>.172: v[q,2]=.02+(z[:,2]-.02)*(.145/(z[:,2].max()-.02))
        v[lidm]=(v[lidm]-h)@Rl.T+h; say('case shut: base',v[~lidm].min(0).round(2),v[~lidm].max(0).round(2),'lid',v[lidm].min(0).round(2),v[lidm].max(0).round(2)); i=N.index('Case'); D=RN[i]@np.linalg.inv(RO[i]); v=tr(D,(v-np.array([1.1,-.29,.075]))*.78+np.array([.805,-.31,.06])); w=np.zeros((len(v),nb)); w[np.arange(len(v)),np.where(lidm,N.index('Lid'),i)]=1; OUT['Briefcase']=dict(v=v,w=w,turn=[(~lidm,D[:3,:3]),(lidm,D[:3,:3]@Rl)]); continue
    e,R,t,s=fitprop(np.concatenate([L[p]['v'] for p in parts]),ov); D=RN[i]@np.linalg.inv(RO[i]); say('prop',bone,'fits within cm',round(e*50,1),'scale',round(s,2))
    for p in parts:
        v=tr(D,L[p]['v']@R.T+(t+(s-1)*0)) if abs(s-1)<.12 else tr(D,L[p]['v']@R.T*s+t); 
        if abs(s-1)<.12: c=np.concatenate([L[q]['v'] for q in parts]); cc=(c.max(0)+c.min(0))/2; v=tr(D,(L[p]['v']-cc)@R.T+(s*R@cc+t))   # keep the sheet's size
        w=np.zeros((len(v),nb))
        if bone=='Bag':
            low=N.index('BagLow'); o_=tr(np.linalg.inv(D),v); d,k=cKDTree(ov).query(o_,k=4); wk=1/(d+.003)**2; wk/=wk.sum(1,keepdims=True); w=lim(np.einsum('ij,ijb->ib',wk,m['w'][k].astype(float)))
        elif bone=='Case' :
            lid=N.index('Lid'); o_=tr(np.linalg.inv(D),v); d,k=cKDTree(ov).query(o_); w[np.arange(len(v)),np.where(m['w'][k,lid]>.5,lid,i)]=1
        else: w[:,i]=1
        OUT[p]=dict(v=v,w=w)
KEEP={}
if LV:
    for o,m in lvseg.L.items():
        v=m['v'].copy(); b=lvseg.BONE[o].copy(); l=lvseg.comps(m); 
        if o in('Scooter','Seat','Basket','Goods'):
            v=tr(E_,v)
            for c in range(l.max()+1):
                q=l==c; p=v[q]; ce_=(p.max(0)+p.min(0))/2; sz=p.max(0)-p.min(0)
                if o=='Scooter': hd=np.linalg.norm((ce_-NHUB)[1:]); b[q]='WheelF' if hd<.075 and max(sz[1:])<.30 and sz[0]<.2 else 'Steer' if ce_[1]<-.40 and (ce_[2]>.5 or hd<.09) and sz[1]<.36 or ce_[2]>1.04 else 'Chassis'
                elif o=='Goods':
                    vg=['BokChoy','Eggplant','Pumpkin','Cabbage','Carrot','Squash']; b[q]=min(vg,key=lambda x:np.linalg.norm(ce_-np.array([0,0,.03])-RO[N.index(x),:3,3])) 
        w=np.zeros((len(v),nb)); w[np.arange(len(v)),[N.index(x) for x in b]]=1; OUT[o]=dict(v=v,w=w); L[o]=m
    def oldpart(nm,bones,f=lambda v:np.ones(len(v),bool)):
        m=old[nm]; w=m['w'].astype(float); w/=np.maximum(w.sum(1,keepdims=True),1e-9); d=w.argmax(1); ok=np.isin(d,[N.index(b) for b in bones])&f(m['v']); X=np.einsum('bij,bjk->bik',RN,np.linalg.inv(ROR)); h=np.c_[m['v'],np.ones(len(d))]; v=np.einsum('ib,bkj,ij->ik',w,X[:,:3],h); t=m['t']; k=ok[t].all(1); u,inv=np.unique(t[k],return_inverse=True); return dict(v=v[u],w=w[u],t=inv.reshape(-1,3),uv=m['uv'][k],mi=m['mi'][k],mat=m['mat'])
    KEEP['OldRoof']=oldpart('Bike',['RoofF','RoofB','PostL','PostR','Shield','Plug1','Plug2','Plug3','Plug4','Plug5','Plug6']); q=KEEP['OldRoof']; pw=q['w'][:,[N.index('PostL'),N.index('PostR')]].sum(1)>.5; q['v'][pw]+=np.c_[-.045*np.sign(q['v'][pw,0]),np.full(pw.sum(),-.12),np.full(pw.sum(),-.03)]; KEEP['OldScreen']=oldpart('Screen',['Shield'])
for q in C['keep']:
    nm,_,dr=q.partition('-'); m=old[nm]; w=m['w'].astype(float); w/=np.maximum(w.sum(1,keepdims=True),1e-9); v=np.einsum('ib,bij,ij->ij',w,np.ones((nb,1,3)),m['v']); A=np.einsum('bij,bjk->bik',RN,np.linalg.inv(RO)); h=np.c_[m['v'],np.ones(len(m['v']))]; v=np.einsum('ib,bij,ij->ib' if 0 else 'ib,bkj,ij->ik',w,A[:,:3],h); t=m['t']; uv=m['uv']; mi=m['mi']
    if dr: bad=w[:,[N.index(x) for x in dr.split(',')]].sum(1)>.5; k=~bad[t].any(1); t,uv,mi=t[k],uv[k],mi[k]
    if not len(t): say('nothing left to keep of',nm); continue
    u,inv=np.unique(t,return_inverse=True); KEEP[nm]=dict(v=v[u],w=w[u],t=inv.reshape(-1,3),uv=uv,mi=mi,mat=m['mat'])
# ------------------------------------------------------------ clips
leg=np.mean([(np.linalg.norm(J[ix(S+'Leg')]-J[ix(S+'UpLeg')])+np.linalg.norm(J[ix(S+'Foot')]-J[ix(S+'Leg')]))/(np.linalg.norm(RO[ix(S+'Leg'),:3,3]-RO[ix(S+'UpLeg'),:3,3])+np.linalg.norm(RO[ix(S+'Foot'),:3,3]-RO[ix(S+'Leg'),:3,3])) for S in('Left','Right')]); hip=ix('Hips')
free=[i for i in range(nb) if i not in DEF and par_n[i]==m_+'Hips']; pts={}
for i in free:
    q=[m['v'][m['w'][:,i]>.5] for m in old.values() if (m['w'][:,i]>.5).any()]
    if q: q=np.concatenate(q); pts[i]=tr(np.linalg.inv(RO[i]),q[::max(1,len(q)//220)])
grab=[N.index(b) for b in('Chair','Stamp','Case','Cart','Card','Tag','Slice','Bottle','Mic','Env','Wad','Roll','Doc','Scroll','SciA','SciB','Strip','CakeT','CakeR','Whip1') if b in N and par_n[N.index(b)]==m_+'Hips']
def qrot(R,ax_from,ax_to): return rmin(ax_from,ax_to)@R
STAT=[]; OLDG=None
if LV:
    q=old['Bike']; v=q['v'][(q['w'][:,N.index('Steer')]>.5)&(np.abs(q['v'][:,0])>.2)]; g_=tr(RO[N.index('Steer')]@np.linalg.inv(ROR[N.index('Steer')]),v); OLDG=(g_.max(0)+g_.min(0))/2; say('old grips',OLDG.round(3))
def twobone(M,a,b,c,tg,helpers,when):
    l1,l2=np.linalg.norm(J[b]-J[a]),np.linalg.norm(J[c]-J[b])
    for k in np.nonzero(when)[0]:
        A,B,Cc=M[k,a,:3,3].copy(),M[k,b,:3,3].copy(),M[k,c,:3,3].copy(); D=tg[k]-A; Ld=np.linalg.norm(D); Ld_=min(Ld,(l1+l2)*.9995); D/=Ld; pol=(B-A)-D*((B-A)@D); 
        if np.linalg.norm(pol)<1e-4: pol=np.array([0,1,-.3])
        pol/=np.linalg.norm(pol); x=(l1*l1-l2*l2+Ld_*Ld_)/(2*Ld_); K=A+D*x+pol*np.sqrt(max(l1*l1-x*x,0)); E=A+D*Ld_; r1=rmin(B-A,K-A); r2=rmin(Cc-B,E-K); M[k,a,:3,:3]=r1@M[k,a,:3,:3]; M[k,b,:3,:3]=r2@M[k,b,:3,:3]
        for i,j in helpers.items():
            if j==a: M[k,i,:3,:3]=r1@M[k,i,:3,:3]
            elif j==b: M[k,i,:3,:3]=.5*(r1+r2)@M[k,i,:3,:3]
        M[k,b,:3,3]=K; M[k,c,:3,3]=E
def solve(MO):
    f=len(MO)
    if LV:
        MO=MO.astype(float).copy(); ch=N.index('Chassis'); up=MO[:,ch,:3,:3]@np.linalg.inv(ROR[ch,:3,:3]); s_=np.clip(np.linalg.norm(MO[:,N.index('MechTorso'),:3,:3],axis=1).mean(1),0,1); s_=s_*s_*(3-2*s_); low=-DROP*(1-s_); d1=np.einsum('fij,j->fi',up,[0,0,1.])*low[:,None]; sit=np.einsum('fij,j->fi',up,SIT); mir=np.einsum('fij,j->fi',up,MIR)*(1-s_)[:,None]; feet=MO.copy()
        for i,x in enumerate(N):
            if x in('Bike','WheelL','WheelR') or x.startswith('Mech'): continue
            MO[:,i,:3,3]+=d1; 
            if i in DEF: MO[:,i,:3,3]+=sit
            if x.startswith('Mirror'): MO[:,i,:3,3]+=mir
            if x.startswith('Roof'): MO[:,i,:3,:3]*=np.maximum(1-1.6*s_,0)[:,None,None]
    f=len(MO); M=np.zeros_like(MO,dtype=float); M[:,3,3]=0; M[...,3,3]=1; MO=MO.astype(float); M[...,:3,:3]=MO[...,:3,:3]; LV and M.__setitem__((slice(None),slice(None),slice(None,3),slice(None,3)),np.where(np.array([i in DEF for i in range(nb)])[None,:,None,None],MO[...,:3,:3],MO[...,:3,:3]@np.linalg.inv(RO[:,:3,:3])@NORM)); inv=np.linalg.inv(np.where(np.abs(np.linalg.det(MO[...,:3,:3]))[...,None,None]<1e-12,ID,MO)); fix={}
    def place(i,Mx):
        p=par[i]
        if i==hip or p<0: return (J[i]+(MO[:,i,:3,3]-RO[i,:3,3])*leg)
        lo=np.einsum('fij,fj->fi',inv[:,p],np.c_[MO[:,i,:3,3],np.ones(f)])[:,:3]-(np.linalg.inv(RO[p])@RO[i])[:3,3]        # how far it slid from its rest place
        ln=(np.linalg.inv(RN[p])@RN[i])[:3,3]; return np.einsum('fij,fj->fi',Mx[:,p,:3,:3],ln+lo)+Mx[:,p,:3,3]
    for i in range(nb):
        M[:,i,:3,3]=place(i,M)
    # legs: ankles go where the old ones went
    for S in('Left','Right'):
        a,b,c=ix(S+'UpLeg'),ix(S+'Leg'),ix(S+'Foot'); tg=MO[:,c,:3,3]+(J[c]-RO[c,:3,3])-(sit if LV else 0); l1,l2=np.linalg.norm(J[b]-J[a]),np.linalg.norm(J[c]-J[b])
        for k in range(f):
            A,B,Cc=M[k,a,:3,3],M[k,b,:3,3],M[k,c,:3,3]; D=tg[k]-A; Ld=np.linalg.norm(D); Ld_=min(Ld,(l1+l2)*.9995); D/=Ld; pol=(B-A)-D*((B-A)@D); 
            if np.linalg.norm(pol)<1e-4: pol=np.array([0,-1,0.])-D*(-D[1])
            pol/=np.linalg.norm(pol); x=(l1*l1-l2*l2+Ld_*Ld_)/(2*Ld_); K=A+D*x+pol*np.sqrt(max(l1*l1-x*x,0)); E=A+D*Ld_
            r1=rmin(B-A,K-A); r2=rmin(Cc-B,E-K); fix[k,S]=(r1,r2)
            M[k,a,:3,:3]=r1@M[k,a,:3,:3]; M[k,b,:3,:3]=r2@M[k,b,:3,:3]
            for i,j in src.items():
                if j==a: M[k,i,:3,:3]=r1@M[k,i,:3,:3]
                elif j==b: M[k,i,:3,:3]=.5*(r1+r2)@M[k,i,:3,:3]
    for i in range(nb): M[:,i,:3,3]=place(i,M)
    if LV:                                  # robot ankles as before, and both hands on the new grips whenever the old ones held the old grips
        for S in 'LR': twobone(M,N.index('MechThigh'+S),N.index('MechShin'+S),N.index('MechFoot'+S),MO[:,N.index('MechFoot'+S),:3,3]+(J[N.index('MechFoot'+S)]-RO[N.index('MechFoot'+S),:3,3]),{},np.linalg.norm(MO[:,N.index('MechThigh'+S),:3,:3],axis=1).mean(1)>.9)
        st=N.index('Steer'); 
        for h,S in enumerate(('Left','Right')):
            ha,mi=ix(S+'Hand'),ix(S+'HandMiddle1'); og=np.array([[.235*(1-2*h),OLDG[1],OLDG[2],1]]); gw=np.einsum('fij,j->fi',feet[:,st]@np.linalg.inv(RO[st]),og[0])[:,:3]; pm=feet[:,ha,:3,3]*.4+feet[:,mi,:3,3]*.6; w=1-ss(.07,.16,np.linalg.norm(pm-gw,axis=1)); w=np.convolve(np.pad(w,4,'edge'),np.ones(9)/9,'valid'); ng=np.einsum('fij,j->fi',M[:,st]@np.linalg.inv(RN[st]),np.r_[GRIP[h],1])[:,:3]; pn=M[:,ha,:3,3]*.4+M[:,mi,:3,3]*.6; tg=M[:,ha,:3,3]+w[:,None]*(ng+np.array([0,.01,.018])-pn); STAT.append(float(np.linalg.norm((ng-pn)*w[:,None],axis=1).max())); twobone(M,ix(S+'Arm'),ix(S+'ForeArm'),ha,tg,src,w>.001)
        for i in range(nb): M[:,i,:3,3]=place(i,M)
    # things in the hands follow the hands
    hands=[ix('LeftHand'),ix('RightHand')]; palm=[(MO[:,h,:3,3]*.35+MO[:,ix(S+'HandMiddle1'),:3,3]*.65) for h,S in zip(hands,('Left','Right'))]
    for i in grab:
        if i not in pts: continue
        sc_=np.abs(np.linalg.det(MO[:,i,:3,:3]))**(1/3); w=np.zeros((f,2)); 
        for k in range(f):
            if sc_[k]<.2: continue
            q=tr(MO[k,i],pts[i]); t_=cKDTree(q); w[k]=[1-ss(.045,.13,t_.query(palm[h][k])[0]) for h in(0,1)]
        w=np.stack([np.convolve(np.pad(w[:,h],3,'edge'),np.ones(7)/7,'valid') for h in(0,1)],1)
        # carried by one hand: turns with it; by two: moves with their middle
        d=np.zeros((f,3)); tot=w.sum(1)
        for h,S in enumerate(('Left','Right')):
            mo,mn=MO[:,ix(S+'HandMiddle1'),:3,3]*.6+MO[:,hands[h],:3,3]*.4,M[:,ix(S+'HandMiddle1'),:3,3]*.6+M[:,hands[h],:3,3]*.4; d+=w[:,h,None]*(mn-mo)
        base=MO[:,i,:3,3]; near=np.maximum(w.max(1),1e-9); M[:,i,:3,3]=base+d/np.maximum(tot,1e-9)[:,None]*near[:,None]
    for i in free:
        if i not in grab: M[:,i,:3,3]=MO[:,i,:3,3]
    kids=[i for i in range(nb) if i not in DEF and i not in free]
    for i in kids: M[:,i,:3,3]=place(i,M)
    return M
CL={k:solve(v).astype('f') for k,v in O['clips'].items()}; LV and say('hands moved to the grips by at most (m)',round(max(STAT),3)); say('clips',len(CL),'leg ratio',round(float(leg),3))
pickle.dump(dict(names=N,par=par,rest=RN,tail=np.where(np.isin(np.arange(nb),list(DEF))[:,None],T,np.einsum('bij,bj->bi',(RN@np.linalg.inv(RO))[:,:3],np.c_[OT,np.ones(nb)])),parts=OUT,keep=KEEP,clips=CL),open(f'wt/{n}.pkl','wb'),4)
# a pose must not tear: longest stretch of any edge in every clip
A=np.linalg.inv(RN); bad=[]
for nm,M in CL.items():
    for part in C['w']:
        v,w=OUT[part]['v'],OUT[part]['w']; t=L[part]['t']; e=t[:,[0,1]]; l=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1); ok=l>.004
        for k in(len(M)//2,): X=np.einsum('bij,bjk->bik',M[k].astype(float),A); p=np.einsum('ib,bkj,ij->ik',w,X[:,:3],np.c_[v,np.ones(len(v))]); r=(np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1)/l)[ok]; len(r) and bad.append((round(float(np.percentile(r,99.8)),2),nm,part))
bad.sort(reverse=True); say('most stretched',bad[:8])
