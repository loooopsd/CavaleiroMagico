import sys,bpy,os,json,time
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as proj
out=os.path.dirname(bpy.data.filepath)+'/'
sys.path.insert(0,'D:/medieval/biblioteca/ferramentas')
import luz_real as L
S=bpy.context.scene
L.DIR_PREV=out+'previews'
O=S.objects
q={'cameras':len([o for o in O if o.type=='CAMERA']),'erros':[]}
for im in bpy.data.images:
 if im.source=='FILE' and not im.packed_file and not os.path.isfile(bpy.path.abspath(im.filepath)):q['erros'].append(im.name)
for o in O:
 if o.type=='CAMERA' and o.location.xy.length<2.75 and o.location.z<54:q['erros'].append(o.name)
 if o.type=='MESH' and not o.hide_render and not o.data.materials and not o.name.startswith('GRAMA_'):q['erros'].append(o.name)
for z in [0,65]:
 v=proj(S,O['CAM_colina'],Vector((0,0,z)));q[str(z)]=list(v)
 if not 0<v.y<1:q['erros'].append('corte')
p=O['Peitoril 3'].location;v=p.xy.normalized()*4.18
q['desvio_impacto_m']=(v-Vector((3.55,-2.57))).length
if q['desvio_impacto_m']>1:q['erros'].append('lama')
print(q,flush=True);json.dump(q,open(out+'qa.json','w'))
if not q['erros']:
 for n in sys.argv[sys.argv.index('--')+1:]:
  modo='tarde' if n=='despedida' else 'dia'
  if modo=='tarde':L.preparar(modo,8)
  sys.path.insert(0,out)
  import vista_colina as vc
  S.view_settings.exposure=vc.expo.get(n,.82)
  S.view_settings.gamma=vc.gamma.get(n,1.)
  S.objects['Luz difusa'].data.energy=vc.fill.get(n,.86)
  print(n,L.vista(n,rel=(-60 if n in ['colina','aerea'] else 70),pct=50 if n=='colina' else 25,amostras=24 if n=='colina' else 10,modo=modo,otimizar=False),flush=True)
