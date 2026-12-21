from mathutils.geometry import interpolate_bezier
import re
def rgb(h):
 def lin(v):return ((v/255+.055)/1.055)**2.4 if v>10 else v/3294.6
 return tuple(lin(v) for v in bytes.fromhex(h))+(1,)
def node(kind,x,y):
 n=nt.nodes.new('ShaderNode'+kind)
 n.location=x,y
 return n
def shader(n):
 global nt,link
 m=bpy.data.materials.new(n)
 m.use_nodes=True
 nt=m.node_tree
 link=nt.links.new
 nt.nodes.clear()
 return m
def base(n,h):
 m=shader(n)
 b=node('BsdfPrincipled',600,140)
 b.inputs['Base Color'].default_value=m.diffuse_color=rgb(h)
 link(b.outputs[0],node('OutputMaterial',1110,160).inputs[0])
 return m,b
def vec(op,x,y,src,v):
 a=node('VectorMath',x,y)
 a.operation=op
 link(src,a.inputs[0])
 a.inputs[1].default_value=v
 return a.outputs[0]
def norm(rx,ry,cx=.5,cy=.5,tx=0,ty=0):
 co=node('TexCoord',-1710,300)
 d=vec('SUBTRACT',-1490,350,co.outputs['Generated'],(cx,cy,0))
 p=vec('MULTIPLY',-1270,350,d,(2*rx,2*ry,0))
 dot=node('VectorMath',-1050,20)
 dot.operation='DOT_PRODUCT'
 link(p,dot.inputs[0])
 link(p,dot.inputs[1])
 f=node('Math',-857,0)
 f.operation='SUBTRACT'
 f.inputs[0].default_value=1.0
 link(dot.outputs[1],f.inputs[1])
 z=node('Math',-680,0)
 z.operation='SQRT'
 link(f.outputs[0],z.inputs[0])
 zv=node('Math',-480,0)
 zv.operation='MULTIPLY_ADD'
 zv.inputs[1].default_value=305
 zv.inputs[2].default_value=28.33333
 link(z.outputs[0],zv.inputs[0])
 c=node('CombineXYZ',-270,0)
 c.inputs[0].default_value=tx
 c.inputs[1].default_value=ty
 link(zv.outputs[0],c.inputs[2])
 a=node('VectorMath',-40,300)
 a.operation='ADD'
 link(p,a.inputs[0])
 link(c.outputs[0],a.inputs[1])
 tr=node('VectorTransform',155,300)
 tr.vector_type='VECTOR'
 tr.convert_from='OBJECT'
 tr.convert_to='WORLD'
 link(a.outputs[0],tr.inputs[0])
 u=node('VectorMath',350,300)
 u.operation='NORMALIZE'
 link(tr.outputs[0],u.inputs[0])
 return u.outputs[0],co
def steel(n,h,rx,ry,rough=.2,cx=.5,cy=.5,tx=0,ty=0):
 m,b=base('Aço • '+n,h)
 b.inputs['Metallic'].default_value=.925
 b.inputs['Coat Weight'].default_value=.14
 b.inputs['Coat Roughness'].default_value=.14
 normal,co=norm(rx,ry,cx,cy,tx,ty)
 p=vec('MULTIPLY',-1380,-360,co.outputs['Object'],(1,9,.3))
 noise=node('TexNoise',-1120,-380)
 noise.inputs['Scale'].default_value=175
 noise.inputs['Detail'].default_value=3.5
 link(p,noise.inputs[0])
 v=node('Math',-830,-380)
 v.operation='MULTIPLY_ADD'
 v.inputs[1].default_value=.25
 v.inputs[2].default_value=rough-.125
 link(noise.outputs[0],v.inputs[0])
 link(v.outputs[0],b.inputs['Roughness'])
 bump=node('Bump',330,-280)
 bump.inputs['Strength'].default_value=.27
 bump.inputs['Distance'].default_value=.00032
 link(noise.outputs[0],bump.inputs['Height'])
 link(normal,bump.inputs['Normal'])
 link(bump.outputs[0],b.inputs['Normal'])
 link(normal,b.inputs['Coat Normal'])
 return m
def hide(o):
 o.hide_render=True
 o.hide_set(True)
 o.hide_viewport=True
def setmat(o,m):o.data.materials[0]=m
def grid(o,mat,rx,ry,cx=.5,cy=.5,depth=.002,levels=90):
 # Amostra o perfil fechado em colunas verticais.
 pts=o.data.splines[0].bezier_points
 line=[]
 for i,p in enumerate(pts):
  q=pts[(i+1)%len(pts)]
  line.extend(interpolate_bezier(p.co,p.handle_right,q.handle_left,q.co,48)[:-1])
 xmin=min(p.x for p in line)
 xmax=max(p.x for p in line)
 ymin=min(p.y for p in line)
 ymax=max(p.y for p in line)
 verts=[]; faces=[]
 rows=levels//2
 for i in range(levels+1):
  u=max(.00002,min(.99998,i/levels))
  x=xmin+(xmax-xmin)*u
  ys=[a.y+(b.y-a.y)*(x-a.x)/(b.x-a.x) for a,b in zip(line,line[1:]+line[:1]) if min(a.x,b.x)<=x<max(a.x,b.x)]
  lo,hi=min(ys),max(ys)
  for j in range(rows+1):
   y=lo+(hi-lo)*j/rows
   v=(y-ymin)/(ymax-ymin)
   z=depth*math.sqrt(max(0,1-((u-cx)*2*rx)**2-((v-cy)*2*ry)**2))
   k=len(verts)
   verts.append((x,y,z))
   if i*j:faces.append((k-rows-2,k-1,k,k-rows-1))
 me=bpy.data.meshes.new('Relevo • '+o.name)
 me.from_pydata(verts,[],faces)
 me.update()
 me.materials.append(mat)
 ob=bpy.data.objects.new(me.name,me)
 o.users_collection[0].objects.link(ob)
 ob.parent=o.parent
 ob.parent_type=o.parent_type
 ob.parent_bone=o.parent_bone
 ob.matrix_parent_inverse=o.matrix_parent_inverse
 ob.matrix_basis=o.matrix_basis
 for f in me.polygons:f.use_smooth=True
 hide(o)
 return ob
def fabric(m,amount,rough=.85):
 global nt,link
 nt=m.node_tree
 link=nt.links.new
 em=next(n for n in nt.nodes if n.type=='EMISSION')
 outnode=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
 outnode.location=(1130,50)
 b=node('BsdfDiffuse',530,40)
 b.inputs['Roughness'].default_value=rough
 if em.inputs[0].is_linked:link(em.inputs[0].links[0].from_socket,b.inputs[0])
 else:b.inputs[0].default_value=em.inputs[0].default_value
 mix=node('MixShader',865,0)
 mix.inputs[0].default_value=amount
 em.location=(460,-240)
 link(b.outputs[0],mix.inputs[1])
 link(em.outputs[0],mix.inputs[2])
 link(mix.outputs[0],outnode.inputs[0])
old=set(o.data.materials[0] for o in col.all_objects if o.type=='CURVE')
for m in old:
 fabric(m,.33 if m.name[:6] in ['fdf9f6','eedfd9','f9f3ee','c4b6b1'] else .105)
metal={
 'Calota':steel('calota','aebcca',.94,.46,.215,.5,.02),
 'Escudo • disco':steel('escudo','b3c0ce',.775,.74,.196,.53,.49),
 'Peitoral • placa':steel('peitoral','abbac6',.65,.32,.23,.49,.4),
 'Viseira • aro':steel('viseira','b6c1cd',.84,.12,.17,.5,.45,0,.15),
 'Escudo • aro':steel('aro torneado','e2e5e8',.98,.98,.15),
 'Espada • aço':steel('espelho','c0cdd9',.07,.04,.17,.5,.5,-.3,.3),
 'Espada • bisel':steel('bisel','d2dbe6',.05,.065,.14,.5,.5,.43,.26),
 'Elmo • nervura':steel('nervura','cbd6de',.61,.2,.17,.5,.48,0,.27),
 'Ponta':steel('ponta','bdc9d1',.87,.18,.195,.5,.5,0,.26),
 'Fíbula • prata':steel('botão','e2e6e9',.93,.93,.15),
 'Escudo • espessura':steel('aço escurecido','636473',.75,.68,.265),
 'Espada • guarda':steel('guarda','c4c8d3',.24,.4,.17)}
metal['Espada • pomo']=metal['Fíbula • prata']
metal['Elmo • guarda-nuca']=metal['Escudo • espessura']
bras=steel('canto polido','e2e9f1',.69,.27,.135,.5,.46,0,.32)
params={'Calota':(.94,.46,.5,.02),'Escudo • disco':(.775,.74,.53,.49),'Peitoral • placa':(.65,.32,.49,.4),'Viseira • aro':(.84,.12,.5,.45),'Fíbula • prata':(.93,.93),'Espada • pomo':(.93,.93)}
for o in list(col.all_objects):
 if o.type!='CURVE' or 'tinta' in o.name:continue
 n=re.sub(r'\.\d+$','',o.name)
 if n in metal:
  if n in params:grid(o,metal[n],*params[n],levels=96 if n not in ['Fíbula • prata','Espada • pomo'] else 40)
  else:setmat(o,metal[n])
 elif n.startswith(('Calota •','Disco •','Aro •','Fíbula • brilho','Fíbula • reflexo','Peitoral • sombra','Aço •','Luz •','Polimento','Ponta •','Nervura •','Viseira • sombra','Viseira • brilho','Viseira • platina','Espada • reflexo','Espada • brilho')):hide(o)
 elif n in ('Elmo • luz lateral','Espada • fio','Espada • filete','Viseira • fio alto','Cume • reflexo','Cava • fio','Peitoral • borda polida','Gola • vira','Viseira • quina','Viseira • arco'):setmat(o,bras)
bpy.context.view_layer.update()
print([o.name for o in col.all_objects if o.type=='MESH'])
