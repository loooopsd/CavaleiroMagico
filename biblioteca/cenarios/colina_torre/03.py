S['vento']=.8
group('06 • Mirante')
def model(a,pref):
 src=ph_veg._carrega(a,pref)
 me=src.data.copy();me.transform(src.matrix_world)
 vs=[v.co for v in me.vertices];z=min(v.z for v in vs);dz=max(v.z for v in vs)-z
 low=[v for v in vs if v.z<z+.09*dz];center=sum(low,Vector())/len(low);center.z=z
 me.transform(Matrix.Scale(1/dz,4)@Matrix.Translation(-center))
 print(a,len(vs),len(me.materials))
 return me
def place(d,x,y,s,name='Pedra',z=None):
 o=obj(name,d,(x,y,h(x,y)-.12*s if z is None else z));o.scale=(s,)*3;o.rotation_euler.z=U(0,tau);return o
rocks=[model('rock_moss_set_01','rock_moss_set_01_rock0'+str(i)) for i in [1,2,3]]
for i in range(26):
 x=U(-7,7);y=U(21,25)
 if abs(x)>1.9:place(random.choice(rocks),x,y,U(.4,2.1))
group('07 • Margens e pedras de passagem')
for i in range(125):
 x=U(-40,40);y=stream(x)+random.choice([-1,1])*U(1.3,3.6)
 if abs(x-path(y))>1.4:place(random.choice(rocks),x,y,U(.23,.94))
for i in range(7):
 y=-43+(i-3)*.64;x=path(y)
 o=place(rocks[0],x,y,1,'Passagem',-9.38);o.scale=(.52,.48,.84)
group('08 • Muro seco')
for i in range(32):
 y=-20+i*.76;x=-6+sin(y*.24)
 for j in range(3):
  o=box('Pedra aparelhada',(x,y+j%2*.23,h(x,y)+.1+j*.27),.63,.75,.298,rock,.068,-.24*cos(.24*y)+U(-.08,.08));o.scale.x=U(.92,1.07);o.rotation_euler.x=U(-.07,.07)
 if i%2:place(random.choice(rocks),x+.46,y,U(.14,.42))
group('09 • Árvores PH LOD1')
trees=[model(a,a+'_LOD1') for a in ['island_tree_01','tree_small_02']]
for i,(x,y,s) in enumerate([(-19,5,7.6),(-12,9,6.5),(18,2,8.3),(9,-23,5.3)]):
 o=place(trees[i%2],x,y,s,'Árvore',h(x,y)-.09);vento.arvore(o,1,.014,i)
group('10 • Clareira e flores')
fl=model('periwinkle_plant','periwinkle_plant_01_LOD4')
leaf=model('shrub_sorrel_01','shrub_sorrel_01_a')
for i in range(185):
 x,y=random.choice([(-15,6),(15,-2),(0,-9),(1,-23),(0,16)])
 x+=U(-7,7);y+=U(-6,6)
 if (abs(x-path(y))<1.65 and y<0) or hypot(x,y)<6 or hypot(x-15,y+3)<3 or abs(x+6)<.8:continue
 for j in range(5):place(fl if j<4 else leaf,x+U(-.46,.46),y+U(-.46,.46),U(.14,.38),'Flor')
group('11 • Trepadeiras')
for i in range(6):
 for j in range(67):
  z=[0,0,43,26,10,37][i]+j*.15
  a=[-.54,1.47,-.74,1.12,2.8,4][i]+.16*sin(z*1.35)+U(-.07,.07)
  x,y,_=polar(a,2.73,z)
  o=place(leaf,x,y,U(.21,.47),'Folhagem',z);o.rotation_euler=(1.19,0,a)
print('missing', [im.name for im in B.images if im.source=='FILE' and not im.packed_file and not os.path.isfile(bpy.path.abspath(im.filepath))][:6])
