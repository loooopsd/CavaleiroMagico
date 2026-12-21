cam=cams['colina'];cam.location=(4,-54,10);cam.rotation_euler=(Vector((0,0,25))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=27
B.objects['G3D_lamina'].data.materials[0]=grass
B.objects['G3D_lamina'].data.transform(Matrix.Diagonal((.7,.7,.49,1)))
B.objects['GRAMA_colina'].hide_render=True
del B.objects['GRAMA_colina']['camera']
LR.apontar_sol(cam,-70)
S.view_settings.exposure=.59
save(2)
