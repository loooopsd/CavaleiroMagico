# bake_fonte.py — assa a simulacao da fonte rochosa em segundo plano.
#   blender -b --factory-startup --python bake_fonte.py
# Abre o .blend da fonte (salvar_para_bake), liga a colecao na cena, 30 fps, quadros 1-300, assa tudo
# (dados, malha, particulas) e salva o .blend (o dominio guarda as flags de cache assado).
import bpy, sys, time, os
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import fonte_rochosa as FR
t = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(FR.ARQ_BAKE, link=False) as (src, dst):
    dst.collections = ['FONTE_ROCHOSA']
sc = bpy.context.scene; sc.collection.children.link(dst.collections[0])
sc.render.fps = 30; sc.frame_start, sc.frame_end = FR.FRAMES
dom = bpy.data.objects['FR_dominio']; ds = dom.modifiers['Fluid'].domain_settings
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
teste = bool(args)
if teste:   # teste rapido: -- <res> <quadro_final>
    ds.resolution_max = int(args[0]); sc.frame_end = int(args[1]); ds.cache_frame_end = int(args[1]); ds.mesh_scale = 2 if ds.resolution_max >= 200 else 1
ds.cache_directory = FR.CACHE + ('_teste' if teste else '')
bpy.context.view_layer.objects.active = dom; dom.select_set(True)
print('BAKE inicio', ds.resolution_max, flush=True)
with bpy.context.temp_override(active_object=dom, object=dom, selected_objects=[dom]):
    r = bpy.ops.fluid.bake_all()
print('BAKE fim', r, round(time.time() - t), 's', flush=True)
# (nao da para sobrescrever ARQ_BAKE: ele foi carregado como biblioteca; e as flags nao sao necessarias: o modo ALL le o cache direto)
bpy.ops.wm.save_as_mainfile(filepath=FR.ARQ_BAKE.replace(".blend", "_teste_assado.blend" if teste else "_assado.blend"))
print('SALVO', FR.ARQ_BAKE, flush=True)
