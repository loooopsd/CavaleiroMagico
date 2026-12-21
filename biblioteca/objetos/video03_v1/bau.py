group('Bau_texturizado',0,32)
h=obj('Tampa_V03',None,(0,.41,.7),r)
t=obj('Boca_V03',None,(0,0,0),r)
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
jaw=obj('Presas_V03',None,(0,0,0),h)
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
tongue=obj('Lingua_V03',None,(0,.24,.62),t)
L=[]
for y,z,f in [(0,0,.5),(-.2,.114,.8),(-.37,.26,1),(-.55,.29,1),(-.72,.26,.96),(-.85,.19,.94),(-.93,.07,.89),(-1.02,.025,.77),(-1.09,.039,.49),(-1.12,.06,.08)]:
 L.append([(u,y,v-.016*m.exp(-1200*u*u) if v>z else v) for u,v,_ in circ(0,z,0,.182*f,.077*f,24)])
o=loft('Lingua',L,pink,tongue,0)
for p in o.data.polygons:p.use_smooth=True
o.modifiers.new('Suave','SUBSURF').levels=2
for ctrl in [jaw,t]:
 for i in [2]:
  d=ctrl.driver_add('scale',i).driver;v=d.variables.new();v.name='abertura';v.targets[0].id=h;v.targets[0].data_path='rotation_euler[0]'
  d.expression='min(1,max(0,(-abertura-.22)*3))'
h.rotation_euler.x=-1.05

for u in c.objects:
 if u.name.startswith('Presa.') and u.parent==jaw and sum(v.co.x for v in u.data.vertices)/len(u.data.vertices)>.35:u.data.materials[0]=gold
print(len(c.objects))
