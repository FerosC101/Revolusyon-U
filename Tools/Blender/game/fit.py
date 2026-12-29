"""new skeleton: trunk and legs keep the old joints, moved with the new eyes and centred in the new limbs; arms and fingers are measured on the new mesh"""
import pickle,numpy as np
from PIL import Image,ImageDraw
from hands_c import C
tips=pickle.load(open('tips.pkl','rb')); m_='mixamorig:'; V=lambda *a:np.array(a,float); OUT={}; tiles=[]
SHO={'TomasTagay':V(.215,-.005,1.485)}
ARM={'LolaVolta':(V(.128,-.020,1.128),V(.218,.026,.915),V(.304,-.026,.703)),'MayorCashiano':(V(.242,.004,1.280),V(.444,.018,1.070),V(.490,-.105,.868))}
LIMB={'SugaRoll':(['Limbs','Hoodie','Cuff_L','Cuff_R'],['Limbs','Shorts']),'BoyBakal':(['Body','Gloves'],['Pants']),'Marites':(['Body'],['Body']),'LolaVolta':(['Body','Sleeves'],['Pants','Body','Socks']),'Promptita':(['Body'],['Body']),'TomasTagay':(['Body'],['Pants','Body']),'Hoardencia':(['Body'],['Leg','Body']),'MayorCashiano':(['Sleeves','Body'],['Trousers'])}
def ring(v,c,ax,h,rad):
    r=v-c; l=r@ax; k=(np.abs(l)<h)&(np.linalg.norm(r-l[:,None]*ax,axis=1)<rad); q=v[k]
    if len(q)<12: return c
    u=np.cross(ax,[0,1,.3]); u/=np.linalg.norm(u); w=np.cross(ax,u); a=np.floor((np.arctan2((q-q.mean(0))@w,(q-q.mean(0))@u)+np.pi)/(2*np.pi)*16).astype(int)%16; P=np.array([q[a==i].mean(0) for i in range(16) if (a==i).any()]); return P.mean(0)
for n,f,b in C:
    o=pickle.load(open(f'old/{n}.pkl','rb')); w=pickle.load(open(f'new/{f}.pkl','rb')); N=o['names']; ix=lambda x:N.index(m_+x if m_+x in N else x); R=o['rest'][:,:3,3].copy(); T=o['tail'].copy(); J=R.copy(); Tn=T.copy()
    oe=next(d['v'] for k,d in o['mesh'].items() if k.endswith('_Eyes')); ne=np.concatenate([w['Eye_L']['v'],w['Eye_R']['v']]); de=ne.mean(0)-oe.mean(0); de[0]=0
    zh=R[ix('Hips'),2]; ze=oe[:,2].mean(); fr=lambda z:np.clip((z-zh)/(ze-zh),0,1)
    for i,x in enumerate(N): J[i]=R[i]+de*fr(R[i,2])**1.5; Tn[i]=T[i]+de*fr(T[i,2])**1.5
    arms=np.concatenate([w[k]['v'] for k in LIMB[n][0]]).astype(float); legs=np.concatenate([w[k]['v'] for k in LIMB[n][1]]).astype(float); info=[]
    for s,S in((1,'Left'),(-1,'Right')):
        mir=V(s,1,1); sh=J[ix(S+'Arm')]
        if n in SHO: sh=SHO[n]*mir
        fg=tips[n,S]; d0=[c[-1] for _,c,_ in fg]
        th=int(np.argmin([np.linalg.norm(p-sh) for p in d0])); rest=[i for i in range(5) if i!=th]; rest.sort(key=lambda i:d0[i][1]); order=dict(zip(('Thumb','Index','Middle','Ring','Pinky'),[th]+rest))
        kn=np.mean([d0[i] for i in rest],0); lh=np.linalg.norm(R[ix(S+'Hand')]-R[ix(S+'HandMiddle1')]); l1,l2=[np.linalg.norm(R[ix(S+a)]-R[ix(S+c)]) for a,c in(('Arm','ForeArm'),('ForeArm','Hand'))]
        if n in ARM: sh,el,wr=[q*mir for q in ARM[n]]; best=(0,0,0)
        else:
            A=arms[(arms[:,0]*s>.10)]; el=sh+(kn-sh)*(l1/(l1+l2+lh*1.25)); ax=(kn-sh)/np.linalg.norm(kn-sh); best=None; HM=w[b]['v'].astype(float); HM=HM[HM[:,0]*s>.1] if n!='BoyBakal' else A
            for _ in range(4): el=ring(A,el,ax,.015,.085)
            for t in np.linspace(.55,.90,29):
                p=el+(kn-el)*t; a2=(kn-el)/np.linalg.norm(kn-el)
                for _ in range(3): p=ring(HM,p,a2,.008,.075)
                r=(HM-p); l=r@a2; k=(np.abs(l)<.008); q=np.linalg.norm(r[k]-l[k][:,None]*a2,axis=1); q=q[q<.08]
                if len(q)<8: continue
                rr=np.sqrt(np.mean(q**2))
                if best is None or rr<best[0]: best=(rr,p,t)
            wr=best[1]; el=sh+(wr-sh)*l1/(l1+l2); ax=(wr-sh)/np.linalg.norm(wr-sh)
            for _ in range(4): el=ring(A,el,ax,.015,.085)
        J[ix(S+'Arm')]=sh; J[ix(S+'ForeArm')]=el; J[ix(S+'Hand')]=wr; Tn[ix(S+'Arm')]=el; Tn[ix(S+'ForeArm')]=wr; Tn[ix(S+'Shoulder')]=sh
        for F,i in order.items():
            t,c,L=fg[i]; a,b_,c_=[ix(f'{S}Hand{F}{q}') for q in(1,2,3)]; o1,o2,o3=np.linalg.norm(R[a]-R[b_]),np.linalg.norm(R[b_]-R[c_]),np.linalg.norm(T[c_]-R[c_]); tot=L/(1-.42*o1/(o1+o2+o3)) if F!='Thumb' else L*1.32; k=tot/(o1+o2+o3); g=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; g=g/g[-1]*L; at=lambda x:np.array([np.interp(x,g,c[:,q]) for q in range(3)])
            p3=at(o3*k); p2=at(min((o3+o2)*k,L*.93)); web=c[-3:].mean(0); d=web-p2; d=d/np.linalg.norm(d) if np.linalg.norm(d)>.008 else (wr-p2)/np.linalg.norm(wr-p2); d=d+.5*(wr-p2)/np.linalg.norm(wr-p2); d/=np.linalg.norm(d); p1=p2+d*o1*k; J[a],J[b_],J[c_]=p1,p2,p3; Tn[a],Tn[b_],Tn[c_]=p2,p3,t
        Tn[ix(S+'Hand')]=J[ix(S+'HandMiddle1')]
        Lg=legs[legs[:,0]*s>-.005]; kn_=J[ix(S+'Leg')]; c=kn_.copy()
        for _ in range(4): c=ring(Lg,np.r_[c[:2],kn_[2]],V(0,0,1),.015,.13 if n!='MayorCashiano' else .2)
        J[ix(S+'Leg')]=np.r_[.5*kn_[0]+.5*c[0],.6*kn_[1]+.4*c[1],kn_[2]]; Tn[ix(S+'UpLeg')]=J[ix(S+'Leg')]; info.append((round(float(np.linalg.norm(el-sh)/l1),2),round(float(np.linalg.norm(wr-el)/l2),2),round(float(best[2]),2)))
    for h,src in(('ArmHalf','Arm'),('ArmSwing','Arm'),('ForeArmHalf','ForeArm'),('ForeArmSwing','ForeArm'),('HandHalf','Hand'),('LegHalf','Leg')):
        for S in('Left','Right'):
            if S+h in N: q=J[ix(S+src)]-R[ix(S+src)]; J[N.index(S+h)]=R[N.index(S+h)]+q; Tn[N.index(S+h)]=T[N.index(S+h)]+q
    print(n,'eyes moved cm',(de*100).round(1),'arm lengths new/old, wrist at',info); OUT[n]=dict(J=J,T=Tn)
    S_=620; H=int(1.95*S_); W_=int(1.12*S_) if n!='MayorCashiano' else int(1.3*S_)
    vv=np.concatenate([d['v'] for k,d in w.items() if d['col'][0] not in('Cakes','PROP_Stamp','PROP_Briefcase','CAT') and not k.startswith(('Stamp','Brief','Cake','Chair','Bottle','Cat','Ground'))])
    for ax in(0,1):
        a=np.zeros((H,W_)); sg=1 if ax==0 else -1; x=((vv[:,ax]*sg+W_/S_/2)*S_).astype(int); y=(H-10-vv[:,2]*S_).astype(int); k=(x>=0)&(x<W_)&(y>=0)&(y<H); np.add.at(a,(y[k],x[k]),12); I=Image.fromarray(np.clip(a+20,0,130).astype('u1')).convert('RGB'); D=ImageDraw.Draw(I); q=lambda v:((v[ax]*sg+W_/S_/2)*S_,H-10-v[2]*S_)
        for i,nm in enumerate(N):
            if nm.startswith(m_) and o['par'][i]>=0: D.line([q(J[o['par'][i]]),q(J[i])],fill=(90,200,255)); x,y=q(J[i]); D.ellipse([x-2,y-2,x+2,y+2],fill=(255,255,0))
            if nm.endswith('3') and 'Hand' in nm: D.line([q(J[i]),q(Tn[i])],fill=(255,120,120))
        D.text((4,4),n,fill='white'); tiles.append(I)
pickle.dump(OUT,open('fit.pkl','wb')); W=max(t.width for t in tiles); s=Image.new('RGB',(W*8,tiles[0].height*2)); [s.paste(t,((i%8)*W,(i//8)*t.height)) for i,t in enumerate(tiles)]; s.save('fit.png')
