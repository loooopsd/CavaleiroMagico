room.name='Video03 | Salao mimico'
group('Poeira',0,29)
dust=tex(mat('Po_glacial','D2E3E4'))
for i in range(28):
 f=random.uniform(.038,.21)
 ball('Nuvem',(random.uniform(-1.1,1.1),random.uniform(-.18,.18),f+random.uniform(0,.15)),(f*1.35,f,f),dust,2,.14)
c.instance_offset=r.location
for vl in s.view_layers:vl.layer_collection.children[c.name].exclude=vl.name!='Pedra e gelo'
for u in s.collection.children['Tesouro_vivo'].objects:
 if u.name.startswith('CTRL_Guela'):
  u['abertura']=1.0
  u.id_properties_ui('abertura').update(min=0,max=1)
  for i in range(3):
   driver=u.driver_add('scale',i).driver
   v=driver.variables.new();v.name='boca';v.targets[0].id=u;v.targets[0].data_path='["abertura"]';driver.expression='boca'
for u in s.collection.children['Bau_texturizado'].objects:
 if u.name.startswith('Presa.') and u.data.materials[0]==gold:print('ouro',u.name)
path=D/'video03_assets_v02.blend'
b.context.view_layer.update()
b.data.libraries.write(str(path),{s,room},fake_user=True,compress=True)
print(path.stat().st_size)
