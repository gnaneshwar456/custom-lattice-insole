"""Optional: puts the finished parts into a Blender file with materials, lights and a camera.
Run insole_for_shoe.py first, then:
    blender --background --python blender_scene.py -- save
    blender --background --python blender_scene.py -- final hero heel fit under
The second line renders pictures. Everything is written to the output folder."""
import bpy,sys,os,math
from mathutils import Vector
H=os.path.join(os.path.dirname(os.path.abspath(__file__)),'output'); final='final' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; u=sc.unit_settings; u.system='METRIC'; u.scale_length=.001; u.length_unit='MILLIMETERS'
def mat(n,rgb,rough=.5,sheen=0,bump=None,coat=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*rgb,1); b.inputs['Roughness'].default_value=rough; b.inputs['Sheen Weight'].default_value=sheen; b.inputs['Coat Weight'].default_value=coat; m.diffuse_color=(*rgb,1)
    if bump:
        tc=nt.nodes.new('ShaderNodeTexCoord'); w=nt.nodes.new('ShaderNodeTexVoronoi'); w.inputs['Scale'].default_value=bump; nt.links.new(tc.outputs['Object'],w.inputs['Vector']); k=nt.nodes.new('ShaderNodeBump'); k.inputs['Strength'].default_value=.35; k.inputs['Distance'].default_value=.15; nt.links.new(w.outputs['Distance'],k.inputs['Height']); nt.links.new(k.outputs[0],b.inputs['Normal'])
        r=nt.nodes.new('ShaderNodeMix'); r.data_type='RGBA'; r.inputs[6].default_value=(*[q*.55 for q in rgb],1); r.inputs[7].default_value=(*[min(q*1.5,1) for q in rgb],1); nt.links.new(w.outputs['Distance'],r.inputs[0]); nt.links.new(r.outputs[2],b.inputs['Base Color'])
    return m
def col(n):
    c=bpy.data.collections.new(n); sc.collection.children.link(c); return c
def imp(f,n,c,m,ang=40):
    bpy.ops.wm.stl_import(filepath=f); o=bpy.context.object; o.name=n; o.data.name=n
    for q in list(o.users_collection): q.objects.unlink(o)
    c.objects.link(o); o.data.materials.clear(); o.data.materials.append(m); o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.shade_smooth_by_angle(angle=math.radians(ang)); return o
A,B,C=col('Insole'),col('Foot scan'),col('Plain shape for nTop or Rhino')
lat=imp(H+'/insole_lattice.stl','Lattice base',A,mat('Safety orange TPU',(.80,.17,.012),.45,coat=.1)); cov=imp(H+'/insole_cover.stl','Top cover',A,mat('Tough fabric',(.016,.017,.02),.9,.15,1.0))
foot=imp(H+'/foot_in_shoe.stl','Foot in shoe',B,mat('Skin',(.72,.50,.40),.6),180); body=imp(H+'/insole_shape.stl','Plain solid shape',C,mat('Grey',(.55,.57,.6)))
gm=mat('Shoe inside',(.25,.28,.32),.5); gm.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.16; gm.diffuse_color=(.25,.28,.32,.25); shoe=imp(H+'/shoe_inside.stl','Reference shoe inside',col('Reference shoe'),gm,60)
w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.92,.95,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.5
L=[]
for n,l,e,s in(('Key',(-260,-120,330),6e5,140),('Fill',(330,60,160),2.4e5,160),('Back',(0,480,260),4e5,200)):
    q=bpy.data.lights.new(n,'AREA'); q.energy=e; q.size=s; o=bpy.data.objects.new(n,q); sc.collection.objects.link(o); o.location=l; o.rotation_euler=(Vector((0,110,0))-Vector(l)).to_track_quat('-Z','Y').to_euler(); L.append(o)
cd=bpy.data.cameras.new('Camera'); cam=bpy.data.objects.new('Camera',cd); sc.collection.objects.link(cam); sc.camera=cam; cd.clip_end=5000; L.append(cam)
bpy.ops.mesh.primitive_plane_add(size=6000,location=(0,0,-.05)); fl=bpy.context.object; fl.name='Floor'; fl.data.materials.append(mat('Floor',(.80,.81,.82),.8)); L.append(fl)
sc.render.engine='CYCLES'; sc.cycles.samples=40 if final else 12; sc.cycles.use_denoising=True; sc.render.resolution_x,sc.render.resolution_y=(1400,900) if final else (800,514); sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.45
S=dict(under=((240,-60,-230),(-6,112,6),60,(foot,body,fl,shoe)),worn=((330,-120,170),(0,105,45),46,(body,)),hero=((330,-110,170),(-6,112,6),66,(foot,body,shoe)),side=((430,112,45),(0,112,8),56,(foot,body,shoe)),fit=((330,-120,170),(0,112,38),46,(body,foot)),heel=((150,-165,85),(-4,45,8),62,(foot,body,shoe)),base=((250,-120,240),(-6,110,4),56,(foot,body,cov,shoe)))
for n in [q for q in sys.argv if q in S]:
    l,a,f,hide=S[n]; cam.location=l; cam.rotation_euler=(Vector(a)-Vector(l)).to_track_quat('-Z','Y').to_euler(); cd.lens=f
    for o in(foot,lat,cov,body,fl,shoe): o.hide_render=o in hide
    sc.render.filepath=f'{H}/{n}.png'; bpy.ops.render.render(write_still=True)
if 'save' in sys.argv:
    foot.hide_set(True); shoe.hide_set(True); body.hide_set(True); body.hide_render=True
    for o in L: o.hide_set(True)
    bpy.context.preferences.filepaths.save_version=0; bpy.ops.wm.save_as_mainfile(filepath=H+'/insole_scene.blend',compress=True)
