import bpy, math, os, time
from math import radians, sin, cos, pi
from mathutils import Vector, Matrix, Euler
from pathlib import Path
out=Path('D:/medieval/biblioteca/personagens/heroi_2d_v02')
sc=bpy.context.scene
cam=sc.camera
rig=bpy.data.objects['HEROI • Controles']
col=bpy.data.collections['HEROI_base']
def empty(n):
 ob=bpy.data.objects.new(n,None)
 col.objects.link(ob)
 ob.empty_display_size=.15
 return ob
pivot=empty('POSIÇÃO • solo')
rot=empty('FRENTE • câmera')
rot.parent=pivot
con=rot.constraints.new('COPY_ROTATION')
con.name='Orientar pelo sensor'
con.target=cam
plane=empty('PLANO • espessura')
plane.parent=rot
plane.rotation_euler.x=-pi/2
plane.scale.y=.003
rig.parent=plane
cam.data.clip_start=.4
cam.data.clip_end=800
bpy.data.objects['Papel'].hide_render=True
bpy.data.objects['Papel'].hide_set(True)
for a in bpy.context.screen.areas:
 if a.type=='VIEW_3D':
  a.spaces.active.shading.type='SOLID'
  a.spaces.active.clip_start=.35
  a.spaces.active.region_3d.view_perspective='CAMERA'
def aim(cam,pt,az,el,dist,z=.955,x=-.104):
 cam.rotation_mode='XYZ'
 cam.rotation_euler=Euler((pi/2-radians(el),0,radians(az)))
 cam.location=Vector(pt)+cam.rotation_euler.to_matrix()@Vector((x,z,dist))
 bpy.context.view_layer.update()
def test():
 from bpy_extras.object_utils import world_to_camera_view
 cam.data.type='PERSP'
 cam.data.lens=60
 objs=[o for o in col.all_objects if o.type=='CURVE']
 refs=None
 err=par=th=0
 for i in range(37):
  aim(cam,pivot.location,i*10,25-35*cos(i*2*pi/36),3.85)
  inv=cam.matrix_world.inverted()
  corners=[inv@o.matrix_world@Vector(c) for o in objs for c in o.bound_box]
  d=[p.z for p in corners]
  th=max(th,max(d)-min(d))
  xy=[(p.x/-p.z,p.y/-p.z) for p in corners]
  if refs is None:refs=xy
  err=max(err,max(math.dist(a,b) for a,b in zip(refs,xy))*1920*60/36)
  par=max(par,max(math.hypot(p.x,p.y)*abs(1/-p.z-1/3.85) for p in corners)*1920*60/36)
 print(len(objs),'curvas',round(th*1000,3),'mm | erro órbita em px',err,'desvio vs plano ideal',par)
test()
sc.render.resolution_percentage=50
sc.eevee.taa_render_samples=12
def proof(n,a,e):
 aim(cam,pivot.location,a,e,3.85)
 sc.render.filepath=str(out/(n+'.png'))
 bpy.ops.render.render(write_still=True)
proof('controle_0',0,0)
proof('controle_90',90,35)
proof('controle_210',210,-8)
