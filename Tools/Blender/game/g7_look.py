"""a copy of a game model with its preview materials, to put two of them in one picture:  blender -b out/Name_GAME.blend -P g7_look.py -- Name"""
import bpy,sys,os
n=sys.argv[sys.argv.index('--')+1]; H=os.path.dirname(os.path.abspath(__file__)); sys.argv=[sys.argv[0],'--',n,'x','8']
exec(open(H+'/g4_see.py').read().split("a=ARGS; n,tag")[0])
for o in list(D.objects):
    if o.type in('LIGHT','CAMERA'): D.objects.remove(o)
[i.pack() for i in D.images if i.filepath and False]
bpy.ops.wm.save_as_mainfile(filepath=f'{H}/out/{n}_LOOK.blend',relative_remap=False); print('OB',n)
