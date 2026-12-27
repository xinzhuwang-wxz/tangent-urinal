"""Cycles render from simulation meshes, no downloaded models or textures.
blender -b -t 6 --python-exit-code 1 -P render/studio.py -- <out-dir> hero 1280 24
"""
import bpy,sys,math,os,json
from pathlib import Path
from mathutils import Vector
from math import pi
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
from arc import ARC as FINAL,BOX
from arc import ARC,MATCH
from shape import mesh
from assembly import parts
from body import person,Pose
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]).resolve()
out.mkdir(exist_ok=True,parents=True)
mode=args[1];width=int(args[2]);samples=int(args[3])
arc_mode=mode.startswith('arc-')
if mode=="slice":FINAL=MATCH
if arc_mode:
    FINAL=ARC
    mode=mode[4:]
if mode!='liquid':bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
if os.environ.get("TANGENT_METAL"):
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='METAL'
    for device in prefs.get_devices_for_type('METAL'):device.use=device.type=='METAL'
    s.cycles.device='GPU'
s.cycles.samples=samples
s.cycles.use_denoising=True
s.cycles.max_bounces=9;s.cycles.glossy_bounces=4;s.cycles.transmission_bounces=7
s.cycles.diffuse_bounces=2;s.cycles.sample_clamp_indirect=6
s.render.resolution_x=width;s.render.resolution_y=round(width*.8)
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Skylight')
s.world.use_nodes=True
world=s.world.node_tree.nodes.get('Background')
world.inputs[0].default_value=(.74,.81,.86,1)
world.inputs[1].default_value=.34
def material(name,col,rough=.5,metal=0,surface=0,scale=100):
    m=bpy.data.materials.new(name);m.use_nodes=True
    nodes=m.node_tree.nodes;links=m.node_tree.links
    b=nodes.get('Principled BSDF')
    for key,val in [('Base Color',(*col,1)),('Metallic',metal),('Roughness',rough)]:b.inputs[key].default_value=val
    if surface:
        coord=nodes.new('ShaderNodeTexCoord')
        noise=nodes.new('ShaderNodeTexNoise')
        bump=nodes.new('ShaderNodeBump')
        noise.inputs['Scale'].default_value=scale
        noise.inputs['Detail'].default_value=3
        bump.inputs['Strength'].default_value=.24
        bump.inputs['Distance'].default_value=surface
        links.new(coord.outputs['Object'],noise.inputs['Vector'])
        links.new(noise.outputs['Fac'],bump.inputs['Height'])
        links.new(bump.outputs['Normal'],b.inputs['Normal'])
    return m
def plastic(n,c,r=.28):
    m=material(n,c,r)
    b=m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Coat Weight'].default_value=.35
    b.inputs['Coat Roughness'].default_value=.13
    return m
glaze=plastic('Ivory glaze',(.84,.88,.863),.16)
steel=material('Brushed stainless',(.68,.73,.72),.235,.97)
rubber=material('Elastomer',(.025,.035,.036),.65)
pipe=material('Satin tube',(.41,.48,.5),.26,.81)
matmap={'steel':steel,'rubber':rubber,'pipe':pipe,'polymer':material('Spacer',(.15,.18,.18))}
water=material('Blue tracer',(.19,.73,.91),.085)
wbs=water.node_tree.nodes.get('Principled BSDF')
wbs.inputs['Transmission Weight'].default_value=.76
wbs.inputs['IOR'].default_value=1.333
def meshob(name,v,f,mat,smooth=False,edge=0):
    me=bpy.data.meshes.new(name)
    me.from_pydata((np.asarray(v)*.001).tolist(),[],np.asarray(f).tolist())
    me.update()
    obj=bpy.data.objects.new(name,me);s.collection.objects.link(obj)
    me.materials.append(mat)
    if smooth:
        me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=bool))
        m=obj.modifiers.new('Area compensated normals','WEIGHTED_NORMAL')
        m.mode='CORNER_ANGLE';m.weight=50
    if edge:
        m=obj.modifiers.new('Visual edge break','BEVEL')
        m.width=edge/1000;m.segments=3;m.limit_method='ANGLE';m.harden_normals=True
        obj.modifiers.new('Face normals','WEIGHTED_NORMAL')
    return obj
def cube(name,pos,size,mat,bevel=.001):
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos)
    obj=bpy.context.object;obj.name=name;obj.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    obj.data.materials.append(mat)
    if bevel:
        m=obj.modifiers.new('Edge','BEVEL');m.width=bevel;m.segments=3;m.harden_normals=True
        obj.modifiers.new('Normals','WEIGHTED_NORMAL')
    return obj
def light(name,pos,target,power,side,side2,color=(1.,1.,1.)):
    l=bpy.data.lights.new(name,'AREA');l.energy=power;l.shape='RECTANGLE';l.size=side;l.size_y=side2;l.color=color
    ob=bpy.data.objects.new(name,l);s.collection.objects.link(ob);ob.location=pos
    ob.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return ob
def camera(pos,at,lens=52,ortho=None):
    cd=bpy.data.cameras.new('Camera')
    ob=bpy.data.objects.new('Camera',cd);s.collection.objects.link(ob);s.camera=ob;ob.location=pos
    ob.rotation_euler=(Vector(at)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    cd.lens=lens
    if ortho:cd.type='ORTHO';cd.ortho_scale=ortho
    return ob
def studio():
    grout=material('Cement joints',(.22,.27,.26),.75,0,.0005,60)
    tilem=[material('Celadon '+str(j),(.043+x,.135+x,.133+x),.29,0,.0018,8) for j,x in enumerate([-.009,.012,0,.005,-.015])]
    cube('Backing',(0,.484,1.6),(7,.03,3.2),grout,0)
    for i in range(-10,11):
        for j in range(6):
            cube('Wall tile',(i*.198,.466,j*.397+.1985),(.196,.012,.395),tilem[(i*97+j*73+i*j)%5],.0014)
    floor=material('Limestone',(.46,.457,.42),.47,0,.0014,160)
    cube('Floor backing',(0,-1.5,-.026),(7,5,.03),grout,0)
    for i in range(-4,5):
        for j in range(6):
            cube('Floor slab',(i*.598,.161-j*.598,-.007),(.596,.596,.014),floor,.0009)
    cube('Shadow reveal',(0,.45,.026),(7,.021,.052),pipe,.001)
    light('Softbox',(-.86,-.86,2.32),(0,.0,.52),58,1.1,1.18,(1,.91,.8))
    light('Tall window',(.99,-.65,1.49),(0,.12,.7),45,.49,1.53,(.79,.92,1))
    light('Strip',(-.15,.18,2.17),(0,.19,.6),30,1.68,.12)
    cube('Dark bounce',(-1.9,0,1.3),(.05,2.8,2.6),rubber,0)
def add_product(spread=False,ref=1):
    v,f,t=mesh(FINAL,ref)
    basin=meshob('A · Tangent',v,f,glaze,True)
    for code,kind,desc,v,f in parts():
        delta=np.zeros(3)
        if spread:
            if code[0]=='B':delta=[0,510,0]
            if code[0]=='C':delta=[0,0,-210 if code not in ('C1','C2') else (-65 if code=='C1' else -125)]
            if code[0]=='D':delta=[0,0,240]
        meshob(code+' '+desc,v+delta,f,matmap[kind],False,.45 if code[0]!='C' else 0)
    return basin
def render(name):
    s.render.filepath=str(out/(('arc-' if arc_mode else '')+name+'.png'))
    bpy.ops.render.render(write_still=True)
if mode=='hero':
    studio()
    add_product(False,2)
    s.render.resolution_y=round(width*1.03)
    camera((.86,-1.71,1.79),(0,.14,.640),58)
    render(mode)
if mode=='explode':
    s.render.film_transparent=True
    s.render.image_settings.color_mode='RGBA'
    add_product(True,2)
    light('Top',(-.6,-.4,2.4),(0,.0,.6),65,1.2,1.1,(1,.9,.75))
    light('Window',(1.56,-.57,1.44),(0,.3,.7),55,.5,1.55)
    light('Rear',(-.15,1.5,1.35),(0,.42,.6),60,1.65,.12)
    camera((2.5,-1.2,1.74),(0,.36,.63),ortho=2.16)
    render(mode)
if mode=='liquid':
    for obj in s.objects:
        if obj.name=='Liquid':
            obj.data.materials.clear();obj.data.materials.append(water)
        else:obj.hide_render=True
    floor=plastic('Test coupon',(.67,.78,.78))
    cube('Panel',(0.,0.,-.12),(30.,20.,.3),floor,.01)
    light('Top',(-2.,-3.,6.),(0,0,0),620,4,2)
    light('Kick',(1.,2.,4.),(0,0,0),410,4,.6)
    light('Edge',(-3.,0.,1.6),(0,0,.3),125,.3,2)
    cube('Dark field',(0,4,3),(20,.1,6),rubber,0)
    camera((1.,-8.,3.4),(-.05,.0,.7),ortho=5.65)
    s.render.resolution_y=round(width*.55)
    s.render.use_persistent_data=True
    for i in range(*map(int,args[4:7])):
        s.frame_set(i);render('fluid%03d'%i)


def tube(name,pts,radius,material):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.resolution_u=1
    data.bevel_depth=radius;data.bevel_resolution=3
    path=data.splines.new('POLY');path.points.add(len(pts)-1)
    for p,x in zip(path.points,pts):p.co=(*x,1)
    ob=bpy.data.objects.new(name,data);s.collection.objects.link(ob);data.materials.append(material)
    return ob
def actor(po):
    v,f,t=person(po)
    knit=material('Dark teal knit',(.047,.19,.18),.69,0,.00087,422)
    pants=material('Navy twill',(.037,.064,.096),.76,0,.00048,520)
    sole=material('Sole',(.75,.75,.70),.52)
    skin=material('Mannequin',(.54,.51,.44),.52)
    shoe=material('Shoe fabric',(.054,.066,.058),.53,0,.00085,420)
    mats=[shoe,pants,pants,knit,skin,skin,sole]
    ob=meshob('Clothed surrogate',v,f,shoe,True)
    for m in mats[1:]:ob.data.materials.append(m)
    indices=np.where((t==10)&(np.mean(v[f,2],axis=1)<21*po.z/864),6,t-10)
    ob.data.polygons.foreach_set('material_index',indices.astype('i4'))
    return ob
def pathpoints(case):
    # Each coated specimen is static. Reconstruct the parabola from saved endpoints and flight time.
    start=np.array(case['start'][:3])*.001
    pts=[]
    for row in case['contacts']:
        end=np.array(row[2:5])*.001;t=row[1]
        u=np.linspace(0,1,101)[:,None]
        pts.append(start+(end-start)*u+np.array([0,0,4.905*t*t])*(u-u*u))
        start=end
    return pts
if mode=='model':
    add_product(False,2)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Arc.blend'),compress=True)
    bpy.ops.export_scene.gltf(filepath=str(out/'Arc.glb'),export_format='GLB',export_apply=True)

def costume(po):
    # Only the display copy receives fabric shading, voxel smoothing and sole trim.
    v,f,t=person(po,32)
    slacks=material('Indigo twill',(.046,.075,.093),.81,0,.0015,485)
    knit=material('Woven fleece',(.02,.155,.145),.77,0,.00125,550)
    skin=material('Porcelain mannequin',(.55,.48,.37),.36)
    canvas=material('Shoe uppers',(.091,.103,.092),.69,0,.0009,520)
    bone=material('Sole',(.63,.6,.48),.61)
    stripe=material('Cuff',(.035,.055,.063),.7)
    shoelace=material('Laces',(.32,.33,.285),.8)
    scale=po.z/864
    labels=[([11,12],slacks,.004),([13],knit,.004),([14,15],skin,.0035),([10],canvas,.0025)]
    for ids,mat,size in labels:
        faces=f[np.isin(t,ids)]
        a,b=np.unique(faces,return_inverse=True)
        pts=v[a].copy()
        if 13 in ids:
            w=pts[:,2]/scale
            pt=np.abs(pts[:,0]-po.x)
            k=((w>908)&(w<1035)&(pt<185))
            pts[k,0]=po.x+(pts[k,0]-po.x)*1.05
            pts[k,1]=po.y-205*scale+(pts[k,1]-po.y+205*scale)*1.13
        obj=meshob('Display '+mat.name,pts,b.reshape(-1,3),mat)
        bpy.ops.object.select_all(action='DESELECT')
        bpy.context.view_layer.objects.active=obj
        obj.select_set(True);obj.data.remesh_voxel_size=size
        bpy.ops.object.voxel_remesh()
        obj.data.polygons.foreach_set('use_smooth',np.ones(len(obj.data.polygons),dtype=bool))
        m=obj.modifiers.new('Tailoring','SMOOTH');m.iterations=6;m.factor=.6
        if ids[0] in (11,13):
            tex=bpy.data.textures.new('Fold grain','CLOUDS');tex.noise_scale=.042;tex.noise_depth=1
            m=obj.modifiers.new('Fabric relief','DISPLACE');m.strength=.006;m.texture=tex
        obj.select_set(False)
    for side in [-1,1]:
        w=po.wide
        center=(112+43*w)*side;ankle=-215-(14*w if side<0 else 0)
        a=side*(.11+.09*w)
        def pt(x,y,z):
            return ((center+math.cos(a)*x+math.sin(a)*y)*scale*.001+po.x*.001,
               (ankle-math.sin(a)*x+math.cos(a)*y)*scale*.001+po.y*.001,z*scale*.001)
        for j in range(5):
            y=31+j*11
            z=91-(y-31)*.42
            tube('Shoe laces',[pt(x,y+.1*x,z-abs(x)*.21+2) for x in [-27,-15,0,15,27]],.00195,shoelace)
        for dz,mat,r in [(6,bone,.006),(14,bone,.006),(21,stripe,.002)]:
            def sp(x):return math.copysign(abs(x)**.81,x)
            tube('Sole edge',[pt(sp(math.cos(t))*56,71+sp(math.sin(t))*143,dz) for t in np.linspace(0,2*pi,100)],r,mat)
if mode in ('slice','portrait'):
    import bmesh
    from bpy_extras.object_utils import world_to_camera_view
    case=json.loads((root/('data/arc/Arc.json' if arc_mode else 'data/arc/Box-E.json')).read_text())[int(args[4])]
    po=Pose(**case['pose']);studio()
    for ob in s.objects:
        if ob.name.startswith('Dark bounce'):ob.hide_render=True
    product=add_product(False,2)
    costume(po)
    if mode=='slice':
        bm=bmesh.new();bm.from_mesh(product.data)
        bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],
            dist=1.e-7,plane_co=(-.112,0,0),plane_no=(-1,0,0),clear_outer=True)
        edges=[e for e in bm.edges if e.is_boundary]
        cap=material('Cut surface',(.045,.21,.195),.33)
        product.data.materials.append(cap)
        for f in bmesh.ops.holes_fill(bm,edges=edges,sides=0)['faces']:
            f.material_index=1;f.smooth=False
        bm.to_mesh(product.data);bm.free()
        camera((-2.90,-.16,1.05),(0,.038,.455),ortho=1.38)
        s.render.resolution_y=round(width*.864)
    else:
        camera((2.2,-.73,1.41),(0.,.056,.79),ortho=1.87)
        s.render.resolution_y=round(width*1.315)
    bpy.context.view_layer.update()
    segments=[]
    for path,row in zip(pathpoints(case),case['contacts']):
        xy=[]
        for co in path:
            pp=world_to_camera_view(s,s.camera,Vector(co));xy.append([pp.x,1-pp.y])
        segments.append(dict(tag=int(row[0]),duration=row[1],xy=xy))
    (out/((('arc-' if arc_mode else '')+mode)+'.json')).write_text(json.dumps(segments))
    render(mode)
if mode=='poster':
    studio();add_product(False,2)
    camera((.78,-1.75,1.83),(0,.10,.68),51)
    s.render.resolution_y=round(width*4/3)
    render(mode)
if mode=='overhead':
    studio();add_product(False,2)
    s.render.resolution_y=width
    camera((.36,-.54,2.61),(0,.165,.778),63)
    render(mode)

if mode=='assembly':
    s.render.resolution_y=round(width*.70)
    s.render.use_persistent_data=True
    add_product(False,1)
    light('Strip',(-1.1,-.5,2.4),(0.,.38,.7),69,1.35,1.75,(1,.92,.82))
    light('Soft',(.85,-.7,1.48),(.18,.03,.6),47,.45,1.45)
    light('Contour',(-.2,1.9,1.8),(0,.32,.68),95,1.65,.27)
    base=material('Backdrop',(.044,.12,.128),.67)
    cube('Plinth',(0,0,-.235),(200,200,.04),base,0)
    cam=camera((2.,-1.77,1.4),(0,.36,.58),ortho=2.28)
    for i in range(65):
        u=max(0,min(1,(i-5)/54));u=u*u*(3-2*u)
        for obj in s.objects:
            key=obj.name.split(' ')[0]
            if key[0]=='B' and key[1].isdigit():obj.location.y=.55*u
            if key[0]=='D' and key[1].isdigit():obj.location.z=(.29 if not key.startswith('D9') else .16)*u
            if key[0]=='C' and key[1].isdigit():obj.location.z=({'C1':-.055,'C2':-.117,'C3':-.147,'C4':-.208}[key])*u
        phi=.42+.76*u
        cam.location=(2.62*math.sin(phi),.29-2.62*math.cos(phi),1.68)
        target=Vector((0,.165+.214*u,.602+.016*u))
        cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=1.98+.695*u
        render('assembly%03d'%i)

if mode=='front':
    # Reference silhouette for registered contacts. Orthographic range x = ±300 mm.
    s.render.resolution_y=round(width*1760/600)
    s.render.film_transparent=True
    s.render.image_settings.color_mode='RGBA'
    metal=material('Graphite cloth',(.145,.199,.215),.60)
    trim=material('Dove',(.41,.48,.47),.44)
    v,f,t=person(Pose(y=0),24)
    ob=meshob('Target',v,f,metal,True)
    ob.data.materials.append(trim)
    ob.data.polygons.foreach_set('material_index',np.isin(t,[14,15]).astype('i4'))
    light('Key',(-.65,1.54,2.34),(0,0,.87),76,1.8,1.3)
    light('Softbox',(.9,.34,1.33),(0,0,.5),26,.25,1.45)
    light('Outline',(-.66,-.97,.89),(0,0,.87),70,.25,.99)
    camera((0,2.7,.88),(0,0,.88),ortho=1.76)
    render('front')
if mode=='orbit':
    # The fixture remains fixed. Move the camera through the room, then toward the rim.
    studio()
    add_product(False,2)
    s.render.resolution_y=round(width*.625)
    s.render.use_persistent_data=True
    cam=camera((.63,-1.22,1.29),(0,.1,.66),54)
    for i in range(89):
        u=i/88;v=u*u*(3-2*u)
        az=math.radians(-30+63*v)
        elev=math.radians(21+12*v)
        rad=3.36-.66*v
        center=Vector((0,.137,.638+.028*v))
        cam.location=center+rad*Vector((math.sin(az)*math.cos(elev),-math.cos(az)*math.cos(elev),math.sin(elev)))
        cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
        render('orbit%03d'%i)
