# ph_veg.py — vegetacao e rochas do Poly Haven (CC0) no lugar das pecas geometricas do kit.
#   Modelos em biblioteca\modelos\polyhaven\<id>\ (baixados em 1k). Usa os LOD leves (sao ~900 instancias).
#   Materiais PBR viram toon (toon_lib.toon com img=): mesma foto, realcada, com degraus de luz e nevoa do estilo.
#   aplicar(): troca o conteudo das colecoes KIT_arvore_g ... KIT_rocha_b. Chamado no fim de kit_pecas.gerar_tudo().
#   Cada arvore ganha o vento de vento.arvore (copa balanca, folhas tremem).
import bpy, os, glob, importlib, sys
from mathutils import Vector, Matrix
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import toon_lib as T
import kit_cidade as K

BASE = r'D:\medieval\biblioteca\modelos\polyhaven'
# kit: (asset, objeto (prefixo), altura final m, raio, vento?, realce)
MAPA = {
    'arvore_g': ('island_tree_01', 'island_tree_01_LOD1', 7.5, 2.6, True, {}),
    'arvore_m': ('tree_small_02', 'tree_small_02_LOD1', 6.0, 2.0, True, {}),
    'arvore_p': ('island_tree_02', 'island_tree_02_LOD1', 4.6, 1.8, True, {}),
    'pinheiro_g': ('fir_tree_01', 'fir_tree_01_a_LOD2', 11.0, 2.2, True, {}),
    'pinheiro_m': ('fir_tree_01', 'fir_tree_01_b_LOD2', 7.5, 1.8, True, {}),
    'arbusto_a': ('shrub_02', 'shrub_02_a_LOD1', 1.25, 0.9, True, {}),
    'arbusto_b': ('shrub_02', 'shrub_02_c_LOD1', 1.2, 1.0, True, {}),
    'rocha_a': ('rock_moss_set_01', 'rock_moss_set_01_rock01', 0.9, 0.9, False, {'sat': 1.1, 'val': 1.3}),
    'rocha_b': ('boulder_01', 'boulder_01_LOD2', 1.5, 1.2, False, {'sat': 1.1, 'val': 1.3}),
}


def _base_image(mat):
    """imagem ligada (direto ou via nos intermediarios) ao Base Color do Principled; e se o alfa vem dela."""
    if not mat or not mat.use_nodes: return None, False
    bs = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bs: return None, False
    def acha(sock, prof=0):
        if not sock.is_linked or prof > 6: return None
        n = sock.links[0].from_node
        if n.type == 'TEX_IMAGE': return n
        for i in n.inputs:
            r = acha(i, prof + 1)
            if r: return r
        return None
    im = acha(bs.inputs['Base Color']); al = acha(bs.inputs['Alpha'])
    return (im.image if im else None), bool(al)


def _toon_de(mat, realce):
    nm = 'k_ph_' + mat.name.split('.')[0]
    if nm in bpy.data.materials: return bpy.data.materials[nm]
    im, al = _base_image(mat)
    folha = al or 'leaf' in mat.name or 'leaves' in mat.name or 'twig' in mat.name
    if im is None:
        m = T.toon(nm, '#6E8F4A', brush=0.04)
    else:
        cfg = dict(image=im, alpha=al, sat=2.0 if folha else 1.2, val=1.9 if folha else 1.25, hue=0.52 if folha else None); cfg.update(realce)
        m = T.toon(nm, '#FFFFFF', brush=0.0, img=cfg, rim='#C8F58A' if folha else None)
    m.use_fake_user = True
    return m


def _carrega(asset, prefixo):
    f = glob.glob(os.path.join(BASE, asset, '*.blend'))[0]
    with bpy.data.libraries.load(f, link=False) as (src, dst):
        alvo = next(n for n in src.objects if n.split('.')[0] == prefixo)
        dst.objects = [alvo]
    return dst.objects[0]


def aplicar(kits=None):
    import vento as VT; importlib.reload(VT)
    feitos = {}
    for kit, (asset, pref, alt, raio, vento, realce) in MAPA.items():
        if kits and kit not in kits: continue
        cache = bpy.data.meshes.get('PH_' + kit)
        if cache is None:
            src = _carrega(asset, pref)
            me = src.data.copy(); me.transform(src.matrix_world)
            for o in list(src.children_recursive): bpy.data.objects.remove(o)   # filhos que vieram junto (outros LOD)
            bpy.data.objects.remove(src)
            vs = [v.co for v in me.vertices]; zmin = min(v.z for v in vs); zmax = max(v.z for v in vs)
            base = [v for v in vs if v.z < zmin + 0.15 * (zmax - zmin)] or vs
            cx = sum(v.x for v in base) / len(base); cy = sum(v.y for v in base) / len(base)
            s = alt / max(zmax - zmin, 1e-3)
            me.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-cx, -cy, -zmin)))
            for i, mt in enumerate(me.materials): me.materials[i] = _toon_de(mt, realce)
            me.name = 'PH_' + kit; me.use_fake_user = True; cache = me
        ob = bpy.data.objects.new('KIT_' + kit, cache); bpy.context.scene.collection.objects.link(ob)
        K.para_colecao(ob, kit); ob.data = cache   # para_colecao renomeia a malha: volta ao cache
        cache.name = 'PH_' + kit
        ob['raio'] = raio; ob['polyhaven'] = asset
        if vento: VT.arvore(ob, alt, amp=0.03 if alt > 3 else 0.06)
        feitos[kit] = len(cache.polygons)
    for im in list(bpy.data.images):
        if im.users == 0: bpy.data.images.remove(im)
    return feitos
