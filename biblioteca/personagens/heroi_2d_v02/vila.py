import bpy,math,sys,os,time
from pathlib import Path
from math import radians,pi
from mathutils import Vector,Matrix,Euler
out=Path('D:/medieval/biblioteca/personagens/heroi_2d_v02')
sc=bpy.context.scene
sys.path.insert(0,'D:/medieval/biblioteca/ferramentas')
import luz_real as LR, otimizar_render as OR
with bpy.data.libraries.load(str(out/'Heroi_2D_v02.blend'),link=False) as (a,b):
 b.collections=['HEROI_base']
col=b.collections[0]
sc.collection.children.link(col)
pivot=col.all_objects['POSIÇÃO • solo']
pivot.location=(.1,-12,.001)
rot=col.all_objects['FRENTE • câmera']
cam=rot.constraints[0].target
bpy.data.collections['CAMERAS'].objects.link(cam)
sc.camera=cam
cam.data.dof.use_dof=True
cam.data.dof.aperture_fstop=1.65
cam.data.dof.aperture_blades=7
cam.data.clip_start=.45
cam.data.clip_end=1200
cam.data.sensor_fit='AUTO'
cam.data.sensor_width=36
cam.data.show_passepartout=True
cam.data.passepartout_alpha=1
for o in sc.objects:
 if o.name.startswith('GRAMA_'):o.hide_render=True
for a in bpy.context.screen.areas:
 if a.type=='VIEW_3D':
  v=a.spaces.active
  v.shading.type='SOLID'
  v.shading.light='FLAT'
  v.shading.color_type='MATERIAL'
  v.overlay.show_overlays=False
  v.region_3d.view_perspective='CAMERA'
  v.camera=cam
  v.clip_start=.4
  v.clip_end=1500
  v.region_3d.view_camera_zoom=-1
sc.render.resolution_x=1080
sc.render.resolution_y=1440
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.fps=30
sc.frame_start=1
sc.frame_end=121
sc.render.filepath='//vila_'
LR.render('dia',24)
LR.set_ajuste(HazeQtd=LR.PRESETS['dia'].get('haze',LR.AJ_DEF['HazeQtd']))
LR.apontar_sol(cam,az_mundo=220)
LR.volume(0.0,cam)
LR.comp('dia',None,None)
print('sol',LR.sol_atual())
def setcam(az,el,dist,lens,z=.975,x=-.098):
 cam.rotation_mode='XYZ'
 cam.rotation_euler=Euler((pi/2-radians(el),0,radians(az)))
 cam.location=pivot.location+cam.rotation_euler.to_matrix()@Vector((x,z,dist))
 cam.data.lens=lens
 cam.data.dof.focus_distance=dist
 bpy.context.view_layer.update()
shots=[('Rua',180,4,3.55,51),('Mercado',234,-11,2.8,38),('Praça',120,32,3.32,47),('Lateral',90,9,3.1,44),('Detalhe',204,7,2.6,62,1.019,-.036)]
positions=[]
for sh in shots:
 setcam(*sh[1:])
 positions.append(cam.location.copy())
print('câmeras',positions)
setcam(*shots[0][1:])
print('otimização',OR.preparar_camera(cam,pos=positions))
print('visível',len([o for o in col.all_objects if o.visible_get()]),'render',len([o for o in col.all_objects if not o.hide_render]),'mundo',sc.world.name)
print('solo',[(v.co[:]) for v in sc.objects['PRACA_chao'].data.vertices][:2])
print('controle câmera',cam.name,cam.data.type,cam.data.sensor_width)
