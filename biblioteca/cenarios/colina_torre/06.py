from mathutils.bvhtree import BVHTree
bv=BVHTree.FromObject(g,bpy.context.evaluated_depsgraph_get())
def terrain(x,y):return bv.ray_cast((x,y,100),(0,0,-1))[0].z
for o in list(S.objects):
 if o.name.startswith('Serra'):
  for f in o.data.polygons:f.use_smooth=True
 if o.name.startswith('Passagem'):o.location.z=max(-9.38,terrain(*o.location.xy)-.53)
 if o.name in ['Caminho do vale','Terreiro','Margem de barro','Poça']:
  for v in o.data.vertices:
   x,y,z=v.co
   v.co.z=terrain(x,y)+{'Caminho do vale':.009,'Terreiro':.016,'Margem de barro':.024,'Poça':.034}[o.name]
for m in [grass,dirt]:
 nt=m.node_tree;new=nt.nodes.new;link=nt.links.new
 bs=nt.nodes.get('Principled BSDF');a=next(n for n in nt.nodes if n.type=='MIX_RGB')
 a.inputs[0].default_value=.2
 noise=new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.13;noise.inputs['Detail'].default_value=5
 link(new('ShaderNodeNewGeometry').outputs['Position'],noise.inputs[0])
 ramp=new('ShaderNodeValToRGB');link(noise.outputs[0],ramp.inputs[0])
 for e,t,col in zip(ramp.color_ramp.elements,[.24,.77],['254F16','819534'] if m==grass else ['966245','E7BE80']):
  e.position=t;e.color=LR.hexcol(col)
 mx=new('ShaderNodeMixRGB');mx.blend_type='MULTIPLY';mx.inputs[0].default_value=.98 if m==grass else .68
 link(a.outputs[0],mx.inputs[1]);link(ramp.outputs[0],mx.inputs[2]);link(mx.outputs[0],bs.inputs[0])
 if m==grass:
  A=new('ShaderNodeGroup');A.node_tree=LR.ajuste()
  link(LR._haze(nt,bs.outputs[0],A),next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
blade=mat('Folha de relva','leafy_grass','668F2D',1,.75)
B.objects['G3D_lamina'].data.materials[0]=blade
for o in list(S.objects):
 if o.name.startswith('GRAMA_'):
  o.data.transform(Matrix.Diagonal((1,1,1,1)))
  for v in o.data.vertices:v.co.z=terrain(v.co.x,v.co.y)-.023
group('14 • Orlas do caminho')
for i in range(310):
 y=U(-30,-6);x=path(y)+random.choice([-1,1])*U(1.08,1.85)
 if abs(x+6)<.55:continue
 place(fl if i%3 else leaf,x,y,U(.12,.28),'Flor')
for i in range(110):
 a=U(pi*.56,pi*1.46);x=3.4*cos(a);y=-5+2.38*sin(a)
 if abs(path(y)-x)>1.14:place(fl,x,y,U(.12,.31),'Flor')
for k,l in [('aerea',28),('varanda',23)]:cams[k].data.lens=l
cams['piquenique'].rotation_euler=(Vector((14,-2,.72))-cams['piquenique'].location).to_track_quat('-Z','Y').to_euler()
S.view_settings.exposure=.82
LR.apontar_sol(cam,-70)
save(3)
