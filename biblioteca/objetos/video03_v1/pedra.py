def split(o,normal,point):
 parts=[]
 for side in [True,False]:
  bm=bmesh.new();bm.from_mesh(o.data)
  cut=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=point,plane_no=normal,clear_inner=side,clear_outer=not side,dist=.00001)
  edges=[e for e in bm.edges if e.is_boundary]
  if edges:bmesh.ops.holes_fill(bm,edges=edges)
  u=o.copy();u.data=o.data.copy();bm.to_mesh(u.data);bm.free();c.objects.link(u);parts.append(u)
 c.objects.unlink(o)
 return parts
for j in range(3):
 group(['Pedra_natural','Pedra_congelada','Pedra_partida'][j],(j-1)*3.1,24,1.25)
 o=ball('Rocha',(0,0,0),(1.21,1.18,1.22),stone if not j else ice,4,.049)
 if j==2:
  parts=[o]
  for normal in [(1,0,-.5),(.45,.25,1),(0,1,.3)]:parts=[w for u in parts for w in split(u,normal,(0,0,0))]
  for u in parts:
   delta=sum((v.co for v in u.data.vertices),Vector())/len(u.data.vertices)
   for v in u.data.vertices:v.co-=delta
   u.location=delta*1.24
 for i in range(14):
  q=i*2.4
  ball('Liquen',(.59+.26*m.cos(q),-.49+.15*m.sin(q),.92-.14*m.cos(q)+.14*(j==2)),(.16,.17,.106),moss if j==0 else pale,2,.18)
 for k in range(2):
  L=[]
  for i in range(42):
   q=i*.059-1.25;x=.55*m.sin(q)+.046*m.sin(9*q);z=m.sin(q)*1.04
   L.append((x,-m.sqrt(max(.09,1.49-x*x-z*z))-.02,z))
  line('Cicatriz',L,.044 if k==0 else .014,black if not k else (aqua if j else dark))
 if j:
  for k in range(7):
   q=k*.89
   line('Geada',[(1.24*m.cos(q+.03*m.sin(i*2))*m.sin(i*.11),-1.24*m.cos(i*.11),1.24*m.sin(q+.03*m.sin(i*2))*m.sin(i*.11)) for i in range(4,15)],.012,aqua)
 if j==2:
  for i in range(38):
   f=random.uniform(.04,.21)
   ball('Cascalho',(random.uniform(-1.38,1.38),random.uniform(-1.25,-.55),f-1.24),(f,f,f),ice if i%3 else stone,1,.25)
group('Raio',0,27)
for j in range(3):
 line('Feixe',[(-1.6+i*.16,.04*j,1+.04*j+.07*m.sin(i*(3+j))) for i in range(21)],.033 if not j else .011,aqua)
for i in range(14):
 q=i*2.4
 rod('Estilhaco',(1.6,0,1),(1.6+.45*m.cos(q),.23*m.sin(3*q),1+.45*m.sin(q)),.076,ice,.001,k=5)
print([(v.name,tuple(round(w,2) for w in v.location),v.instance_collection.name if v.instance_collection else '') for v in b.data.collections['MAS_salao_tesouro'].objects if 'pilha' in v.name][:7])
