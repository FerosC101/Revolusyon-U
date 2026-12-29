"""which robot piece belongs to which bone, and where the new joints are"""
import pickle,numpy as np; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
L=pickle.load(open('low/LolaMech.pkl','rb')); O=pickle.load(open('old/LolaVolta.pkl','rb')); N=O['names']; M0=O['clips']['MechaIdle'][0].astype(float)
def comps(m):
    e=np.concatenate([m['t'][:,[0,1]],m['t'][:,[1,2]]]); k=np.unique(np.round(m['v'],5),axis=0,return_inverse=True)[1].ravel(); _,l=cc(coo_matrix((np.ones(len(e)),(k[e[:,0]],k[e[:,1]])),(k.max()+1,)*2)); return l[k]
def yat(o,x,z,r=.055): v=L[o]['v']; q=np.hypot(v[:,0]-x,v[:,2]-z)<r; v=v[q]; return np.array([x,(v[:,1].min()+v[:,1].max())/2,z])
P={}
for S,s in(('L',1),('R',-1)):
    a,g='Arm_'+S,'Leg_'+S
    P['sho'+S]=yat(a,s*.50,1.56); P['elb'+S]=yat(a,s*(.80 if s>0 else .73),1.31); P['hip'+S]=yat(g,s*.22,.75); P['kne'+S]=yat(g,s*.605,.53); P['ank'+S]=yat(g,s*.60,.22)
P['wriL']=yat('Arm_L',.92,.93); P['finL']=yat('Arm_L',.92,.69); w=L['Wheel_Arm']['v']; P['hub']=(w.max(0)+w.min(0))/2
if __name__=='__main__': print({k:v.round(3).tolist() for k,v in P.items()})
def near(p,a,b): d=b-a; t=np.clip((p-a)@d/max(d@d,1e-9),0,1); return np.linalg.norm(p-a-t[...,None]*d,axis=-1)
V=np.array
SEG={'Arm_L':[('MechPadL',V([.52,.02,1.74]),V([.98,.02,1.66])),('MechArmL',P['shoL'],P['elbL']),('MechForeArmL',P['elbL'],P['wriL']),('MechForeArmL',V([1.02,P['elbL'][1],1.45]),V([1.02,P['wriL'][1],1.05])),('MechHandL',P['wriL'],P['finL']),('MechFingersL',P['finL'],P['finL']+V([0,-.05,-.07]))],
 'Arm_R':[('MechPadR',V([-.52,.02,1.74]),V([-.98,.02,1.66])),('MechArmR',P['shoR'],P['elbR']),('MechForeArmR',P['elbR'],P['hub'])],
 'Leg_L':[('MechThighL',P['hipL'],P['kneL']),('MechShinL',P['kneL'],P['ankL']),('MechFootL',P['ankL'],P['ankL']*V([1,1,0])+V([0,-.12,.04]))],'Leg_R':[('MechThighR',P['hipR'],P['kneR']),('MechShinR',P['kneR'],P['ankR']),('MechFootR',P['ankR'],P['ankR']*V([1,1,0])+V([0,-.12,.04]))]}
BONE={}
for o,m in L.items():
    v=m['v']; l=comps(m); b=np.empty(len(v),object)
    for c in range(l.max()+1):
        q=l==c; p=v[q]; ce=(p.max(0)+p.min(0))/2; sz=p.max(0)-p.min(0)
        if o in SEG:
            d={}
            for n,a,e in SEG[o]: d[n]=min(d.get(n,9),np.median(near(p,a,e))+ .3*near(ce[None],a,e)[0])
            n=min(d,key=d.get)
            if o[:3]=='Arm' and sz.max()<.045 and ce[2]>1.5: n='MechPad'+o[-1]
            if o[:3]=='Leg' and sz.max()<.045 and .38<ce[2]<.66 and ce[1]<P['kne'+o[-1]][1]-.02: n='MechThigh'+o[-1]
            if o[:3]=='Leg' and abs(ce[0])>.66 and ce[2]<.30 and ce[1]>-.02: n='WheelL' if ce[0]>0 else 'WheelR'
        elif o=='Mirrors': n='MirrorL' if ce[0]>0 else 'MirrorR'
        elif o=='Wheel_Arm': n='MechWheel'
        elif o=='Battery': n='MechBattery'
        elif o=='Torso': n='MechCollar' if ce[2]>1.70 and abs(ce[0])<.2 and ce[1]<.3 else 'MechRibL' if ce[0]>.17 and ce[1]<.30 else 'MechRibR' if ce[0]<-.17 and ce[1]<.30 else 'MechTorso'
        elif o=='Seat': n='Chassis'
        elif o=='Goods': n='Goods'
        elif o=='Basket': n='Basket'
        else: n='Scooter'
        b[q]=n
    BONE[o]=b
