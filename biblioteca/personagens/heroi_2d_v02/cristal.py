# Vidro fino no EEVEE. Uma reflexão de Fresnel por face, sem competir com os raios de transmissão da outra.
for name,inside in [('Vidro • cristal',False),('Vidro • parede interna',True)]:
 m=bpy.data.materials[name]
 nt=m.node_tree
 b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 normal=b.inputs['Normal'].links[0].from_socket
 fres=next(n for n in nt.nodes if n.type=='FRESNEL')
 outmat=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
 outmat.location=(1480,40)
 def nd(k,x,y):
  n=nt.nodes.new('ShaderNode'+k)
  n.location=x,y
  return n
 link=nt.links.new
 refl=nd('BsdfAnisotropic',740,380)
 refl.inputs['Color'].default_value=(.68,.81,.96,1) if inside else (.97,.995,1,1)
 refl.inputs['Roughness'].default_value=.1 if inside else .039
 link(normal,refl.inputs['Normal'])
 gain=nd('Math',670,-50)
 gain.operation='MULTIPLY_ADD'
 gain.inputs[1].default_value=.72 if inside else .89
 gain.inputs[2].default_value=.21 if inside else .032
 gain.use_clamp=True
 link(fres.outputs[0],gain.inputs[0])
 trans=nd('BsdfTransparent',830,-220)
 trans.inputs[0].default_value=(.42,.66,.78,1) if inside else (.93,.984,1,1)
 mix=nd('MixShader',1150,90)
 link(gain.outputs[0],mix.inputs[0])
 link(trans.outputs[0],mix.inputs[1])
 link(refl.outputs[0],mix.inputs[2])
 link(mix.outputs[0],outmat.inputs[0])
 nt.nodes.remove(b)
 m.use_transparent_shadow=False
 m.use_transparency_overlap=True
 m.surface_render_method='BLENDED'
for name,h in [('Rubi','ff5944'),('Safira','36a6fa'),('Esmeralda','b5f449')]:
 ob=col.all_objects[name+' • nível']
 mat=bpy.data.materials['Elixir • '+name].copy()
 mat.name='Menisco • '+name
 nt=mat.node_tree
 b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 for s in ['Base Color','Emission Color']:
  for li in list(b.inputs[s].links):nt.links.remove(li)
  b.inputs[s].default_value=srgb(h)
 b.inputs['Emission Strength'].default_value=.22
 b.inputs['Coat Weight'].default_value=.12
 ob.data.materials[0]=mat
 for suffix in [' • brilho',' • ponto','.006']:
  o=col.all_objects[name+suffix]
  for n in o.data.materials[0].node_tree.nodes:
   if n.type=='EMISSION':n.inputs['Strength'].default_value=1.1
# Equilibra a exposição da vista lateral sob as fachadas.
sc.view_settings.keyframe_insert(data_path='exposure',frame=1)
sc.view_settings.keyframe_insert(data_path='exposure',frame=91)
sc.view_settings.exposure=1.03
sc.view_settings.keyframe_insert(data_path='exposure',frame=121)
sc.frame_set(61)
print('câmera',sc.camera.name,sc.view_settings.exposure)
saveas('Heroi_na_Vila_v03')
