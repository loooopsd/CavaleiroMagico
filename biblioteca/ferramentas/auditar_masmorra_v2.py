import bpy,json,math,collections
from pathlib import Path
D=Path(__file__).resolve().parents[1]/'cenarios'/'masmorra';V=D/'v2'
def estado():
 s=bpy.context.scene
 return {o.name:[list(o.location),list(o.rotation_euler),list(o.scale),o.instance_collection.name if o.instance_collection else '',o.parent.name if o.parent else '',len(o.data.vertices) if o.type=='MESH' else 0] for o in [*s.objects,*s.collection.children['KIT'].all_objects]}
def diff(fix=False):
 ref=json.loads((V/'original.json').read_text());now=estado();di={}
 for k,vals in ref.items():
  if k not in now:di[k]='ausente';continue
  o=bpy.data.objects[k];v=now[k]
  if v[3:]!=vals[3:]:di[k]=[v,vals]
  for i,prop in enumerate(['location','rotation_euler','scale']):
   if max(abs(a-b) for a,b in zip(v[i],vals[i]))>.0001:
    di[k]=[v,vals]
    if fix:setattr(o,prop,vals[i])
 print(len(di),collections.Counter((k.split('.')[0] for k in di)).most_common(8),list(set(now)-set(ref))[:6])
 if not fix:(V/'alteracoes.json').write_text(json.dumps(di,indent=1))
if __name__=='__main__':(V/'original.json').write_text(json.dumps(estado()))
