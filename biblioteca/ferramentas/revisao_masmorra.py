import bpy,bmesh,json,math,random,collections
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from pathlib import Path
D=Path(__file__).resolve().parents[1]/'cenarios'/'masmorra';V=D/'v2'
s=bpy.context.scene;O=s.objects;ROOT=s.collection.children['MASMORRA'];KIT=s.collection.children['KIT']
def kind(o):return o.instance_collection.name.removeprefix('KIT_masmorra_') if o.instance_collection else ''
def mesh(o):
 return o.instance_collection.objects[0] if kind(o) else o
def matrix(o):
 return o.matrix_world@mesh(o).matrix_basis if kind(o) else o.matrix_world
def bbox(o):
 m=matrix(o);pts=[m@Vector(p) for p in mesh(o).bound_box]
 return tuple(Vector([fn(p[i] for p in pts) for i in range(3)]) for fn in [min,max])
def tree(o):
 m=matrix(o);d=mesh(o).data
 return BVHTree.FromPolygons([m@v.co for v in d.vertices],[p.vertices[:] for p in d.polygons])
def audit(label):
 bpy.context.view_layer.update();errors=[];tested=0
 for c in ROOT.children:
  walls=[o for o in c.objects if kind(o).startswith('parede_') or kind(o) in ['pilar','arco'] or o.name.endswith('_vigamento') or '_fecha_parede_' in o.name]
  tests=[o for o in c.objects if kind(o) in ['barril','caixa','vaso','tocha','pilha','corrente','cristal','sarcofago','ossos','vela','caldeirao','estante','cela','lustre'] or o.name.endswith('_detalhes') or o.type=='FONT']
  bb={o:bbox(o) for o in walls+tests};trees={}
  for o in tests:
   tested+=1
   a,b=bb[o]
   for w in walls:
    l,u=bb[w]
    if any(min(b[j],u[j])-max(a[j],l[j])<.0001 for j in range(3)):continue
    if o.type!='FONT':
     for v in [o,w]:
      if v not in trees:trees[v]=tree(v)
     pairs=trees[o].overlap(trees[w])
     if not pairs:continue
     mats=sorted(set(mesh(o).data.materials[mesh(o).data.polygons[p].material_index].name for p,q in pairs))
    else:
     dg=bpy.context.evaluated_depsgraph_get();me=o.evaluated_get(dg).to_mesh()
     if not BVHTree.FromPolygons([o.matrix_world@v.co for v in me.vertices],[p.vertices[:] for p in me.polygons]).overlap(tree(w)):continue
     mats=['texto']
    errors.append([c['id'],o.name,w.name,mats])
 (V/(label+'.json')).write_text(json.dumps(dict(testados=tested,colisoes=errors),indent=1))
 print(tested,len(errors),collections.Counter((o.split('.')[0],w.split('.')[0].split('_')[0]) for _,o,w,m in errors).most_common(22))
def save(n):
 p=D/n
 assert not p.exists()
 bpy.context.view_layer.update();bpy.data.libraries.write(str(p),{s},fake_user=True,compress=True,path_remap='ABSOLUTE');print(p.stat().st_size)

def reposicionar():
 layout=json.loads((D/'layout.json').read_text())['salas']
 for c in ROOT.children:
  k=c['id'];r=layout[k];X,Y=r['centro'];w,d,h=r['dim']
  for o in c.objects:
   a=kind(o);x,y,z=o.location;x-=X;y-=Y;u=math.copysign(1,x);t=math.copysign(1,y)
   if a=='tocha':
    old=o.location.copy()
    if k=='entrada':
     o.location.x=X+5.865;o.rotation_euler.z=-math.pi/2;o.location.y=Y+t*2.06
    elif k.startswith('corredor'):
     if k=='corredor_fuga':
      off=lambda q:.46*(1+math.cos(math.pi*q/12))
      o.rotation_euler.z+=math.atan(off(x+.5)-off(x-.5))
     o.location.y-=t*.04
    else:o.location.y=Y+t*(d/2-.263)
    fire=min((p for p in c.objects if kind(p)=='chama'),key=lambda p:(p.location-old).length)
    fire.location=o.location+o.rotation_euler.to_matrix()@Vector((0,-.28,.53))
   if a in ('caixa','barril','vaso') and abs(x)>w/2-1.56 and abs(y)>d/2-1.85:
    o.location.x=X+u*(w/2-{'caixa':1.27,'barril':1.2,'vaso':1.91}[a])
    o.location.y=Y+t*(d/2-{'caixa':1.65,'barril':.575,'vaso':.5}[a])
   if a=='corrente' and k.startswith('corredor'):
    o.location.x+=.33
    if k=='corredor_fuga':o.location.y=Y+.46*(1+math.cos(math.pi*(x+.33)/12))+t*(d/2-.07)
   if a=='corrente' and k=='sala_piso_falso':o.location.z-=.12
   if a=='pilha' and k=='sala_bau':
    if abs(y)>2.75:o.location.x=X+u*2.13;o.location.y=Y+t*3.19
    elif abs(y)>2.3:o.location.x=X+5.52;o.location.y=Y+t*2.7
    else:o.location.x+=.28
   if a=='lustre' and k=='sala_bau':o.location.x=X+1.64
   if a=='pilha' and k=='salao_tesouro':
    if abs(abs(y)-4.65)<.02:o.location.y=Y+t*3.98;o.scale.x=o.scale.y=1.08
    if abs(abs(y)-11.5)<.02:o.location.y=Y+t*12.13;o.scale.x=o.scale.y=2.21
    if x>16:o.location.x=X+18.23;o.scale.x=o.scale.y=1.34
    if abs(abs(y)-16)<.02:o.scale.x=o.scale.y=2.05
   if a=='estante':
    if abs(x)>7:o.location.x=X+u*6.82
    else:o.location.y=Y+t*7.13
    if abs(x)>5 and abs(y)>5:
     if abs(x)>7:o.location.y=Y+t*5.15
     else:o.location.x=X+u*5.32
   if o.name=='INT_sala_bau_detalhes':
    for v in o.data.vertices:
     if v.co.z>2 and abs(v.co.x)<5:v.co.y-=math.copysign(.32,v.co.y);v.co.z-=.25
   if o.name=='INT_salao_tesouro_detalhes':
    for v in o.data.vertices:v.co.y*=.84;v.co.z=24.87+(v.co.z-24.85)*.3
   if o.name=='INT_vestibulo_detalhes':
    for v in o.data.vertices:
     if v.co.x>1.12:v.co.x-=1.24;v.co.y-=.026
   if o.type=='FONT':o.location.x-=1.24;o.location.y-=.03
 bpy.context.view_layer.update()


def detalhes():
 for c in ROOT.children:
  k=c['id']
  for o in c.objects:
   a=kind(o)
   if k.startswith('corredor') and a=='corrente':
    o.location.x+=.29
    if k=='corredor_fuga':o.location.y=.46*(1+math.cos(math.pi*(o.location.x-60)/12))+math.copysign(1.53,o.location.y)
   if k=='sala_piso_falso' and a=='corrente':o.scale.z=.83
   if k=='entrada' and a in ('tocha','chama'):o.location.x-=.36
   if k=='sala_bau' and a=='pilha' and o.location.x>45.4:o.location.x+=.28
   if k=='salao_tesouro' and a=='pilha':
    if o.location.x>214 and 4<abs(o.location.y)<11:o.scale.x=o.scale.y=.71
    if 198<o.location.x<202 and 3.3<abs(o.location.y)<3.5:o.scale.x=o.scale.y=1.46
   if o.name=='INT_sala_bau_detalhes':
    for v in o.data.vertices:
     if v.co.z>5 and abs(v.co.x)<5:v.co.z=4.94
   if o.name=='INT_salao_tesouro_detalhes':
    for v in o.data.vertices:v.co.x=4+(v.co.x-4)*.78;v.co.y*=.59
   if o.name=='INT_trono_chefao_detalhes':
    for v in o.data.vertices:
     if v.co.x>6 and v.co.x<14.5 and v.co.z>.09:v.co.x+=1.47
   if o.name=='INT_cripta_vigamento':
    for v in o.data.vertices:
     if v.co.z<6.6 and abs(v.co.y)>7.1:v.co.y-=math.copysign(.91,v.co.y)
   if o.name=='INT_cisterna_detalhes':
    for v in o.data.vertices:
     for i in range(2):
      if abs(v.co[i])>7.5:v.co[i]=math.copysign(7.57+(abs(v.co[i])-7.5)*.36,v.co[i])
   if o.name=='INT_cisterna_espelho':o.scale.x=o.scale.y=.977
 bpy.context.view_layer.update()

def juntas():
 for o in bpy.data.collections['MAS_salao_tesouro'].objects:
  if kind(o)=='arco' and o.scale.z>5:o.scale.z=5.53
 for v in O['INT_cripta_vigamento'].data.vertices:
  if abs(v.co.y)>6 and abs(v.co.x)<3.3 and v.co.z<6.6:
   v.co.y+=math.copysign(.91,v.co.y)
   if v.co.z<4:v.co.z=3.7+v.co.z*.5
 for v in O['INT_trono_chefao_detalhes'].data.vertices:
  if v.co.x>9 and v.co.x<14.5 and abs(v.co.y)>4.3 and v.co.z<.1:v.co.x+=1.47
 bpy.context.view_layer.update()
def node(m,t):
 return next(n for n in m.node_tree.nodes if n.type==t)
def gas_material(n,energy):
 m=bpy.data.materials.new(n);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
 def add(t,x,y):
  a=nt.nodes.new(t);a.location=(x,y);return a
 def link(x,y):nt.links.new(x,y)
 out=add('ShaderNodeOutputMaterial',640,0);vol=add('ShaderNodeVolumePrincipled',340,0)
 vol.inputs['Density'].default_value=0
 attr=add('ShaderNodeAttribute',-530,0);attr.attribute_name='density'
 ramp=add('ShaderNodeValToRGB',-210,160);r=ramp.color_ramp
 r.elements[0].color=(.94,.015,.001,1);r.elements[1].color=(1,.93,.49,1)
 for t,c in [(.11,(1,.075,.002,1)),(.35,(1,.26,.006,1)),(.66,(1,.61,.059,1))]:r.elements.new(t).color=c
 power=add('ShaderNodeMath',-170,-165);power.operation='MULTIPLY';power.inputs[1].default_value=energy
 link(attr.outputs['Fac'],power.inputs[0]);link(attr.outputs['Fac'],ramp.inputs[0])
 link(ramp.outputs[0],vol.inputs['Emission Color']);link(power.outputs[0],vol.inputs['Emission Strength'])
 link(vol.outputs[0],out.inputs['Volume']);return m
def voldata(key,mat,delay):
 d=bpy.data.volumes.new('VDB');d.filepath=str(V/'gas'/'pluma_0001.vdb');d.name='Pluma_'+key+str(delay)
 d.is_sequence=True;d.frame_start=1-delay;d.frame_duration=64;d.sequence_mode='REPEAT';d.frame_offset=0
 d.materials.append(mat);d.render.clipping=.0001;return d


def trono():
 ob=O['INT_trono_chefao_detalhes'];name=ob.data.name
 with bpy.data.libraries.load(str(D/'masmorra.blend')) as (src,dst):dst.meshes=[name]
 tmp=dst.meshes[0]
 assert len(tmp.vertices)==len(ob.data.vertices)
 for v in ob.data.vertices:v.co=tmp.vertices[v.index].co
 ob.data.update()
 for o in bpy.data.collections['MAS_trono_chefao'].objects:
  if kind(o)=='pilar' and o.location.x>103:o.location.x=102.
 bpy.context.view_layer.update()
def emitters(o):
 bm=bmesh.new();bm.from_mesh(o.data)
 verts={v for f in bm.faces if o.data.materials[f.material_index].name=='ki_chama' for v in f.verts}
 points=[]
 while verts:
  todo=[verts.pop()];island=[]
  while todo:
   v=todo.pop();island.append(v)
   for e in v.link_edges:
    j=e.other_vert(v)
    if j in verts:verts.remove(j);todo.append(j)
  a=sum((v.co for v in island),Vector())/len(island);a.z=min(v.co.z for v in island)
  points.append(a);bmesh.ops.delete(bm,geom=island,context='VERTS')
 bm.to_mesh(o.data);bm.free()
 return points
def gas():
 torch=gas_material('GAS | âmbar',27);candle=gas_material('GAS | vela',295)
 def plumes(name,m):return [voldata(name,m,j) for j in (0,21,43)]
 td=plumes('Tocha',torch);cd=plumes('Vela',candle)
 n=0
 for c in ROOT.children:
  for o in list(c.objects):
   if kind(o)=='chama':
    d=bpy.data.objects.new('GAS_tocha' if c['id']!='sala_ritual' else 'GAS_braseiro',td[n%3]);n+=1
    c.objects.link(d);d.location=o.location;d.scale=(1.22,1.22,.91) if c['id']!='sala_ritual' else (2.4,2.4,1.64)
    c.objects.unlink(o)
 print('fontes',n)
 count=0
 for o in list(s.objects):
  if o.type!='MESH' or 'ki_chama' not in o.data.materials:continue
  pts=emitters(o);large='forja' in o.name
  print(o.name,len(pts))
  for i,p in enumerate(pts):
   d=bpy.data.objects.new('GAS_vela' if not large else 'GAS_forja',td[i%3] if large else cd[i%3]);count+=1
   o.users_collection[0].objects.link(d);d.location=o.matrix_world@p;d.scale=(1.45,1.1,1.12) if large else (.14,.14,.154)
 # O antigo molde deixa de fazer parte do kit exportado.
 KIT.children.unlink(KIT.children['KIT_masmorra_chama'])
 s.eevee.volumetric_tile_size='4';s.eevee.volumetric_samples=128;s.eevee.volumetric_end=48;s.eevee.volumetric_start=.035;s.eevee.use_volumetric_shadows=False
 s.frame_set(1);print('velas e forja',count,td[0].filepath)

def materiais():
 mats={m for o in s.objects if o.type in ('MESH','FONT') for m in o.data.materials if m}
 report={}
 for m in mats:
  nt=m.node_tree
  if not nt:print('sem nos',m.name);continue
  n=nt.nodes;link=nt.links.new;key=m.name
  imgs=[a.image.name for a in n if a.type=='TEX_IMAGE' and a.image]
  if imgs:report[key]=imgs;continue
  if key in ('ki_chama','mas_fogo','mas_agua'):continue
  bs=next((a for a in n if a.type=='BSDF_PRINCIPLED'),None)
  if not bs:print('sem BSDF',key);continue
  tex='clay_plaster'
  for word,typ in [('ouro','rusty_metal_02'),('latao','rusty_metal_02'),('aco','rusty_metal_02'),('escudo','medieval_wood'),('corda','rough_linen'),('papel','rough_linen'),('teia','rough_linen'),('brasa','dark_rock'),('runa','old_stone_wall'),('sombra','dark_rock'),('rubi','rock_boulder_cracked'),('esmeralda','rock_boulder_cracked'),('ciano','rock_boulder_cracked')]:
   if word in key:tex=typ
  path=next((D.parents[1]/'texturas'/tex).glob('*_disp*'))
  im=bpy.data.images.load(str(path),check_existing=True);im.colorspace_settings.name='Non-Color'
  uv=n.new('ShaderNodeTexCoord');uv.location=(-1050,-420)
  pic=n.new('ShaderNodeTexImage');pic.image=im;pic.projection='BOX';pic.projection_blend=.25;pic.location=(-770,-450);link(uv.outputs['Object'],pic.inputs[0])
  bump=n.new('ShaderNodeBump');bump.location=(-380,-390);bump.inputs['Distance'].default_value=.004;bump.inputs['Strength'].default_value=.25
  link(pic.outputs[0],bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
  report[key]=[im.name]
 (V/'texturas.json').write_text(json.dumps(report,indent=2))
 print(len(report))
def agua():
 m=bpy.data.materials['mas_agua'];nt=m.node_tree;n=nt.nodes;link=nt.links.new
 bs=node(m,'BSDF_PRINCIPLED');out=node(m,'OUTPUT_MATERIAL')
 for k,v in [('Base Color',(.54,.79,.81,1)),('Metallic',.0),('Roughness',.09),('IOR',1.333),('Transmission Weight',.68),('Emission Strength',0)]:bs.inputs[k].default_value=v
 m.diffuse_color=(.35,.66,.68,.37);m.use_raytrace_refraction=True
 uv=n.new('ShaderNodeTexCoord');noise=n.new('ShaderNodeTexNoise');noise.noise_dimensions='4D';noise.inputs['Scale'].default_value=3.8
 noise.inputs['W'].driver_add('default_value').driver.expression='frame/115'
 link(uv.outputs['Object'],noise.inputs[0]);b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.23;b.inputs['Distance'].default_value=.038
 link(noise.outputs[0],b.inputs['Height']);link(b.outputs[0],bs.inputs['Normal'])
 trans=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader');mix.inputs[0].default_value=.36
 link(trans.outputs[0],mix.inputs[1]);link(bs.outputs[0],mix.inputs[2]);link(mix.outputs[0],out.inputs['Surface'])
 for i,a in enumerate([uv,noise,b,bs,mix,out]):a.location=(i*290,0)
 trans.location=(880,260)


def acabamento():
 for d in {o.data for o in s.objects if o.type=='LIGHT' and o.name.startswith('Facho_') and o.data.animation_data}:
  drv=d.animation_data.drivers[0].driver
  drv.expression='.28*('+drv.expression+')'
 for name,power in [('âmbar',144),('vela',900)]:
  m=bpy.data.materials['GAS | '+name];node(m,'MATH').inputs[1].default_value=power
 s.eevee.volumetric_tile_size='2'
 s.eevee.volumetric_samples=192
 s.frame_set(1)
 m=bpy.data.materials['mas_agua']
 m.surface_render_method='BLENDED';m.use_transparency_overlap=False
 m.use_backface_culling=True
 node(m,'MIX_SHADER').inputs[0].default_value=.29
 bs=node(m,'BSDF_PRINCIPLED');bs.inputs['Base Color'].default_value=(.82,.94,.97,1);bs.inputs['Transmission Weight'].default_value=.43
 m.diffuse_color=(.67,.79,.81,.32)
 O['Banho_cisterna'].data.color=(.55,.79,1)
 o=O['INT_vestibulo_detalhes']
 for i in {j for p in o.data.polygons if p.material_index==2 for j in p.vertices}:o.data.vertices[i].co.z-=.23
 o.data.update();O['INT_texto_PERIGO'].location.z-=.23
 for o in s.objects:
  if o.name.startswith('GAS_vela'):o.scale.z=.105
 s.eevee.taa_render_samples=max(64,s.eevee.taa_render_samples)
 print(s.camera.name,s.eevee.taa_render_samples)
 audit('final')


def reflexos():
 m=bpy.data.materials['mas_agua'];m.use_raytrace_refraction=False
 for o in s.objects:
  if o.name.startswith(('INT_cisterna_espelho','INT_esgoto_gruta_cascata')):o.visible_shadow=False
 bs=node(m,'BSDF_PRINCIPLED');bs.inputs['Transmission Weight'].default_value=0
 bs.inputs['Base Color'].default_value=(.21,.47,.58,1)
 nt=m.node_tree;f=nt.nodes.new('ShaderNodeFresnel');f.inputs[0].default_value=1.333;f.location=(840,-550)
 nt.links.new(node(m,'BUMP').outputs[0],f.inputs['Normal'])
 a=nt.nodes.new('ShaderNodeMath');a.operation='MULTIPLY_ADD';a.inputs[1].default_value=.72;a.inputs[2].default_value=.19;a.location=(1050,-500)
 nt.links.new(f.outputs[0],a.inputs[0]);nt.links.new(a.outputs[0],node(m,'MIX_SHADER').inputs[0])
 node(m,'BUMP').inputs['Strength'].default_value=.42

