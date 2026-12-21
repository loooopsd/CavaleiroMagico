import bpy as b, math as m
from mathutils import Vector
s=b.data.scenes.new('Mimico v01')
b.context.window.scene=s
c=b.data.collections.new('BAU_MIMICO')
s.collection.children.link(c)
def obj(n,d,p,a):
 o=b.data.objects.new(n,d);c.objects.link(o);o.parent=a;o.location=p;return o
r=obj('CTRL_Bau',None,(0,0,0),None)
h=obj('CTRL_Tampa',None,(0,.41,.7),r)
t=obj('CTRL_Boca',None,(0,0,0),r)
def mat(n,col,metal=0):
 a=b.data.materials.new(n);a.use_nodes=True
 a.diffuse_color=(*[v**2.2 for v in bytes.fromhex(col) for v in [v/255]],1)
 q=next(x for x in a.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
 for k,v in [('Base Color',a.diffuse_color),('Metallic',metal),('Roughness',.32)]:q.inputs[k].default_value=v
 return a
gold=mat('Mel','EBA446',.74);light=mat('Champanhe','FFD97B',.68);dark=mat('Bronze','633225',.52)
wine=mat('Mogno','772235');red=mat('Cereja','933142');black=mat('Garganta','240F19');bone=mat('Marfim','FFF1CC');pink=mat('Lingua','E4416B');gum=mat('Gengiva','892039')
def mesh(n,v,f,M,a=r,w=.006):
 d=b.data.meshes.new(n);d.from_pydata(v,[],f);d.update();d.materials.append(M)
 o=obj(n,d,(0,0,0),a)
 if w:
  z=o.modifiers.new('Borda','BEVEL');z.width=w;z.segments=3;z.harden_normals=True
 return o
def loft(n,L,M,a=r,w=.006):
 k=len(L[0]);N=len(L)
 return mesh(n,sum(L,[]),[list(reversed(range(k))),list(range((N-1)*k,N*k))]+[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(N-1) for i in range(k)],M,a,w)
def box(n,x,y,z,X,Y,Z,M,a=r,w=.009):
 return loft(n,[[(x+i*X/2,y+j*Y/2,z+l*Z/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]] for l in [-1,1]],M,a,w)
def circ(x,y,z,X,Y,k=16):
 return [(x+X*m.cos(i*m.tau/k),y+Y*m.sin(i*m.tau/k),z) for i in range(k)]
def stud(x,y,z,R,M,a=r):
 return loft('Cravo',[[(u,y-d,v) for u,v,_ in circ(x,z,0,R*f,R*f,12)] for d,f in [(0,1),(.012,.9),(.019,.55)]],M,a,.002)
box('Fundo',0,0,.14,1.27,.8,.12,black)
for i in range(3):
 z=.243+i*.166
 for j in [-1,1]:
  box('Tabua',0,j*.37,z,1.26,.06,.164,[wine,red,wine][i])
  box('Lateral',j*.6,0,z,.06,.74,.164,wine)
for j in [-1,1]:
 for i in [-1,1]:
  x=i*.57;y=j*.35
  box('Pe',x,y,.055,.15,.14,.11,dark,w=.022)
  box('Sapata',x,y,.094,.17,.16,.047,gold)
  box('Canto',i*.6,j*.37,.4,.11,.11,.54,gold)
  for z in [.23,.55]:stud(i*.6,j*.425,z,.022,light)
 for z in [.15,.65]:
  box('Cinta',0,j*.393,z,1.33,.08,.1,gold)
  box('Cinta',j*.626,0,z,.08,.8,.1,gold)
  box('Filete',0,j*.435,z+.028,1.31,.009,.012,light,w=.003)
def arch(x,W,R,I,A,B,M):
 return loft('Abobada',[[(u,-.41-rad*m.cos(q),rad*m.sin(q)+.004) for rad,angles in [(I,range(17)),(R,range(16,-1,-1))] for l in angles for q in [A+(B-A)*l/16]] for u in [x-W/2,x+W/2]],M,h,.003)
for i in range(9):arch(0,1.23,.404,.364,i*m.pi/9+.003,(i+1)*m.pi/9-.003,[wine,red][i%2])
for i in [-1,1]:
 arch(i*.60,.052,.41,.001,0,m.pi,wine)
 box('Labio',0,-.41+i*.391,.045,1.31,.093,.087,gold,h)
for i in [-.60,0,.60]:
 arch(i,.113,.437,.39,0,m.pi,gold)
 for j in [-1,1]:arch(i+j*.047,.012,.444,.432,0,m.pi,light)
 stud(i,-.842,.114,.021,light,h)
for R,y,M in [(.157,-.433,dark),(.135,-.456,gold),(.105,-.477,light),(.083,-.498,gold)]:
 stud(0,y,.515,R,M)
stud(0,-.519,.53,.033,black)
box('Segredo',0,-.526,.488,.036,.015,.068,black)
box('Fecho',0,-.86,.06,.15,.046,.112,dark,h)
stud(0,-.886,.06,.032,light,h)
jaw=obj('CTRL_Presas',None,(0,0,0),h)
for i in range(-4,5):
 x=i*.119
 for top in [True,False]:
  z=.009 if top else .69
  Y=-.743 if top else -.306
  H=(-1 if top else 1)*(.155 if abs(i)==3 else .092+.025*(i%2))
  rows=[circ(x-.013*l,Y+.024*l,z+H*l,.051*f,.049*f) for l,f in [(0,1),(.36,.82),(.8,.34),(1,.045)]]
  loft('Presa',rows[::-1] if top else rows,bone,jaw if top else t,.002)
box('Palato',0,-.41,.04,1.08,.66,.052,black,jaw)
box('Gengiva',0,-.41,.686,1.09,.03,.025,gum,t)
tongue=obj('CTRL_Lingua',None,(0,.24,.62),t)
L=[]
for y,z,f in [(0,0,.5),(-.2,.114,.8),(-.37,.26,1),(-.55,.29,1),(-.72,.26,.96),(-.85,.19,.94),(-.93,.07,.89),(-1.02,.025,.77),(-1.09,.039,.49),(-1.12,.06,.08)]:
 L.append([(u,y,v-.016*m.exp(-1200*u*u) if v>z else v) for u,v,_ in circ(0,z,0,.182*f,.077*f,24)])
o=loft('Lingua',L,pink,tongue,0)
for p in o.data.polygons:p.use_smooth=True
o.modifiers.new('Suave','SUBSURF').levels=2
for ctrl in [jaw,t]:
 for i in range(3):
  d=ctrl.driver_add('scale',i).driver;v=d.variables.new();v.name='abertura';v.targets[0].id=h;v.targets[0].data_path='rotation_euler[0]'
  d.expression='min(1,max(0,(-abertura-.22)*3))'
h.rotation_euler.x=-1.05
s.display.shading.color_type='MATERIAL'
s.display.shading.show_cavity=True
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':
  sp=area.spaces.active;sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL';sp.shading.show_cavity=True
  rv=sp.region_3d;rv.view_location=(0,0,.78);rv.view_distance=3.3;rv.view_rotation=Vector((-.55,1,-.34)).to_track_quat('-Z','Y')
b.context.view_layer.update()
print(len(c.objects),t.scale[:])

