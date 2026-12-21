import bpy, math, re, os
from mathutils import Vector
from math import pi,cos,sin
out='D:/medieval/biblioteca/personagens/heroi_2d_v01/'
sc=bpy.context.scene
assert not bpy.data.filepath and not bpy.data.is_dirty and {o.name for o in sc.objects}=={'Cube','Light','Camera'}
for o in list(sc.objects): bpy.data.objects.remove(o,do_unlink=True)
sc.name='Cavaleiro • frente'
root=sc.collection.children[0]
root.name='HEROI_base'
def col(name,par=root):
 c=bpy.data.collections.new(name)
 par.children.link(c)
 return c
studio=col('Estúdio',sc.collection)
corpo=col('01 • Corpo')
face=col('02 • Expressão')
capa=col('FIG_Capa')
traje=col('FIG_Túnica')
aco=col('FIG_Peitoral')
elmo=col('FIG_Elmo')
esc=col('ACC_Escudo')
esp=col('ACC_Espada')
cinto=col('ACC_Cinto e poções')
S=.004
def xyz(x,y,d=0):return Vector(((x-350)*S,-d,(536-y)*S))
def obj(name,data,cl):
 o=bpy.data.objects.new(name,data)
 cl.objects.link(o)
 return o
def rgb(h):
 def lin(x):return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
 return tuple(lin(v/255) for v in bytes.fromhex(h))+(1,)
mats={}
ink='211512'
def mat(key):
 if key in mats:return mats[key]
 colors=key.split('/')
 m=bpy.data.materials.new(key)
 mats[key]=m
 m.diffuse_color=rgb(colors[len(colors)//2])
 m.use_nodes=True
 nt=m.node_tree
 nt.nodes.clear()
 def node(kind,x,y):
  n=nt.nodes.new('ShaderNode'+kind)
  n.location=x,y
  return n
 link=nt.links.new
 tc=node('TexCoord',-1160,120)
 em=node('Emission',260,90)
 link(em.outputs[0],node('OutputMaterial',480,90).inputs[0])
 if len(colors)==1:
  em.inputs[0].default_value=rgb(key)
  return m
 dot=node('VectorMath',-930,340)
 dot.operation='DOT_PRODUCT'
 dot.inputs[1].default_value=(.38,-.62,0)
 link(tc.outputs['Generated'],dot.inputs[0])
 plus=node('Math',-725,340)
 plus.operation='ADD'
 plus.inputs[1].default_value=.62
 link(dot.outputs[1],plus.inputs[0])
 ramp=node('ValToRGB',-508,340)
 cr=ramp.color_ramp
 cr.elements[0].color=rgb(colors[0])
 cr.elements[1].color=rgb(colors[-1])
 for i,h in enumerate(colors[1:-1],1):cr.elements.new(i/(len(colors)-1)).color=rgb(h)
 link(plus.outputs[0],ramp.inputs[0])
 color=ramp.outputs[0]
 for j,(scale,gain) in enumerate(((84,.55),(740,.31))):
  y=-50-300*j
  n=node('TexNoise',-930,y)
  n.inputs['Scale'].default_value=scale
  n.inputs['Detail'].default_value=3
  link(tc.outputs['Object'],n.inputs[0])
  val=node('Math',-625,y)
  val.operation='MULTIPLY_ADD'
  val.inputs[1].default_value=gain
  val.inputs[2].default_value=1-gain*.5
  link(n.outputs[0],val.inputs[0])
  mix=node('VectorMath',-200+220*j,120)
  mix.operation='SCALE'
  link(val.outputs[0],mix.inputs['Scale'])
  link(color,mix.inputs[0])
  color=mix.outputs[0]
 link(color,em.inputs[0])
 return m
def path(s):
 a=iter(re.findall(r'[MLCQ]|-?(?:\d*\.)?\d+',s))
 def pt():return Vector((float(next(a)),float(next(a))))
 r=[]
 for cmd in a:
  if cmd in 'ML':p=pt()
  elif cmd=='Q':
   q,p=pt(),pt()
   r[-1][2]=r[-1][1].lerp(q,2/3)
   r.append([p.lerp(q,2/3),p,p])
   continue
  elif cmd=='C':
   r[-1][2]=pt()
   l,p=pt(),pt()
   r.append([l,p,p])
   continue
  else:raise ValueError((cmd,s))
  r.append([p,p,p])
 if (r[-1][1]-r[0][1]).length<.0001:
  r[0][0]=r.pop()[0]
 return r
def oval(x,y,w,h,ang=0):
 a=math.radians(ang)
 def trans(i,j):return Vector((x+w*i*cos(a)-h*j*sin(a),y+h*j*cos(a)+w*i*sin(a)))
 return [[trans(i+.55228475*j,j-.55228475*i),trans(i,j),trans(i-.55228475*j,j+.55228475*i)] for i,j in [(1,0),(0,1),(-1,0),(0,-1)]]
def group(collection,bone,depth):
 global cl,bn,z
 cl,bn,z=collection,bone,depth
parts=[]
def draw(name,paint,s,stroke=0,line=ink,closed=True):
 global z
 pts=path(s) if isinstance(s,str) else s
 center=sum((p[1] for p in pts),Vector((0,0)))/len(pts)
 def make(title,h,width):
  global z
  cu=bpy.data.curves.new(title,'CURVE')
  cu.dimensions='3D' if width else '2D'
  if not width:cu.fill_mode='FRONT'
  cu.resolution_u=24
  if width:
   cu.bevel_depth=width*.5*S
   cu.bevel_resolution=3
  sp=cu.splines.new('BEZIER')
  sp.bezier_points.add(len(pts)-1)
  sp.use_cyclic_u=closed
  def local(v):return ((v.x-center.x)*S,(center.y-v.y)*S,0)
  for b,(l,p,r) in zip(sp.bezier_points,pts):
   b.handle_left_type=b.handle_right_type='FREE'
   b.co=local(p)
   b.handle_left=local(l)
   b.handle_right=local(r)
  cu.materials.append(mat(h))
  o=obj(title,cu,cl)
  o.location=xyz(*center,z)
  o.rotation_euler.x=pi/2
  if bn:parts.append((o,bn))
  z+=.0052+width*.5*S
  return o
 if stroke:lineobj=make(name+' • tinta',line,stroke*2 if paint else stroke)
 if paint:return make(name,paint,0)
 return lineobj
P=draw
def L(name,h,s,w):return P(name,None,s,w,h,False)
def E(name,h,x,y,w,r,stroke=0,line=ink,ang=0):return P(name,h,oval(x,y,w,r,ang),stroke,line)
def batch(items):
 for v in items:P(*v)
sc.view_settings.view_transform='Standard'
sc.render.resolution_x=1440
sc.render.resolution_y=1800
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGBA'
sc.render.fps=30
sc.render.dither_intensity=.55
cam=obj('Retrato • frente',bpy.data.cameras.new('Ortográfica'),studio)
cam.location=xyz(324,297,6)
cam.rotation_euler.x=pi/2
cam.data.type='ORTHO'
cam.data.ortho_scale=560*S
sc.camera=cam
sc.render.filepath=out+'preview.png'
print(sc.render.engine,hasattr(sc,'eevee'))
