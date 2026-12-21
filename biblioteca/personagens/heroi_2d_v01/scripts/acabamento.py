for o in sc.objects:
 if o.type=='CURVE' and o.data.dimensions=='2D':o.data.fill_mode='FRONT'
for m in list(mats.values()):
 for n in m.node_tree.nodes:
  if n.type=='MATH' and n.operation=='MULTIPLY_ADD':
   value=n.inputs[1].default_value
   if m==back.data.materials[0]:value=.085 if value>.45 else .195
   elif m.name.startswith(('fdf9f6','f9f3ee','eedfd9','c4b6b1','ffffff')):value=.052 if value>.45 else .09
   elif value>.45:value=.37
   n.inputs[1].default_value=value
   n.inputs[2].default_value=1-.5*value
for o in studio.objects:
 if o.name.startswith(('Sombra','Contato')):
  nt=o.data.materials[0].node_tree
  dist=next(n for n in nt.nodes if n.type=='VECT_MATH')
  tc=next(n for n in nt.nodes if n.type=='TEX_COORD')
  tc.location.x-=210
  flat=nt.nodes.new('ShaderNodeVectorMath')
  flat.operation='MULTIPLY'
  flat.location=-820,50
  flat.inputs[1].default_value=(1,1,0)
  nt.links.new(tc.outputs['Generated'],flat.inputs[0])
  nt.links.new(flat.outputs[0],dist.inputs[0])
  o.location.z-=.008
  o.hide_set(True)
for o in sc.objects:
 if o.name.startswith('Pé.'):
  bpy.context.view_layer.update()
  o.location.z-=min((o.matrix_world@Vector(p)).z for p in o.bound_box)
group(esc,'mao.E',.265)
P('Disco • claridade',glow,'M418 341 Q430 331 431 325 L435 329 L429 338 L427 336 L424 341')
P('Disco • claridade curta',glow,'M401 359 L404 353 L408 352 L406 356')
group(aco,'torax',.181)
P('Polimento',glow,'M321 297 Q329 294 334 287 L337 289 L334 293 L329 294 L332 294 L326 297')
group(elmo,'cabeca',.453)
P('Calota • desgaste',glow,'M309 105 Q315 98 318 99 L316 102 L313 103 L311 107')
P('Calota • desgaste fino',glow,'M323 115 L326 109 L329 108 L328 112')
bpy.context.view_layer.update()
print([(o.name,round(min((o.matrix_world@Vector(p)).z for p in o.bound_box),5)) for o,b in parts if b.startswith('pe.')])
