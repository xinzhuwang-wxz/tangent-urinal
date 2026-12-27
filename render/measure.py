"""Blender: extract frame-by-frame diagnostics of the reconstructed FLIP surface."""
import bpy,numpy as np,sys,csv
from pathlib import Path
s=bpy.context.scene;obj=s.objects['Liquid']
out=Path(sys.argv[-1])
with out.open('w',newline='') as fh:
    w=csv.writer(fh,lineterminator='\n')
    w.writerow(['frame','faces','min_z','max_z','core_top','surface_volume','relative_to_f1'])
    for i in range(1,61):
        s.frame_set(i)
        ob=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m=ob.data
        xx=np.empty(len(m.vertices)*3,'f')
        m.vertices.foreach_get('co',xx)
        mx=np.array(ob.matrix_world)
        v=np.einsum("ij,kj->ik",xx.reshape(-1,3),mx[:3,:3])+mx[:3,3]
        assert np.isfinite(v).all()
        ff=np.empty(len(m.polygons)*3,'i')
        m.polygons.foreach_get('vertices',ff)
        t=v[ff.reshape(-1,3)]
        volume=abs(np.sum(t[:,0]*np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])))/6
        if i==1:v0=volume
        a=v[(np.abs(v[:,0])<2.45)&(np.abs(v[:,1])<1.42)]
        w.writerow([i,len(t),v[:,2].min(),v[:,2].max(),a[:,2].max(),volume,volume/v0])
