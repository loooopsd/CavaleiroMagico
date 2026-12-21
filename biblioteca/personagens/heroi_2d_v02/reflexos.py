studio=bpy.data.collections.new('Luz da praça')
sc.collection.children.link(studio)
def put(n,data,pos):
 o=bpy.data.objects.new(n,data)
 studio.objects.link(o)
 o.location=pos
 return o
probe=put('Reflexo • fachadas',bpy.data.lightprobes.new('Praça','SPHERE'),pivot.location+Vector((0,0,1.23)))
probe.data.influence_distance=3.25
probe.data.clip_start=.45
probe.data.visibility_collection=col
probe.data.invert_visibility_collection=True
if hasattr(probe.data,'clip_end'):probe.data.clip_end=150
light=put('Rebatimento • pedra',bpy.data.lights.new('Pedra clara','AREA'),pivot.location+Vector((.7,2.6,2.9)))
light.data.energy=235
light.data.shape='DISK'
light.data.size=4.2
light.data.use_shadow=False
light.data.color=(1,.794,.607)
light.data.specular_factor=.23
light.data.use_custom_distance=True
light.data.cutoff_distance=5.7
light.rotation_euler=(pivot.location+Vector((0,0,.9))-light.location).to_track_quat('-Z','Y').to_euler()
for cname in ['FIG_Capa','FIG_Túnica','ACC_Cinto e poções']:
 for o in bpy.data.collections[cname].objects:
  if o.type!='CURVE' or 'tinta' in o.name:continue
  m=o.data.materials[0]
  for n in m.node_tree.nodes:
   if n.type=='MIX_SHADER':
    n.inputs[0].default_value=.27 if cname=='FIG_Capa' else .18
def contact():
 floor=sc.objects['PRACA_chao']
 m=floor.data.materials[0].copy()
 m.name='Praça • contato com a pedra'
 floor.data.materials[0]=m
 nt=m.node_tree
 link=nt.links.new
 b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 def add(kind,x,y):
  n=nt.nodes.new('ShaderNode'+kind);n.location=x,y
  return n
 color=b.inputs[0].links[0].from_socket
 for i,k in enumerate([-.173,.173]):
  obj=put('Contato • pé '+str(i+1),None,(k,0,0))
  obj.empty_display_size=.06
  obj.parent=rot
  y=-1950-400*i
  tc=add('TexCoord',-680,y);tc.object=obj
  scale=add('VectorMath',-450,y);scale.operation='MULTIPLY'
  scale.inputs[1].default_value=(5.9,10.4,10.4)
  link(tc.outputs['Object'],scale.inputs[0])
  l=add('VectorMath',-244,y);l.operation='LENGTH'
  link(scale.outputs[0],l.inputs[0])
  ramp=add('ValToRGB',-35,y)
  cr=ramp.color_ramp
  cr.elements[0].color=(.09,.061,.04,1)
  cr.elements.new(.37).color=(.48,.45,.42,1)
  cr.interpolation='EASE'
  link(l.outputs[1],ramp.inputs[0])
  mx=add('VectorMath',490+i*250,y)
  mx.operation='MULTIPLY';link(color,mx.inputs[0]);link(ramp.outputs[0],mx.inputs[1])
  color=mx.outputs[0]
 link(color,b.inputs[0])
contact()
for m in bpy.data.materials:
 if m.name.startswith('Aço • '):
  b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
  b.inputs['Metallic'].default_value=.875
  for n in m.node_tree.nodes:
   if n.type=='MATH' and n.operation=='MULTIPLY_ADD' and n.inputs[1].default_value==.25:
    n.inputs[2].default_value+=.033
for name in ['Rubi','Safira','Esmeralda']:
 for part in [' • brilho',' • ponto','.006']:
  o=col.all_objects[name+part]
  m=o.data.materials[0].copy()
  m.name='Reflexo do vidro • '+name
  o.data.materials[0]=m
  for n in m.node_tree.nodes:
   if n.type=='MIX_SHADER':n.inputs[0].default_value=.93
   if n.type=='EMISSION':n.inputs['Strength'].default_value=1.4
sc.frame_set(61)
print('probe',probe.data.type,probe.data.influence_distance)
saveas('Vila_luz')
