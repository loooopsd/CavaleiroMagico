# teste_mov_heroi.py — monta um teste de 2,8 s: herói desliza, para seco (capa e líquidos reagem),
# rosto passa por neutro -> pânico -> maroto -> determinado com piscadas e olhar. Usar com heroi_preview.blend aberto.
import bpy, importlib.util

def _load(n):
    spec = importlib.util.spec_from_file_location(n, rf"D:\medieval\biblioteca\ferramentas\{n}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def montar(out_prefix, pct=50):
    ha = _load('heroi_anim')
    rig = bpy.data.objects['HEROI_rig']; sc = bpy.context.scene
    for pn in ha.PARTES:
        for kb in bpy.data.objects[pn].data.shape_keys.key_blocks[1:]: kb.value = 0.0
    sc.frame_start, sc.frame_end = 1, 84; sc.render.fps = 30
    def kx(f, x):
        rig.location.x = x; rig.keyframe_insert('location', index=0, frame=f)
    kx(1, -0.5); kx(12, 0.45); kx(14, 0.5); kx(36, 0.5); kx(44, -0.35); kx(46, -0.4); kx(84, -0.4)
    ha.set_expressao('neutro', 1, 1)
    ha.set_expressao('panico', 6, 5)
    ha.piscar(24)
    ha.set_expressao('maroto', 30, 6)
    ha.olhar(40, -0.9, 0.2, 3)
    ha.set_expressao('determinado', 52, 6)
    ha.olhar(55, 0.0, 0.0, 4)
    ha.piscar(66)
    n = ha.bake_molas(rig, 1, 84)
    sc.render.resolution_percentage = pct
    sc.render.filepath = out_prefix
    return n
