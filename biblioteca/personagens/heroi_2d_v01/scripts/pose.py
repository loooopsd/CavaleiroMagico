# Sombra de contato impressa no mesmo material do papel, sem ruído de transparência.
nt=back.data.materials[0].node_tree
em=next(n for n in nt.nodes if n.type=='EMISSION')
source=em.inputs[0].links[0].from_socket
tc=next(n for n in nt.nodes if n.type=='TEX_COORD')
def node(kind,x,y):
 n=nt.nodes.new('ShaderNode'+kind)
 n.location=x,y
 return n
link=nt.links.new
for j,(x,y,rx,ry,alpha) in enumerate([(351,535,117,11,.19),(309,535,32,4,.33),(394,535,32,4,.33)]):
 base_y=-820-j*220
 sub=node('VectorMath',-900,base_y)
 sub.operation='SUBTRACT'
 sub.inputs[1].default_value=((x-325)*S,(296-y)*S,0)
 link(tc.outputs['Object'],sub.inputs[0])
 mul=node('VectorMath',-680,base_y)
 mul.operation='MULTIPLY'
 mul.inputs[1].default_value=(1/(S*rx),1/(S*ry),0)
 link(sub.outputs[0],mul.inputs[0])
 length=node('VectorMath',-455,base_y)
 length.operation='LENGTH'
 link(mul.outputs[0],length.inputs[0])
 ramp=node('ValToRGB',-235,base_y)
 ramp.color_ramp.elements[0].color=(alpha,alpha,alpha,1)
 ramp.color_ramp.elements[1].color=(0,0,0,1)
 ramp.color_ramp.interpolation='EASE'
 link(length.outputs[1],ramp.inputs[0])
 mix=node('MixRGB',240*j+240,-160)
 link(ramp.outputs[0],mix.inputs[0])
 link(source,mix.inputs[1])
 mix.inputs[2].default_value=rgb('4f3028')
 source=mix.outputs[0]
link(source,em.inputs[0])
em.location.x=1050
next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL').location.x=1260
for o in list(studio.objects):
 if o.name.startswith(('Sombra','Contato')):bpy.data.objects.remove(o,do_unlink=True)
group(capa,'torax',-.045)
P('Ombreira • forro','351415','M382 264 L405 274 L406 292 L394 280')
P('Ombreira • pescoço','43191c','M365 251 L383 249 L392 254 L379 262')
rig=obj('HEROI • Controles',bpy.data.armatures.new('Esqueleto 2D'),root)
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
rig.data.display_type='STICK'
rig.show_in_front=True
bones=[
 ('raiz',(350,536),(350,496),None),
 ('quadril',(350,400),(350,361),'raiz'),
 ('torax',(350,361),(350,255),'quadril'),
 ('cabeca',(350,251),(350,139),'torax'),
 ('capa',(350,261),(350,447),'torax')]
for side,arm,leg in [('D',[(297,275),(272,315),(225,341),(209,345)],[(319,401),(316.5,464),(320,520),(293,535)]),('E',[(395,275),(425,317),(431,367),(448,365)],[(382,401),(384,464),(382,520),(407,535)])]:
 for ns,pt,parent in [(['braco','antebraco','mao'],arm,'torax'),(['coxa','canela','pe'],leg,'quadril')]:
  for j,n in enumerate(ns):
   name=n+'.'+side
   bones.append((name,pt[j],pt[j+1],parent))
   parent=name
bpy.ops.object.mode_set(mode='EDIT')
for name,a,b,parent in bones:
 bone=rig.data.edit_bones.new(name)
 bone.head=xyz(*a)
 bone.tail=xyz(*b)
 bone.align_roll(Vector((0,-1,0)))
 if parent:bone.parent=rig.data.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')
for pb in rig.pose.bones:
 pb.rotation_mode='XYZ'
 pb.lock_rotation=(True,True,False)
 pb.lock_location=(False,False,True)
bpy.context.view_layer.update()
orig={o:o.matrix_world.copy() for o,b in parts}
for o,b in parts:
 o.parent=rig
 o.parent_type='BONE'
 o.parent_bone=b
bpy.context.view_layer.update()
for o,b in parts:o.matrix_world=orig[o]
bpy.context.view_layer.update()
print('Deslocamento máximo',max((o.matrix_world.translation-orig[o].translation).length for o,b in parts))
for prop in ['Piscar','Sorrir','Surpresa','Olhar X','Olhar Y']:
 rig[prop]=0.
 lo=-1 if prop.startswith('Olhar') else 0
 rig.id_properties_ui(prop).update(min=lo,max=1,default=0.)
def driver(f,prop,expr='v'):
 d=f.driver
 v=d.variables.new()
 v.name='v'
 v.type='SINGLE_PROP'
 v.targets[0].id=rig
 v.targets[0].data_path='["'+prop+'"]'
 d.expression=expr
for o in face.objects:
 for k in o.data.shape_keys.key_blocks[1:]:
  driver(k.driver_add('value'),k.name)
 if o.name.startswith('Olho'):
  for i,prop,amount in [(0,'Olhar X',.026),(1,'Olhar Y',.015)]:
   driver(o.driver_add('location',i),prop,f'{o.location[i]}+v*{amount}')
def set_expressao(piscar=0,sorrir=0,surpresa=0,x=0,y=0):
 for k,v in zip(['Piscar','Sorrir','Surpresa','Olhar X','Olhar Y'],[piscar,sorrir,surpresa,x,y]):
  rig[k]=float(v)
 rig.update_tag()
 bpy.context.view_layer.update()
set_expressao()
print([(o.name,[round(k.value,3) for k in o.data.shape_keys.key_blocks]) for o in face.objects])
