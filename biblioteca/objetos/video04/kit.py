"""Peças e controles compartilhados da biblioteca do vídeo da princesa."""
import bpy, math, random, sys
from pathlib import Path
from mathutils import Vector, Matrix
from math import sin, cos, pi, tau
pasta=Path('D:/medieval/biblioteca/objetos/video04')
colina=pasta.parents[1]/'cenarios/colina_torre'
sys.path.insert(0,str(colina))
import vista_vila, luz_real as lr
D=bpy.data
cena_torre=bpy.context.scene
h=D.collections['HEROI_base']
cena_torre.collection.children.link(h)
bpy.context.view_layer.update()
origem=h.all_objects['POSIÇÃO • solo'].matrix_world.translation.copy()
rig0=h.all_objects['HEROI • Controles']
ossos_base={b.name:(rig0.matrix_world@b.head-origem,rig0.matrix_world@b.tail-origem,b.parent.name if b.parent else None) for b in rig0.pose.bones}
cabeca_base={o.name:(o.data,o.matrix_world.copy()) for o in h.all_objects if o.name.startswith('Cabeça •')}
cena_torre.collection.children.unlink(h)
studio=D.scenes.new('Biblioteca • Princesa')
bpy.context.window.scene=studio
colecoes={}
def grupo(nome):
    global C
    C=D.collections.new(nome)
    studio.collection.children.link(C)
    colecoes[nome]=C
    return C
def objeto(nome,data,pos):
    ob=D.objects.new(nome,data)
    C.objects.link(ob)
    ob.location=pos
    return ob
def material(nome,cor,rough=.5,metal=0):
    nome='04 • '+nome
    if nome in D.materials:return D.materials[nome]
    m=D.materials.new(nome)
    m.diffuse_color=lr.hexcol(cor)
    m.use_nodes=True
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    return m
def malha(nome,v,f,mat,pos=(0,0,0),liso=False):
    me=D.meshes.new(nome)
    me.from_pydata(v,[],f)
    me.update()
    me.materials.append(mat)
    if liso:me.polygons.foreach_set('use_smooth',[True]*len(f))
    return objeto(nome,me,pos)
def bisel(ob,r):
    md=ob.modifiers.new('Arestas arredondadas','BEVEL')
    md.width=r
    md.segments=3
    normal=ob.modifiers.new('Normais','WEIGHTED_NORMAL')
    return ob
def caixa(nome,pos,tam,mat,r=0):
    x,y,z=[d/2 for d in tam]
    v=[(a*x,b*y,c*z) for c in (-1,1) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    o=malha(nome,v,[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],mat,pos)
    return bisel(o,r) if r else o
def torno(nome,pos,perfil,mat,N=40):
    v=[(r*cos(i*tau/N),r*sin(i*tau/N),z) for z,r in perfil for i in range(N)]
    f=[tuple(reversed(range(N)))]
    for k in range(len(perfil)-1):
        f.extend([(k*N+i,k*N+(i+1)%N,(k+1)*N+(i+1)%N,(k+1)*N+i) for i in range(N)])
    f.append(tuple(range(len(v)-N,len(v))))
    return malha(nome,v,f,mat,pos,True)
def bola(nome,pos,escala,mat):
    o=torno(nome,pos,[(sin(-pi/2+j*pi/20),max(.002,cos(-pi/2+j*pi/20))) for j in range(21)],mat,32)
    o.scale=escala
    return o
def fio(nome,pts,r,mat,ciclo=False):
    cu=D.curves.new(nome,'CURVE')
    cu.dimensions='3D';cu.resolution_u=8;cu.bevel_depth=r;cu.bevel_resolution=3
    sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
    for bp,pt in zip(sp.bezier_points,pts):
        bp.co=pt;bp.handle_left_type=bp.handle_right_type='AUTO'
    sp.use_cyclic_u=ciclo
    cu.materials.append(mat)
    return objeto(nome,cu,(0,0,0))
def forma(nome,pts,y,mat,linha=.011,suave=True):
    cu=D.curves.new(nome,'CURVE');cu.dimensions='2D';cu.fill_mode='BOTH';cu.resolution_u=12
    sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
    for bp,(x,z) in zip(sp.bezier_points,pts):
        bp.co=(x,z,0);bp.handle_left_type=bp.handle_right_type='AUTO' if suave else 'VECTOR'
    sp.use_cyclic_u=True;cu.materials.append(mat)
    o=objeto(nome,cu,(0,y,0));o.rotation_euler.x=pi/2
    if linha:
        cont=fio(nome+' • traço',[(x,y-.002,z) for x,z in pts],linha,tinta,True) if suave else None
        if cont is None:
            cont=o.copy();cont.data=o.data.copy();C.objects.link(cont);cont.data.dimensions='3D';cont.data.bevel_depth=linha;cont.data.bevel_resolution=2;cont.data.materials[0]=tinta;cont.location.y-=.002
    return o
def oval(nome,x,z,rx,rz,y,mat,linha=.009):
    return forma(nome,[(x+rx*cos(i*tau/8),z+rz*sin(i*tau/8)) for i in range(8)],y,mat,linha)
def inst(nome,coll,pos,ang=0,escala=1):
    ob=objeto(nome,None,pos);ob.instance_type='COLLECTION';ob.instance_collection=coll;ob.rotation_euler.z=ang;ob.scale=(escala,)*3
    return ob
def bone_rig(nome,bones):
    arm=D.armatures.new(nome)
    rig=objeto(nome,arm,(0,0,0))
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for key,(a,b,parent) in bones.items():
        eb=arm.edit_bones.new(key)
        eb.head=Vector(a);eb.tail=Vector(b)
        if parent:eb.parent=arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.select_set(False)
    return rig
def prender(ob,rig,bone):
    bpy.context.view_layer.update()
    mw=ob.matrix_world.copy()
    ob.parent=rig;ob.parent_type='BONE';ob.parent_bone=bone
    b=rig.data.bones[bone]
    ob.matrix_parent_inverse=(rig.matrix_world@b.matrix_local@Matrix.Translation((0,b.length,0))).inverted()
    ob.matrix_basis=mw
def partes(rig,bone,fn,*args):
    antes=set(C.objects)
    res=fn(*args)
    for o in set(C.objects)-antes:prender(o,rig,bone)
    return res
rng=random.Random(428)
tinta=material('Contorno','382430')
osso=material('Marfim','F6EAD2')
branco=material('Porcelana','FFF6F0',.3)
ouro=material('Ouro gravado','F5B846',.22,.83)
cobre=material('Cobre','B96439',.34,.63)
rosa=material('Seda rosa','D474AB',.41)
lilas=material('Seda de íris','A880D6',.35)
vinho=material('Ameixa','743B79')
cabelo=material('Castanha','84492F')
madeira=D.materials['Carvalho']
aco=D.materials['Ferro']
teal=material('Escamas','36A89D')
jade=material('Luz das escamas','69D0AD')
laranja=material('Damasco','F19C5C')
azul=material('Esmalte azul','446798',.23)
celeste=material('Porcelana azul','C1E9F2',.23)
pano=material('Linho cru','FFE2A9')
folha=material('Folha','4B813F')
