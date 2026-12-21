"""Kit das Galerias da Coroa. Eixo local X aponta para o tesouro."""
import bpy,sys,random,math,importlib,json
from math import sin,cos,pi,atan2,sqrt
from mathutils import Vector,Euler
from pathlib import Path
import kit_interior as I
importlib.reload(I)
D=Path(__file__).resolve().parents[1]/'cenarios'/'masmorra'
L=json.loads((D/'layout.json').read_text(encoding='utf8'))
R=L['salas']
B=I.B
A='pedra_int';P='pedra_piso';T='pedra_lisa';W='madeira_esc';F='ferro';G='ki_ouro';J='ki_latao';Q=pi/2
def col(n,parent):
 c=bpy.data.collections.new(n);parent.children.link(c);return c
def setup():
 global sc,root,kit,cams,M,cache
 sc=bpy.data.scenes.new('Galerias da Coroa')
 bpy.context.window.scene=sc
 root=col('MASMORRA',sc.collection);kit=col('KIT',sc.collection);cams=col('CAMERAS',sc.collection)
 sc.render.fps=30;sc.frame_end=1950;sc.frame_start=0;sc.render.resolution_x=1080;sc.render.resolution_y=1920
 cache={};M=I.mats()
 for k,h,e in [('ciano','#16EDFF',2),('runa','#17FCE1',1.6),('violeta','#BC45FF',2),('fogo','#FF6308',5),('brasa','#FFDE61',9),('poeira','#FFE7A8',1.7),('sombra','#162035',0),('osso','#EADAC3',0),('agua','#187E99',0.06),('esmeralda','#2CEB86',.7),('rubi','#E02C45',.4)]:
  M[k]=I.pmat('mas_'+k,h,.11 if k=='agua' else .38,.38 if k=='agua' else 0,emit=(h,e))
 v=next(x for x in M['runa'].node_tree.nodes if x.type=='BSDF_PRINCIPLED')
 v.inputs['Emission Strength'].driver_add('default_value').driver.expression='1.7+0.55*sin(frame/12)'
 print(sc.name,len(M),set([A,P,T,W,F,G,J,'pedra_cinza','tapete_verm','grama'])-set(M))
def box(b,m,x,y,z,w,d,h,r=0,rot=(0,0,0)):
 b.box(m,(x,y,z),(w,d,h),rot=rot,bevel=min(r,w*.3,d*.3,h*.3))
def obj(b,n,c,p=(0,0,0),a=0):
 o=b.obj(n,c,M);o.location=p;o.rotation_euler.z=a;return o
def piece(n,fn):
 if n not in cache:
  k=col('KIT_masmorra_'+n,kit);b=B();fn(b);obj(b,k.name,k);cache[n]=k
 return cache[n]
def put(c,k,p,a=0,s=1,name=None):
 o=bpy.data.objects.new(name or k.name[13:],None);c.objects.link(o);o.instance_type='COLLECTION';o.instance_collection=k;o.location=p;o.rotation_euler.z=a;o.scale=(s,s,s) if isinstance(s,(float,int)) else s;o.empty_display_size=.08;return o
def arch(b,r=1.65,h=2.35,t=.25):
 for i in (-1,1):
  for j in range(5):box(b,A,i*(r+t/2),0,h*(j+.5)/5,t,.4,h/5-.012,.02)
  for z in (.13,h-.1):box(b,T,i*(r+t/2),0,z,t+.14,.52,.2,.02)
 for j in range(17):
  a=pi*(j+.5)/17;rr=r+t/2
  box(b,T if j in (0,8,16) else A,rr*cos(a),0,h+rr*sin(a),t*(1.35 if j==8 else 1),.43,rr*pi/17*.986,.018,(0,-a,0))
def pillar(b):
 for z,r,h in [(.14,.72,.28),(.39,.6,.22),(.53,.55,.06),(3.45,.55,.1),(3.65,.63,.3),(3.9,.74,.2)]:
  box(b,T,0,0,z,2*r,2*r,h,.038)
 for j in range(6):b.cyl(A,(0,0,.56+(j+.5)*2.84/6),.51,2.84/6-.008,12,smooth=False)
 for z in (.63,3.31):b.cyl(J,(0,0,z),.54,.078,16)
 for j in range(8):b.cyl('pedra_cinza',(.47*cos(j*pi/4),.47*sin(j*pi/4),1.95),.067,2.5,8)
def fire(b):
 for x,y,h in [(0,0,.53),(.085,.02,.28),(-.08,-.03,.31)]:
  b.cyl('fogo',(x,y,h/2),.105,h,8,r2=.004,rot=(0,x*3,0))
 b.sphere('brasa',(0,0,.07),.115,2,scale=(1,1,1.6))
def torch(b):
 b.cyl(F,(0,0,0),.19,.06,12,rot=(Q,0,0))
 box(b,F,0,-.16,0,.09,.34,.09,.02)
 b.cyl(W,(0,-.28,.09),.055,.73,10,r2=.09)
 for z in (-.2,.22,.38):b.cyl(J,(0,-.28,z),.1,.055,12)
 b.cyl(F,(0,-.28,.46),.095,.16,10,r2=.18)
def pile(b):
 rng=random.Random(77)
 for j in range(-7,8):
  for i in range(-7,8):
   x=(i+.5*(j%2))*.127;y=j*.112;d=sqrt(x*x+y*y)
   if d>.86:continue
   h=max(1,int(20*(.88-d)*rng.uniform(.78,1.15)))
   for l in range(h):
    b.cyl(G if rng.random()>.18 else J,(x,y,.026*(l+.5)),.061,.026,10,smooth=False)
   if rng.random()<.065:b.cyl(rng.choice(['rubi','ciano','esmeralda']),(x,y,h*.026+.043),.056,.086,6,r2=.025,smooth=False)
def basekit():
 piece('pilar',pillar);piece('arco',arch);piece('chama',fire);piece('tocha',torch);piece('pilha',pile)
 piece('barril',lambda b:I.barril(b,(0,0,0)));piece('caixa',lambda b:I.caixote(b,(0,0,0),.84))
 piece('saco',lambda b:I.saco(b,(0,0,0)));piece('vaso',lambda b:I.pote(b,(0,0,0),.25,.62))
 piece('lustre',lambda b:I.lustre(b,(0,0,0),.78,9))
 piece('vela',lambda b:I.vela(b,(0,0,0),.36))
 print(list(cache))

