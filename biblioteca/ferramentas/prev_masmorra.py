import bpy,sys,time,json
from pathlib import Path
D=Path(bpy.data.filepath).parent
sc=bpy.context.scene
arg=sys.argv[sys.argv.index('--')+1:]
dir=D/'previews'/arg[0];dir.mkdir(exist_ok=True,parents=True)
sc.render.resolution_percentage=int(arg[1]);sc.eevee.taa_render_samples=int(arg[2])
sc.render.image_settings.file_format='PNG';sc.render.use_overwrite=False
for name in arg[3:]:
 cam=sc.objects['CAM_'+name];sc.camera=cam;sc.view_settings.exposure=cam['ev'];sc.view_settings.gamma=cam['gamma'];sc.compositing_node_group.nodes['Cor por vista'].inputs['Saturation'].default_value=cam['sat']
 if arg[0].startswith('final'):sc.render.resolution_percentage=100 if name.startswith('v3_') else 45
 path=dir/(cam.name+'.png')
 if path.exists():continue
 sc.render.filepath=str(path);start=time.monotonic()
 bpy.ops.render.render(write_still=True)
 sec=time.monotonic()-start
 with (dir/'tempos.txt').open('a') as f:f.write(f'{name} {sec:.2f}\n')
 print(name,sec,flush=True)


