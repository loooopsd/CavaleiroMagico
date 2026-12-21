from mathutils.bvhtree import BVHTree
def camera(nome,de,para,lente=40,ortho=None):
    cam=objeto('CAM_'+nome,D.cameras.new(nome),de)
    cam.rotation_euler=(Vector(para)-Vector(de)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lente;cam.data.clip_end=900
    if ortho:
        cam.data.type='ORTHO';cam.data.ortho_scale=ortho
    return cam
def alinhar(ob,cam):
    c=ob.constraints.new('LOCKED_TRACK');c.target=cam;c.track_axis='TRACK_NEGATIVE_Y';c.lock_axis='LOCK_Z'
assets=list(colecoes.values())
for coll in assets:
    studio.collection.children.unlink(coll)
    coll.asset_mark()
grupo('Mostruário • instâncias')
def por(nome,x,y,z,esc=1,ang=0):
    return inst(nome,colecoes['04 • '+nome],(x,y,z),ang,esc)
for n,x,esc in [('Princesa',-2.06,1),('Filhote',-.82,1.67),('Esqueleto',.51,1),('Corvo',1.68,1.85),('Pombo',2.40,1.65)]:
    por(n,x,0,0,esc)
cam_el=camera('elenco',(0,-9,1.38),(0,0,.96),ortho=5.65)
por('Banca de flores',12.4,.53,0,.88)
por('Manta e cesta',14.23,-.26,0,.85,.14)
por('Alaúde',11.43,-.76,.30,1.46,-.15)
por('Bolsa e vinte moedas',12.20,-.81,.3,1.35)
por('Coroa',13.01,-.84,.30,1.70)
caixa('Balcão da vitrine',(12.10,-.83,.15),(2.43,.74,.30),material('Pedra da vitrine','C8BCAD'),.04)
cam_prop=camera('aderecos',(13.2,-8,3.48),(13.12,0,1.04),ortho=4.95)
por('Alaúde',25.8,0,.02,1.45,-.07)
por('Bolsa e vinte moedas',26.25,-.15,.015,1.33)
por('Coroa',27.31,-.11,.018,1.7)
por('Três espadas',28.45,.2,.03,1.13)
cam_det=camera('tesouros',(27.13,-6,2.0),(27.1,0,.59),ortho=3.72)
por('Filhote com flores',39.5,0,.01,1.15)
por('Buquê',40.33,0,.02,1.24)
por('Buquê comido',40.82,.09,.02,1.18)
por('Respingo',42.10,.04,.012,1.12)
por('Trilha de formigas',40.46,-.43,.012,1.3)
cam_efe=camera('variantes',(40.86,-6,2),(40.85,0,.47),ortho=4.25)
studio.camera=cam_el
chao=material('Piso do mostruário','BFB7A7',.83)
caixa('Piso de estúdio',(20,0,-.095),(100,100,.18),chao)
lr.ceu('dia');lr.render('dia',48)
# Usar um sol próprio do mostruário. O preset pode encontrar o sol da torre pelo nome.
if not any(ob.type=='LIGHT' for ob in studio.objects):
    sun=cena_torre.objects['SOL_REAL'].copy();sun.data=sun.data.copy();C.objects.link(sun)
    sun.name='Sol do mostruário';sun.rotation_euler=Vector((.42,.74,-.75)).to_track_quat('-Z','Y').to_euler()
studio.view_settings.exposure=.38
lr.comp('dia')
studio.render.resolution_x=1600;studio.render.resolution_y=840;studio.render.resolution_percentage=100
studio.render.fps=30
bpy.context.view_layer.update()
# Variantes não expostas na vitrine continuam disponíveis via Append > Collection.
D.libraries.write(str(pasta/'assets_princesa_v01.blend'),{studio,*assets},fake_user=True,compress=True)
bpy.context.window.scene=cena_torre
C=D.collections.new('18 • Quarto e chá')
cena_torre.collection.children.link(C)
por('Quarto da varanda',0,0,54.30)
cam_cha=camera('cha',(.13,-3.24,55.95),(-.04,.09,55.05),27)
cam_livro=camera('livro',(-.28,-2.17,55.52),(-.31,-.82,55.12),36)
C=D.collections.new('19 • Adereços do piquenique')
cena_torre.collection.children.link(C)
por('Manta e cesta',15,-3,.012,1.15)
por('Trilha de formigas',15.45,-3.76,.027,1.0,-.3)
cam_pi=camera('manta',(15.86,-5.82,1.62),(15,-3,.32),34)
cam_rio=camera('leito',(-5.65,-44.5,-7.38),(-4.28,-43.98,-8.96),24)
cam_luz=camera('cantaria',(-3.5,-9.5,1.55),(0,-2.8,2.0),35)
cena_torre.name='Colina da Torre • v08'
vv= vista_vila
vv.selecionar('colina')
cena_torre.render.resolution_x=1080;cena_torre.render.resolution_y=1920
cena_torre.render.resolution_percentage=100
bpy.context.view_layer.update()
D.libraries.write(str(colina/'colina_torre_v08.blend'),{cena_torre},fake_user=True,compress=True)
print('Coleções',len(assets),'objetos',len(cena_torre.objects))
