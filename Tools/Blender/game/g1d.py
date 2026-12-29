import bpy,sys,pickle,numpy as np
r={}
for o in bpy.data.objects:
    if o.type!='MESH': continue
    m=o.data; v=np.empty(len(m.vertices)*3,'f'); m.vertices.foreach_get('co',v); m.calc_loop_triangles(); t=np.empty(len(m.loop_triangles)*3,np.int32); m.loop_triangles.foreach_get('vertices',t); r[o.name]=dict(v=v.reshape(-1,3).astype(float),t=t.reshape(-1,3))
pickle.dump(r,open(sys.argv[-1],'wb'),4)
