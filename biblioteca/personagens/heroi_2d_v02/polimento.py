def srgb(h):
 def lin(v):return ((v/255+.055)/1.055)**2.4 if v>10 else v/3294.6
 return tuple(lin(v) for v in bytes.fromhex(h))+(1,)
for n in sc.compositing_node_group.nodes:
 if n.type=='GLARE' and n.inputs['Type'].default_value=='Ghosts':n.inputs['Strength'].default_value=.025
 if n.type=='COLORBALANCE':
  n.inputs['Color Lift'].default_value=(.992,.996,1.019,1)
 if n.type=='CURVE_RGB':
  curve=n.mapping.curves[3]
  for p,v in zip(curve.points,[.009,.244,.62,.92,1]):p.location.y=v
  curve.points.new(.05,.076)
  n.mapping.update()
light.data.energy=163
light.data.specular_factor=.105
for m in bpy.data.materials:
 if m.name.startswith('Aço • '):
  b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
  if m.name.split(' • ')[1] in ('aro torneado','nervura','ponta','guarda','canto polido','bisel','espelho'):
   b.inputs['Base Color'].default_value=srgb('93a2b4')
  if m.name=='Aço • escudo':
   b.inputs['Base Color'].default_value=srgb('8b9bad')
   for n in m.node_tree.nodes:
    if n.type=='MATH' and n.operation=='MULTIPLY_ADD' and n.inputs[1].default_value==.25:
     n.inputs[2].default_value-=.034
def inners():
 glass=bpy.data.materials['Vidro • cristal']
 g=glass.copy()
 g.name='Vidro • parede interna'
 b=next(n for n in g.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 b.inputs['Base Color'].default_value=srgb('648599')
 b.inputs['Transmission Weight'].default_value=.42
 b.inputs['Roughness'].default_value=.115
 b.inputs['Coat Weight'].default_value=.22
 for n in g.node_tree.nodes:
  if n.type=='MATH' and n.operation=='MULTIPLY_ADD' and n.inputs[1].default_value==1.5:
   n.inputs[2].default_value=.46
 for name,colors in [('Rubi',('ff843e','ac0015','590014','e80726')),('Safira',('27beef','0040ba','021369','245ce9')),('Esmeralda',('baf847','43990b','054316','5fbd04'))]:
  o=col.all_objects[name]
  o.data.materials[0]=g
  m=bpy.data.materials['Elixir • '+name]
  nt=m.node_tree
  b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
  co=next(n for n in nt.nodes if n.type=='TEX_COORD')
  sep=nt.nodes.new('ShaderNodeSeparateXYZ')
  sep.location=(-1070,-400)
  ramp=nt.nodes.new('ShaderNodeValToRGB')
  ramp.location=(-720,-400)
  cr=ramp.color_ramp
  cr.elements[0].color=srgb(colors[0])
  cr.elements[1].color=srgb(colors[-1])
  cr.elements.new(.40).color=srgb(colors[1])
  cr.elements.new(.77).color=srgb(colors[2])
  nt.links.new(co.outputs['Generated'],sep.inputs[0])
  nt.links.new(sep.outputs[1],ramp.inputs[0])
  nt.links.new(ramp.outputs[0],b.inputs['Base Color'])
  nt.links.new(ramp.outputs[0],b.inputs['Emission Color'])
  b.inputs['Emission Strength'].default_value=.27
  b.inputs['Coat Weight'].default_value=.18
  b.inputs['Specular IOR Level'].default_value=.18
  col.all_objects[name+'.003'].scale*=.89
  col.all_objects[name+' • brilho'].scale*=.72
  col.all_objects[name+' • nível'].scale.y*=.66
  col.all_objects[name+'.006'].scale*=.7
inners()
sc.frame_set(31)
detail=bpy.data.objects.new('CAM_Detalhe • frascos',cam.data.copy())
detail.data.animation_data_clear()
bpy.data.collections['CAMERAS'].objects.link(detail)
detail.data.lens=90
detail.data.dof.aperture_fstop=4
detail.data.sensor_fit='HORIZONTAL'
detail.parent=rot
detail.location=(-.001,.77,2.6)
detail.data.dof.focus_distance=2.6
sc.frame_set(61)
sc.eevee.taa_render_samples=32
sc.render.filepath='//quadros/vila_'
sc['Guia do herói']='Use CAM_Heroi e percorra 1, 31, 61, 91 e 121. O objeto FRENTE • câmera orienta as peças. Para mudar de câmera, troque o alvo da restrição Copiar rotação. Para mudar de posição, mova POSIÇÃO • solo.'
sc['Guia dos materiais']='O close usa CAM_Detalhe • frascos no quadro 31 em 1440 × 900. A sonda capta as fachadas e o céu. Os materiais de vidro usam Fresnel e transmissão.'
print('detalhe',detail.location,sc.camera.name)
saveas('Heroi_na_Vila_v02')
