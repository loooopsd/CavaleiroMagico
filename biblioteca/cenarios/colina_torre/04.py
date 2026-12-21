import grama3d as G
group('12 • Câmeras')
S.render.resolution_x=1080;S.render.resolution_y=1920;S.render.resolution_percentage=100;S.render.fps=30
cams={}
def camera(n,p,t,l):
 d=B.cameras.new(n);o=obj('CAM_'+n,d,p);d.lens=l;d.clip_end=800;o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler();cams[n]=o
camera('colina',(-9,-35,h(-9,-35)+1.5),(0,0,21),24)
camera('entrada',(-4,-11,1.35),(0,-2,2.38),34)
camera('lama',(6.6,-6.2,1.15),(3,-2.4,.6),31)
camera('serenata',(4,-12,1.05),(0,-3,3.2),30)
camera('parede',(4.4,-3.4,1.36),(2,-1.5,18),19)
camera('pombo',(4.7,-4.6,20.1),(2.32,-1.8,17.57),27)
camera('varanda',(6,-10,55.9),(0,0,56),32)
camera('vista',(0,-3.29,56.2),(1,-19,0),24)
camera('piquenique',(11,-9,1.1),(15,-2,1.23),38)
camera('despedida',(18,-.4,1.26),(10,-12,1.1),33)
camera('mirante',(0,24,h(0,24)+1.9),(0,0,6),22)
camera('clareira',(-18,-1,1.45),(-15,7,1.8),26)
camera('riacho',(-6,-45,-7.24),(1,-42,-8.2),29)
camera('trilha',(-2,-3.4,1.6),(-1,-24,-1.2),29)
camera('aerea',(25,-60,87),(0,0,15),33)
camera('planta',(0,-8,120),(0,-8,0),35)
cams['planta'].data.type='ORTHO';cams['planta'].data.ortho_scale=105
S.camera=cams['colina'];bpy.context.view_layer.update()
group('13 • Grama de câmera')
def excl(x,y):
 return (y< -2.6 and abs(x-path(y))<1.04) or hypot(x/3.25,(y+5)/2.28)<1 or hypot((x-3.45)/2,(y+2.52)/1.52)<1 or hypot(x,y)<2.82 or abs(y-stream(x))<1.8
for k in ['colina','entrada','lama','serenata','piquenique','despedida','mirante','clareira','riacho','trilha']:
 o=G.grama_camera(cams[k],h,d1=17,excluir=excl,c=C,dens=510,flores=0,passo=.31);o.hide_viewport=True
G.so_da_camera('CAM_colina')
LR.preparar('dia',32);LR.apontar_sol(S.camera,48)
S.frame_end=1860;S.render.image_settings.file_format='PNG'
for a in bpy.context.screen.areas:
 if a.type=='VIEW_3D':
  a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.overlay.show_overlays=False;a.spaces.active.shading.color_type='MATERIAL'
def save(n):
 bpy.context.view_layer.update()
 B.libraries.write(out+'colina_torre_v%02d.blend'%n,{S},fake_user=True,compress=True)
save(1)
