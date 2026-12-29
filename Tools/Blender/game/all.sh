# every clip of one fighter at its middle, one sheet:  zsh all.sh Name [skip regex]
cd "${0:A:h}"; n=$1; rm -f prev/${n}_z_*.png; c=(${(f)"$(${PY:-python3} -c "
import pickle; k=pickle.load(open('wt/$n.pkl','rb'))['clips']
for x in sorted(k):
    if x!='TurnPoses': print(x+':.42:-60')")"}); /Applications/Blender.app/Contents/MacOS/Blender -b out/${n}_GAME.blend -P g4_see.py -- $n z 300 $c </dev/null 2>&1 | grep "Error\|line "; ${PY:-python3} - $n $c <<'P'
import sys; from PIL import Image,ImageDraw
n=sys.argv[1]; c=sys.argv[2:]; k=8; s=Image.new('RGB',(k*300,-(-len(c)//k)*300))
for i,x in enumerate(c): a=Image.open(f'prev/{n}_z_{i:02d}.png').convert('RGB'); ImageDraw.Draw(a).text((6,5),x.split(':')[0],fill=(255,255,120)); s.paste(a,(i%k*300,i//k*300))
s.save(f'prev/ALL_{n}.png')
P
