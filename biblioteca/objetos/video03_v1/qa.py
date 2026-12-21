import bpy as b,os
s=b.data.scenes['Video03 | Acervo']
print('CENAS',list(b.data.scenes.keys()))
print('FALTAS',[i.filepath for i in b.data.images if i.source=='FILE' and not i.packed_file and not os.path.isfile(b.path.abspath(i.filepath))][:8])
print('IMAGENS',len(b.data.images))
print('RIGS',sum(o.type=='ARMATURE' for o in s.objects),'ESPETOS',sum(o.name.startswith('Espeto') for o in s.objects),'DARDOS',sum(o.name.startswith('Dardo_') for o in s.objects))
for q in list(s.collection.children)[5:]:
 for u in q.objects:
  if u.type in ['MESH','CURVE']:
   for ma in u.data.materials:
    if not any(n.type in ['TEX_NOISE','TEX_IMAGE'] for n in ma.node_tree.nodes):print('SEM',u.name)
print('ATIVA',b.context.scene.name,b.context.view_layer.name,len(b.context.visible_objects))
for vl in s.view_layers:print(vl.name,len(vl.objects))
print('FIM')
