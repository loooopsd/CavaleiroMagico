import bpy,sys,os
sys.path.insert(0,os.path.dirname(__file__))
import vista_vila
def selecionar(nome,modo=None,amostras=32):
 s=bpy.context.scene
 s.view_layers[0].use_pass_mist=True
 cam=vista_vila.selecionar(nome,modo,amostras)
 mist=s.world.mist_settings;mist.start=78;mist.depth=78;mist.falloff='LINEAR'
 g=s.compositing_node_group;n=g.nodes.new;l=g.links.new
 rl=next(a for a in g.nodes if a.type=='R_LAYERS')
 src=rl.outputs['Image'];targets=[a.to_socket for a in src.links]
 mask=rl.outputs['Mist']
 def mix(a,b,mode,fac=None):
  q=n('ShaderNodeMix');q.data_type='RGBA';q.blend_type=mode
  get=lambda key:next(i for i in q.inputs if i.identifier==key)
  l(a,get('A_Color'));l(b,get('B_Color'))
  if fac is None:get('Factor_Float').default_value=1
  else:l(fac,get('Factor_Float'))
  return next(i for i in q.outputs if i.type=='RGBA')
 def blur(a):
  q=n('CompositorNodeBlur');q.inputs['Type'].default_value='Gaussian'
  size=s.render.resolution_x*s.render.resolution_percentage*.00038
  q.inputs['Size'].default_value=(size,size);l(a,q.inputs[0]);return q.outputs[0]
 distant=mix(blur(mix(src,mask,'MULTIPLY')),blur(mask),'DIVIDE')
 out=mix(src,distant,'MIX',mask)
 for t in targets:l(out,t)
 return cam
