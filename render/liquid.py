"""Optional 3-D FLIP cross-check. Blender 4.5 background task. Dimensionless, gravity off."""
import bpy,math,sys,os
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
work=Path(args[0]).resolve()
angle,res,frames=map(int,args[1:4])
work.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.frame_start=1;s.frame_end=frames;s.render.fps=60
s.gravity=(0,0,0)
def box(name,center,sizes):
    bpy.ops.mesh.primitive_cube_add(size=1,location=center)
    obj=bpy.context.object;obj.name=name;obj.dimensions=sizes
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return obj
def fluid(obj,kind):
    m=obj.modifiers.new('FLIP','FLUID')
    m.fluid_type=kind
    bpy.context.view_layer.update()
    return m
def flow(obj,velocity):
    m=fluid(obj,'FLOW')
    f=m.flow_settings
    f.flow_type='LIQUID';f.flow_behavior='GEOMETRY'
    f.surface_distance=0.0
    f.use_initial_velocity=True
    f.velocity_coord=velocity
    obj.hide_render=True
domain=box('Liquid',(.0,.0,1.9),(6.8,4.2,3.8))
md=fluid(domain,'DOMAIN')
d=md.domain_settings
d.domain_type='LIQUID'
bpy.context.view_layer.update()
d.resolution_max=res
d.cache_type='MODULAR'
d.cache_directory=str(work/'cache')
d.cache_frame_start=1;d.cache_frame_end=frames
d.use_mesh=True;d.mesh_scale=2
d.mesh_particle_radius=1.65
d.mesh_smoothen_pos=2;d.mesh_smoothen_neg=2
d.flip_ratio=.95
d.timesteps_min=2;d.timesteps_max=8
d.use_adaptive_timesteps=True
d.time_scale=1.75
d.simulation_method='FLIP'
d.particle_randomness=.08
d.surface_tension=0.
d.use_diffusion=False
d.cache_data_format='UNI'
flow(box('Film',(0,0,.145),(6.82,4.22,.31)),(0,0,0))
a=math.radians(angle)
for i in range(3):
    rr=.32
    r=.50+.84*i
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=20,radius=rr,
        location=(-1.08-r*math.cos(a),0,.30+rr+r*math.sin(a)))
    drop=bpy.context.object;drop.name='Drop%d'%i
    flow(drop,(3*math.cos(a),0,-3*math.sin(a)))
bpy.ops.object.select_all(action='DESELECT')
domain.select_set(True)
bpy.context.view_layer.objects.active=domain
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(work/'case.blend'))
print('DATA',bpy.ops.fluid.bake_data(),flush=True)
print('MESH',bpy.ops.fluid.bake_mesh(),flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(work/'case.blend'))
for i in range(1,frames+1):
    s.frame_set(i)
    obj=domain.evaluated_get(bpy.context.evaluated_depsgraph_get())
    if len(obj.data.vertices)>0:
        pts=[obj.matrix_world@v.co for v in obj.data.vertices]
        print('check',i,len(pts),max(v.z for v in pts))
