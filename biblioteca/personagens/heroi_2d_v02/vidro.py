def cristal():
 m,b=base('Vidro • cristal','c0eaff')
 m.surface_render_method='BLENDED'
 m.use_transparency_overlap=False
 m.use_transparent_shadow=True
 b.inputs['Roughness'].default_value=.075
 b.inputs['IOR'].default_value=1.47
 b.inputs['Transmission Weight'].default_value=.84
 b.inputs['Coat Weight'].default_value=.45
 b.inputs['Coat Roughness'].default_value=.048
 normal,co=norm(.95,.74,.5,.375)
 link(normal,b.inputs['Normal'])
 link(normal,b.inputs['Coat Normal'])
 fres=node('Fresnel',380,-160)
 fres.inputs[0].default_value=1.47
 link(normal,fres.inputs['Normal'])
 f=node('Math',625,-280)
 f.operation='MULTIPLY_ADD'
 f.inputs[1].default_value=1.5
 f.inputs[2].default_value=.17
 link(fres.outputs[0],f.inputs[0])
 link(f.outputs[0],b.inputs['Alpha'])
 return m
glass=cristal()
for name,h in [('Rubi','ef1932'),('Safira','0c77ed'),('Esmeralda','73db28')]:
 o=sc.objects[name]
 ob=grid(o,glass,.95,.74,.5,.375,.0018,60)
 ob.location.z+=.022
 ob.name='Cristal • '+name
 o.hide_viewport=False
 o.hide_render=False
 o.hide_set(False)
 m,b=base('Elixir • '+name,h)
 b.inputs['Roughness'].default_value=.13
 b.inputs['IOR'].default_value=1.36
 b.inputs['Coat Weight'].default_value=.52
 b.inputs['Coat Roughness'].default_value=.09
 b.inputs['Emission Color'].default_value=rgb(h)
 b.inputs['Emission Strength'].default_value=.23
 normal,_=norm(.91,.54,.5,.73)
 link(normal,b.inputs['Normal'])
 link(normal,b.inputs['Coat Normal'])
 setmat(sc.objects[name+'.001'],m)
 setmat(sc.objects[name+'.005'],glass)
bpy.context.view_layer.update()
sc.camera.name='CAM_Heroi'
sc.camera.data.name='Ótica • Herói'
sc.render.filepath='//estudo.png'
sc.render.resolution_percentage=100
sc.render.fps=30
sc['Controles']='POSIÇÃO • solo move o herói. FRENTE • câmera copia a orientação da câmera do plano. HEROI • Controles permite alterar pose e expressões.'
print([(o.name,tuple(round(x,4) for x in o.matrix_world.translation)) for o in col.all_objects if o.type=='MESH'])
print('total',len(col.all_objects))
assert not (out/'Heroi_2D_v02.blend').exists()
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Heroi_2D_v02.blend'),relative_remap=False)
