roof=next(u for u in hall.objects if 'cobertura' in u.name).copy()
roof.data=roof.data.copy();room.collection.objects.link(roof);roof.name='Cobertura destacavel';roof.location=(0,0,0)
bm=bmesh.new();bm.from_mesh(roof.data);bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z<=15],context='VERTS');bm.to_mesh(roof.data);bm.free()
roof.hide_set(True)
b.context.window.scene=s
for q in list(s.collection.children)[5:]:
 for u in q.objects:
  if u.type in ['MESH','CURVE']:
   for ma in u.data.materials:
    if ma and not any(v.type in ['TEX_NOISE','TEX_IMAGE'] for v in ma.node_tree.nodes):print('sem',ma.name)
for q in list(s.collection.children)[1:5]:
 for u in q.objects:
  if u.type=='MESH' and u.data.shape_keys:
   u.data.shape_keys.name=q.name+'_'+u.name
for name,lo,hi in [('Acessorios',5,12),('Armadilhas',13,21),('Pedra e gelo',22,25),('Bau',26,26),('Tesouro',27,27)]:
 vl=s.view_layers.new(name)
 for i,q in enumerate(s.collection.children):vl.layer_collection.children[q.name].exclude=not lo<=i<=hi
s.view_layers[0].name='Quarteto'
view(0,0,1,4.24,(0,1,0),'equipados')
path=D/'video03_assets_v01.blend'
b.data.libraries.write(str(path),{s,room},fake_user=True,compress=True)
print(path.stat().st_size)
