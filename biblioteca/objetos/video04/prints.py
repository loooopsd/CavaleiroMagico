from pathlib import Path
import bpy,sys,time
pasta=Path('D:/medieval/biblioteca/objetos/video04')
colina=pasta.parents[1]/'cenarios/colina_torre'
sys.path.insert(0,str(colina))
from vista_vila import selecionar
s=bpy.context.scene
estudio='Biblioteca' in s.name
versao=Path(bpy.data.filepath).stem.split('_')[-1]
destino=(pasta/'prints' if estudio else colina/('previews_'+versao))
destino.mkdir(exist_ok=True)
for nome in sys.argv[sys.argv.index('--')+1:]:
    if estudio:
        s.camera=s.objects['CAM_'+nome]
    else:
        selecionar(nome,amostras=48)
        s.render.resolution_percentage=100 if nome in ['colina','leito','riacho','cha','manta','cantaria','varanda','entrada','lama'] else 50
    s.render.filepath=str(destino/(nome+'.png'))
    t=time.monotonic()
    bpy.ops.render.render(write_still=True)
    print(nome,round(time.monotonic()-t,2),flush=True)
