# Fazer o contorno do terreiro penetrar no solo e fechar a fresta junto à trilha.
for n in ['Terreiro','Margem de barro','Poça']:
 o=B.objects[n];md=o.modifiers.new('Borda','SOLIDIFY');md.thickness=.04
for o in S.objects:
 if o.name=='Caminho do vale':
  md=o.modifiers.new('Borda','SOLIDIFY');md.thickness=.03
# Reforçar a gradação de distância sem agredir o primeiro plano.
for m in [grass]:
 for n in m.node_tree.nodes:
  if n.type=='MAP_RANGE':
   for sock,val in [('From Min',64),('From Max',480)]:
    s=n.inputs[sock]
    if s.is_linked:m.node_tree.links.remove(s.links[0])
    s.default_value=val
S.view_settings.exposure=.86;S.view_settings.gamma=.91
light.energy=.52
LR.apontar_sol(cam,-60)
S.name='Colina da Torre • v05'
save(5)
