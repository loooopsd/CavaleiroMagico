import bpy,sys,glob,random,os,json
from math import *
from mathutils import Vector, Matrix
D='D:/medieval/biblioteca/'
out=D+'cenarios/colina_torre/'
sys.path.insert(0,D+'ferramentas')
import luz_real as LR,vento,ph_veg
B=bpy.data
S=B.scenes.new('Colina da Torre • v01')
bpy.context.window.scene=S
random.seed(42)
U=random.uniform
def group(n):
 global C
 C=B.collections.new(n);S.collection.children.link(C)
def obj(n,d,p=(0,0,0)):
 o=B.objects.new(n,d);C.objects.link(o);o.location=p;return o
def mesh(n,v,f,m,p=(0,0,0),be=0):
 d=B.meshes.new(n);d.from_pydata(v,[],f);d.materials.append(m);d.update()
 o=obj(n,d,p)
 if be:
  mod=o.modifiers.new('Arestas','BEVEL');mod.width=be;mod.segments=2
 return o
def mat(n,t,col,scale=2,mix=.45,metal=0):
 m=B.materials.new(n);m.use_nodes=True
 nt=m.node_tree;new=nt.nodes.new;link=nt.links.new
 bs=nt.nodes.get('Principled BSDF');bs.inputs['Metallic'].default_value=metal
 tc=new('ShaderNodeTexCoord');tc.location=(-1250,0)
 vec=new('ShaderNodeVectorMath');vec.operation='SCALE';vec.inputs['Scale'].default_value=1/scale;vec.location=(-1020,0);link(tc.outputs['Object'],vec.inputs[0])
 def tex(k,y):
  im=new('ShaderNodeTexImage');im.image=B.images.load(glob.glob(D+'texturas/'+t+'/*_'+k+'_*.jpg')[0],check_existing=True)
  if k!='diff':im.image.colorspace_settings.name='Non-Color'
  im.location=(-810,y);im.projection='BOX';im.projection_blend=.22;link(vec.outputs[0],im.inputs[0]);return im.outputs[0]
 a=new('ShaderNodeMixRGB');a.location=(-470,360);a.inputs[0].default_value=mix;a.inputs[2].default_value=LR.hexcol(col);link(tex('diff',400),a.inputs[1]);link(a.outputs[0],bs.inputs[0])
 link(tex('rough',80),bs.inputs['Roughness'])
 b=new('ShaderNodeBump');b.location=(-440,-260);b.inputs['Strength'].default_value=.42;b.inputs['Distance'].default_value=.065;link(tex('disp',-260),b.inputs['Height']);link(b.outputs[0],bs.inputs['Normal'])
 m.diffuse_color=LR.hexcol(col);return m
grass=mat('Prado','leafy_grass','83AB39',3,.54)
dirt=mat('Trilha','stony_dirt_path','C68D52',2,.54)
mud=mat('Barro','brown_mud_03','65361D',2,.33)
water=mat('Riacho','mossy_rock','207487',2,.82,.32)
pool=mat('Lama molhada','brown_mud_03','754323',3,.7,.23)
for m in [water,pool]:
 nt=m.node_tree;bs=nt.nodes.get('Principled BSDF');r=bs.inputs['Roughness'];nt.links.remove(r.links[0]);r.default_value=.13
 b=next(n for n in nt.nodes if n.type=='BUMP');b.inputs['Distance'].default_value=.012
 vec=next(n for n in nt.nodes if n.type=='VECT_MATH');v=vec.inputs[1];vec.operation='ADD';v.driver_add('default_value',0).driver.expression='frame*0.003' if m==water else 'frame*0.0002'
def grid(n,a,b,fn,m):
 v=[fn(i/a,j/b) for j in range(b+1) for i in range(a+1)]
 f=[(k,k+1,k+a+2,k+a+1) for j in range(b) for k in range(j*(a+1),j*(a+1)+a)]
 return mesh(n,v,f,m)
def stream(x):return -43+3*sin(x*.19)
def h(x,y):
 r=hypot(x,y);d=abs(y-stream(x))
 z=-min(8,max(0,r-19)**1.6*.049)+min(1,max(0,r-19)/17)*(1.1*sin(x*.22)+.8*sin(y*.22))
 z+=max(0,min(1,(r-55)/90))*(14+10*sin(x*.052+y*.023)+7*cos(y*.067)+4*sin(x*.131-y*.05))
 return z+(min(1,d/8)**.65-1)*(z+9.3) if d<8 else z
group('01 • Colina e vale')
g=grid('Colina',440,440,lambda u,v:(220*u-110,220*v-110,h(220*u-110,220*v-110)),grass)
g.data.polygons.foreach_set('use_smooth',[True]*len(g.data.polygons))
for i in range(4):
 def far(u,v):
  x=(u-.5)*(220+660*v);y=-110-v*330
  for _ in range(i):x,y=-y,x
  return x,y,h(x,y)-.06
 grid('Serra',220,90,far,grass)
def path(y):return 3.6*sin((y+3)*.24)*(min(1,abs(y+3)*.14))
def road(u,v):
 y=-90+87.25*v;x=path(y)+(u-.5)*(2.3+.27*sin(y*1.8)+U(-.13,.13))
 return x,y,h(x,y)+.038
grid('Caminho do vale',12,390,road,dirt)
def spot(n,x,y,a,b,z,m):
 def pt(u,v):
  t=u*tau;r=(1+.08*sin(5*t)+.04*cos(9*t))*v
  return x+a*r*cos(t),y-b*r*sin(t),z+.009*(1-v)
 return grid(n,80,8,pt,m)
spot('Terreiro',0,-5,3.4,2.36,.056,dirt)
spot('Margem de barro',3.45,-2.52,2.03,1.53,.074,mud)
spot('Poça',3.55,-2.57,1.73,1.23,.093,pool)
group('02 • Travessia')
grid('Água corrente',500,10,lambda u,v:(200*u-100,stream(200*u-100)+5*v-2.5,-8.76),water)
group('03 • Piquenique')
for i in range(7):
 x=U(13,17);y=U(-5,-2);spot('Terra exposta',x,y,.21,.15,.014,dirt);spot('Formigueiro',x,y,.052,.045,.029,mud)
