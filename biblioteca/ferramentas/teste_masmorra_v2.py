import bpy,sys,time,json
from pathlib import Path
from mathutils import Vector
F=Path(__file__).parent;sys.path.insert(0,str(F));import vista_masmorra as vm
s=bpy.context.scene
V=F.parents[0]/'cenarios'/'masmorra'/'v2'
a=sys.argv[sys.argv.index('--')+1:];p=V/a[0];p.mkdir(exist_ok=True)
s.render.resolution_percentage=int(a[1]);s.eevee.taa_render_samples=int(a[2]);s.render.image_settings.file_format='PNG'
details={'tocha':('corredor_tochas',(1.2,.15,-5.27),(1.78,-1.28,-5.34),38),'vela':('refeitorio_goblin',(42.83,28.18,-6.9),(42.67,28.56,-7.05),43),'placa':('vestibulo',(-24.25,2.9,1.73),(-20,7.4,1.7),13),'agua':('cisterna',(71.52,70.7,-18.8),(74.9,67.87,-20.4),17),'canto':('vestibulo',(-21.8,4.28,1.64),(-17.28,7.02,1.35),18)}
for name in a[3:]:
 k,_,frame=name.partition('@');s.frame_set(int(frame or '1'))
 if k in details:
  key,eye,tgt,f=details[k];o=vm.selecionar(key);o.location=eye;o.rotation_euler=(Vector(tgt)-Vector(eye)).to_track_quat('-Z','Y').to_euler();o.data.lens=f
 else:o=vm.selecionar(k)
 s.render.filepath=str(p/(name+'.png'));start=time.time()
 bpy.ops.render.render(write_still=True)
 print('TEMPO',name,round(time.time()-start,2),flush=True)

