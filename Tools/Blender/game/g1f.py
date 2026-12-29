"""fill every place the bake missed (left magenta) from its nearest painted neighbour; pack metal and smoothness"""
import sys,glob,os,numpy as np; from PIL import Image; from scipy.ndimage import distance_transform_edt as edt
d=sys.argv[1]
def fill(f):
    a=np.asarray(Image.open(f).convert('RGB')).astype(int); bad=(a[...,0]>250)&(a[...,1]<5)&(a[...,2]>250); 
    if bad.any(): i=edt(bad,return_distances=False,return_indices=True); a=a[i[0],i[1]]
    return a.astype('u1'),bad.mean()
for f in sorted(glob.glob(d+'/T_*.png')):
    b=os.path.basename(f)[2:-4]
    if b.split('_')[-1] in('M','R','Mask'): continue
    a,q=fill(f); Image.fromarray(a).save(f)
    if not b.endswith('_N'):
        m,_=fill(f'{d}/T_{b}_M.png'); r,_=fill(f'{d}/T_{b}_R.png'); Image.fromarray(np.dstack([(m[...,0]*.45).astype('u1'),np.zeros_like(m[...,0]),np.zeros_like(m[...,0]),np.clip((255-r[...,0].astype(int))*.8,0,255).astype('u1')]),'RGBA').save(f'{d}/T_{b}_Mask.png')
    print('OB',b,'empty share',round(float(q),2))
