import sys,glob; from PIL import Image
f=sorted(glob.glob(f'prev/{sys.argv[1]}_{sys.argv[2]}_[0-9][0-9].png')); c=int(sys.argv[3]); i=[Image.open(x).convert('RGB') for x in f]; w=i[0].width; s=Image.new('RGB',(c*w,-(-len(i)//c)*w)); [s.paste(x,(k%c*w,k//c*w)) for k,x in enumerate(i)]; s.save(sys.argv[4] if len(sys.argv)>4 else 'm.png')
