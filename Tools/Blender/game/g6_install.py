"""puts the game models and their paintings into the Unity project:  python g6_install.py <folder with the first paintings>"""
import sys,os,re,shutil; from PIL import Image
OLD=sys.argv[1]; A=os.path.dirname(os.path.abspath(__file__))+'/../../../Assets/Revolusyon/Art'; src=open(A+'/../Editor/ProjectBuilder.cs').read()
for n,paints in re.findall(r'Folder = "(\w+)".*?Paints = "([^"]*)"',src,re.S):
    d=f'{A}/{n}/Textures'; want={}
    shutil.copyfile(f'out/{n}.fbx',f'{A}/{n}/{n}.fbx')
    for p in paints.split():
        t='T_Screen' if p=='PhoneScreen' else 'T_'+p
        if p.startswith('Old') or p=='PhoneScreen' or (p=='Glow' and not os.path.exists(f'tex/{n}/T_Glow.png')): want[t+'.png']=f"{OLD}/{n}/Textures/{t.replace('Old','')}.png"
        elif p=='Glass': want[t+'.png']=None
        else:
            want[t+'.png']=f'tex/{n}/{t}.png'
            if p!='Glow': want[t+'_N.png']=f'tex/{n}/{t}_N.png'; want[t+'_Mask.png']=f'tex/{n}/{t}_Mask.png'
    for k,s in want.items():
        if s: shutil.copyfile(s,f'{d}/{k}')
        else: Image.new('RGBA',(16,16),(228,238,246,56)).save(f'{d}/{k}')
    left=[f for f in os.listdir(d) if f.endswith('.png') and f not in want]
    for f in left: os.remove(f'{d}/{f}')                       # first paintings no material uses any more; kept in OLD
    print(n,len(want),'paintings, no longer used:',left,round(sum(os.path.getsize(f'{d}/{f}') for f in os.listdir(d))/1e6),'MB')
