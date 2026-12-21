def disc(n,x,y,z,R,M,th=.04):
 return rod(n,(x,y+th/2,z),(x,y-th/2,z),R,M,k=48)
for j in range(2):
 group(['Escudo','Escudo_mordido'][j],-3+j,7,.48)
 def edge(i,R,y):
  q=m.pi*i/64
  if j and 4<i<29:R=min(R,.27+.045*m.sin(i*2)+.0014*(i-17)**2)
  return (R*m.cos(q),y,R*m.sin(q))
 loft('Disco',[ [edge(i,.42,y) for i in range(128)] for y in [.04,-.02]],teal)
 for R,w,M in [(.413,.029,gold),(.365,.009,dark),(.348,.006,light)]:
  line('Orla',[edge(i,R,-.023) for i in range(129) if not j or not 4<i<29],w,M) if not j else line('Orla',[edge(i%128,R,-.023) for i in range(29,133)],w,M)
 for i in range(0,128,8):
  if not j or not 4<i<29:ball('Rebite',edge(i,.415,-.052),(.016,)*3,dark)
 disc('Umbo',0,-.052,0,.168,dark);ring((0,-.078,0),.15,.012,light);ball('Calota',(0,-.08,0),(.133,.087,.133),gold,3)
 line('Alca',[(0,.04,-.13),(0,.13,-.09),(0,.13,.09),(0,.04,.13)],.029,wood)
group('Cajado',-1.2,7)
line('Vara',[(0,0,0),(.04,0,.7),(-.02,0,1.07),(0,0,1.31)],.032,wood)
for i in [-1,1]:
 line('Garra',[(0,0,1.07),(.15*i,0,1.32),(.18*i,0,1.49),(.145*i,0,1.54)],.034,violet)
 rod('Ponta',(.18*i,0,1.49),(.116*i,0,1.61),.042,gold,.005)
ball('Orbe',(0,0,1.45),(.125,)*3,aqua,3)
for z in [1.09,1.15,1.2]:rod('Anel',(0,0,z),(0,0,z+.026),.056,gold)
group('Arco',-.52,7)
line('Arco recurvo',[(.18*m.cos(i*m.pi/20)-.09,0,.05+i*.064) for i in range(-10,11) for i0 in [0]],.022,wood).location.z=.64
line('Corda',[(-.09,0,.05),(-.09,0,1.33)],.003,pale)
for z in [.14,.66,1.24]:rod('Laco',(.18*m.cos((z-.69)*m.pi/1.28)-.09,0,z-.038),(.18*m.cos((z-.69)*m.pi/1.28)-.09,0,z+.038),.035,moss)
group('Aljava',.05,7)
rod('Couro',(0,0,.05),(0,0,.74),.09,moss,.137)
for z,R in [(.06,.103),(.64,.14),(.73,.15)]:rod('Virola',(0,0,z),(0,0,z+.038),R,wood)
line('Tira',[(.09,0,.12),(.24,0,.2),(.23,0,.47),(.11,0,.68)],.018,dark)
for i in range(6):
 x=(i-2.5)*.052;y=.04*(-1)**i;z=1.02+.055*(i%3)
 rod('Flecha',(x*.5,y,.68),(x,y,z),.01,wood)
 ball('Pena',(x,y,z-.051),(.029,.016,.079),moss)
group('Adagas',.8,7)
for x in [-.136,.136]:
 loft('Lamina',[[(x+u*w,v*w*.38,z) for u,v in [(1,0),(0,1),(-1,0),(0,-1)]] for z,w in [(.06,.002),(.17,.044),(.56,.057)]],iron)
 box('Guarda',x,0,.56,.2,.075,.036,gold)
 rod('Cabo',(x,0,.58),(x,0,.78),.035,dark)
 ball('Pomo',(x,0,.79),(.044,)*3,iron)
group('Corda',1.67,7)
for i in range(3):line('Volta',[((.24+i*.033)*m.cos(q*.1),(.24+i*.033)*m.sin(q*.1),.02+.0051*q) for q in range(190)],.017,wood)
line('Ponta',[(.3,0,.02),(.42,-.13,.02),(.54,-.1,.02)],.018,wood)
group('Presa_ouro',2.6,7)
loft('Canino',[circ(x,0,z,w,.77*w,9) for x,z,w in [(0,.02,.135),(0,.14,.185),(.014,.35,.13),(.09,.52,.066),(.193,.66,.004)]],gold)
for i in range(5):ball('Raiz',((i-2)*.058,-.099,.1),(.055,.052,.08),light,1)
view(0,7,.7,4.5,(.05,1,-.22),'acessorios')
