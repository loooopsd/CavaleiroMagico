"""Olho do PERSONAGEM: confere a cabeça de cada receita do elenco, sozinha, ANTES de gerar a folha de aprovação.

Uso: blender -b --factory-startup -P blender/tools/olho_personagem.py -- <saida.txt> <id1> <id2> ...

Mede duas coisas que o olho das cenas não pega (erros do lote 1 de One Piece, 13/11):
  1. cabelo_por_cima — cabelo saindo POR FORA de algo que cobre a cabeça: chapéu, cartola, bandana, tenugui,
     máscara, bandagem (raio a partir do centro da cabeça; vale para qualquer chapéu, não só os do Naruto).
     Exceção: a franja que cai NA FRENTE do rosto (abaixo da aba) é do anime.
  2. cranio_exposto — "buraco" no cabelo: raios de fora para dentro em volta da cabeça (laterais, nuca e topo,
     fora do rosto); se o primeiro objeto atingido é a PELE da cabeça, o cabelo está falhando ali.
     Só vale para quem tem cabelo; o que estiver coberto por chapéu/bandana conta como coberto.
Saída: texto com cada problema (direção em graus: el = elevação, az = 0 rosto / ±90 lado / 180 nuca).
"""
import sys
import os
import math
import re
import importlib
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))
from animeif_cfg import ROOT  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, 'blender'))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from lib import core, characters as C, cast, onepiece as OP  # noqa: E402
for m in (core, C, cast, OP):
    importlib.reload(m)
cast.CAST.update(OP.RECIPES)

argv = sys.argv[sys.argv.index('--') + 1:]
out, ids = argv[0], argv[1:]

HAIR = re.compile(r'_(hair|haircap|sidehair|spike|bang|(?<!tenugui_)tail|bun|curl|afro|lock)', re.I)
COVER = re.compile(r'_(hat|tophat|cowboy|bandana|tenugui|mask|bandage|helmet|hardhat)', re.I)
ESPECIAIS = {k: (lambda f: (lambda n: f(n, (0, 0, 0), 0)))(f) for k, f in OP.ESPECIAIS.items()}


def bvh_world(o):
    dg = bpy.context.evaluated_depsgraph_get()
    oe = o.evaluated_get(dg)
    me = oe.to_mesh()
    M = o.matrix_world
    verts = [M @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    oe.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys), verts


def raw_verts(o):
    M = o.matrix_world
    return [M @ v.co for v in o.data.vertices]


def check(pid):
    core.clear_scene()
    C._MAT_CACHE.clear()
    core._OUTLINE.clear()
    ch = ESPECIAIS[pid]('T') if pid in ESPECIAIS else cast.build(pid, 'T')
    bpy.context.view_layer.update()
    hp = ch.head_pivot
    c = hp.matrix_world.translation.copy()
    kids = [o for o in hp.children_recursive if o.type == 'MESH' and not o.hide_render]
    hair = [o for o in kids if HAIR.search(o.name)]
    cover = [o for o in kids if COVER.search(o.name) and not HAIR.search(o.name)]
    probs = []
    # 1) cabelo por cima do que cobre: o cabelo está mais longe do centro que a superfície MAIS EXTERNA da
    #    cobertura naquela direção (o que fica dentro da copa do chapéu não aparece e não conta)
    ctrees = [bvh_world(a)[0] for a in cover]
    for h in hair:
        worst, onde = 0.0, ''
        for p in raw_verts(h)[::3]:
            d = p - c
            if d.length < 1e-6:
                continue
            rel = d.normalized()
            if rel.y < -0.55 and rel.z < 0.35:              # franja na frente do rosto: do anime
                continue
            orig = c + rel * 2.0
            r_out = None
            for k, t in enumerate(ctrees):
                hit = t.ray_cast(orig, -rel, 2.0)
                if hit[0] is not None:
                    r = 2.0 - hit[3]
                    if r_out is None or r > r_out[0]:
                        r_out = (r, cover[k].name)
            if r_out and d.length > r_out[0] + 0.004 and d.length - r_out[0] > worst:
                worst, onde = d.length - r_out[0], r_out[1]
        if worst > 0:
            probs.append(f'  cabelo_por_cima: {h.name} sai {worst * 100:.1f} cm por fora de {onde}')
    # 2) crânio exposto (só quem tem cabelo)
    if hair:
        trees = [(o, bvh_world(o)[0]) for o in kids]
        buracos = []
        for el in range(-15, 86, 10):
            for az in range(-180, 180, 15):
                if abs(az) < 60 and el < 40:                  # rosto (testa alta ainda conta)
                    continue
                if abs(az) < 125 and el < 0:                  # bochecha e orelha: pele no estilo do canal
                    continue
                d = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)),
                            -math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
                orig = c + d * 1.5
                best = None
                for o, t in trees:
                    hit = t.ray_cast(orig, -d, 3.0)
                    if hit[0] is not None and (best is None or hit[3] < best[1]):
                        best = (o, hit[3])
                if best and best[0] == ch.head:
                    buracos.append((el, az))
        if buracos:
            lados = sorted({('nuca' if abs(az) > 135 else ('lado esq' if az > 0 else 'lado dir')) + f' el{el}'
                            for el, az in buracos})
            probs.append(f'  cranio_exposto: {len(buracos)} raios batem na pele — ' + ', '.join(lados[:14]))
    return probs


linhas = []
for pid in ids:
    try:
        p = check(pid)
        linhas.append(f'{pid}: ' + ('OK' if not p else f'{len(p)} problema(s)'))
        linhas += p
    except Exception as e:  # noqa: BLE001
        linhas.append(f'{pid}: ERRO {e!r}')
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
open(out, 'w', encoding='utf-8').write('\n'.join(linhas) + '\n')
print('\n'.join(linhas))
