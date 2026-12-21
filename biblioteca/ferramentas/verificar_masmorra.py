import bpy,sys,json
from pathlib import Path
F=Path(__file__).resolve().parent;sys.path.insert(0,str(F))
import qa_masmorra as qa
sc=bpy.context.scene;D=qa.D
print('CENA',sc.name,len(sc.objects),[x.name for x in bpy.data.scenes],flush=True)
assert sc.name=='Galerias da Coroa'
assert len(bpy.data.scenes)==1
assert len(sc.collection.children['CAMERAS'].objects)==38
assert len(sc.collection.children['MASMORRA'].children)==24
assert sc.view_layers[0].layer_collection.children['KIT'].exclude
assert sc.camera and sc.camera.name=='CAM_v3_corredor_tochas'
missing=[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file and im.filepath and not Path(bpy.path.abspath(im.filepath)).is_file()]
print('AUSENTES',missing,flush=True)
v=qa.completo()
assert not v['erros']
info={'cena':sc.name,'objetos':len(sc.objects),'kit':len(sc.collection.children['KIT'].children),'imagens_ausentes':missing,'textos':list(bpy.data.texts.keys()),'resolucao':[sc.render.resolution_x,sc.render.resolution_y],'fps':sc.render.fps,'sombras':sc.eevee.shadow_pool_size}
ns={};exec((F/'peso_cena.py').read_text(encoding='utf-8-sig'),ns)
info['peso']=ns['r']
(D/'qa'/'arquivo.json').write_text(json.dumps(info,indent=2),encoding='utf8')
print('VERIFICADO',flush=True)

