"""health bars, names and move names over a drawn fight, like the game's HUD:  python g7_hud.py rows.txt folder"""
import sys,glob; from PIL import Image,ImageDraw,ImageFont
R=[[q.split(',',9) for q in l.strip().split('|')] for l in open(sys.argv[1])]; d=sys.argv[2]; W,H=1280,720
try: B=lambda s: ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',s); B(10)
except OSError: B=lambda s: ImageFont.load_default(s)
A={'SUGA-ROLL':(255,184,51),'BOY BAKAL':(255,115,31),'MARITES':(184,107,242),'LOLA VOLTA':(64,166,255),'PROMPTITA':(38,217,204),'TOMAS TAGAY':(235,158,41),'HOARDENCIA':(184,51,61),'MAYOR CASHIANO BULSA':(219,168,51)}; say=[('',0),('',0)]; show=[100.,100.]
for i,r in enumerate(R):
    im=Image.open(f'{d}/{i:04d}.jpg').convert('RGB'); g=ImageDraw.Draw(im)
    for k,q in enumerate(r):
        hp,mt,name,mv=int(q[6]),int(q[7]),q[8],q[9]; show[k]=hp if hp>show[k] else max(hp,show[k]-.9); L=540; y=34
        def bar(x0,y,w,h,f,c,k=k): g.rectangle((x0,y,x0+w*f,y+h) if k else (x0+w*(1-f),y,x0+w,y+h),fill=c)
        x=40 if k==0 else W-40-L; g.rectangle((x-4,y-4,x+L+4,y+30),fill=(20,20,26)); bar(x,y,L,26,show[k]/100,(235,235,225)); bar(x,y,L,26,hp/100,A[name]); f=B(24)
        w=g.textlength(name,font=f); g.text((x if k==0 else x+L-w,y+36),name,font=f,fill=(245,240,225),stroke_width=2,stroke_fill=(20,20,26))
        x=40 if k==0 else W-40-300; g.rectangle((x-3,H-43,x+303,H-24),fill=(20,20,26)); g.rectangle((x,H-40,x+3*mt,H-27) if k==0 else (x+300-3*mt,H-40,x+300,H-27),fill=(255,205,70) if mt>=100 else (90,170,235))
        if mv: say[k]=(mv,36)
        if say[k][1]>0: f=B(30); t=say[k][0]; w=g.textlength(t,font=f); g.text((40 if k==0 else W-40-w,H-88),t,font=f,fill=(255,250,235),stroke_width=3,stroke_fill=(20,20,26)); say[k]=(t,say[k][1]-1)
    im.save(f'{d}/h{i:04d}.jpg',quality=93)
