"""the rules' numbers for every extra move. Reach, height and moment of the hit are measured on the animated model itself; damage is the design sheet's times ten.  python g5_moves.py -> Core/FighterMoves.cs, moves.json"""
import pickle,json,numpy as np
S,G,P,D,B,H='Strike Grab Parry Dodge Boost Dash'.split()
# slot: (clip, name, kind, damage, extra numbers)
T={
'SugaRoll':(1.0,dict(ForwardHeavy=('SlowSpin','Slow Spin',S,160,{}),CrouchHeavy=('LeverPull','Lever Pull',S,180,dict(Level='Overhead')),Grab=('BorrowMoney','Borrow Money',G,70,dict(MeterSteal=20)),Parry=('DoubleOrNothing','Double or Nothing',P,0,{}),Dodge=('LuckySlip','Lucky Slip',D,0,{}),SkillForward=('ReelShot','Reel Shot',S,120,dict(fly=1)),SkillBack=('PowerBankBoost','Power Bank Boost',B,0,dict(SelfMeter=35)),SkillDown=('CoinScatter','Coin Scatter',S,100,dict(fly=1)),Super2=('Jackpot777','Jackpot 777',S,350,{}),Dash=('ChaseTheLoss','Chase the Loss',H,0,{}),BackDash=('CashOut','Cash Out',H,0,{}))),
'BoyBakal':(1.12,dict(ForwardLight=('SteelSwing','Steel Swing',S,100,{}),ForwardHeavy=('LateShift','Late Shift',S,180,{}),Grab=('SiteEviction','Site Eviction',G,100,{}),Parry=('HardHatParry','Hard Hat Parry',P,0,{}),Dodge=('DuckAndRoll','Duck and Roll',D,0,dict(Lunge=45)),SkillForward=('PipeToss','Pipe Toss',S,140,dict(fly=1)),SkillBack=('SmokeBreak','Smoke Break',B,0,dict(ShieldSteps=150)),SkillDown=('EnergySplash','Energy Splash',S,80,dict(fly=1)),Super2=('Overtime','Overtime',B,0,dict(PowerSteps=420,PowerPercent=30)),Dash=('Bulldoze','Bulldoze',H,0,{}),BackDash=('BackOff','Back Off',H,0,{}))),
'Marites':(.95,dict(ForwardLight=('TowelWhip','Towel Whip',S,70,{}),ForwardHeavy=('WaitTheresMore',"Wait, There's More!",S,150,{}),Grab=('EarPinch','Ear Pinch',G,80,{}),Parry=('TalkToTheFan','Talk to the Fan',P,0,{}),Dodge=('WhoMe','Who, Me?',D,0,{}),SkillForward=('SpreadRumor','Spread Rumor',S,60,dict(fly=1,LockFoe=120)),SkillBack=('Eavesdrop','Eavesdrop',B,0,dict(SelfMeter=35)),SkillDown=('FanGust','Fan Gust',S,80,dict(fly=1,Knockback=200)),Super2=('TalkOfTheTown','Talk of the Town',S,280,dict(LockFoe=180)),Dash=('RushToTheScene','Rush to the Scene',H,0,{}),BackDash=('NotMyBusiness','Not My Business',H,0,{}))),
'LolaVolta':(1.25,dict(ForwardLight=('MechaTailSwing','Tail Swing',S,90,{}),ForwardHeavy=('MechaSignal','Left Signal, Right Turn',S,160,{}),Grab=('MechaFreeRide','Free Ride',G,90,{}),Parry=('MechaHorn','Horn Blast',P,0,{}),Dodge=('MechaUTurn','Sudden U-Turn',D,0,{}),SkillBack=('MechaCharge','Quick Charge',B,0,dict(SelfMeter=25,PowerSteps=180,PowerPercent=25)),Dash=('MechaFullThrottle','Full Throttle',H,0,{}),BackDash=('MechaReverse','Reverse',H,0,{}))),
'Promptita':(1.0,dict(ForwardLight=('SleeveSlash','Sleeve Slash',S,80,{}),ForwardHeavy=('Loading','Loading...',S,150,{}),Grab=('ForcedSelfie','Forced Selfie',G,70,{}),Parry=('AccessDenied','Access Denied',P,0,{}),Dodge=('GlitchOut','Glitch Out',D,0,{}),SkillForward=('WingedCat','Winged Cat',S,120,dict(fly=1)),SkillBack=('GoldenWall','Golden Wall',B,0,dict(ShieldSteps=180)),SkillDown=('CopyPaste','Copy-Paste',S,80,{}),Super2=('Duplicate','Duplicate',B,0,dict(PowerSteps=360,PowerPercent=50)),Dash=('FastForward','Fast Forward',H,0,{}),BackDash=('Backspace','Backspace',H,0,{}))),
'TomasTagay':(1.15,dict(ForwardLight=('ChairSwing','Chair Swing',S,90,{}),ForwardHeavy=('FakeNap','Fake Nap',S,170,{}),CrouchHeavy=('DrinkingBuddy','Drinking Buddy',G,150,dict(Cooldown=270)),Grab=('ComeHere','Come Here',G,100,{}),Parry=('TowelSnap','Towel Snap',P,0,{}),Dodge=('DrunkenSway','Drunken Sway',D,0,{}),SkillForward=('FlyingChair','Flying Chair',S,130,dict(fly=1)),SkillBack=('BottomsUp','Bottoms Up',B,0,dict(SelfHeal=50,PowerSteps=180,PowerPercent=20)),SkillDown=('BeerSpray','Beer Spray',S,80,{}),Super2=('LastRound','Last Round',G,420,dict(Lunge=25)),Dash=('ChairSlide','Chair Slide',H,0,{}),BackDash=('NotToday','Not Today',H,0,{}))),
'Hoardencia':(1.0,dict(ForwardLight=('BagSwing','Bag Swing',S,90,{}),ForwardHeavy=('CheckLabel','Checking the Label',S,150,{}),CrouchHeavy=('CartShove','Cart Shove',S,130,dict(fly=1,Cooldown=270,Knockback=160)),Grab=('ThatsMine',"That's Mine!",G,70,{}),Parry=('MembersOnly','Members Only',P,0,{}),Dodge=('AisleDodge','Aisle Dodge',D,0,{}),SkillForward=('BundtBomb','Bundt Bomb',S,110,dict(fly=1,Level='Overhead')),SkillBack=('FreeTaste','Free Taste',B,0,dict(SelfHeal=60)),SkillDown=('ChocoRoller','Choco Roller',S,60,dict(fly=1,Level='Low')),Super2=('PanicBuying','Panic Buying',S,320,{}),Dash=('DoorsOpen','Doors Open',H,0,{}),BackDash=('WrongAisle','Wrong Aisle',H,0,{}))),
'MayorCashiano':(1.15,dict(ForwardLight=('BriefcaseSwing','Briefcase Swing',S,90,{}),ForwardHeavy=('UnderReview','Under Review',S,160,{}),CrouchHeavy=('RibbonCutting','Ribbon Cutting',S,120,dict(Cooldown=270)),Grab=('Shakedown','Shakedown',G,80,dict(MeterSteal=20)),Parry=('RequestDenied','Request Denied',P,0,{}),Dodge=('NoComment','No Comment',D,0,{}),SkillForward=('RedTape','Red Tape',S,80,dict(fly=1,LockFoe=90)),SkillBack=('Bodyguard','Bodyguard',B,0,dict(ShieldSteps=180)),SkillDown=('Bribe','Bribe',S,50,dict(fly=1,MeterSteal=20)),Super2=('NewOrdinance','New Ordinance',B,0,dict(LockFoe=420)),Dash=('Motorcade','Motorcade',H,0,{}),BackDash=('OfficialLeave','Official Leave',H,0,{})))}
# start-up, active, recovery, hit stun, block stun, hit stop, push, meter gained, cooldown, cost
BASE=dict(ForwardLight=(11,4,16,20,13,6,70,10,0,0),ForwardHeavy=(28,5,24,30,18,11,110,16,0,0),CrouchHeavy=(22,5,26,30,18,11,95,16,0,0),Grab=(7,3,26,44,1,12,170,12,0,0),Parry=(3,12,22,48,1,12,60,15,90,0),Dodge=(2,20,10,1,1,1,0,0,120,0),SkillForward=(17,22,20,24,14,7,85,6,270,0),SkillBack=(26,10,22,1,1,1,0,0,360,0),SkillDown=(15,14,20,24,14,7,90,6,270,0),Super2=(34,14,40,44,24,16,140,0,0,100),Dash=(4,14,6,1,1,1,0,0,30,0),BackDash=(3,12,7,1,1,1,0,0,40,0))
WHEN={'TalkOfTheTown':(.46,.70,2.75),'Jackpot777':(.40,.62,2.75)}   # the moment and reach where the picture says so, not the farthest speck
def curve(R,M):
    if 'smp' not in R:
        V=[];W=[]
        for q,own in [(q,0) for q in R['parts'].values()]+[(q,1) for q in R['keep'].values()]: v=np.asarray(q['v']); k=np.arange(0,len(v),max(1,len(v)//(900 if own else 90))); V.append(v[k]); W.append(np.asarray(q['w'])[k])
        V=np.concatenate(V); W=np.concatenate(W); R['smp']=(np.c_[V,np.ones(len(V))],W,np.linalg.inv(R['rest']))
    h,W,inv=R['smp']; far=[]; P_=[]
    for m in M: X=m.astype(float)@inv; p=np.einsum('ib,bj k,ik->ij'.replace(' ',''),W,X[:,:3],h); p=p[np.abs(np.linalg.det(X[:,:3,:3]))[W.argmax(1)]>1e-5]; far.append(np.sort(-p[:,1])[-3]); P_.append(p)
    return np.array(far),P_
out=["namespace Revolusyon.Core","{","    /// <summary>","    /// Every named move beyond the five basic ones. Damage is the design sheet's number times ten.","    /// Reach, height and the moment of the hit were measured on the animated models by Tools/Blender/game/g5_moves.py, so what you see is what can hit.","    /// </summary>","    public static class FighterMoves","    {"]; J={}
def one(n):
    slow,ms=T[n]; out=[]; J={}
    R=pickle.load(open(f'wt/{n}.pkl','rb')); out.append(f"        public static SlotMove[] {n}() => new[]\n        {{"); J[n]={}; print('##',n)
    for slot,(clip,name,kind,dmg,x) in ms.items():
        x=dict(x); fly=x.pop('fly',0); su,ac,re,hs,bs,hp,kb,mg,cd,cost=BASE[slot]; M=R['clips'][clip]; su,re=[int(round(v*(slow if slot not in('Parry','Dodge') else 1))) for v in(su,re)]; q=dict(Name=name,Clip=clip)
        if kind!=S: q['Kind']='MoveKind.'+kind
        if 'Level' in x: q['Level']='HitLevel.'+x.pop('Level')
        a,b=.40,.60
        if kind in(S,G):
            far,Pp=curve(R,M); f=len(M)-1; lo,hi=int((.33 if fly else .15)*f),int(.80*f); seg=far[lo:hi+1]; base=np.median(np.r_[far[:3],far[-3:]]); pk=seg.max()
            if fly: i0=lo+int(np.argmax(seg>base+.18*(pk-base))); i1=lo+int(seg.argmax())
            elif kind==G: i0,i1=int(.38*f),int(.46*f)
            else:
                k=seg>=base+.72*(pk-base); i0=lo+int(np.argmax(k)); j=i0-lo
                while j+1<len(k) and k[j+1]: j+=1
                i1=min(lo+j,i0+int(.2*f))
            i1=max(i1,i0+2); a,b=i0/f,i1/f; 
            if fly: r0,r1=far[i0],far[i1]; w=.55; q.update(BoxForward=int(max(.1,r0-w)*100)*10,BoxWidth=int(w*100)*10); q['BoxTravel']=int((r1-r0)*1000/max(1,ac-1)+.5); at=[(i0,r0),(i1,r1)]
            else: r=max(far[i0:i1+1].max(),.72 if kind==G else .6); q.update(BoxForward=100 if r<1 else 200); q['BoxWidth']=int(r*100)*10-q['BoxForward']; at=[(i,far[i]) for i in(i0,(i0+i1)//2,i1)]
            z=np.concatenate([Pp[i][-Pp[i][:,1]>fr-.45][:,2] for i,fr in at]); z0,z1=np.percentile(z,[4,96])
            if kind==G: z0,z1=.3,1.6
            if clip in WHEN: a,b,r=WHEN[clip]; q.update(BoxForward=300,BoxWidth=int(r*1000)-300); z0,z1=.2,1.7
            if slot in('ForwardHeavy','CrouchHeavy') and not fly and kind==S: z0=min(z0,.6)
            z1=max(z1,z0+.35); z0=min(z0,1.15)
            if x.get('SelfHeal') is None and q.get('Level')=='HitLevel.Low': z0,z1=0,.4
            q.update(BoxBottom=int(max(0,z0)*100)*10,BoxHeight=int((z1-max(0,z0))*100)*10)
        elif kind==P: a,b=.30,.62
        elif kind in(D,H): a,b=.18,.75
        q.update(Startup=su,Active=ac,Recovery=re)
        if kind in(S,G): q.update(Damage=dmg,ChipDamage=0 if kind==G else dmg//10,Hitstun=hs,Blockstun=bs,HitStop=hp,Knockback=kb,MeterGain=mg)
        elif kind==P: q.update(Damage=0,ChipDamage=0,Hitstun=hs,HitStop=hp,Knockback=kb,MeterGain=mg)
        else: q.update(Damage=0,ChipDamage=0,MeterGain=0)
        if kind==D: q.update(SafeFrom=1,SafeSteps=22)
        if kind==H: q['Lunge']={'Dash':105,'BackDash':-85}[slot] if slow<1.2 else {'Dash':90,'BackDash':-70}[slot]; slot=='BackDash' and q.update(SafeFrom=1,SafeSteps=7)
        if slot=='ForwardLight': q['Lunge']=10
        if slot=='ForwardHeavy': q['Lunge']=12
        if cd: q['Cooldown']=cd
        if cost: q['MeterCost']=cost
        q.update(x); q['StrikeFrom'],q['StrikeTo']=int(round(a*100)),int(round(b*100)); J[n][slot]=dict(kind=kind,**{k:v for k,v in q.items() if k!='Kind'})
        s=', '.join(f'{k} = '+(json.dumps(v) if k in('Name','Clip') else str(v)) for k,v in q.items()); out.append(f"            new SlotMove(MoveSlot.{slot}, new MoveData {{ {s} }}),"); print(f"{slot:13}{clip:16}{q['StrikeFrom']}-{q['StrikeTo']}% reach {q.get('BoxForward',0)+q.get('BoxWidth',0)} +{q.get('BoxTravel',0)*(ac-1)} z {q.get('BoxBottom','')}+{q.get('BoxHeight','')}")
    out.append("        };\n")
    return out,J
from multiprocessing import get_context
if __name__=='__main__':
    with get_context('fork').Pool(4) as pool:
        for o,j in pool.imap(one,T): out+=o; J.update(j)
    out[-1]="        };"; out+=["    }","}"]; open('FighterMoves.cs','w').write('\n'.join(out)+'\n'); json.dump(J,open('moves.json','w'),indent=1)
