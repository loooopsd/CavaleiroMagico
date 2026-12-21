bpy.context.window.scene=studio
C=colecoes['04 • Alaúde']
# A frente plana precisa ficar adiante da secção mais larga da caixa.
for o in C.objects:
    if o.name.startswith('Caixa de ressonância'):
        o.scale.y=.48
        o.location.y=.036
C=colecoes['04 • Esqueleto']
studio.collection.children.link(C)
partes(esq,'quadril',fio,'Sacro',[(0,-.07,.57),(0,-.07,.66),(0,-.07,.81)],.026,osso)
for z in [.646,.7,.75]:
    partes(esq,'quadril',oval,'Vértebra',0,z,.038,.017,-.091,osso,.005)
studio.collection.children.unlink(C)
cam_prop.data.ortho_scale=5.83
studio.camera=cam_el
D.libraries.write(str(pasta/'assets_princesa_v02.blend'),{studio,*assets},fake_user=True,compress=True)
# Cena leve da feira com coleções vinculadas da vila. Os props ficam locais como instâncias.
cidade_src=str(colina.parent/'cidade_medieval/cidade_medieval_luz.blend')
with D.libraries.load(cidade_src,link=True) as (src,dst):
    dst.collections=['CIDADE_chao','CIDADE_casas','CIDADE_muralha','CIDADE_natureza','CIDADE_props']
chao,casas,muralha,natureza,props=dst.collections
feira=D.scenes.new('Feira • Flores')
bpy.context.window.scene=feira
for coll in [chao,casas,muralha,natureza]:feira.collection.children.link(coll)
C=D.collections.new('Praça • bancas e vendedores');feira.collection.children.link(C)
banca=next(o for o in props.all_objects if o.name.startswith('I_barraca_azul'))
for ob in props.objects:
    if ob!=banca:C.objects.link(ob)
pos=banca.matrix_world.translation.copy()
ang=banca.rotation_euler.z
por('Banca de flores',*pos,1.05,ang)
rot=Matrix.Rotation(ang,3,'Z')
def local(x,y,z):return pos+rot@Vector((x,y,z))
cam_feira=camera('feira',local(1.15,-5.25,1.85),local(0,0,1.26),43)
feira.camera=cam_feira
feira.world=cena_torre.world.copy()
luz=cena_torre.objects['SOL_REAL'].copy();luz.data=luz.data.copy();C.objects.link(luz)
lr.render('dia',48)
feira.compositing_node_group=cena_torre.compositing_node_group.copy()
for n in feira.compositing_node_group.nodes:
    if n.type=='R_LAYERS':n.scene=feira
feira.render.resolution_x=1080;feira.render.resolution_y=1920;feira.render.resolution_percentage=100
feira.render.filepath=str(pasta/'prints/feira.png')
D.libraries.write(str(pasta/'feira_flores_v01.blend'),{feira},fake_user=True,compress=True)
bpy.context.window.scene=cena_torre
