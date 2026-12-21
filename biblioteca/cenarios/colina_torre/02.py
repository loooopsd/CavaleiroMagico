stone=mat('Calcário','castle_brick_01','F1DBAD',3.1,.58)
trim=mat('Cantaria','castle_brick_01','FFE6BB',1.4,.72)
rock=mat('Muro','old_stone_wall','887B62',1.2,.29)
blue=mat('Ardósia','roof_slates_02','134468',1.7,.78)
oak=mat('Carvalho','medieval_wood','7A3C16',1.9,.46)
iron=mat('Ferro','rusty_metal_02','191D24',1,.85,.8)
gold=mat('Latão','rusty_metal_02','E79C23',1,.84,.85)
red=mat('Flâmula','rough_linen','C70733',1,.96)
cache={}
def piece(n,v,f,m,p,be=0,ang=0):
 key=(n,tuple(v),m)
 if key in cache:
  o=cache[key].copy();C.objects.link(o);o.location=p
 else:o=mesh(n,v,f,m,p,be);cache[key]=o
 o.rotation_euler.z=ang;return o
def box(n,p,a,b,c,m,be=.02,ang=0):
 return piece(n,[(i*a/2,j*b/2,k*c/2) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],m,p,be,ang)
def cyl(n,p,r,z,m,r2=None,k=64,be=.018):
 v=[(a*cos(t*tau/k),a*sin(t*tau/k),b) for a,b in [(r,0),(r if r2 is None else r2,z)] for t in range(k)]
 return piece(n,v,[tuple(reversed(range(k))),tuple(range(k,2*k))]+[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)],m,p,be)
def polar(a,r,z,x=0):return (r*sin(a)+x*cos(a),-r*cos(a)+x*sin(a),z)
def arch(a,R,z,w,l,t,d,door=False,openarc=False):
 def block(x,y,b,c,m,depth=d):return box('Ad上ela'.replace('上','u'),polar(a,R,z+y,x),b,depth,c,m,.015,a)
 if not openarc:
  for side in [-1,1]:
   for j in range(4):block(side*(w+t/2),l*(j+.5)/4,t,l/4-.012,trim)
  for j in range(16):
   x=w*((j+.5)/8-1);b=l+sqrt(w*w-x*x)
   box('Prancha' if door else 'Vão',polar(a,R-.095,z+b/2,x),w/8-.003,.09,b,oak if door else iron,.006,a)
 for i in range(11):
  ang=pi*(i+.5)/11
  o=block((w+t*.5)*cos(ang),l+(w+t*.5)*sin(ang),t*(1.16 if i==5 else 1),2*(w+t*.43)*sin(pi/22),trim)
  o.rotation_euler.y=-ang
 if door:
  for j in [.37,1.54]:
   box('Cinta',polar(a,R,z+j),w*1.99,.085,.12,iron,.013,a)
   for x in [-.68,-.35,.35,.68]:box('Cravo',polar(a,R+.05,z+j,x),.045,.04,.045,gold,.009,a)
  box('Fechadura',polar(a,R,z+.99,.47),.15,.14,.26,iron,.02,a)
  cyl('Puxador',polar(a,R+.1,z+.96,.47),.066,.11,gold,k=12)
group('04 • Torre | fuste e porta')
cyl('Fuste',(0,0,-.16),2.75,53.36,stone,k=128)
for z,r,b in [(-.12,2.92,.51),(.39,2.84,.13),(51.6,2.89,.21),(52.9,3.18,.31)]:cyl('Friso',(0,0,z),r,b,trim)
arch(0,2.91,.035,.84,1.89,.26,.53,True)
for j in range(1,9):
 a=.94 if j==3 else .15*sin(j)
 for q in range(3):
  A=a+q*tau/3;z=6*j
  arch(A,2.85,z,.43,1.09,.18,.38)
  box('Peitoril 3' if j==3 and not q else 'Peitoril',polar(A,2.99,z-.1),1.46,1.02 if j==3 else .81,.2,trim,.04,A)
  for x in [-.39,.39]:box('Apoio',polar(A,2.84,z-.32,x),.17,.41,.28,trim,.03,A)
group('05 • Coroamento | varanda')
cyl('Transição',(0,0,52.94),3,1.01,stone,3.85)
cyl('Piso',(0,0,53.91),4.13,.39,trim)
for i in range(16):
 a=i*tau/16
 box('Mísula',polar(a,3.18,53.32),.45,1.25,1.21,trim,.08,a)
 box('Corrimão',polar(a,3.85,55.21),1.55,.27,.15,trim,.034,a)
 box('Soco',polar(a,3.85,54.39),1.55,.29,.18,trim,.02,a)
 for j in range(4):
  b=a+(j-1.5)*tau/64
  cyl('Balaústre',polar(b,3.87,54.47),.105,.4,trim,.061,12)
  cyl('Balaústre',polar(b,3.87,54.86),.061,.29,trim,.112,12)
for i in range(8):
 a=i*tau/8
 for z,r,l in [(54.3,.28,.32),(54.61,.19,1.75),(56.34,.28,.22)]:cyl('Coluna',polar(a-pi/8,2.71,z),r,l,trim,k=24)
 arch(a,2.5,54.3,1.035,2.13,.245,.45,openarc=True)
cyl('Cornija',(0,0,57.57),3.03,.33,trim,3.32)
for i in range(18):
 z=i/18;r=lambda t:3.42*(1-t)**1.24+.09
 cyl('Fiada de escamas',(0,0,57.87+6.14*z),r(z),.37,blue,r(z+1/18)-.07)
cyl('Mastro',(0,0,63.8),.056,1.2,gold)
cyl('Ponteira',(0,0,63.84),.21,.32,gold,.09)
o=grid('Flâmula',36,8,lambda u,v:((3-.72*(1-abs(v*2-1)))*u,0,.8*v+.08*sin(u*7)),red);o.location.z=64.18
vento.bandeira(o,3)
cache.clear()
