"""extra named moves put together from poses a fighter already has:  python g2_more.py SugaRoll|LolaVolta   (runs after g2_rig.py, changes wt/Name.pkl)
A move is a list of (time 0-1, pose, changes). Pose = web pose name (SugaRoll) or 'Clip@fraction'. Changes: yaw (deg, turn on the spot), fwd / up (m), lean (deg, forward), and any effect bone: name=(forward, side, up, size, turn)."""
import os,sys,pickle,json,numpy as np
from scipy.spatial.transform import Rotation as Ro, Slerp
n=sys.argv[1]; R=pickle.load(open(f'wt/{n}.pkl','rb')); N,par,rest=list(R['names']),list(R['par']),np.asarray(R['rest'],float); CL=R['clips']; nb=len(N)
WEB=list(json.load(open(os.path.dirname(os.path.abspath(__file__))+'/../../../Tools/Blender/poses/suga-roll.json'))['poses'])
def pose(p):
    if '@' in p: c,f=p.split('@'); M=CL[c]; return M[int(round(float(f)*(len(M)-1)))].astype(float)
    return CL['TurnPoses'][WEB.index(p)*4+1].astype(float)
FX=[]; MESH={}
if n=='SugaRoll':
    # ---- his effects: a fan of coins, three slot reels, one big coin. Painted by T_Glow (made below)
    from PIL import Image,ImageDraw,ImageFont
    im=Image.new('RGB',(512,512),(255,190,50)); d=ImageDraw.Draw(im); F=lambda s:ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Black.ttf',s)
    d.ellipse((6,6,250,250),fill=(255,206,70),outline=(196,120,20),width=14); d.ellipse((38,38,218,218),outline=(214,140,30),width=7); d.text((128,126),'S',font=F(120),fill=(190,110,16),anchor='mm')           # coin face 0-.5, top half
    for y in range(256,512): d.line((0,y,511,y),fill=tuple(int(a+(b-a)*abs((y-384)/128)) for a,b in zip((255,226,120),(206,128,24))))                                          # gold for rims, lower half
    d.rectangle((256,0,511,255),fill=(250,244,226))
    for i,(t,c) in enumerate((('7',(214,28,34)),('BAR',(30,34,60)),('7',(214,28,34)),('$',(28,130,60)))):                                                                   # a strip that wraps round a reel
        y=i*64; g=Image.new('RGB',(186,256),(250,244,226)); ImageDraw.Draw(g).text((93,122),t,font=F(200 if len(t)<2 else 74),fill=c,anchor='mm'); im.paste(g.resize((256,64),Image.LANCZOS),(256,y)); d.line((256,y,511,y),fill=(214,196,150),width=3)
    im.save('tex/SugaRoll/T_Glow.png')
    def disc(r,w,seg,face,rim):                                       # axis = side to side for a reel, forward for a coin
        a=np.linspace(0,2*np.pi,seg,endpoint=False); c,s=np.cos(a),np.sin(a); V=[];T=[];U=[]
        def add(v,uv): V.append(v); U.append(uv); return len(V)-1
        for sd in(-1,1):
            e_=(lambda p,q_:(.249+.236*p,.754+.236*q_)) if face else (lambda p,q_:(.25+.1*p,.25+.2*q_)); m=add((0,0,sd*w/2),e_(0,0)); q=[add((r*c[i],r*s[i],sd*w/2),e_(c[i]*(sd if face else 1),s[i])) for i in range(seg)]
            for i in range(seg): T.append((m,q[i],q[(i+1)%seg])[::sd])
        for i in range(seg):
            j=(i+1)%seg; f0,f1=i/seg,(i+1)/seg
            if rim=='strip': uv=[(.52,1-f0/2),(.52,1-f1/2),(.98,1-f1/2),(.98,1-f0/2)]
            else: uv=[(.3,.1),(.35,.1),(.35,.4),(.3,.4)]
            q=[add((r*c[k],r*s[k],z),u) for (k,z),u in zip(((i,-w/2),(j,-w/2),(j,w/2),(i,w/2)),uv)]; T+=[(q[0],q[1],q[2]),(q[0],q[2],q[3])]
        return np.array(V,float),np.array(T),np.array(U,float)
    cv,ct,cu=disc(.075,.018,20,1,'gold'); rv,rt,ru=disc(.30,.34,28,0,'strip')
    # coin: turn its axis (z) to face sideways to the camera -> along x (side); reel axis z -> along x as well, so the strip faces forward and the camera sees the drum from the side of the arena
    side=Ro.from_euler('y',90,degrees=True).as_matrix()
    for i in range(9): FX.append(f'Coin{i}')
    for i in range(3): FX.append(f'Reel{i}')
    for k,b in enumerate(FX):
        v,t,u=(cv,ct,cu) if b[0]=='C' else (rv,rt,ru); MESH[b]=((v@side.T),t,u)
    # reels stand facing the camera (side of the arena): the drum's strip must be seen from +-x, so their axis points up-down... they spin round the forward axis
    for b in('Reel0','Reel1','Reel2'): MESH[b]=(rv@Ro.from_euler('x',90,degrees=True).as_matrix().T,rt,ru)
def ball(cell,seg=10,rings=7):
    V=[];U=[];T=[]; x0,y0=cell
    for i in range(rings+1):
        for j in range(seg+1): a,b=np.pi*i/rings,2*np.pi*j/seg; V.append((.5*np.sin(a)*np.cos(b),.5*np.sin(a)*np.sin(b),.5*np.cos(a))); U.append((x0+.03+.19*j/seg,y0+.03+.19*(1-i/rings)))
    for i in range(rings):
        for j in range(seg): p=i*(seg+1)+j; T+=[(p,p+seg+1,p+seg+2),(p,p+seg+2,p+1)]
    return np.array(V),np.array(T),np.array(U)
def plate(w,h,d,uv):                                                 # a flat card seen from the side of the arena, picture on both faces, readable from the camera
    x0,y0,x1,y1=uv; V=[];U=[];T=[]
    for sd in(-1,1):
        k=len(V); V+=[(sd*d/2,w/2,-h/2),(sd*d/2,-w/2,-h/2),(sd*d/2,-w/2,h/2),(sd*d/2,w/2,h/2)]; U+=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]; T+=[(k,k+2,k+1),(k,k+3,k+2)] if sd<0 else [(k,k+1,k+2),(k,k+2,k+3)]
    return np.array(V,float),np.array(T)[:,::-1],np.array(U,float)
def paper(cells,cards):
    from PIL import Image,ImageDraw,ImageFont
    im=Image.new('RGBA',(1024,1024),(0,0,0,0)); d=ImageDraw.Draw(im); F=lambda s:ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Black.ttf',s)
    for (cx,cy),(top,bot) in cells.items():                        # painted balls: light above, colour below; cell = lower left corner, 0-1
        for y in range(256):
            t=(y/255)**.8; d.line((cx*1024,1024-(cy+.25)*1024+y,cx*1024+255,1024-(cy+.25)*1024+y),fill=tuple(int(a+(b-a)*t) for a,b in zip(top,bot))+(255,))
    for (x0,y0,x1,y1),draw in cards.items(): draw(d,F,(x0*1024,1024-y1*1024,x1*1024,1024-y0*1024))
    os.makedirs(f'tex/{n}',exist_ok=True); im.convert('RGB').save(f'tex/{n}/T_Glow.png')
import os
if n=='Marites':
    def bub(t):                                                    # a speech balloon: card filled edge to edge, dark rim
        def f(d,F,b): d.rectangle(b,fill=(250,246,255)); d.rectangle((b[0]+6,b[1]+6,b[2]-7,b[3]-7),outline=(96,52,140),width=16); d.text(((b[0]+b[2])/2,(b[1]+b[3])/2),t,font=F(78 if len(t)>5 else 104),fill=(96,40,150),anchor='mm')
        return f
    paper({(0,0):((255,255,255),(176,214,246)),(.25,0):((250,255,250),(178,232,214)),(.5,0):((255,250,255),(206,176,240))},{(0,.75,.5,1):bub('HUY!'),(.5,.75,1,1):bub('ALAM MO?'),(0,.5,.5,.75):bub('...'),(.5,.5,1,.75):bub('GRABE')})
    for i,c in enumerate(((0,.75,.5,1),(.5,.75,1,1),(0,.5,.5,.75),(.5,.5,1,.75))): FX.append(f'Talk{i}'); MESH[f'Talk{i}']=plate(.62,.34,.05,c)
    for i in range(9): FX.append(f'Suds{i}'); MESH[f'Suds{i}']=ball((0,0) if i%2 else (.25,0))
if n=='BoyBakal':
    paper({(0,0):((214,210,204),(120,116,116)),(.25,0):((255,250,170),(176,214,30)),(.5,0):((226,170,120),(120,66,40)),(.75,0):((255,236,150),(255,120,30))},{})
    for i in range(8): FX.append(f'Smoke{i}'); MESH[f'Smoke{i}']=ball((0,0))
    for i in range(8): FX.append(f'Drink{i}'); MESH[f'Drink{i}']=ball((.25,0),7,5)
    def box(w,h,l,cell):
        P=[plate(l,h,w,(cell[0]+.03,cell[1]+.03,cell[0]+.22,cell[1]+.22))]; v,t,u=P[0]; v2=v[:,[2,1,0]]*np.array([w/h,1,h/w]); return np.concatenate([v,v2]),np.concatenate([t,t[:,::-1]+len(v)]),np.concatenate([u,u])
    def beam():                                                    # an I-beam from three boxes
        V=[];T=[];U=[];b=0
        for w,h,z in((.03,.26,0),(.22,.035,.13),(.22,.035,-.13)): v,t,u=box(w,h,1.5,(.5,0)); V.append(v+[0,0,z]);T.append(t+b);U.append(u);b+=len(v)
        return np.concatenate(V),np.concatenate(T),np.concatenate(U)
    for i in range(4): FX.append(f'Beam{i}'); MESH[f'Beam{i}']=beam()
nf=len(FX); SPIN=45
if nf:
    N+=FX; par+=[-1]*nf if par[0]<0 else []; rest=np.concatenate([rest,np.tile(np.eye(4),(nf,1,1))]); R['tail']=np.concatenate([R['tail'],np.tile([0,0,.1],(nf,1))]); hide=np.diag([1e-3,1e-3,1e-3,1.]); 
    for k in list(CL): CL[k]=np.concatenate([CL[k],np.tile(hide,(len(CL[k]),nf,1,1)).astype('f')],1)
    for q in list(R['parts'].values())+list(R['keep'].values()): q['w']=np.c_[q['w'],np.zeros((len(q['w']),nf))]
    V=[];T=[];U=[];W=[];b=0
    for k,x in enumerate(FX):
        v,t,u=MESH[x]; w=np.zeros((len(v),nb+nf)); w[:,nb+k]=1; V.append(v);T.append(t+b);U.append(u[t].reshape(-1,2));W.append(w);b+=len(v)
    t=np.concatenate(T); R['keep']['Prop_Luck' if n=='SugaRoll' else 'Prop_Fx']=dict(v=np.concatenate(V),w=np.concatenate(W),t=t,uv=np.concatenate(U),mi=np.zeros(len(t),int),mat=['XX_Glow'])
SV=[];SW=[]
for q in R['parts'].values(): k=np.arange(0,len(q['v']),max(1,len(q['v'])//400)); SV.append(np.c_[np.asarray(q['v'])[k],np.ones(len(k))]); SW.append(np.asarray(q['w'])[k])
SV=np.concatenate(SV); SW=np.concatenate(SW)[:,:nb]; IR=np.linalg.inv(rest[:nb])
def low(G):
    X=G[:nb]@IR; big=np.abs(np.linalg.det(X[:,:3,:3]))>.05; k=big[SW.argmax(1)]; return float(np.einsum('ib,bj,ij->i',SW[k],X[:,2],SV[k]).min())
def clip(name,frames,keys,fx=None,flat=()):
    """keys: (t,pose,dict). In between, bones turn smoothly (fast in, soft out)"""
    K=[(t,pose(p),dict(d)) for t,p,d in keys]; base=nb; LOWS=[]; f=np.arange(frames)/(frames-1); out=np.zeros((frames,len(N),4,4)); loc=[]
    for _,M,_ in K:
        L=M.copy(); 
        for i in range(base):
            if par[i]>=0:
                P=M[par[i]]; L[i]=np.linalg.inv(P)@M[i] if abs(np.linalg.det(P[:3,:3]))>1e-9 else np.eye(4)
        loc.append(L)
    tk=[k[0] for k in K]
    for x,u in enumerate(f):
        j=min(max(np.searchsorted(tk,u,'right')-1,0),len(K)-2); a=(u-tk[j])/(tk[j+1]-tk[j]); a=float(np.clip(a,0,1)); e=K[j+1][2].get('ease','s'); a=a*a*(3-2*a) if e=='s' else a**2.2 if e=='in' else 1-(1-a)**2.2
        A,B=loc[j],loc[j+1]; G=np.zeros((base,4,4))
        for i in range(base):
            sa,sb=np.linalg.norm(A[i,:3,:3],axis=0),np.linalg.norm(B[i,:3,:3],axis=0); ra,rb=Ro.from_matrix(A[i,:3,:3]/np.maximum(sa,1e-9)) if sa.min()>1e-6 else Ro.identity(),Ro.from_matrix(B[i,:3,:3]/np.maximum(sb,1e-9)) if sb.min()>1e-6 else Ro.identity()
            r=ra*Ro.from_rotvec((ra.inv()*rb).as_rotvec()*a); M=np.eye(4); M[:3,:3]=r.as_matrix()*(sa+(sb-sa)*a); M[:3,3]=A[i,:3,3]+(B[i,:3,3]-A[i,:3,3])*a; G[i]=G[par[i]]@M if par[i]>=0 else M
        mix=lambda k:K[j][2].get(k,0)+(K[j+1][2].get(k,0)-K[j][2].get(k,0))*a
        c=G[0,:3,3].copy(); c[2]=0; X=np.eye(4); X[:3,:3]=(Ro.from_euler('z',mix('yaw'),degrees=True)*Ro.from_euler('x',mix('lean'),degrees=True)).as_matrix(); X[:3,3]=c-X[:3,:3]@c+np.array([0,-mix('fwd'),mix('up')]); out[x,:base]=X@G
        dz=mix('up')-low(out[x]); out[x,:base,2,3]+=dz; LOWS.append(dz)
        for i in range(base,len(N)): out[x,i]=np.diag([1e-3,1e-3,1e-3,1])
        for b,(fw,sd,up,sz,ax,tn) in (fx(u) if fx else {}).items():
            i=N.index(b); out[x,i]=np.eye(4); out[x,i,:3,:3]=Ro.from_euler(ax,tn,degrees=True).as_matrix()*max(sz,1e-3); out[x,i,:3,3]=(sd,-fw,up)
    CL[name]=out.astype('f'); print('OB',name,'floor put right by (cm)',round(min(LOWS)*100,1),round(max(LOWS)*100,1))
def over(name,fx):
    M=CL[name]; f=len(M)
    for x in range(f):
        for b,(fw,sd,up,sz,ax,tn) in fx(x/(f-1)).items(): i=N.index(b); M[x,i]=np.eye(4); M[x,i,:3,:3]=Ro.from_euler(ax,tn,degrees=True).as_matrix()*max(sz,1e-3); M[x,i,:3,3]=(sd,-fw,up)
ram=lambda u,a,b:float(np.clip((u-a)/(b-a),0,1))
if n=='SugaRoll':
    I='Idle@0'
    clip('SlowSpin',47,[(0,I,{}),(.14,'wind',{}),(.26,'wind',dict(yaw=20)),(.40,'spin',dict(yaw=-300,fwd=.15,ease='in')),(.50,'spin',dict(yaw=-370,fwd=.2,ease='o')),(.62,'cut',dict(yaw=-360,fwd=.2)),(1,I,dict(yaw=-360))])
    clip('LeverPull',47,[(0,I,{}),(.20,'over',{}),(.32,'over',{}),(.42,'smash',dict(fwd=.12,ease='in')),(.64,'smash',dict(fwd=.12)),(1,I,{})])
    def shaken(u): return {f'Coin{i}':(.62+.20*np.sin(i*2.1)*q,.10*np.cos(i*1.7),1.25-1.2*q**2+.25*q*np.sin(i),.8*(q<.999),'x',720*q+40*i) for i in range(6) for q in[ram(u,.46+.02*i,.80+.02*i)] if 0<q<1}
    clip('BorrowMoney',55,[(0,I,{}),(.18,'dash',{}),(.40,'grab',dict(fwd=.10,ease='in')),(.48,'grab',dict(up=.03,fwd=.08)),(.54,'grab',dict(fwd=.14)),(.60,'grab',dict(up=.03,fwd=.08)),(.72,'toss',{}),(1,I,{})],shaken)
    clip('DoubleOrNothing',33,[(0,I,{}),(.20,'guard',{}),(.38,'wave',dict(ease='in')),(.50,'spin',dict(ease='o')),(.62,'spin',{}),(1,I,{})])
    clip('LuckySlip',39,[(0,I,{}),(.30,'lean',dict(ease='o')),(.55,'lean',dict(lean=-8)),(.72,'low',{}),(1,I,{})])
    clip('ReelShot',47,[(0,I,{}),(.24,'wind',{}),(.40,'throw',dict(ease='in')),(.62,'throw',{}),(1,I,{})],lambda u:{'Reel0':(.75+2.0*ram(u,.38,.62),0,1.12,.62*min(1,ram(u,.34,.40)/1)*(1-ram(u,.60,.64)),'y',900*u)} if .34<u<.64 else {})
    clip('CoinScatter',45,[(0,I,{}),(.22,'sheath',{}),(.40,'wave',dict(ease='in')),(.60,'wave',{}),(1,I,{})],lambda u:{f'Coin{i}':(.65+1.35*q+.16*q*np.sin(i*2.7),(i-4)*.10*q,1.15+(i-4)*.115*q-.25*q*q,1.15*(1-ram(u,.62,.70)),'x',900*q+50*i) for i in range(9) for q in[ram(u,.37,.64)] if .37<u<.70})
    clip('PowerBankBoost',61,[(0,I,{}),(.20,'call',{}),(.40,'call',{}),(.60,'call',dict(up=.0)),(.74,'win',{}),(.84,'win',{}),(1,I,{})],lambda u:{f'Coin{i}':(.42*np.cos(6.28*(i/6+u*2)),.42*np.sin(6.28*(i/6+u*2)),.25+1.5*ram(u,.30+.03*i,.80),.8*(1-ram(u,.74,.82)),'z',360*u*3) for i in range(6) if .30+.03*i<u<.82})
    def jack(u):
        o={}; g=1-ram(u,.62,.70)
        for i in range(3):
            q=ram(u,.24+.05*i,.40); 
            if u>.24+.05*i and g>0: o[f'Reel{i}']=(1.85+.40*(i-1)*1.55,0,3.6-(3.6-.92)*q**1.6,1.0*g,'y',SPIN+1440*(1-ram(u,.24,.44+.05*i))**2)
        q=ram(u,.52,.86)
        if 0<q<1:
            for i in range(9): o[f'Coin{i}']=(1.85+(i-4)*.36*q*1.3,.25*np.sin(i*2.),.9+2.4*q*(1+.25*np.sin(i*1.9))-3.1*q*q,2.0*(1-ram(q,.85,1)),'x',1000*q+40*i)
        return o
    clip('Jackpot777',101,[(0,I,{}),(.14,'low',{}),(.24,'win',{}),(.36,'win',{}),(.42,'smash',dict(ease='in')),(.60,'smash',{}),(.74,'star',{}),(.86,'win',{}),(1,I,{})],jack)
    clip('ChaseTheLoss',35,[(0,I,{}),(.18,'dash',{}),(.80,'dash',{}),(1,I,{})])
    clip('CashOut',25,[(0,I,{}),(.25,'back',dict(up=.10)),(.70,'back',dict(up=.06)),(1,I,{})])
elif n=='Marites':
    pop=lambda u,a,b,c,d:min(1,ram(u,a,b)*1.0)*(1-ram(u,c,d))
    over('SpreadRumor',lambda u:{'Talk1':(.55+2.1*ram(u,.42,.66),0,1.30+.05*np.sin(u*30),.25+.75*ram(u,.36,.48) if u<.66 else 1-ram(u,.66,.72),'x',6*np.sin(u*24))} if .36<u<.72 else {})
    over('TalkOfTheTown',lambda u:{f'Talk{i}':(1.75+.75*np.cos(1.57*i+.6),0,1.05+.55*np.sin(1.57*i+.6),1.25*pop(u,.18+.05*i,.30+.05*i,.50+.05*i,.55+.05*i)*(1+.5*ram(u,.46+.05*i,.55+.05*i)),'x',7*(-1)**i) for i in range(4) if .18+.05*i<u<.55+.05*i})
    def gust(u): q=ram(u,.36,.66); return {f'Suds{i}':(.75+1.5*q+.18*np.sin(i*2.3),.10*np.cos(i),1.15+(i-4)*.13*(.4+q),(.10+.05*(i%3))*(1-ram(u,.60,.70)),'x',0) for i in range(9)} if .36<u<.70 else {}
    over('FanGust',gust)
    def soap(u): q=ram(u,.34,.60); return {f'Suds{i}':(.55+(.10+.12*i)*q,.12*np.cos(i*2),max(.05,.55*(1-q)+.40*np.sin(3.14*q)*(.5+.5*np.sin(i))),(.13+.05*(i%4))*(1-ram(u,.86,.98)),'x',0) for i in range(9)} if .34<u<.98 else {}
    over('SoapSpill',soap)
    over('LaundryDay',lambda u:{f'Suds{i}':(.85+.35*np.sin(i*1.9+u*26),.2*np.cos(i*2.7),.85+.55*np.sin(i*2.6+u*19),(.09+.05*(i%3))*pop(u,.24,.34,.70,.80),'x',0) for i in range(9)} if .24<u<.8 else {})
elif n=='BoyBakal':
    over('SmokeBreak',lambda u:{f'Smoke{i}':(.30+.95*q*(.4+.09*i),.12*np.cos(i*2),1.42+.30*np.sin(i*1.8)*q+.12*q,(.12+.50*q)*(1-ram(u,.84,.97)),'x',40*i) for i in range(8) for q in[ram(u,.40+.03*i,.80)] if q>0 and u<.97})
    over('EnergySplash',lambda u:{f'Drink{i}':(.62+1.05*q*(.72+.07*(i%4)),.18*np.sin(i*2),1.12+(i-3.5)*.13*q+.18*np.sin(3.14*q)-.35*q*q,(.09+.04*(i%3))*(1-ram(u,.64,.74)),'x',0) for i in range(8) for q in[ram(u,.38,.66)] if .38<u<.74})
    def quake(u): q=ram(u,.40,.66); return {f'Smoke{i}':(.80+1.15*ram(q,.09*i,.09*i+.35),.10*np.cos(i*2),.06+.34*np.sin(3.14*ram(q,.07*i,.07*i+.5)),(.16+.20*q)*(1-ram(u,.64,.80)),'x',50*i) for i in range(8)} if .40<u<.80 else {}
    over('Groundbreaker',quake)
    def demo(u):
        o={f'Smoke{i}':(.9+(i-1)*.24*ram(u,.40,.70)*1.5,.25*np.cos(i*2),.10+.35*np.sin(3.14*ram(u,.42,.82)),(.2+.35*ram(u,.42,.7))*(1-ram(u,.74,.90)),'x',50*i) for i in range(8)} if .42<u<.90 else {}
        for i in range(4):
            q=ram(u,.34+.035*i,.46+.04*i)
            if q>0 and u<.92: o[f'Beam{i}']=(1.05+.42*i,.12*(-1)**i,3.6-(3.6-.62)*q**2,1-ram(u,.84,.92),'x',(62,108,78,120)[i]+(1-q)*60)
        return o
    over('DemolitionDay',demo)
else:
    I='MechaIdle@0'; S='MechaSweep@'
    clip('MechaTailSwing',55,[(0,I,{}),(.20,S+'.3',dict(yaw=30)),(.40,S+'.5',dict(yaw=-200,ease='in')),(.52,S+'.55',dict(yaw=-320,ease='o')),(.66,'MechaWalk@.25',dict(yaw=-360)),(1,I,dict(yaw=-360))])
    clip('MechaSignal',71,[(0,I,{}),(.12,'MechaPunch@.25',dict(yaw=28)),(.32,'MechaPunch@.25',dict(yaw=34)),(.42,'MechaPunch@.5',dict(yaw=-10,fwd=.25,ease='in')),(.60,'MechaPunch@.55',dict(yaw=-16,fwd=.25)),(1,I,{})])
    clip('MechaFreeRide',67,[(0,I,{}),(.22,'MechaBlock@.5',dict(fwd=.1)),(.40,'MechaPunch@.5',dict(fwd=.25,ease='in')),(.50,'MechaSlam@.3',dict(fwd=.2)),(.62,'MechaSlam@.4',{}),(.72,'MechaSlam@.55',dict(ease='in')),(.82,'MechaSlam@.6',{}),(1,I,{})])
    clip('MechaHorn',45,[(0,I,{}),(.18,'MechaCrouch@0',{}),(.36,'MechaVictory@.5',dict(lean=10,ease='in')),(.60,'MechaVictory@.5',dict(lean=12)),(1,I,{})])
    clip('MechaUTurn',49,[(0,I,{}),(.15,'MechaCrouch@0',dict(yaw=-30)),(.60,'MechaCrouch@0',dict(yaw=-330)),(.75,'MechaCrouch@0',dict(yaw=-360)),(1,I,dict(yaw=-360))])
    clip('MechaFullThrottle',41,[(0,I,{}),(.20,'MechaCrouch@0',dict(lean=14)),(.75,'MechaCrouch@.3',dict(lean=16)),(1,I,{})])
    clip('MechaReverse',37,[(0,I,{}),(.25,'MechaCrouch@0',dict(lean=-8)),(.70,'MechaCrouch@.2',dict(lean=-8)),(1,I,{})])
    clip('MechaCharge',73,[(0,I,{}),(.20,'MechaCrouch@0',{}),(.32,'MechaCrouch@.3',dict(up=-.03)),(.44,'MechaCrouch@0',{}),(.56,'MechaCrouch@.3',dict(up=-.03)),(.74,'MechaVictory@.5',{}),(.84,'MechaVictory@.5',{}),(1,I,{})])

R.update(names=N,par=par,rest=rest,clips=CL); pickle.dump(R,open(f'wt/{n}.pkl','wb'),4); print('OB',n,'clips now',len(CL),'bones',len(N))
