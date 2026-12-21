group('15 • Bordas e sopé')
bush=model('shrub_02','shrub_02_a_LOD1')
for i in range(102):
 x,y=random.choice([(-15,11),(-10,-20),(21,7),(0,25),(-10,-42),(13,-40),(-30,0),(34,-12)])
 x+=U(-6,6);y+=U(-4,4)
 if abs(x-path(y))<2.2 or abs(y-stream(x))<2.6 or abs(x+6)<1.6:continue
 place(bush,x,y,U(.55,1.7),'Arbusto',terrain(x,y)-.09)
for i in range(76):
 a=U(0,tau);x=15+cos(a)*U(3.4,4.5);y=-3+sin(a)*U(3.3,4)
 for j in range(3):place(fl,x+U(-.4,.4),y+U(-.4,.4),U(.22,.46),'Flor')
for i in range(42):
 z=U(1,50);a=random.choice([-.55,1.5,2.85,4])+.11*sin(z*1.35)
 for j in range(5):
  x,y,_=polar(a+U(-.1,.1),2.72,z);o=place(leaf,x,y,U(.3,.56),'Trepadeira',z+j*.102);o.rotation_euler=(1.32,0,a)
def framecam(n,p,t,l):
 o=cams[n];o.location=p;o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler();o.data.lens=l
framecam('vista',(.5,-4.45,56.2),(1,-24,0),24)
framecam('varanda',(7,-12,57),(0,0,57),24)
framecam('despedida',(18,-.4,1.6),(6,-10,1),31)
framecam('mirante',(0,24,h(0,24)+2.6),(0,0,12),19)
for m,factor,col in [(grass,.78,'719835'),(dirt,.45,'DAAB6A')]:
 for n in m.node_tree.nodes:
  if n.type=='MIX_RGB':
   if n.blend_type=='MULTIPLY':n.inputs[0].default_value=factor
   else:n.inputs[0].default_value=.48;n.inputs[2].default_value=LR.hexcol(col)
for m in [blade,grass]:
 bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Emission Color'].default_value=LR.hexcol('80A537');bs.inputs['Emission Strength'].default_value=.26 if m==blade else .05
B.objects['G3D_lamina'].data.transform(Matrix.Diagonal((.88,.9,.78,1)))
group('16 • Luz de céu')
light=B.lights.new('Preenchimento do vale','SUN');light.energy=.86;light.angle=1.2;light.color=(.79,.875,1);light.use_shadow=False
o=obj('Luz difusa',light,(0,-10,32));o.rotation_euler=(.95,0,.26)
group('17 • Nuvens baixas')
cloud=B.materials.new('Névoa móvel');cloud.use_nodes=True;nt=cloud.node_tree;new=nt.nodes.new;link=nt.links.new
outn=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');nt.links.remove(outn.inputs[0].links[0])
vol=new('ShaderNodeVolumeScatter');link(vol.outputs[0],outn.inputs['Volume'])
tc=new('ShaderNodeTexCoord');noise=new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=4;link(tc.outputs['Generated'],noise.inputs[0])
dist=new('ShaderNodeVectorMath');dist.operation='DISTANCE';dist.inputs[1].default_value=(.5,.5,.5);link(tc.outputs['Generated'],dist.inputs[0])
sub=new('ShaderNodeMath');sub.operation='SUBTRACT';sub.use_clamp=True;link(noise.outputs[0],sub.inputs[0]);link(dist.outputs[1],sub.inputs[1])
power=new('ShaderNodeMath');power.operation='POWER';power.inputs[1].default_value=3;link(sub.outputs[0],power.inputs[0]);link(power.outputs[0],vol.inputs['Density'])
for i,(x,y,z) in enumerate([(-12,6,49),(13,9,53),(4,16,48),(-11,-9,46)]):
 o=box('Nuvem',(x,y,z),21,9,3.8,cloud,0);o.display_type='WIRE';o.driver_add('location',0).driver.expression=f'{x}+frame*.003'
S.view_settings.exposure=1.06
save(4)
