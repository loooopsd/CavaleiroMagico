import bpy,math
from math import pi,tau,sin,cos,exp,sqrt
D=bpy.data;c=D.collections['04 • Quarto da varanda']
def tecido(n,col):
 m=D.materials.new(n);m.use_nodes=True;t=m.node_tree;N=t.nodes.new;L=t.links.new
 bs=next(a for a in t.nodes if a.type=='BSDF_PRINCIPLED')
 bs.inputs['Sheen Weight'].default_value=.27
 vec=N('ShaderNodeVectorMath');vec.operation='SCALE';vec.inputs['Scale'].default_value=1.85
 L(N('ShaderNodeTexCoord').outputs['Object'],vec.inputs[0])
 def tex(kind):
  a=N('ShaderNodeTexImage');a.image=D.images['rough_linen_'+kind+'_1k.jpg'];a.projection='BOX';a.projection_blend=.28;L(vec.outputs[0],a.inputs[0]);return a.outputs[0]
 ramp=N('ShaderNodeValToRGB');L(tex('diff'),ramp.inputs[0])
 for e,f,v in zip(ramp.color_ramp.elements,[.28,1.6],[.025,.61]):e.position=v;e.color=(*[i*f for i in col],1)
 L(ramp.outputs[0],bs.inputs[0]);L(tex('rough'),bs.inputs['Roughness'])
 b=N('ShaderNodeBump');b.inputs['Strength'].default_value=.57;b.inputs['Distance'].default_value=.004;L(tex('disp'),b.inputs['Height']);L(b.outputs[0],bs.inputs['Normal'])
 return m
rose=tecido('Linho framboesa',(.54,.116,.15));plum=tecido('Linho amora',(.24,.046,.097));lilac=tecido('Linho urze',(.39,.21,.45));gold=D.materials['04 • Ouro gravado'];wood=D.materials['Carvalho']
def fio(n,p,r,m,loop=False):
 d=D.curves.new(n,'CURVE');d.dimensions='3D';d.bevel_depth=r;d.bevel_resolution=3;d.use_fill_caps=True
 a=d.splines.new('POLY');a.points.add(len(p)-1)
 for v,x in zip(a.points,p):v.co=(*x,1)
 a.use_cyclic_u=loop;o=D.objects.new(n,d);c.objects.link(o);d.materials.append(m);return o
def grid(n,U,V,fn,m):
 me=D.meshes.new(n);o=D.objects.new(n,me);c.objects.link(o)
 me.from_pydata([fn(i/U,j/V) for j in range(V+1) for i in range(U+1)],[],[(a,a+1,a+U+2,a+U+1) for j in range(V) for i in range(U) for a in [j*(U+1)+i]])
 me.materials.append(m);me.update()
 for p in me.polygons:p.use_smooth=True
 return o
def sp(x,p=.46):return math.copysign(abs(x)**p,x)
def pad(n,x,y,z,w,d,h,m,back=False):
 def pt(u,v):
  a=u*tau;b=(v-.5)*pi
  X=sp(cos(a))*sp(cos(b));Y=sp(sin(a))*sp(cos(b));Z=sp(sin(b))
  if back:
   Y+=.24*sum(exp(-36*((X-i)**2+(Z-j)**2)) for i,j in [(-.53,.34),(0,.34),(.53,.34),(-.27,-.32),(.27,-.32)])*max(0,-Y)
   Y+=.16*Z-.28*X*X;Z+=.1*(1-X*X)
  return x+w*X,y+d*Y,z+h*Z
 o=grid(n,144,64,pt,m)
 if back:
  fio('Vivo', [pt(.5+i/200,.5+.49*sin(i*pi/100)) for i in range(201)],.004,plum)
 else:
  fio('Vivo',[pt(i/120,.58) for i in range(120)],.005,plum,True)
 return o
for o in list(c.objects):
 if o.name.startswith(('Assento','Espaldar','Braço da poltrona','Almofada','Cortina','Abraçadeira')):c.objects.unlink(o)
 elif o.name.startswith(('Colcha','Travesseiro','Colchão')):o.active_material=plum if 'Colcha' in o.name else lilac
pad('Base forrada',.53,-.46,.306,.371,.345,.072,plum)
pad('Assento com vivo',.53,-.49,.408,.321,.307,.082,rose)
pad('Espaldar capitonê',.53,-.16,.683,.364,.105,.325,rose,True)
for side in [-1,1]:
 x=.53+side*.335
 pad('Braço estofado',x,-.47,.53,.077,.302,.13,rose)
 fio('Travessa',[(x,-.72,.32),(x,-.72,.57),(x,-.24,.57)],.031,wood)
 for j in range(7):fio('Tacha',[(x,-.76,.47+j*.021),(x,-.781,.47+j*.021)],.006,gold)
 x=side*1.04
 fio('Suporte na aduela',[(x,2.52,2.62),(x,2.05,2.62),(x,1.91,2.76)],.024,gold)
 fio('Escora',[(x,2.49,2.31),(x,2.05,2.62)],.017,gold)
 fio('Varão',[(x-.42,1.91,2.76),(x+.42,1.91,2.76)],.018,wood)
 for i in range(7):
  cx=x+.62*(i/6-.5)
  fio('Argola',[(cx,1.91+.042*sin(j*tau/32),2.744+.059*cos(j*tau/32)) for j in range(32)],.007,gold,True)
 def pano(u,v):
  t=1-v;w=.205+.42*(abs(t-.64)/.64)**.85+.19*max(0,(t-.68)/.32)
  f=tau*(6*u+.17*sin(5*u+5*t)*sin(t*pi))
  return x+(u-.5)*w+side*.085*sin(t*pi),1.91+(.022+.061*abs(t-.64))*sin(f)-.084*sin(t*pi)**2,2.70-2.62*t-(.027+.04*t)*sin(6*pi*u)**2+.033*t*sin(tau*2*u)
 o=grid('Cortina de linho',128,74,pano,lilac)
 o.shape_key_add(name='Basis');key=o.shape_key_add(name='Brisa');key.value=0
 for p in key.data:
  a,b,z=p.co;v=(2.70-z)/2.62;p.co.y+=.11*sin(7*a+3*z)*v*(v-.64)*2;p.co.x+=.06*v*(v-.64)
 for frame,val in [(1,0),(41,.9),(89,.14),(121,.72),(168,0)]:
  key.value=val;key.keyframe_insert('value',frame=frame)
 for layer in o.data.shape_keys.animation_data.action.layers:
  for strip in layer.strips:
   for bag in strip.channelbags:
    for fc in bag.fcurves:fc.modifiers.new('CYCLES')
 mod=o.modifiers.new('Bainha','SOLIDIFY');mod.thickness=.003
 fio('Cordão',[(x+side*.077+.128*cos(j*tau/48),1.85+.096*sin(j*tau/48),1.013+.025*sin(j*tau/48)) for j in range(48)],.014,gold,True)
 fio('Retentor',[(x,2.5,1.04),(x+side*.08,1.94,1.02)],.012,gold)
import sys
sys.path.insert(0,'D:/medieval/biblioteca/cenarios/colina_torre')
import vista_v10
vista_v10.selecionar('cha')
bpy.context.scene.name='Colina da Torre • v11'
print(len(c.objects))
