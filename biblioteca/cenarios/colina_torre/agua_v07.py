import bpy, math, random, sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
pasta=Path('D:/medieval/biblioteca/cenarios/colina_torre')
sys.path.insert(0,str(pasta))
import vista_vila as vv
import luz_real as lr
s=bpy.context.scene
def agua(nome,cor,trans,alpha,escala):
    m=bpy.data.materials[nome]
    nt=m.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    for sock in ['Base Color','Normal','Roughness']:
        for link in list(bs.inputs[sock].links):
            nt.links.remove(link)
    bs.inputs['Base Color'].default_value=lr.hexcol(cor)
    for sock,val in [('Roughness',.095),('Metallic',0),('IOR',1.333),('Transmission Weight',trans),('Alpha',alpha),('Coat Weight',.18),('Coat Roughness',.09)]:
        bs.inputs[sock].default_value=val
    if hasattr(m,'use_raytrace_refraction'):
        m.use_raytrace_refraction=True
    tc=nt.nodes.new('ShaderNodeTexCoord')
    v=nt.nodes.new('ShaderNodeVectorMath')
    v.operation='MULTIPLY'
    v.inputs[1].default_value=(1,4,1)
    nt.links.new(tc.outputs['Object'],v.inputs[0])
    n=nt.nodes.new('ShaderNodeTexNoise')
    n.noise_dimensions='4D'
    n.inputs['Scale'].default_value=escala
    n.inputs['Detail'].default_value=2
    n.inputs['W'].driver_add('default_value').driver.expression='frame*.009'
    nt.links.new(v.outputs[0],n.inputs[0])
    b=nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value=.24
    b.inputs['Distance'].default_value=.045
    nt.links.new(n.outputs[0],b.inputs['Height'])
    nt.links.new(b.outputs[0],bs.inputs['Normal'])
agua('Riacho','91D9DA',.78,.52,1.45)
agua('Lama molhada','956F4C',.40,.76,2.3)
# A superfície e o leito têm geometrias distintas. A projeção acompanha o relevo.
solo=s.objects['Colina']
bv=BVHTree.FromObject(solo,bpy.context.evaluated_depsgraph_get())
def altura(x,y):
    return bv.ray_cast((x,y,100),(0,0,-1))[0].z
leito=bpy.data.materials['Trilha'].copy()
leito.name='Cascalho • leito submerso'
mix=next(n for n in leito.node_tree.nodes if n.type=='MIX_RGB' and n.blend_type=='MIX')
mix.inputs[0].default_value=.09
verts=[]
faces=[]
for i in range(601):
    x=-100+i/3
    for j in range(17):
        y=-43+3*math.sin(x*.19)+(j-8)*.26
        z=altura(x,y)
        verts.append((x,y,z+.014))
        if i and j:
            a=i*17+j
            faces.append((a-18,a-1,a,a-17))
mesh=bpy.data.meshes.new('Cascalho e areia')
mesh.from_pydata(verts,[],faces)
mesh.materials.append(leito)
leito_ob=bpy.data.objects.new('Leito de cascalho',mesh)
col=s.objects['Água corrente'].users_collection[0]
col.objects.link(leito_ob)
rng=random.Random(719)
fonte=s.objects['Passagem']
for i in range(265):
    x=rng.uniform(-16,13)
    y=-43+3*math.sin(x*.19)+rng.uniform(-1.75,1.75)
    z=altura(x,y)
    if z> -8.80:continue
    ob=bpy.data.objects.new('Seixo submerso',fonte.data)
    col.objects.link(ob)
    r=rng.uniform(.05,.21)
    ob.scale=(r*2,r*1.6,r)
    ob.rotation_euler.z=rng.uniform(0,6.28)
    ob.location=(x,y,z+.015)
# Desaturar e azular progressivamente as colinas do fundo em coordenadas do mundo.
nt=bpy.data.materials['Prado'].node_tree
bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
src=bs.inputs[0].links[0].from_socket
geo=nt.nodes.new('ShaderNodeNewGeometry')
dist=nt.nodes.new('ShaderNodeVectorMath')
dist.operation='LENGTH'
nt.links.new(geo.outputs['Position'],dist.inputs[0])
fade=nt.nodes.new('ShaderNodeMapRange')
fade.inputs['From Min'].default_value=52
fade.inputs['From Max'].default_value=145
nt.links.new(dist.outputs['Value'],fade.inputs[0])
mx=nt.nodes.new('ShaderNodeMixRGB')
mx.inputs[2].default_value=lr.hexcol('749EB2')
nt.links.new(fade.outputs[0],mx.inputs[0])
nt.links.new(src,mx.inputs[1])
nt.links.new(mx.outputs[0],bs.inputs[0])
s.name='Colina da Torre • v07'
vv.selecionar('colina')
bpy.data.libraries.write(str(pasta/'colina_torre_v07.blend'),{s},fake_user=True,compress=True)
print(s.name,len(s.objects))
