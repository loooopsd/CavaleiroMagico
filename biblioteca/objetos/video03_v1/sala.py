for ctrl in [jaw,t]:
 for i in [0,1]:
  d=ctrl.driver_add('scale',i).driver;v=d.variables.new();v.name='abertura';v.targets[0].id=h;v.targets[0].data_path='rotation_euler[0]';d.expression='min(1,max(0,(-abertura-.22)*3))'
for u in c.objects:
 if u.name.startswith('Presa.') and u.parent==jaw and u.data.materials[0]==gold:
  u.data.materials[0]=bone;break
group('Tesouro_vivo',0,39)
amber=tex(mat('Ducados','E89C29',.57),'rusty_metal_02',.22)
ruby=tex(mat('Rubi','D52654',.4))
def mound(x,y,scale,index):
 a=obj('Monte_'+str(index),None,(x,y,0),r);a.scale=(scale,)*3
 ball('Ouro',(0,0,-.045),(1.6,1.42,1.53),amber,4,.044,a)
 coin=rod('Moeda',(0,0,0),(0,0,.032),.096,gold,a=a,k=12)
 for i in range(510):
  q=i*2.39996;z=i/510;f=m.sqrt(1-z*z)
  u=coin if i==0 else coin.copy()
  if i:c.objects.link(u)
  u.location=(1.6*f*m.cos(q),1.42*f*m.sin(q),1.53*z)
  u.rotation_euler=Vector((f*m.cos(q),f*m.sin(q),z+.27)).to_track_quat('Z','Y').to_euler()
  if i%23==0:ball('Joia',u.location,(.119,.112,.13),[teal,ruby,violet][i%3],1,a=a)
 mouth=obj('CTRL_Guela_'+str(index),None,(0,-1.33,.69),a)
 ball('Goela',(0,0,0),(.84,.24,.53),black,3,a=mouth)
 line('Labios',[(.84*m.cos(i*m.pi/32),-.06,.53*m.sin(i*m.pi/32)) for i in range(65)],.048,dark,mouth)
 for j in range(-4,5):
  for sign in [-1,1]:
   z=sign*.49*m.sqrt(1-(j*.205)**2)
   rod('Canino',(j*.16,-.14,z),(j*.15,-.246,z-sign*(.16+.08*(abs(j)==3))),.075,gold if j==3 and sign==1 else bone,.003,mouth,9)
 if not index:
  line('Lingua',[(0,-.17,-.22),(.13,-.63,-.15),(.06,-1,-.45),(-.31,-1.35,-.54)],.155,pink,mouth)
for i,p in enumerate([(0,0,1.17),(-2.65,.35,1),(2.74,.42,1.03),(-1.65,2.86,1.64),(1.83,2.95,1.57)]):mound(*p,i)
for u in list(c.objects):
 if u.name.startswith('Ouro') and u.type=='MESH':
  for v in u.data.vertices:v.co.z=max(.002,v.co.z)
print(len(c.objects))
