import bpy,math
from math import sin,cos,exp,pi
D=bpy.data;c=D.collections['04 • Quarto da varanda']
for name in ['Linho framboesa','Linho amora','Linho urze']:
 m=D.materials[name]
 for n in m.node_tree.nodes:
  if n.type=='VECT_MATH':n.inputs['Scale'].default_value=.38
  if n.type=='VALTORGB':
   a,b=n.color_ramp.elements;a.position=.21;b.position=.57
  if n.type=='BUMP':n.inputs['Strength'].default_value=.78;n.inputs['Distance'].default_value=.012
for i,o in enumerate([a for a in c.objects if a.name.startswith('Cortina de linho')]):
 for key in o.data.shape_keys.key_blocks:
  for j,p in enumerate(key.data):
   u=(j%129)/128;t=(j//129)/74;v=(t-.64)
   p.co.y+=sin(t*pi)*v*.13*sin(18*u+5*t+i)+.095*t*v*sin(9*u+i)
   p.co.x+=.16*t*v*sin(6*u+4*t+i)+.055*v*sin(t*pi*2+i)
   p.co.z+=.044*t*sin(10*u+2*i)*v
for i,j in [(-.53,.34),(0,.34),(.53,.34),(-.27,-.32),(.27,-.32)]:
 x=.53+.364*i;z=.683+.325*(j+.1*(1-i*i))
 y=-.16+.105*(-.76+.16*j-.28*i*i)
 bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=10,location=(x,y-.013,z))
 o=bpy.context.object;o.name='Botão forrado';o.scale=(.019,.017,.019)
 for a in list(o.users_collection):a.objects.unlink(o)
 c.objects.link(o);o.data.materials.append(D.materials['Linho amora'])
 for f in o.data.polygons:f.use_smooth=True
for o in c.objects:
 if o.name.startswith('Argola'):
  o.data.bevel_depth=.009
bpy.context.scene.name='Colina da Torre • v12'
print(len(c.objects))
