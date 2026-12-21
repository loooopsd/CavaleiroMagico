import bpy,math
from math import sin,cos,pi
from mathutils import Vector
D='D:/medieval/biblioteca/personagens/elenco04/'
s=bpy.context.scene
img=bpy.data.images.load(D+'aves.jpg');img.pack()
def mat(name,color,photo=False):
 m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;bs=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
 bs.inputs[0].default_value=(*color,1);bs.inputs['Roughness'].default_value=.48
 if photo:
  tx=t.nodes.new('ShaderNodeTexImage');tx.image=img;t.links.new(tx.outputs[0],bs.inputs[0])
 noise=t.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=68
 b=t.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.22;b.inputs['Distance'].default_value=.0004;t.links.new(noise.outputs[0],b.inputs['Height']);t.links.new(b.outputs[0],bs.inputs['Normal'])
 return m
pluma=mat('Plumagem Flow',(.2,)*3,True);preto=mat('Grafite',(.014,.016,.022));rosa=mat('Escamas',(.36,.07,.08));iris=mat('Âmbar',(.43,.105,.012))
def obj(n,data,parent):
 o=bpy.data.objects.new(n,data);c.objects.link(o);o.parent=parent
 if data is None:o.empty_display_size=.02
 return o
def pt(x,y,z):return Vector(((x-200)*k,y*k,(floor-z)*k))
def loft(n,rows,axis=0,side=0,parent=None,material=pluma):
 verts=[];faces=[];uv=[];N=32
 for i,(a,b,d,r,*off) in enumerate(rows):
  for j in range(N):
   t=j*2*pi/N;q=(b+d)/2+(d-b)*cos(t)/2
   x,z=(a,q) if axis else (q,a)
   y=(off[0] if off else 0)*side+r*sin(t)
   verts.append(pt(x,y,z));uv.append((x/400,1-z/600))
   u=i*N+j;v=i*N+(j+1)%N
   if i:faces.append((u-N,v-N,v,u) if axis else (u,v,v-N,u-N))
 faces.extend([tuple(range(N)),tuple(range(len(verts)-1,len(verts)-N-1,-1))])
 me=bpy.data.meshes.new(n);me.from_pydata(verts,[],faces);me.update()
 import bmesh
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free()
 layer=me.uv_layers.new()
 for l in me.loops:layer.data[l.index].uv=uv[l.vertex_index]
 for f in me.polygons:f.use_smooth=True
 me.materials.append(material);o=obj(n,me,parent or root)
 mod=o.modifiers.new('Curvatura','SUBSURF');mod.levels=2;mod.render_levels=2
 return o
def tube(n,a,b,r,m,parent=None):
 a=pt(*a);b=pt(*b);d=b-a
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10)
 o=bpy.context.object;o.name=n
 for col in list(o.users_collection):col.objects.unlink(o)
 c.objects.link(o);o.parent=parent or root;o.location=(a+b)/2;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.scale=(r*k,r*k,d.length*.55+r*k*.5);o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 return o
for P in [0,1]:
 name=['Corvo','Pombo'][P];c=bpy.data.collections.new(name+' 3D');s.collection.children.link(c)
 k=[.00175,.00119][P];floor=[280,572][P];root=obj(name,None,None)
 body=[(35,295,302,4),(39,278,317,17),(55,263,326,29),(77,250,319,32),(98,229,320,39),(128,191,307,51),(156,158,290,58),(184,141,261,47),(210,164,228,32),(223,192,209,7)] if not P else [(335,281,299,5),(340,271,307,16),(355,259,315,24),(373,255,301,22),(399,246,301,28),(426,212,305,43),(460,166,305,54),(490,132,285,48),(516,150,244,30),(528,195,218,6)]
 loft('Corpo',body)
 loft('Bico',[(307,352,366,7),(321,358,366,5),(329,369,369.4,.3)] if P else [(314,45,66,13),(341,47,62,10),(361,54,61,4),(369,64,64.3,.3)],1)
 for side in [-1,1]:
  x,z,y=(292,348,21) if P else (308,49,24)
  tube('Íris',(x,side*y,z),(x,side*(y+3),z),5,iris if P else preto)
  tube('Pupila',(x,side*(y+3),z),(x,side*(y+5),z),3.3,preto)
  wing=obj('Asa',None,root)
  rows=[(66,502,505,1,10),(109,487,508,5,20),(163,462,506,11,38),(214,423,506,16,48),(254,415,492,14,41),(278,431,466,7,35),(277.9,447,451,1,32)] if P else [(48,217,219,1,10),(98,184,207,5,19),(156,150,200,11,38),(222,102,187,16,48),(263,101,149,14,40),(279,111,125,3,32)]
  loft('Coberturas',rows,1,side,wing)
  pivot=pt(*((248,side*36,448) if P else (251,side*38,128)))
  wing.location=pivot
  for o in wing.children:o.location=-pivot
  m=rosa if P else preto
  y=side*19;x=211+side*7
  tube('Coxa',(x,y,floor-72),(x-1,y,floor-36),10,pluma if False else m)
  tube('Tarso',(x-2,y,floor-41),(x+28,y,floor-6),4,m)
  for j in [-1,0,1,2]:
   end=(x+(0 if j==2 else 68-6*abs(j)),y+(0 if j==2 else j*13),floor-3)
   tube('Dedo',(x+27,y,floor-6),end,2.8,m)
   tube('Unha',end,(end[0]+(-6 if j==2 else 6),end[1],floor-1),1.3,preto)
 for i in range(-4,5):
  tube('Retriz',(193,i*3,floor-82),((53 if P else 22)+abs(i)*6,i*8,floor-(47 if P else 34)-abs(i)*2),5,preto)
 root.location=(.015,0,.34) if not P else (0,0,0)
cam=obj('Estudo',bpy.data.cameras.new('Lente'),None);s.camera=cam;cam.location=(.72,-2,.76);cam.rotation_euler=(Vector((0,0,.37))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=.88
sun=obj('Luz',bpy.data.lights.new('Luz','AREA'),None);sun.location=(.4,-.8,1.4);sun.data.energy=42;sun.data.shape='DISK';sun.data.size=1.3;sun.rotation_euler=(Vector((0,0,.3))-sun.location).to_track_quat('-Z','Y').to_euler()
s.world=bpy.data.worlds.new('Estudio');s.world.color=(.38,.4,.44);s.render.resolution_x=540;s.render.resolution_y=720;s.render.resolution_percentage=100;s.eevee.taa_render_samples=8
for o in (cam,sun):s.collection.objects.link(o);c.objects.unlink(o)
for a in bpy.context.screen.areas:
 if a.type=='VIEW_3D':a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.overlay.show_overlays=False

