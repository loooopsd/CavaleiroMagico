import bpy,json,os,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from math import hypot
O=bpy.context.scene.objects
out=os.path.dirname(bpy.data.filepath)+'/'
terrain=BVHTree.FromObject(O['Colina'],bpy.context.evaluated_depsgraph_get())
def ground(x,y):return terrain.ray_cast((x,y,100),(0,0,-1))[0].z
def foot(o):return min((o.matrix_world@Vector(c)).z for c in o.bound_box)
errors=[]
counts={}
for o in O:
 n=o.name.split('.')[0]
 if n in ['Árvore','Pedra','Pedra aparelhada','Flor','Passagem'] or o.type=='CAMERA':
  x,y,z=o.location
  dz=(z if o.type=='CAMERA' else foot(o))-ground(x,y)
  if n=='Pedra aparelhada' and dz>.09:
   supports=[b for b in O if b.name.startswith(n) and (b.location.xy-o.location.xy).length<.42 and b.location.z<z]
   if supports:dz=foot(o)-max(b.location.z+.149 for b in supports)
  counts[n]=counts.get(n,0)+1
  if (dz<=0 if o.type=='CAMERA' else dz>.09 or dz< -1.2):errors.append([o.name,round(dz,3)])
 if n in ['Árvore','Arbusto','Pedra aparelhada'] and min(hypot(v.co.x-o.location.x,v.co.y-o.location.y) for v in O['Caminho do vale'].data.vertices)<.5:errors.append([o.name,'trilha'])
d=O['Caminho do vale'].data
gaps=[v.co.z-ground(v.co.x,v.co.y) for v in d.vertices]
r={'contagens':counts,'erros':errors,'trilha_min_max':[min(gaps),max(gaps)]}
print(str(r)[:800]);json.dump(r,open(out+'contatos.json','w'),ensure_ascii=False,indent=2)


