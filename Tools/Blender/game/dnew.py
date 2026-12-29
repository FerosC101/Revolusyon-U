"""sculpt -> npz of evaluated visible meshes (positions, triangles)"""
import bpy,sys,numpy as np,pickle
D=bpy.data; dg=bpy.context.evaluated_depsgraph_get(); r={}
for o in D.objects:
    if o.type!='MESH' or o.hide_render: continue
    e=o.evaluated_get(dg).to_mesh(); W=np.array(o.matrix_world); v=np.empty(len(e.vertices)*3); e.vertices.foreach_get('co',v); e.calc_loop_triangles(); t=np.empty(len(e.loop_triangles)*3,int); e.loop_triangles.foreach_get('vertices',t); mi=np.empty(len(e.loop_triangles),int); e.loop_triangles.foreach_get('material_index',mi)
    r[o.name]=dict(v=(v.reshape(-1,3)@W[:3,:3].T+W[:3,3]).astype('f'),t=t.reshape(-1,3).astype(np.int32),mi=mi.astype('b'),mat=[m.name if m else '' for m in o.data.materials],col=[c.name for c in o.users_collection])
pickle.dump(r,open(sys.argv[-1],'wb'),4)
