import bpy,sys,time
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
prefix,pct,samples=args[:3]
sc=bpy.context.scene
sc.render.resolution_percentage=int(pct)
sc.eevee.taa_render_samples=int(samples)
sc.render.use_persistent_data=True
dir=Path(bpy.data.filepath).parent
main=sc.camera
for item in args[3:]:
 f=int(item) if item!='vidro' else 31
 sc.frame_set(f)
 if item=='vidro':
  sc.camera=sc.objects['CAM_Detalhe • frascos']
  sc.render.resolution_x=1440
  sc.render.resolution_y=900
 else:
  sc.camera=main
  sc.render.resolution_x=1080
  sc.render.resolution_y=1440
 dest=dir/(prefix+'_'+item+'.png')
 if dest.exists():continue
 sc.render.filepath=str(dest)
 t=time.monotonic()
 bpy.ops.render.render(write_still=True)
 print('MEDIDA',item,round(time.monotonic()-t,2),flush=True)
