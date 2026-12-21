random.seed(31)
s=b.data.scenes.new('Video03 | Acervo')
b.context.window.scene=s
def group(n,x,y=0,z=0):
 global c,r
 c=b.data.collections.new(n);s.collection.children.link(c)
 r=b.data.objects.new(n,None);c.objects.link(r);r.location=(x,y,z)
 return r
group('Estudo',0)
def obj(n,d,p,a):
 o=b.data.objects.new(n,d);c.objects.link(o);o.parent=a;o.location=p;return o
def mat(n,col,metal=0):
 a=b.data.materials.new(n);a.use_nodes=True
 a.diffuse_color=(*[v**2.2 for v in bytes.fromhex(col) for v in [v/255]],1)
 q=next(x for x in a.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
 for k,v in [('Base Color',a.diffuse_color),('Metallic',metal),('Roughness',.32)]:q.inputs[k].default_value=v
 return a
gold=mat('Mel','EBA446',.74);light=mat('Champanhe','FFD97B',.68);dark=mat('Bronze','633225',.52)
wine=mat('Mogno','772235');red=mat('Cereja','933142');black=mat('Garganta','240F19');bone=mat('Marfim','FFF1CC');pink=mat('Lingua','E4416B');gum=mat('Gengiva','892039')
def mesh(n,v,f,M,a=None,w=.006):
 d=b.data.meshes.new(n);d.from_pydata(v,[],f);d.update();d.materials.append(M)
 o=obj(n,d,(0,0,0),a or r)
 if w:
  z=o.modifiers.new('Borda','BEVEL');z.width=w;z.segments=3;z.harden_normals=True
 return o
def loft(n,L,M,a=None,w=.006):
 k=len(L[0]);N=len(L)
 return mesh(n,sum(L,[]),[list(reversed(range(k))),list(range((N-1)*k,N*k))]+[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(N-1) for i in range(k)],M,a,w)
def box(n,x,y,z,X,Y,Z,M,a=None,w=.009):
 return loft(n,[[(x+i*X/2,y+j*Y/2,z+l*Z/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]] for l in [-1,1]],M,a,w)
def circ(x,y,z,X,Y,k=16):
 return [(x+X*m.cos(i*m.tau/k),y+Y*m.sin(i*m.tau/k),z) for i in range(k)]
def stud(x,y,z,R,M,a=None):
 return loft('Cravo',[[(u,y-d,v) for u,v,_ in circ(x,z,0,R*f,R*f,12)] for d,f in [(0,1),(.012,.9),(.019,.55)]],M,a,.002)

def tex(a,kind='',strength=.32):
 nodes=a.node_tree.nodes;link=a.node_tree.links.new
 q=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
 co=nodes.new('ShaderNodeTexCoord')
 if kind:
  path=next((D.parents[1]/'texturas'/kind).glob('*diff*.jpg'))
  f=nodes.new('ShaderNodeTexImage');f.image=b.data.images.load(str(path),check_existing=True);f.projection='BOX';f.projection_blend=.24
  link(co.outputs['Generated'],f.inputs[0]);out=f.outputs[0]
 else:
  f=nodes.new('ShaderNodeTexNoise');f.inputs['Scale'].default_value=16;link(co.outputs['Generated'],f.inputs[0]);out=f.outputs[0]
 mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=strength;mix.inputs[1].default_value=a.diffuse_color
 link(out,mix.inputs[2]);link(mix.outputs[0],q.inputs[0])
 bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.26;bump.inputs['Distance'].default_value=.009;link(out,bump.inputs['Height']);link(bump.outputs[0],q.inputs['Normal'])
 return a
stone=tex(mat('Basalto','827D81'),'rock_boulder_cracked',.72)
pale=tex(mat('Calcario','FFE5B5'),'monastery_stone_floor',.46)
iron=tex(mat('Ferro','616175',.68),'rusty_metal_02')
wood=tex(mat('Nogueira','A16039'),'medieval_wood',.47)
moss=tex(mat('Musgo','899637'),'mossy_rock')
ice=tex(mat('Glacial','82EBFF',.22),'rock_boulder_cracked')
aqua=tex(mat('Magia','49F6FF'))
bs=next(n for n in aqua.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
bs.inputs['Emission Color'].default_value=(.025,.85,1,1);bs.inputs['Emission Strength'].default_value=2
teal=tex(mat('Esmalte','218886',.45));violet=tex(mat('Ametista','663377'))
for a in [gold,light,dark,wine,red,black,pink,bone,gum]:tex(a,'medieval_wood' if a in [wine,red] else '')
def ball(n,P,R,M,sub=2,rough=0,a=None):
 bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1)
 bm.verts.index_update()
 V=[tuple(v.co[i]*R[i]*(1+rough*m.sin(v.index*37))+P[i] for i in range(3)) for v in bm.verts]
 o=mesh(n,V,[[v.index for v in f.verts] for f in bm.faces],M,a,0);bm.free();return o
def rod(n,A,B,R,M,R2=None,a=None,k=16):
 v=Vector(B)-Vector(A)
 o=loft(n,[circ(0,0,z,f,f,k) for z,f in [(0,R),(v.length,R if R2==None else R2)]],M,a,min(.006,R*.16));o.location=A;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();return o
def line(n,L,w,M,a=None):
 d=b.data.curves.new(n,'CURVE');d.dimensions='3D';d.bevel_depth=w;d.bevel_resolution=2
 p=d.splines.new('POLY');p.points.add(len(L)-1)
 for u,v in zip(p.points,L):u.co=(*v,1)
 d.materials.append(M);return obj(n,d,(0,0,0),a or r)
def ring(P,R,w,M,a=None):
 return line('Aro',[(P[0]+R*m.cos(i*m.pi/32),P[1],P[2]+R*m.sin(i*m.pi/32)) for i in range(65)],w,M,a)
s.collection.children.link(hero)
b.context.view_layer.update()
for o in list(hero.all_objects)[:5]+[b.data.objects['tunica']]:
 print(o.name,o.type,tuple(round(v,3) for v in o.matrix_world.translation),tuple(round(v,3) for v in o.dimensions))

