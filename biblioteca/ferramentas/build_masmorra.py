"""No Blender visível, importar kit_masmorra, chamar setup/basekit e depois montar por grupos."""
from kit_masmorra import *
from math import ceil
import kit_masmorra as K
def part(n,b,p=(0,0,0),a=0):
 return obj(b,'INT_'+id+'_'+n,C,pt(*p),a)
def pt(x,y,z):return X+x,Y+y,Z+z
def ins(k,x,y,z=0,a=0,s=1,name=None):
 return put(C,cache[k] if isinstance(k,str) else k,pt(x,y,z),a,s,name)
def cam(n,p,t,l=18):
 o=I.camera(cams,n,pt(*p),pt(*t),l);o.data.sensor_fit='VERTICAL';o.data.sensor_height=36;o.data.clip_start=.025;o['sala']=id;return o
def light(x,y,z,power,cor='#FF9945',size=.45):
 o=I.luz_pontual(C,'Facho_'+id,pt(x,y,z),cor,power,size);o.data.use_custom_distance=True;o.data.cutoff_distance=min(30,max(5,sqrt(power)*.52));return o
def area(x,y,z,power,cor='#82C5FF',size=5,target=None):
 o=I.luz_area(C,'Banho_'+id,pt(x,y,z),pt(*(target or (x,y,0))),cor,power,(size,size));return o
def torch(x,y,z,sign,power=170):
 ins('tocha',x,y,z,0 if sign>0 else pi)
 o=ins('chama',x,y-.28*sign,z+.53);o.driver_add('scale',2).driver.expression=f'1+0.16*sin(frame*.44+{abs(x)})+.09*cos(frame*.72)'
 l=light(x,y-.54*sign,z+.62,power)
 l.data.driver_add('energy').driver.expression=f'{power}*(1+.07*sin(frame*.44+{abs(x)}))'
def plate(n,p,d,m=A,r=.025):
 b=B();box(b,m,0,0,0,*d,r);return part(n,b,p)
def wallpiece(w,h):
 def build(b):
  box(b,'sombra',0,.07,h/2,w,.07,h)
  rows=max(1,round(h/.54))
  for j in range(rows):
   count=max(1,round(w/1.05)+(j%2 if w>1.8 else 0));u=w/count;v=h/rows
   for i in range(count):
    box(b,random.choice([A,A,A,'pedra_base',P]),(i+.5)*u-w/2,0,(j+.5)*v,u-.008,.18+random.uniform(0,.026),v-.01,.027)
 return piece(f'parede_{w:.2f}_{h:.2f}',build)
def surf(b,x,y,z,w,d,m=P):
 box(b,m,x,y,z-.093,w-.006,d-.006,.186,.019)
def wall(x,y,w,h,a,z=0):
 if w<.03 or h<.03:return
 n=ceil(w/4);u=w/n
 for j in range(n):
  t=(j+.5)*u-w/2;ins(wallpiece(u,h),x+t*cos(a),y+t*sin(a),z,a)
def gaps(side):
 for e in L['portas']:
  if id not in (e['de'],e['para']):continue
  x,y,z=e['xyz'];x-=X;y-=Y
  if abs([y-DY,-x-DX,-y-DY,x-DX][side])<.01:yield [x,y,-x,-y][side],e['vao'][0],z-Z
def walls():
 for side in range(4):
  if id=='entrada' and side!=3:continue
  a=side*Q;u,v=(DX,DY) if side%2==0 else (DY,DX)
  t=-u
  def strip(start,end,z,h):
   m=(start+end)/2
   wall(m*cos(a)-(v-.12)*sin(a),m*sin(a)+(v-.12)*cos(a),end-start,h,a,z)
  for m,w,z in sorted(gaps(side)):
   strip(t,m-w/2,0,H);strip(m-w/2,m+w/2,3.4,H-3.4)
   if id!='entrada':
    ins('arco',m*cos(a)-(v-.37)*sin(a),m*sin(a)+(v-.37)*cos(a),0,a,(w/3.3,.65,.855))
   t=m+w/2
  strip(t,u,0,H)
def piso():
 b=B();nx=round(DX*1.6);ny=round(DY*1.6)
 if id=='sala_piso_falso':nx=ny=6
 if id=='entrada':nx=ny=1
 for i in range(nx):
  for j in range(ny):
   u=2*DX/nx;v=2*DY/ny;x=(i+.5)*u-DX;y=(j+.5)*v-DY
   if id=='sala_piso_falso' and (i,j)==(3,3):continue
   if id=='cisterna' and abs(x)>2 and abs(y)>2:continue
   surf(b,x,y,0,u,v,('grama' if id=='entrada' else (T if (i+j)%2==0 else 'pedra_base') if id=='sala_piso_falso' else random.choice([P,P,P,A])))
 if id!='entrada':
  if id=='sala_piso_falso':
   for s in (-1,1):
    box(b,A,s*3.75,0,H+.12,4.5,12,.24);box(b,A,0,s*3.75,H+.12,3,4.5,.24)
   box(b,A,0,0,H+.8,3,3,.2)
  else:box(b,A,0,0,H+.18,2*DX,2*DY,.36)
 part('piso_e_cobertura',b)
def corr():
 slope=(Z-end)/(2*DX);incl=atan2(slope,1);curve=id=='corredor_fuga';stone=id=='corredor_pedra';dart=id=='corredor_dardos'
 def offset(x):return .46*(1+cos(pi*x/DX)) if curve else 0
 b=B();N=int(DX*2)
 for i in range(N):
  x=i+.5-DX;y=offset(x);z=-slope*(x+DX);a=atan2(offset(x+.5)-offset(x-.5),1)
  for s in (-1,1):ins(wallpiece(1.02,H+.12),x,y+s*(DY+.11),z-.06,a+(pi if s<0 else 0))
  if not (stone and i==9):
   for j in range(3):
    box(b,P if j==1 else A,x,y+(j-1)*DY*2/3,z-.105,1.003,DY*2/3-.006,.21,.016,(0,incl,0))
  else:
   plate('botao',(x,0,z-.105),(1,DY*2/3-.01,.21),P).rotation_euler.y=incl
   for s in (-1,1):box(b,A,x,s*DY*2/3,z-.105,1,DY*2/3,.21,.016,(0,incl,0))
  if not (stone and 24<=i<28):box(b,A,x,y,z+H+.127,1.01,DY*2+.33,.25,.008,(0,incl,0))
  if stone:
   for s in (-1,1):box(b,'pedra_base',x,s*.72,z+.006,1.003,.12,.012,.002,(0,incl,0))
  if i%4==2:
   if not dart:
    ins('arco',x,y,z,Q,(DY/1.65,.9,H/4.1))
   for s in (-1,1):
    if not stone and not dart:torch(x-.72,offset(x-.72)+s*DY,2.12,s,110)
    elif s==1:light(x,y+.8,z+H-.76,250,'#FFAE62')
   area(x,y,z+H-.42,175 if not stone else 330,'#6CC6FF',2.5,(x,y,z))
 if stone:
  plate('alcapao',(0,0,H-(Z-end)/2+.125),(4.008,4.4,.25)).rotation_euler.y=incl
  for y in (-2.28,2.28):box(b,A,0,y,5.5,4.2,.16,5)
  for x in (-2.1,2.1):box(b,A,x,0,5.5,.2,4.4,5)
  box(b,A,0,0,8,4.4,4.7,.2)
  cam('v3_pedra_frente',(19,0,-2.11),(-2,0,.05),16)
  cam('v3_pedra_lateral',(2,-2.04,-.28),(1,.2,-.13),12)
 if dart:
  for j in range(12):
   s=(-1)**j;x=(j//2)*4-10;z=1.35+.18*(j%2)
   h=B();h.ring(J,(0,0,0),.24,.149,.096,24);h.cyl('sombra',(0,0,-.04),.15,.025)
   o=part(f'furo_{j+1:02}',h,(x,s*(DY-.052),z));o.rotation_euler.x=s*Q
  for s in (-1,1):
   h=B();h.ring(F,(0,0,0),.07,.048,.025,14);part('gancho_fio',h,(-12,s*1.14,.25)).rotation_euler.y=Q
  cam('v3_dardos_lateral',(-10,-1.06,1.28),(-9.9,1.1,1.41),13)
 if curve:cam('v3_fuga',(0,-.51,1.26),(1,1.64,1.35),12)
 if id=='corredor_tochas':cam('v3_corredor_tochas',(6,0,.67),(19,0,1.72),19)
 part('galeria',b);cam(id,(-DX+1,offset(-DX+1),1.52),(0,offset(0),1.65-(Z-end)/2),18)
def begin(n):
 global C,id,X,Y,Z,DX,DY,H,end
 id=n;r=R[n];X,Y=r['centro'];w,d,H=r['dim'];DX=w/2;DY=d/2;Z=r['z'];end=r['z_final']
 random.seed(300+list(R).index(n));C=col('ENTRADA' if n=='entrada' else 'MAS_'+n,root);C['id']=id
def group(start,stop):
 for n in list(R)[start:stop]:
  begin(n)
  if n.startswith('corredor'):corr()
  elif n.startswith('escada'):stairs()
  elif n=='sala_fecha':fechar()
  else:
   piso();walls();decor()
  print(n,len(C.objects))

def drive(o,key,i,expr):
 fc=o.driver_add(key,i);d=fc.driver;v=d.variables.new();v.name='f';v.targets[0].id_type='SCENE';v.targets[0].id=sc;v.targets[0].data_path='["fecho"]';d.expression=expr
def fechar():
 sc['fecho']=0.;sc.id_properties_ui('fecho').update(min=0,max=1,description='0 aberta / 1 recolhida')
 plate('base',(0,0,-.14),(8,8,.28),P)
 for i in range(4):
  s=1 if i in (0,3) else -1;a=i*Q;b=B();w=3.2 if i==1 else 2.4 if i==3 else 0
  for j in range(8):
   for l in range(10):
    x=j-3.5
    if abs(x)<w/2 and l<7:continue
    box(b,A,x,0,l*.5+.25,.987,.19,.493,.024)
  if w:
   for k in (-1,1):
    box(b,T,k*(1+w/4),0,1.75,2-w/2,.20,3.5,.018)
    box(b,J,k*(w/2+.05),-.113,1.75,.10,.04,3.5,.015)
   box(b,J,0,-.112,3.53,w+.2,.04,.11)
  for j in range(-3,4):
   if abs(j)<2 and w:continue
   box(b,'sombra',j,-.104,2.38,.78,.04,2.82,.016)
   for l in range(3):
    z=1.52+l*.86
    for k in (-1,1):
     for r in (-1,1):box(b,'runa',j+k*.104,-.135,z+r*.14,.045,.024,.37,.005,(0,-r*k*.64,0))
    box(b,'runa',j,-.14,z,.04,.024,.74)
  o=part('parede_'+str(i+1),b,(-3.89*sin(a),3.89*cos(a),0),a)
  drive(o,'location',1-i%2,f'{X if i%2 else Y}+{s}*(3.89-3.18*f)')
  drive(o,'scale',0,'1-.823*f');drive(o,'scale',2,'1-.54*f')
 teto=plate('teto',(0,0,5.12),(8,8,.24));drive(teto,'location',2,f'{Z+5.12}-2.7*f')
 for i in range(2):drive(teto,'scale',i,'1-.823*f')
 b=B()
 for j in range(8):box(b,W,0,.15+j*.3,1.72,.15,.294,3.44,.02)
 for z in (.32,1.65,3.02):
  box(b,F,-.089,1.2,z,.06,2.37,.17,.02)
  for y in (.14,.57,1.84,2.26):b.cyl(J,(-.133,y,z),.058,.052,12,rot=(0,Q,0))
 o=part('porta',b,(3.89,-1.2,0));drive(o,'location',0,f'{X+3.89}-3.18*f');drive(o,'location',1,'-1.2*(1-.823*f)');drive(o,'scale',1,'1-.823*f');drive(o,'scale',2,'1-.54*f')
 b=B();box(b,J,0,.18,0,.12,1.02,.12,.03);b.cyl(G,(0,0,0),.15,.17,16,rot=(0,Q,0))
 t=part('trava',b);t.parent=o;t.location=(-.21,1.84,1.65)
 b=B();box(b,A,0,0,.36,.58,.58,.72,.035);box(b,J,0,0,.74,.64,.64,.09,.025)
 o=part('suporte',b,(-2.95,2.95,0))
 for i in range(2):drive(o,'location',i,f'{[X,Y][i]}+{[-2.95,2.95][i]}*(1-.94*f)')
 b=B();b.cyl(J,(0,0,.36),.044,.72);b.sphere('rubi',(0,0,.75),.14)
 t=part('alavanca',b);t.parent=o;t.location=(0,0,.78);t.rotation_euler.y=.46
 area(0,0,4.64,530);light(2,-2,2.7,270);light(-2,2.5,2.2,150)
 cam(id,(-3,-2.5,1.56),(3,.4,1.9),14)
 cam('v3_sala_fecha_cima',(0,0,4.84),(0,0,0),5.7)
 cam('v3_trava_macro',(2.52,.19,1.8),(3.71,.78,1.65),24)
 cam('v3_alavanca',(-1.69,1.6,1.58),(-2.92,2.95,1),22)
def stairs():
 b=B()
 if id=='escada_espiral':
  N=80
  for i in range(N):
   a=pi+(i+.5)*(3.5*pi)/N;z=-12*(i+1)/N
   box(b,P,4.5*cos(a),4.5*sin(a),z-.13,3.4,.91,.26,.017,(0,0,a))
   b.cyl(F,(6.05*cos(a),6.05*sin(a),z+.48),.042,.96,8)
   box(b,J,6.05*cos(a),6.05*sin(a),z+.96,.09,.86,.09,.018,(.18,0,a))
   if i%10==0:light(4.6*cos(a),4.6*sin(a),z+2,350,'#FFBF73')
  box(b,P,-7,0,-.11,2,3.2,.22);box(b,P,0,7,-12.12,3.2,2,.24)
  b.cyl(A,(0,0,-3.5),2.9,17,28);box(b,A,0,0,-12.6,16,16,.32);box(b,A,0,0,4.7,16,16,.3)
  wall(0,-7.86,16,17,pi,-12.4);wall(7.86,0,16,17,3*Q,-12.4)
  for s in (-1,1):
   wall(-7.86,s*4.6,6.8,17,Q,-12.4);wall(s*4.6,7.86,6.8,17,0,-12.4)
  wall(-7.86,0,2.4,12.4,Q,-12.4);wall(-7.86,0,2.4,1.2,Q,3.4);wall(0,7.86,2.4,13.2,0,-8.6)
  cam(id,(-5,1,2),(-4.1,-3,-1),13)
 else:
  a=0 if id=='escada_1' else Q;length=16 if not a else 24
  for i in range(length*3):
   x=(i+.5)/3-length/2;z=-(i+1)/6
   box(b,P,x,0,z-.16,.333,4,.32,.013)
   if i%12==0:
    for s in (-1,1):ins(wallpiece(4,7),(x+1.84)*cos(a)-s*1.88*sin(a),(x+1.84)*sin(a)+s*1.88*cos(a),z-2,a)
    light(x*cos(a),x*sin(a),z+2.7,240,'#FFC086' if i%24 else '#76C7FF')
  box(b,A,0,0,H-length/4,1.119*length,4,.28,.01,(0,atan2(1,2),0))
  cam(id,(-(length/2-1)*cos(a),-(length/2-1)*sin(a),1.2),(0,0,1-length/4),15)
  part('degraus',b,a=a);return
 part('helice',b)
def ph(asset,prefix):
 k=col('KIT_masmorra_'+asset,kit)
 with bpy.data.libraries.load(str(next((D.parents[1]/'modelos'/'polyhaven'/asset).glob('*.blend')))) as (src,dst):dst.objects=[prefix]
 ob=dst.objects[0];k.objects.link(ob);ob.parent=None;ob.location=(0,0,0);bpy.context.view_layer.update()
 pts=[ob.matrix_basis@Vector(v) for v in ob.bound_box];lo,hi=[Vector([f(v[j] for v in pts) for j in range(3)]) for f in (min,max)]
 scale=1/max(hi.z-lo.z,.001);ob.scale*=scale;ob.location=(-scale*(lo.x+hi.x)/2,-scale*(lo.y+hi.y)/2,-lo.z*scale)
 cache[asset]=k
def nature():
 for k,p in [('rock_moss_set_01','rock_moss_set_01_rock06'),('boulder_01','boulder_01_LOD2'),('fern_02','fern_02_a'),('shrub_01','shrub_01_i_LOD2')]:ph(k,p)
 print('PH',len(cache))

def disk(b,r,z,h,m):b.cyl(m,(0,0,z+h/2),r,h,32,smooth=False)
def standard():
 colr={'cripta':'#3595FF','sala_ritual':'#A465FF','cisterna':'#30CEFF','esgoto_gruta':'#4CFAB0','forja_anao':'#FF793A','biblioteca_arquivo':'#FFC58C','salao_tesouro':'#FFDB87'}.get(id,'#74C4FF')
 area(0,0,min(H-.5,8),DX*DY*13,colr,min(DX*1.4,10))
 for s in (-1,1):
  for r in (-1,1):
   torch(s*(DX-.98),r*(DY-.25),2.1,r,290)
   if id not in ['esgoto_gruta','cisterna','salao_tesouro','cripta','trono_chefao']:
    ins('barril',s*(DX-.63),r*(DY-.64));ins('vaso',s*(DX-1.4),r*(DY-.57));ins('caixa',s*(DX-.73),r*(DY-1.65))
  if id not in ['sala_piso_falso','esgoto_gruta','salao_tesouro','cisterna']:
   ins('arco',s*(DX-.52),0,0,Q,(DY/1.95,1,H/4.35))
 o=I.teia(C,M,pt(-DX+.28,DY-.29,H-.05),1.35);o.driver_add('rotation_euler',0).driver.expression='.065*sin(frame/24)'
 b=B()
 for i in range(88):b.sphere('poeira',(random.uniform(-DX*.76,DX*.76),random.uniform(-DY*.76,DY*.76),random.uniform(.5,H-.7)),.008,1)
 o=part('poeira',b);o.driver_add('location',2).driver.expression=f'{Z}+.25*sin(frame/47)'
 cam(id,(-DX+1,0,1.68),(2,0,min(2.7,H/2)),14)
def front():
 b=B()
 for s in (-1,1):
  for j in range(3):
   ins('boulder_01',5.8-j*1.6,s*(5.6+j*.52),-.28,j*.16,(4.4,3.35,6.3-j*1.48))
   ins('rock_moss_set_01',1.3-j*1.8,s*(3.94+j*1.25),-.18,j*.46,(1.7,1.25,1.98-j*.31))
  for j in range(20):
   x=random.uniform(-7.3,3.6);y=s*random.uniform(2.9,7.55)
   ins('fern_02' if j%3 else 'shrub_01',x,y,-.025,j,random.uniform(.62,1.65))
  torch(6.62,s*2.4,2.2,s)
  for j in range(7):box(b,A,6.94,s*2.19,.36+j*.72,1.52,1.04,.714,.055)
  box(b,T,6.94,s*2.19,4.79,1.75,1.28,.34,.035)
  for j in range(7):
   x=4.7+.3*sin(j*.63);y=s*(3.12+.2*sin(j));b.cyl('tronco',(x,y,.27+j*.53),.06+j*.024,.84,8,rot=(.14,.3*cos(j*.63),0))
 ins('arco',6.14,0,0,Q,(1.02,2.7,1.27))
 ins('rock_moss_set_01',6.1,0,4.99,.1,(1.91,2.15,2.55))
 box(b,T,6.83,0,5.12,1.82,5.77,.36,.055)
 for i in range(1650):
  x=random.uniform(-7.9,4.8);y=random.uniform(-7.9,7.9)
  if abs(y)>1.85:b.cyl('grama',(x,y,.055),.028,.17,3,r2=.001,rot=(random.uniform(-.42,.42),.25,0))
 part('encosta',b)
 cam(id,(-7.64,-.6,1.52),(6,0,2.9),17);cam('v3_saida',(7.64,.2,1.5),(-6,0,1.04),14)
def mainroom(b):
 if id=='vestibulo':
  I.escudo_parede(b,(0,DY-.28,2.65),.88)
  box(b,'papel',2,DY-.29,1.6,1.54,.06,1.14)
  I.texto(C,M,'PERIGO',pt(2,DY-.33,1.65),.31)
  g=B()
  for i in range(-5,6):box(g,F,0,i*.3,.95,.08,.08,1.9)
  for z in (.15,1.03,1.8):box(g,J,0,0,z,.13,3.3,.12,.018)
  part('grade',g,(DX-.67,0,3.22))
  ins('lustre',0,0,4.65)
 if id=='sala_bau':
  for s in (-1,1):
   for r in (-1,1):
    ins('pilar',s*3.86,r*3.62,0,0,(1.12,1.12,H/4))
    box(b,'tapete_verm',s*3.86,r*3.02,4.92,1.06,.044,3.61)
    for k in (-1,1):box(b,J,s*3.86+k*.476,r*2.99,4.92,.035,.018,3.59)
    ins('pilha',s*3.18,r*2.77,0,.26,.85)
   ins('arco',s*3.86,0,0,Q,(2.18,1.7,1.65))
   ins('pilha',4.8,s*2.36,0,.55,1.15)
  for i in range(3):b.cyl(T if i!=1 else J,(3.6,0,.095+.19*i),1.64-.22*i,.19,12,smooth=False)
  area(3.6,0,5.84,970,'#FFCC73',2.2);ins('lustre',3.6,0,5.9)
  cam('v3_sala_bau',(-1.5,-.54,.51),(3.65,0,1.28),20)
 if id=='sala_piso_falso':
  plate('laje',(1,1,-.093),(1.994,1.994,.186),T)
  box(b,A,1,1,-2.64,2.5,2.5,.28)
  for s in (-1,1):
   box(b,A,1+s*1.1,1,-1.34,.2,2.4,2.32);box(b,A,1,1+s*1.1,-1.34,2,.2,2.32)
   for j in (-1,1):
    g=B();g.ring(F,(0,0,0),.3,.21,.098);part('anel',g,(s*1.9,j*1.9,H-.22)).rotation_euler.x=Q
  for j in range(7):
   x=1 if j==0 else 1+.64*cos(j*pi/3);y=1 if j==0 else 1+.64*sin(j*pi/3)
   g=B();g.ring(J,(0,0,.046),.155,.103,.092,16);g.cyl('sombra',(0,0,.007),.104,.014)
   part(f'encaixe_{j+1}',g,(x,y,-2.5))
  light(1.5,1.6,-1.2,37,'#73CFFF',.32);light(.48,.72,-1.46,32)
  cam('v3_piso_cima',(0,0,7.74),(0,0,0),7);cam('v3_espetos_macro',(1,.4,-.56),(1,1,-2.47),12)
 if id=='salao_tesouro':
  for s in (-1,1):
   for x in range(-15,16,6):
    ins('pilar',x,s*7.5,0,0,(3.5,3.5,6.25))
    ins('arco',x,0,0,Q,(4.55,5,6))
    light(x,s*5.1,4,1200,'#FFAC40',1)
    area(x,s*11,11,1800,'#68C5FF',6)
    for y in (4.65,11.5,16):
     h=random.uniform(2,3.44) if y!=4.65 else 1.85
     ins('pilha',x,s*y,0,x,(h,h,h*2.6))
   for j in range(7):ins('pilha',17,s*(2.65*j),0,0,(2.5,2.5,6))
  for j in range(10):ins('pilha',4+3.6*cos(j*pi/5),3.6*sin(j*pi/5),0,j,(2.23,2.23,5.5))
  ins('pilha',4,0,0,0,(2.72,2.72,9),'INT_salao_tesouro_monticulo')
  for z,r,m in [(24.85,5.4,J),(24.67,4.9,'brasa')]:b.cyl(m,(4,0,z),r,.2,16)
  for j in range(8):box(b,J,4,0,24.5,10,.13,.19,0,(0,0,j*pi/8))
  area(4,0,15,11500,'#FFD473',7);light(4,0,6,2350,'#FFCF56',2)
  cam('v3_tesouro_zoomout',(-18.8,0,3.45),(4,0,7.4),13.7)
def decor():
 if id=='entrada':front();return
 standard();b=B()
 if id in list(R)[:11]:mainroom(b)
 else:side(b)
 if len(b.bm.verts):part('detalhes',b)
 else:b.bm.free()

def lighting():
 import luz_real as LR
 importlib.reload(LR);sc.camera=bpy.data.objects['CAM_v3_sala_bau'];LR.preparar('dia')
 LR.apontar_sol(cam=bpy.data.objects['CAM_entrada'],rel=48)
 sc.render.resolution_percentage=100;sc.render.use_persistent_data=True;sc.render.use_overwrite=False
 sc.render.image_settings.file_format='PNG'
 print(sc.render.engine,sc.world.name,sc.render.resolution_x,sc.render.resolution_y)
def save(n):
 path=D/n
 if path.exists():raise FileExistsError(path)
 bpy.context.view_layer.update();bpy.data.libraries.write(str(path),{sc},fake_user=True,compress=True,path_remap='ABSOLUTE')
 print(path,path.stat().st_size)

def juntas():
 c=bpy.data.collections['MAS_sala_piso_falso'];b=B()
 for x,y,w,h in [(-3,0,6,12),(4,0,4,12),(1,-3,2,6),(1,4,2,4)]:
  box(b,'pedra_base',x,y,-.096,w+.0002,h+.0002,.122)
 for x in (-6,6):box(b,P,x,0,-.08,.16,3.15,.1)
 obj(b,'INT_rejunte',c,(78,0,-8))
 bpy.data.objects['CAM_v3_dardos_lateral'].location.y=-.91

def bones(b):
 b.sphere('osso',(0,0,.136),.144,2,scale=(1,.82,1))
 for s in (-1,1):
  b.sphere('sombra',(s*.056,-.096,.165),.042,2)
  b.cyl('osso',(s*.26,0,.047),.035,.48,8,rot=(0,Q,.72*s))
  for t in (-1,1):b.sphere('osso',(s*(.26+.18*t),.16*t,.049),.049)
def shelf(b):
 for i,h in enumerate(I.prateleira(b,(0,0,0),2.2,6,2.7,.48)):I.livros(b,(0,0,h),2.09,seed=i)
def cell(b):
 for i in range(13):box(b,F,(i-6)*.31,0,1.76,.055,.07,3.52,.01)
 for z in (.23,1.3,3.32):box(b,F,0,0,z,3.96,.1,.1,.014)
 box(b,J,.42,-.06,1.3,.33,.1,.27,.02)
 for j in range(48):box(b,'juta',random.uniform(-1.5,1.5),random.uniform(.51,3.8),.025,.58,.026,.027,0,(0,0,random.random()*pi))
def chain(b):
 for i in range(14):
  b.ring(F,(0,0,.137*i),.104,.079,.035,12)
def casket(b):
 for h,w,d,m,z in [(.16,1.55,2.9,A,.08),(.64,1.36,2.62,P,.48),(.15,1.54,2.86,T,.875),(.12,1.38,2.68,A,1.01)]:
  box(b,m,0,0,z,w,d,h,.047)
 box(b,J,0,0,1.08,.11,1.82,.035);box(b,J,0,.46,1.08,.87,.11,.036)
def crystal(b):
 for s in (-1,0,1):
  h=1.22-abs(s)*.49
  b.cyl('esmeralda',(s*.28,0,h/2),.17,h,5,r2=.085,rot=(0,s*.32,0),smooth=False)
  b.cyl('ciano',(s*.412,0,h),.092,.16,5,r2=.001,smooth=False)
def sidekit():
 for key,fn in [('ossos',bones),('estante',shelf),('cela',cell),('sarcofago',casket),('cristal',crystal)]:piece(key,fn)
 def corrente(b):
  for j in range(16):
   for s in (-1,1):
    box(b,F,s*.066,0,.16*j,.024,.04,.15,.006);box(b,F,0,0,.16*j+s*.076,.13,.042,.024,.006)
 piece('corrente',corrente)
 piece('caldeirao',lambda b:I.caldeirao(b,(0,0,0)))

def side(b):
 if id=='hub_central':
  for r in [1.5,3.8,4,5.84]:b.ring(J,(0,0,.018),r,r-.082,.032,64)
  for j in range(16):
   a=pi*j/8
   if j%4:
    ins('pilar',6.66*cos(a),6.66*sin(a),0,a,(1,1,2))
    ins('arco',6.4*cos(a),6.4*sin(a),0,a-Q,(.78,1,1.96))
   box(b,J,2.67*cos(a),2.67*sin(a),.018,1.6,.08,.034,.01,(0,0,a))
  ins('lustre',0,0,5.1,0,2);light(0,0,4.8,800)
 if id=='celas':
  for s in (-1,1):
   for x in (-8,-4,0,4,8):
    ins('cela',x,s*2.8,0,0 if s==1 else pi);ins('ossos',x,s*4.5,0,.4)
    ins('corrente',x+1,s*7.65,1.12)
    box(b,A,x-2,s*5.26,1.8,.18,5,3.6)
    b.ring(F,(x+1,s*7.61,1.12),.16,.12,.052)
   light(s*6,0,3.2,330,'#75ACF8')
 if id=='biblioteca_arquivo':
  for s in (-1,1):
   for j in (-5.53,-3.12,3.12,5.53):
    for h in (0,2.7):
     ins('estante',j,7.38*s,h,0 if s>0 else pi)
     ins('estante',7.38*s,j,h,-s*Q)
  I.mesa(b,(0,2.3,0),3.4,1.36);I.cadeira(b,(0,3.32,0));I.pergaminhos(b,(-.5,2.4,.78));I.globo(b,(.94,2.2,.78))
  I.tapete(b,(0,2.3,0),5,3.3);ins('lustre',0,2.3,4.1);light(0,2,2.8,440)
 if id=='refeitorio_goblin':
  for s in (-1,1):
   I.mesa(b,(0,3.44*s,0),9,1.5)
   for r in (-1,1):I.banco(b,(0,3.44*s+r*1.1,0),8)
   for j in range(-4,5):
    I.prato(b,(j,3.44*s+.34,.78));I.caneca(b,(j+.25,3.44*s-.28,.78));I.vela(b,(j-.33,3.44*s,.78))
   ins('ossos',4.88,3.46*s);ins('caldeirao',-5.75,3.4*s,0,0,2.3);light(0,s*3.5,2.4,400)
 if id=='forja_anao':
  I.lareira(b,(0,7.25,0),4,3.8)
  light(0,5.84,1.63,1050,'#FF5D12')
  for s in (-1,1):
   box(b,F,3.63+s*.65,0,.11,.095,14,.12,.014)
   for j in range(4):ins('barril',-5.5+j,6.74*s)
  for j in range(-7,8):box(b,W,3.63,j,.044,1.8,.21,.088)
  b.cyl(W,(0,3.67,.45),.62,.9,12)
  for w,z,h in [(1,.97,.14),(.54,1.2,.42),(1.44,1.49,.25)]:box(b,F,0,3.67,z,w,.52,h,.045)
  b.cyl('ki_aco',(.99,3.67,1.5),.16,.62,10,r2=.025,rot=(0,Q,0))
 if id=='cripta':
  for s in (-1,1):
   for x in range(-5,6,2):
    ins('sarcofago',x,s*3.84);ins('ossos',x,s*6.91,.87);ins('vela',x,s*2.27,0,0,1.46)
    box(b,A,x,s*7,.43,2,1.48,.87)
    box(b,T,x-.87,s*7,2,.26,1.46,2.38)
    box(b,A,x,s*7,3.36,2,1.48,.4)
    b.sphere('ciano',(x,s*2.27,.68),.09)
   light(0,s*3,2,560,'#26D8FF')
 if id=='sala_ritual':
  for r in (2,3.6,4,4.4):b.ring('violeta',(0,0,.021),r,r-.063,.035,64)
  for j in range(12):
   a=pi*j/6
   box(b,'violeta',2.75*cos(a),2.75*sin(a),.024,1.29,.08,.027,.01,(0,0,a+.6))
   if j%3:
    b.cyl(A,(5.12*cos(a),5.12*sin(a),.61),.41,1.22,8,r2=.61)
    ins('chama',5.12*cos(a),5.12*sin(a),1.22,0,1.77)
  box(b,A,5.76,0,.72,1.6,3,1.44,.12);light(0,0,1.9,480,'#CF40FF')
 if id in ['cisterna','esgoto_gruta']:
  if id=='cisterna':
   for s in (-1,1):
    for x in (-4.8,4.8):
     ins('arco',x,s*3.62,-.85,Q,(1.27,1.7,2.12))
     ins('pilar',x,s*5.72,-.85,0,(1,1,2.21))
    box(b,A,0,s*7.83,-.52,16,.32,1.1);box(b,A,s*7.83,0,-.52,.32,16,1.1)
   box(b,A,0,0,-1.16,16,16,.32);box(b,A,0,0,-.53,3.69,16,.91);box(b,A,0,0,-.53,16,3.69,.91)
   water=plate('espelho',(0,0,-.33),(15.6,15.6,.12),'agua')
   water.driver_add('location',2).driver.expression=f'{Z-.33}+.009*sin(frame/14)'
  else:
   for s in (-1,1):
    for j in range(-8,9):
     if s<0 and abs(2*j-12)<3:continue
     ins('boulder_01',s*6.3,j*2,-.16,j,(2.33,2.53,random.uniform(3,6)))
     ins('cristal',s*3.69,j*2,0,j,random.uniform(.6,1.28))
     b.cyl('osso',(s*3,j*2,.16),.067,.32);b.sphere('esmeralda',(s*3,j*2,.34),.16,scale=(1,1,.62))
    for y in (-13,-6,0,6,13):light(s*3,y,1.8,370,'#56FFAE')
   for j in range(12):
    o=plate('cascata',(3.6+.14*sin(j),j*.18,2.65),(.19,.26,5.3),'agua')
    o.driver_add('scale',0).driver.expression=f'1+.38*sin(frame/4+{j})'
   b.cyl('agua',(3.1,1,.028),1.63,.045,30)
  for j in range(6):
   o=plate('gota',(2.4,j*.41,3),(.038,.038,.086),'ciano')
   o.driver_add('location',2).driver.expression=f'{Z+H-.1}-(frame/5+{j})%{H-.16}'
 if id=='trono_chefao':
  box(b,'tapete_verm',0,0,.023,25,3.8,.042)
  for s in (-1,1):
   box(b,J,0,s*1.74,.05,25,.07,.02)
   for x in (-10,-4,2,8):
    ins('pilar',x,s*5,0,0,(2,2,3.5));light(x,s*4,3.6,640)
   for j in range(4):box(b,P,10.6,0,.16+j*.31,6-j*.77,8-j*.75,.31,.04)
   box(b,J,10.5,s*1.14,2.21,2,.24,1.9,.065)
   b.cyl(T,(10,s*5.6,1.4),1.24,2.8,8);b.cyl(P,(10,s*5.6,4.35),1.09,3.1,8,r2=.67)
   b.sphere(T,(10,s*5.6,6.4),.77);box(b,J,10,s*5.6,5.46,.83,2.38,.36,.08)
  box(b,'tapete_verm',10.6,0,1.87,2.22,2.33,1.3,.1);box(b,'tapete_verm',11.66,0,4.12,.42,2.64,5.4,.1)
  for j in range(-4,5):
   box(b,['rubi','ciano','brasa'][j%3],15.66,j*.74,7,.12,.66,10-abs(j),.035)
  area(14,0,9,4250,'#FFD987',5,(7,0,1));cam('trono_detalhe',(1,0,2),(10,0,4),17)
 if id=='armazem_tesouro_menor':
  for s in (-1,1):
   for i in range(7):
    x=(i-3)*1.45
    for j in range(random.randint(1,3)):ins('caixa',x,5.42*s,j*.84)
    box(b,W,x,s*3.76,.08,1.25,.84,.16)
    for t in (-1,1):box(b,'madeira',x+t*.565,s*3.76,.38,.114,.83,.55);box(b,'madeira',x,s*3.76+.36*t,.38,1.07,.097,.55)
    box(b,W,x,s*4.19,.99,1.24,.1,.81,.018,(.22*s,0,0))
    ins('pilha',x,s*2.65,0,i,.45)


def retocar(corrigir=False):
 global C,id,X,Y,Z
 if corrigir:
  for i in range(4):
   ob=bpy.data.objects['INT_sala_fecha_parede_'+str(i+1)]
   ob.driver_remove('location',i%2);ob.location[i%2]=140 if i%2==0 else 0
   drive(ob,'location',1-i%2,f'{140 if i%2 else 0}+{1 if i in (0,3) else -1}*(3.89-3.18*f)')
 for s in sc.world.node_tree.nodes['FORCA'].inputs:
  if s.identifier=='A_Float':s.default_value=.25
 for o in sc.objects:
  if o.type!='LIGHT' or o.data.type=='SUN':continue
  if 'corredor' in o.name:
   if o.data.animation_data is None:o.data.energy*=.32
   if o.data.type=='AREA':o.data.color=I.hexcol('#419FFF')[:3]
  if 'salao_tesouro' in o.name:o.data.energy*=.42
  if 'sala_piso_falso' in o.name and o.data.type=='AREA':o.data.color=I.hexcol('#3FA9FF')[:3]
 id='entrada';C=bpy.data.collections['ENTRADA'];X=-36;Y=Z=0;random.seed(75)
 ph('fir_tree_01','fir_tree_01_a_LOD2')
 b=B()
 box(b,'grama',-24,0,-.36,32,78,.69)
 for s in [-1,1]:
  box(b,'grama',0,s*18,-.36,16,20,.69)
  for j in range(18):
   x=random.uniform(-30,1);y=s*random.uniform(8.8,18)
   ins('fir_tree_01',x,y,-.25,j,random.uniform(4,12))
  for x in [4.4,6.6]:
   ins('boulder_01',x,s*6.6,-.5,.2,(5,4.35,7.8))
  for j in range(24):ins('fern_02',random.uniform(-8,4),s*random.uniform(2.5,5.4),-.05,j,1.4)
  for j in range(11):
   x=4-j*1.13
   b.sphere('pedra_base',(x,1.96*s,.009),.17,1,scale=(1.17,.65,.57))
 for j in range(15):
  ins('fir_tree_01',-31,3*j-21,-.32,j,random.uniform(4,9))
 for j in range(7):ins('rock_moss_set_01',5.9,(j-3)*2.42,5.21,.8*j,(2.1,1.8,2.38+1.65*sin(j*.59)))
 for j in range(26):
  x=7.5-j
  for s in (-1,1):box(b,'terra',x,.93*s,.004,.997,1.85,.038,.012)
 part('prado',b)
 area(0,0,7,1600,'#FFEBBD',6,(6,0,3))
 for name in ['corredor_pedra','corredor_dardos','corredor_tochas','corredor_fuga']:
  C=bpy.data.collections['MAS_'+name];id=name;X,Y=R[id]['centro'];Z=R[id]['z'];w,d,h=R[id]['dim']
  b=B()
  for j in range(int(w/4)):
   x=-w/2+2+j*4;z=(R[id]['z_final']-Z)*(x/w+.5)
   y=.46*(1+cos(pi*x/12)) if id=='corredor_fuga' else 0
   if id!='corredor_pedra' or abs(x)>2:
    box(b,W,x,y,z+h-.13,.22,d,.24,.025)
    for s in (-1,1):
     box(b,W,x,y+s*(d/2-.22),z+h-.42,.23,.19,.83,.02,(-s*.64,0,0))
     box(b,J,x,y+s*(d/2-.12),z+h-.61,.26,.22,.13,.01)
   if id in ['corredor_pedra','corredor_dardos']:
    for s in (-1,1):torch(x-1.1,d/2*s,z+2.24,s,50)
  part('travessas',b)
 for n,p,t,l in [('v3_sala_bau',(31+4.7,-1.7,-7.29),(43.6,0,-6.04),15),('v3_pedra_lateral',(110,-1.93,-10.1),(106,1.9,-9.45),12),('v3_fuga',(60,-.44,-6.72),(56,2,-6.52),13),('v3_dardos_lateral',(151,-.92,-10.3),(148,1.1,-10.16),13),('v3_saida',(-28.62,.18,1.55),(-46,0,1.2),18)]:
  o=bpy.data.objects['CAM_'+n];o.location=p;o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler();o.data.lens=l
 sc.frame_set(1)

def refine():
 global id,C,X,Y,Z
 def context(n):
  global id,C,X,Y,Z
  id=n;C=bpy.data.collections['MAS_'+id];X,Y=R[id]['centro'];Z=R[id]['z']
 def view(n,p,t,l=14):
  c=bpy.data.objects['CAM_'+n];context(c['sala']);c.location=pt(*p);c.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler();c.data.lens=l
 view('v3_pedra_lateral',(3,-1.93,-.34),(-.2,1,-.12),13)
 view('forja_anao',(-3,-1,1.89),(.5,5.9,1.35),15)
 view('esgoto_gruta',(-.97,-5,1.66),(2,2,1.75),13)
 view('armazem_tesouro_menor',(-5,.46,2.7),(1,4,1.24),15)
 view('biblioteca_arquivo',(-4.25,-1.2,1.6),(1.04,3.65,1.66))
 view('vestibulo',(-4.2,2.3,1.6),(1,7.51,2.24),12)
 view('refeitorio_goblin',(-6,-.42,1.62),(.5,3,1.2))
 view('celas',(6,1.21,1.53),(1,-3.35,1.36))
 view('cripta',(-6,.15,2.12),(-2,3.68,1.2))
 view('cisterna',(-6,1,2.2),(1,-3,.8),13)
 view('sala_piso_falso',(-4.9,-3.78,2.5),(1,1,1.68),12)
 view('sala_bau',(-5.97,1.27,1.83),(3.43,0,1.56),14)
 view('v3_trava_macro',(2.16,-.21,1.88),(3.63,.74,1.66),23)
 view('hub_central',(-4,0,3.81),(2,1,1.42),12)
 view('trono_chefao',(-7,-1,2),(9.5,0,3.55),17)
 view('escada_espiral',(-5,.27,1.34),(-3.5,-3.24,-.58),12)
 context('sala_piso_falso')
 b=B()
 for s in (-1,1):
  box(b,A,s*1.5,0,8.38,.12,3,.76);box(b,A,0,s*1.5,8.38,3,.12,.76)
 part('vao_anel',b);light(-2.3,-2.9,3,480,'#FFE5C0');light(3,3,3,340,'#B0D9FF')
 for n in ['escada_1','escada_2']:
  context(n)
  for o in C.objects:
   if o.type=='EMPTY' and (o.location.y<Y if n=='escada_1' else o.location.x>X):o.rotation_euler.z+=pi
 for n in ['armazem_tesouro_menor','biblioteca_arquivo','refeitorio_goblin','forja_anao','celas','cripta','vestibulo','sala_ritual','cisterna','trono_chefao','sala_bau','hub_central']:
  context(n)
  for s in [-1,1]:
   light(-1,3*s,3.7,420 if n!='trono_chefao' else 1300,'#BCDFFF' if s==-1 else '#FFE9BB',1.6)
 context('sala_fecha');light(2.65,.47,2.28,68,'#FFEFDB',.7)
 context('esgoto_gruta');light(.54,-.4,3,438,'#C6EDFF')
 context('sala_bau');light(-3.21,0,3.1,355,'#BFDFFF',1.3)
 for c in cams.objects:
  c['ev']=.82;c['sat']=1.;c['gamma']=1.
 g=sc.compositing_node_group;n=g.nodes.get('Cor por vista') or g.nodes.new('CompositorNodeHueSat');n.name='Cor por vista'
 out=next(x for x in g.nodes if x.type=='GROUP_OUTPUT')
 g.links.new(next(x for x in g.nodes if x.type=='FILTER').outputs[0],n.inputs['Image']);g.links.new(n.outputs[0],out.inputs['Image'])
 sc.camera=bpy.data.objects['CAM_v3_tesouro_zoomout']
def grade(path):
 table=json.loads((D/'previews'/path/'luz.json').read_text())
 for k,(l,s,d) in table.items():
  c=bpy.data.objects['CAM_'+k]
  if k=='v3_pedra_lateral' and path=='avaliacao2':l,s,d=36,45,20
  if k=='esgoto_gruta' and path=='avaliacao2':l,s,d=39,62,25
  if path=='avaliacao2' and k in ['biblioteca_arquivo','celas','armazem_tesouro_menor','forja_anao','sala_piso_falso','sala_bau','cripta','cisterna','vestibulo','sala_ritual','v3_trava_macro']:l+=10;d-=18;s-=11
  if path=='avaliacao2' and k in ['v3_piso_cima','v3_sala_bau','hub_central','refeitorio_goblin']:l+=5;d-=10
  goal=67 if k in ['entrada','v3_saida'] else 50
  gamma=min(.36,max(0,(d-17)*.008))
  c['gamma']=min(1.75,c['gamma']+gamma)
  c['ev']+=min(2,max(-2,(goal-l-gamma*30)/15))
  c['sat']=min(1.6,max(.25,c['sat']*(1+.78*(47-s)/max(s,22))))
def vista(c):
 sc.camera=c;sc.view_settings.exposure=c['ev'];sc.view_settings.gamma=c['gamma'];sc.compositing_node_group.nodes['Cor por vista'].inputs['Saturation'].default_value=c['sat']

def polish():
 global C,X,Y,Z,id
 def use(n):
  global C,X,Y,Z,id
  id=n;C=bpy.data.collections['MAS_'+id if id!='entrada' else 'ENTRADA'];X,Y=R[id]['centro'];Z=R[id]['z']
 random.seed(504)
 for name in ['sala_bau','sala_piso_falso','biblioteca_arquivo','sala_ritual','forja_anao','cripta','refeitorio_goblin','vestibulo','armazem_tesouro_menor']:
  use(name);b=B();w,d,h=R[name]['dim']
  for i in range(-2,3):
   box(b,W,w*i/6,0,h-.19,.31,d-.46,.39,.028)
   for s in [-1,1]:
    box(b,J,w*i/6,s*(d/2-.53),h-.2,.35,.1,.4,.016)
    if abs(i)==1:
     box(b,W,w*i/6,s*(d/2-.36),h/2,.33,.27,h-.3,.025)
     for zz in (.4,2.5,h-.69):box(b,J,w*i/6,s*(d/2-.36),zz,.41,.34,.12,.015)
  if name=='sala_bau':
   for s in (-1,1):
    for i in range(2):
     x=5.87 if i else 1.59;y=s*5.25
     ins('barril',x,y);ins('caixa',x-.8,y+.24);ins('pilha',x,y-s*.94,0,.1,.94)
    box(b,'tapete_verm',7.57,s*2.39,4.49,.06,1.12,4.68)
    for i in (-1,1):box(b,J,7.52,s*2.39+i*.51,4.49,.04,.044,4.68)
    box(b,J,7.49,s*2.39,4.32,.05,.65,.65,.01,(pi/4,0,0))
   light(3.36,0,1.8,85,'#FFC64D')
  if name=='sala_piso_falso':
   for s in (-1,1):
    ins('corrente',s*1.9,1.9,h-2.62)
  if name=='vestibulo':
   for s in (-1,1):ins('corrente',s*1.38,7.49,h-2.49)
  if name=='sala_ritual':
   for j in range(8):
    a=j*pi/4;ins('cristal',5.93*cos(a+.28),5.93*sin(a+.28),0,j,.8)
  part('vigamento',b)
 use('entrada')
 o=next(x for x in C.objects if x.name.endswith('_prado'))
 for v in o.data.vertices:
  if v.co.z>0 and abs(v.co.y)<1.91 and abs(v.co.x)<19:
   v.co.y=v.co.y*(.68+.09*cos(v.co.x*.72))+.51*sin(v.co.x*.39)
 for s in (-1,1):
  for j in range(20):
   x=2.7-j*.83;ins('fern_02',x,s*random.uniform(2.2,3.55),-.04,j,random.uniform(.21,.47))
 use('salao_tesouro')
 for o in list(C.objects):
  if o.instance_collection==cache['pilha'] and o.location.y==0 and o.location.x>212 and o.name.endswith('001'):print(o.name)
 piles=[o for o in C.objects if o.instance_collection==cache['pilha'] and o.location.x>212 and abs(o.location.y)<.01]
 if len(piles)==2:piles[1].location.x-=4.9
 for s in (-1,1):
  for j in range(12):
   x=-16+j*2.7;y=s*(3.06+random.uniform(-.31,.38))
   ins('pilha',x,y,0,j,random.uniform(.39,.79))
   if j%3==0:ins('vaso',x+.81,y,0,j,1.43)
 use('trono_chefao')
 b=B()
 for i in range(5):
  box(b,J,11.3,(i-2)*.49,4.58,.24,.18,4.2-abs(i-2)*.6,.038)
 for i in (-1,1):
  b.sphere('rubi',(10.18,i*1.14,3.23),.23)
  for j in range(-2,3):
   box(b,F,15.52,i*1.63,6+1.44*j,.1,3.5,.09)
 part('coroa',b)
 for o in C.objects:
  if o.type=='LIGHT' and o.data.type=='AREA' and o.location.x>105:o.data.energy*=.39
 use('esgoto_gruta');b=B()
 for i in range(31):
  t=2*pi*i/31
  b.sphere('pedra_base',(3.14+1.63*cos(t),1+1.68*sin(t),.071),.22,1,scale=(1,.82,.78))
 for j in range(-6,7):
  ins('rock_moss_set_01',4.73,j*1.1,-.19,j,(1.15,.76,1.67))
 for j in range(13):
  ins('fern_02',random.uniform(1.6,3.35),random.uniform(-4,-1),-.017,j,.7)
 part('margem',b)
 for o in C.objects:
  if 'cascata' in o.name:o.location.z-=.54
 ins('boulder_01',4.95,1,3.84,0,(3.25,2,1.76))
 for k in ('corredor_tochas','corredor_fuga','corredor_dardos','corredor_pedra'):
  use(k);w,d,h=R[k]['dim'];b=B()
  for j in range(int(w/4)):
   x=4*j+2-w/2;z=(R[id]['z_final']-Z)*(x/w+.5);y=.46*(1+cos(pi*x/12)) if id=='corredor_fuga' else 0
   if k=='corredor_pedra' and abs(x)<4:continue
   for s in (-1,1):
    for a in (0,.15):
     box(b,'pedra_base',x,y+s*(d/2-.035),z+.11+a,.26,.089,.12,.014)
    if k=='corredor_dardos' or k=='corredor_pedra':
     box(b,J,x+.49,y+s*(d/2-.021),z+h-.93,1.03,.041,.059,.009)
    elif j%2==0:ins('corrente',x+.38,y+s*(d/2-.042),h-1.37,0,.53)
  part('remates',b)
def ajuste(n):
 table=json.loads((D/'previews'/n/'luz.json').read_text())
 for k,(l,s,d) in table.items():
  c=bpy.data.objects['CAM_'+k]
  if k in ['entrada','v3_saida']:continue
  g=min(.24,max(0,(d-20)*.006))
  c['gamma']=min(1.55,c['gamma']+g)
  c['ev']+=max(-1.65,min(1.2,(50-l-g*32)/19))
  c['sat']=max(.3,min(1.65,c['sat']*(1+.59*(46-s)/max(28,s))))
 vista(sc.camera)

def finaliza():
 global id,C,X,Y,Z
 import bmesh
 o=bpy.data.objects['INT_sala_piso_falso_vigamento']
 for v in o.data.vertices:
  if abs(v.co.x)<.22:v.co.x+=1.36
 o.data.update()
 c=bpy.data.objects['CAM_v3_piso_cima'];c.location.z=-.61;c.data.lens=6.71
 id='entrada';C=bpy.data.collections['ENTRADA'];X=-36;Y=Z=0
 o=bpy.data.objects['INT_entrada_prado'];bm=bmesh.new();bm.from_mesh(o.data)
 bm.faces.ensure_lookup_table();bmesh.ops.delete(bm,geom=[f for f in bm.faces if o.data.materials[f.material_index]==M['terra']],context='FACES')
 bm.to_mesh(o.data);bm.free()
 b=B();random.seed(384);last=[]
 for i in range(125):
  x=-23+i*.25
  center=.76*sin(x*.32)*min(1,abs(x-7.5)/5)
  w=(1.46+.15*cos(x*1.2))*min(1,(i+1)/30)
  row=[]
  for sign in (-1,1):
   y=center+sign*(w+random.uniform(-.07,.07))
   row.append(b.bm.verts.new((x,y,.011 if x>=-8 else -.008)))
   for j in range(6):
    rx=x+random.uniform(-.12,.12);ry=y+sign*random.uniform(-.072,.43)
    b.cyl('grama',(rx,ry,.039),.022,.13,3,r2=.001,rot=(random.uniform(-.4,.4),.2,0))
   if random.random()<.24:b.sphere(P,(x,y,.014),random.uniform(.027,.083),1,scale=(1.2,1,.61))
  if last:
   f=b.bm.faces.new([last[0],row[0],row[1],last[1]]);b._tagf([f],'terra')
  last=row
 part('trilha',b)
 for i in range(25):ins('shrub_01',-24+random.uniform(-3,3),random.uniform(-12,12),-.12,i,random.uniform(1.5,3.75))
 for i in range(14):ins('boulder_01',-32,3*i-20,-1.26,i,(4.4,5.7,random.uniform(3,8.6)))
 for s in (-1,1):
  for i in range(9):ins('fern_02',4.24,s*(2.62+i*.5),4.83-.34*i,1.6*i,1.48)
 for k in ('v3_tesouro_zoomout','v3_sala_bau','armazem_tesouro_menor','trono_detalhe','sala_piso_falso'):
  o=bpy.data.objects['CAM_'+k];o['gamma']+=.13 if k!='sala_piso_falso' else .21;o['ev']-=.135;o['sat']*=1.05
 for k,d in {'vestibulo':.3,'cripta':.25,'refeitorio_goblin':.23,'sala_ritual':.38,'esgoto_gruta':-.43,'trono_chefao':-.25,'trono_detalhe':.22}.items():
  o=bpy.data.objects['CAM_'+k];o['ev']+=d;o['sat']*=.92 if k!='cripta' else 1.05
 bpy.data.objects['CAM_forja_anao']['sat']*=.93
 for o in (bpy.data.objects['CAM_v3_piso_cima'],):
  o['ev']=.58;o['gamma']=1.08;o['sat']=1.2
 # Cintilação da forja e reflexos quentes das moedas.
 m=M[G].copy();m.name='mas_ouro_cunhado'
 bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 bs.inputs['Emission Color'].default_value=I.hexcol('#FFAA1A');bs.inputs['Emission Strength'].default_value=.34
 ob=cache['pilha'].objects[0]
 for i,mat in enumerate(ob.data.materials):
  if mat==M[G]:ob.data.materials[i]=m
 sc.frame_set(1);vista(sc.camera)
def build_all():
 basekit();sc.view_layers[0].layer_collection.children[kit.name].exclude=True
 for i in [3,5,7,9,8,2,16,17]:group(i,i+1)
 nature()
 for i in [0,1,4,6,10]:group(i,i+1)
 lighting();juntas();sidekit();group(11,16);group(18,24);retocar();refine();grade('avaliacao2');polish();ajuste('avaliacao3');finaliza()

def acabamento():
 import bmesh
 ob=bpy.data.objects['INT_entrada_prado'];bm=bmesh.new();bm.from_mesh(ob.data)
 bmesh.ops.delete(bm,geom=[f for f in bm.faces if ob.data.materials[f.material_index]==M['pedra_base']],context='FACES')
 bm.to_mesh(ob.data);bm.free()
 for k,ex,ga,sa in [('sala_piso_falso',-.055,.105,1),('v3_piso_cima',.17,0,.95),('esgoto_gruta',-.12,0,.93),('trono_detalhe',.03,.04,1.14),('v3_tesouro_zoomout',-.27,.12,1.05),('v3_sala_bau',-.08,.078,1),('biblioteca_arquivo',-.08,.07,.96),('armazem_tesouro_menor',.09,.055,.98),('vestibulo',0,0,.96)]:
  c=bpy.data.objects['CAM_'+k];c['ev']+=ex;c['gamma']+=ga;c['sat']*=sa
 # Painel de admissão retrai até a soleira durante o fechamento.
 support=bpy.data.objects['INT_sala_fecha_suporte']
 for i in [0,1]:
  for f in support.animation_data.drivers:
   if f.data_path=='location' and f.array_index==i:f.driver.expression=f'{[140,0][i]}+{[-2.95,2.95][i]}*(1-.90*f)'
  drive(support,'scale',i,'1-.64*f')
 # Reforço dourado para manter leitura das moedas no interior.
 gold=cache['pilha'].objects[0].data.materials
 for m in gold:
  if m.name=='mas_ouro_cunhado':
   bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
   bs.inputs['Emission Color'].default_value=I.hexcol('#FFCC28');bs.inputs['Emission Strength'].default_value=.27
 # A câmera fica acima da linha do trajeto, inteiramente dentro do corredor.
 sc.render.resolution_percentage=100;sc.eevee.taa_render_samples=48
 vista(bpy.data.objects['CAM_v3_corredor_tochas'])
 for a in bpy.context.screen.areas:
  if a.type=='VIEW_3D':
   a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.overlay.show_overlays=False
 sc['guia']='Câmeras e exposição em NOTAS.md • fecho 0 a 1 • ctrl + espaço maximiza a vista'
 for c in cams.objects:c.data.passepartout_alpha=1
 bpy.context.view_layer.update()
def exportar(nome="masmorra_v2.blend"):
 acabamento();transicoes();passagem();batente()
 import qa_masmorra as qa
 qa.topo()
 if not qa.completo()['erros']:save(nome)

def transicoes():
 import bmesh
 c=bpy.data.collections['MAS_cripta']
 for o in c.objects:
  if o.instance_collection and o.instance_collection.name.split('masmorra_')[-1] in ('sarcofago','ossos','vela') and o.location.y<72 and abs(o.location.x-40)<1.5:
   o.location.x=40+6.51*(1 if o.location.x>40 else -1)
   if 'ossos' in o.name:o.location.z=-20;o.location.y=66.7
 ob=bpy.data.objects['INT_cripta_detalhes'];bm=bmesh.new();bm.from_mesh(ob.data)
 visited=set();drop=[]
 for v in bm.verts:
  if v in visited:continue
  todo=[v];comp=set()
  while todo:
   w=todo.pop()
   if w in comp:continue
   comp.add(w);todo.extend(e.other_vert(w) for e in w.link_edges)
  visited.update(comp);cen=sum((j.co for j in comp),Vector())/len(comp)
  if cen.y<-5.9 and abs(cen.x)<1.99:drop.extend(comp)
  elif cen.y<0 and abs(cen.x)<1.5 and cen.z<1:
   for j in comp:j.co.x+=5.51*(1 if cen.x>0 else -1)
 bmesh.ops.delete(bm,geom=drop,context='VERTS');bm.to_mesh(ob.data);bm.free()
 sc.eevee.shadow_pool_size='2048';sc.eevee.shadow_resolution_scale=.78
 bpy.context.view_layer.update()

def passagem():
 import bmesh
 o=bpy.data.objects['INT_sala_bau_detalhes'];c=o.users_collection[0];bm=bmesh.new();bm.from_mesh(o.data)
 vs=[v for v in bm.verts if 1.9<v.co.x<5.3 and abs(v.co.y)<1.7 and v.co.z<.6]
 assert len(vs)==72
 bmesh.ops.delete(bm,geom=vs,context='VERTS');bm.to_mesh(o.data);bm.free()
 b=B()
 for i in range(3):b.cyl(T if i!=1 else J,(0,0,.095+.19*i),1.64-.22*i,.19,12,smooth=False)
 p=obj(b,'INT_sala_bau_pedestal',c,(43.6,0,-8));p['curso_m']=.58
 sc['ferramentas']=bpy.data.texts.load(str(Path(__file__).parent/'vista_masmorra.py'),internal=True)
 sc['ferramentas'].use_fake_user=True
 sc['ferramentas'].name='Vistas e fechamento.py'
 sc.frame_set(1)


def batente():
 b=B();box(b,J,0,0,1.72,.042,.055,3.42,.008)
 o=bpy.data.objects['INT_sala_fecha_porta'];t=obj(b,'INT_sala_fecha_batente',o.users_collection[0],(-.091,1.2,0));t.parent=o
 bpy.context.view_layer.update()


