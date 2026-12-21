# kit_pecas.py — parte 2 do kit da cidade: predios especiais, fortificacao, props e natureza (refs props_2, muralha_2)
# Cada funcao cria 1 objeto e o coloca em KIT_<nome> (origem no chao). gerar_tudo() cria o kit inteiro.
import bpy, bmesh, math, random, importlib, sys
from mathutils import Vector, Matrix, Euler
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import toon_lib as T
import kit_cidade as K
B = T.Builder


_FLAGS = []   # bandeiras de mastro pedidas durante a construcao da peca: viram objetos proprios com vento


def bandeira_obj(nome, c, base, L=0.9, A=0.55, fase=0.0):
    """bandeira de mastro: malha subdividida presa em x=0 (no mastro), ponta em +X; vento.bandeira faz tremular."""
    import vento as VT
    bm = bmesh.new(); nx, nz = 14, 5
    vs = [[bm.verts.new((L * i / nx, 0.0, A * (j / nz - 0.5))) for j in range(nz + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(nz): bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free(); me.materials.append(K.mats()['bandeira'])
    ob = bpy.data.objects.new(nome, me); c.objects.link(ob); ob.location = base
    VT.bandeira(ob, L, fase=fase, amp=0.22)
    return ob


def _fim(b, nome, **props):
    ob = b.obj('KIT_' + nome, bpy.context.scene.collection, K.mats()); col = K.para_colecao(ob, nome)
    for k, v in props.items(): ob[k] = v
    for i, (x, y, z) in enumerate(_FLAGS):
        bandeira_obj(f'KIT_{nome}_bandeira{i}', col, (x + 0.05, y, z), fase=i * 1.37)
    _FLAGS.clear()
    return ob


# ------------------------------------------------------------------ PROPS (folha props_2)
def barril(b, c=(0, 0, 0), s=1.0, rot=0.0):
    x, y, z = c
    b.cyl('madeira_cl', (x, y, z + 0.45 * s), 0.3 * s, 0.9 * s, seg=14, r2=0.3 * s)
    b.cyl('madeira_cl', (x, y, z + 0.45 * s), 0.34 * s, 0.4 * s, seg=14)
    for zz in (0.12, 0.45, 0.78):
        b.cyl('ferro', (x, y, z + zz * s), 0.335 * s if zz != 0.45 else 0.355 * s, 0.05 * s, seg=14)
    b.cyl('madeira', (x, y, z + 0.9 * s), 0.27 * s, 0.03 * s, seg=14)


def caixote(b, c=(0, 0, 0), s=0.6, rot=0.0):
    x, y, z = c
    b.box('madeira_cl', (x, y, z + s / 2), (s, s, s), rot=(0, 0, rot), bevel=0.02)
    for dz in (0.08, s - 0.08):
        b.box('madeira', (x, y, z + dz), (s + 0.03, s + 0.03, 0.07), rot=(0, 0, rot))
    for sgn in (-1, 1):
        b.box('madeira', (x + sgn * 0.0, y, z + s / 2), (s * 1.25, s + 0.035, 0.07), rot=(0, sgn * 0.78, rot)) if False else None


def saco(b, c=(0, 0, 0), s=1.0, seed=0):
    x, y, z = c
    b.sphere('saco', (x, y, z + 0.28 * s), 0.3 * s, sub=2, scale=(1, 0.85, 1.1), wob=0.15, seed=seed)
    b.cyl('saco', (x, y, z + 0.62 * s), 0.09 * s, 0.14 * s, seg=8)


def produtos(b, c, tipo, n=7, r=0.35, seed=0):
    rnd = random.Random(seed); x, y, z = c
    for i in range(n):
        a = rnd.uniform(0, 6.28); d = rnd.uniform(0, r)
        if tipo == 'abobora':
            b.sphere('abobora', (x + math.cos(a) * d, y + math.sin(a) * d, z + 0.14), 0.16, sub=1, scale=(1, 1, 0.75), wob=0.1, seed=i)
        else:
            b.sphere(tipo, (x + math.cos(a) * d, y + math.sin(a) * d, z + 0.07 + rnd.uniform(0, 0.06)), 0.075 if tipo != 'pao' else 0.1, sub=1, scale=(1, 1, 0.9 if tipo != 'pao' else 0.6))


def k_barril():
    b = B(); barril(b); return _fim(b, 'barril', raio=0.35)


def k_barris():
    b = B(); barril(b, (0, 0, 0)); barril(b, (0.72, 0.1, 0)); barril(b, (0.35, 0.62, 0)); barril(b, (0.36, 0.3, 0.92), 0.95)
    return _fim(b, 'barris', raio=1.0)


def k_caixotes():
    b = B(); caixote(b, (0, 0, 0), 0.65); caixote(b, (0.7, 0.05, 0), 0.6, 0.2); caixote(b, (0.3, 0.05, 0.65), 0.6, -0.15)
    saco(b, (-0.55, 0.1, 0), 0.9, 1); saco(b, (-0.45, 0.6, 0), 0.8, 2)
    return _fim(b, 'caixotes', raio=1.0)


def roda(b, c, r=0.55, axis='x'):
    rot = (0, math.pi / 2, 0) if axis == 'x' else (math.pi / 2, 0, 0)
    b.cyl('madeira', c, r, 0.08, seg=18, rot=rot)
    b.cyl('ferro', c, r + 0.025, 0.06, seg=18, rot=rot)
    b.cyl('madeira_cl', c, 0.1, 0.16, seg=10, rot=rot)


def k_carrinho():
    b = B()
    b.box('madeira_cl', (0, 0, 0.55), (0.9, 1.3, 0.08), bevel=0.02)
    for sx in (-0.45, 0.45): b.box('madeira_cl', (sx, 0, 0.75), (0.06, 1.3, 0.38))
    for sy in (-0.65, 0.65): b.box('madeira_cl', (0, sy, 0.75), (0.9, 0.06, 0.38))
    roda(b, (0, -0.35, 0.32), 0.32)
    for sx in (-0.3, 0.3):
        b.box('madeira', (sx, 0.95, 0.55), (0.06, 1.0, 0.06), rot=(0.15, 0, 0)); b.box('madeira', (sx, 0.5, 0.25), (0.06, 0.06, 0.5))
    return _fim(b, 'carrinho_mao', raio=1.0)


def k_carroca(feno=True):
    b = B()
    b.box('madeira_cl', (0, 0, 0.85), (1.6, 2.8, 0.12), bevel=0.02)
    for sx in (-0.8, 0.8): b.box('madeira_cl', (sx, 0, 1.15), (0.08, 2.8, 0.5), bevel=0.01)
    for sy in (-1.4, 1.4): b.box('madeira_cl', (0, sy, 1.15), (1.6, 0.08, 0.5), bevel=0.01)
    for sx in (-0.9, 0.9):
        for sy in (-0.85, 0.85): roda(b, (sx, sy, 0.6), 0.6)
    b.box('madeira', (0, 0, 0.62), (0.12, 2.0, 0.12)); b.box('madeira', (0, -2.0, 0.7), (0.1, 1.6, 0.1), rot=(0.12, 0, 0))
    if feno:
        for i in range(5):
            b.sphere('feno', (random.Random(i).uniform(-0.4, 0.4), -1.0 + i * 0.5, 1.4), 0.7, sub=2, scale=(1.05, 0.8, 0.75), wob=0.2, seed=i)
    return _fim(b, 'carroca_feno' if feno else 'carroca', raio=2.0)


def k_barraca(toldo='toldo_verm', seed=0):
    rnd = random.Random(seed); b = B()
    b.box('madeira_cl', (0, 0, 0.85), (2.4, 1.1, 0.1), bevel=0.02)
    b.box('madeira', (0, 0.0, 0.42), (2.3, 1.0, 0.06))
    for sx in (-1.15, 1.15):
        for sy in (-0.5, 0.5): b.box('madeira', (sx, sy, 0.43), (0.08, 0.08, 0.86))
    for sx in (-1.2, 1.2):
        b.box('madeira', (sx, -0.65, 1.25), (0.08, 0.08, 2.5)); b.box('madeira', (sx, 0.55, 1.15), (0.08, 0.08, 2.3))
    # toldo inclinado + franja recortada
    b.box(toldo, (0, -0.1, 2.45), (2.7, 1.7, 0.04), rot=(-0.22, 0, 0))
    for k in range(10):
        b.box(toldo, (-1.35 + (k + 0.5) * 0.27, -0.95, 2.48), (0.24, 0.03, 0.2))
    # cestos e caixotes com produtos
    for i, tipo in enumerate(rnd.sample(['maca', 'abobora', 'pao', 'repolho', 'maca'], 3)):
        x = -0.75 + i * 0.75
        b.cyl('madeira_cl', (x, -0.1, 0.98), 0.3, 0.18, seg=12, r2=0.34)
        produtos(b, (x, -0.1, 1.02), tipo, n=8 if tipo != 'abobora' else 3, r=0.22, seed=seed * 10 + i)
    caixote(b, (0.9, -0.85, 0), 0.5); b.cyl('madeira_cl', (0.9, -0.85, 0.6), 0.22, 0.14, seg=12)
    produtos(b, (0.9, -0.85, 0.62), 'maca', n=6, r=0.15, seed=seed + 5)
    b.cyl('ceramica', (-1.0, -0.9, 0.25), 0.22, 0.5, seg=12, r2=0.15)
    return _fim(b, 'barraca_' + toldo.split('_')[1], raio=1.6)


def k_poste_lanterna():
    b = B()
    b.cyl('pedra_lisa', (0, 0, 0.15), 0.25, 0.3, seg=10)
    b.cyl('ferro', (0, 0, 1.8), 0.06, 3.3, seg=8)
    b.box('ferro', (0.3, 0, 3.35), (0.65, 0.05, 0.05)); b.box('ferro', (0.15, 0, 3.15), (0.05, 0.05, 0.4), rot=(0, 0.7, 0))
    b.box('ferro', (0.55, 0, 3.22), (0.03, 0.03, 0.22))
    b.box('lanterna', (0.55, 0, 2.95), (0.24, 0.24, 0.34), bevel=0.01)
    b.cyl('ferro', (0.55, 0, 3.17), 0.2, 0.12, seg=4, r2=0.02, rot=(0, 0, math.pi / 4))
    b.box('ferro', (0.55, 0, 2.77), (0.28, 0.28, 0.04))
    return _fim(b, 'poste_lanterna', raio=0.3, luz=(0.55, 0, 2.95))


def k_tocha():
    b = B()
    b.box('ferro', (0, 0.12, 0), (0.08, 0.25, 0.06)); b.cyl('madeira', (0, 0.25, 0.12), 0.05, 0.5, seg=8, rot=(-0.3, 0, 0))
    b.cyl('ferro', (0, 0.3, 0.38), 0.09, 0.14, seg=8, r2=0.11)
    b.sphere('fogo', (0, 0.3, 0.55), 0.13, sub=1, scale=(0.9, 0.9, 1.6), wob=0.3)
    return _fim(b, 'tocha', luz=(0, 0.3, 0.6))


def k_banco():
    b = B()
    b.box('madeira_cl', (0, 0, 0.45), (1.8, 0.4, 0.07), bevel=0.02)
    for sx in (-0.7, 0.7): b.box('madeira', (sx, 0, 0.22), (0.08, 0.36, 0.44))
    b.box('madeira_cl', (0, 0.2, 0.75), (1.8, 0.05, 0.25), rot=(0.15, 0, 0), bevel=0.01)
    return _fim(b, 'banco', raio=0.9)


def k_poco():
    b = B()
    b.ring('pedra', (0, 0, 0.0), 0.85, 0.62, 0.9, seg=20, smooth=False); b.cyl('agua_fonte', (0, 0, 0.6), 0.64, 0.05, seg=20)
    b.ring('pedra_lisa', (0, 0, 0.88), 0.92, 0.58, 0.1, seg=20)
    for sx in (-0.8, 0.8): b.box('madeira', (sx, 0, 1.55), (0.12, 0.12, 2.1))
    b.box('madeira', (0, 0, 2.3), (1.8, 0.1, 0.1)); b.cyl('madeira_cl', (0, 0, 1.95), 0.08, 1.5, seg=8, rot=(0, math.pi / 2, 0))
    b.prism('telha_verm', (0, 0, 2.55), 2.3, 1.6, 0.7, rot=math.pi / 2)
    b.cyl('madeira_cl', (0.2, 0, 1.35), 0.14, 0.3, seg=10)
    return _fim(b, 'poco', raio=1.3)


def k_fonte():
    b = B()
    b.cyl('pedra_lisa', (0, 0, 0.12), 3.1, 0.24, seg=40)
    b.ring('pedra', (0, 0, 0.2), 2.7, 2.35, 0.6, seg=40, smooth=False)
    b.ring('pedra_lisa', (0, 0, 0.8), 2.85, 2.25, 0.14, seg=40)
    b.cyl('agua_fonte', (0, 0, 0.62), 2.36, 0.04, seg=40)
    b.cyl('pedra', (0, 0, 1.3), 0.45, 1.6, seg=16)
    b.cyl('pedra_lisa', (0, 0, 2.0), 1.05, 0.25, seg=24, r2=0.55)
    b.ring('pedra_lisa', (0, 0, 2.12), 1.15, 0.95, 0.16, seg=24)
    b.cyl('agua_fonte', (0, 0, 2.22), 0.96, 0.03, seg=24)
    # cortina de agua caindo da bacia de cima e jato central
    b.ring('agua_queda', (0, 0, 0.64), 1.06, 1.0, 1.52, seg=32)
    b.cyl('pedra', (0, 0, 2.6), 0.2, 0.8, seg=12); b.sphere('pedra_lisa', (0, 0, 3.1), 0.28, sub=2)
    b.cyl('agua_queda', (0, 0, 3.55), 0.07, 0.6, seg=8, r2=0.03)
    for k in range(4):   # bicas: arco continuo (tubo em segmentos) do bico ate a bacia de cima
        a = k * math.pi / 2 + math.pi / 4; ca, sa = math.cos(a), math.sin(a)
        b.sphere('pedra_lisa', (ca * 0.2, sa * 0.2, 2.85), 0.1, sub=1)
        P_ = [(ca * (0.28 + t * 0.55), sa * (0.28 + t * 0.55), 2.85 + 0.22 * math.sin(math.pi * t * 0.7) - t * t * 0.62) for t in [j / 10 for j in range(11)]]
        for j in range(10):
            p0, p1 = Vector(P_[j]), Vector(P_[j + 1]); d = p1 - p0
            b.cyl('agua_queda', (p0 + p1) / 2, 0.045, d.length + 0.02, seg=8, rot=d.to_track_quat('Z', 'Y').to_euler())
    return _fim(b, 'fonte', raio=3.1)


def k_feno():
    b = B(); T.blob(b, 'feno', (0, 0, 0.9), 1.2, n=4, seed=3, sub=2, wob=0.15, flat=0.85)
    b.cyl('feno', (0, 0, 0.4), 1.3, 0.8, seg=16, r2=1.2)
    return _fim(b, 'feno', raio=1.4)


def k_cerca(L=3.0):
    b = B()
    for x in (-L / 2, 0, L / 2): b.box('madeira', (x, 0, 0.55), (0.12, 0.12, 1.1), bevel=0.02)
    for z in (0.45, 0.85): b.box('madeira_cl', (0, 0, z), (L + 0.2, 0.07, 0.12), rot=(0, random.uniform(-0.03, 0.03), 0), bevel=0.01)
    return _fim(b, 'cerca', comprimento=L)


def k_placa_direcao():
    b = B(); b.box('madeira', (0, 0, 1.1), (0.12, 0.12, 2.2), bevel=0.02)
    for z, r in ((1.85, 0.3), (1.5, -0.4), (1.15, 0.9)):
        b.box('madeira_cl', (0.25 * math.cos(r), 0.25 * math.sin(r), z), (0.8, 0.05, 0.22), rot=(0, 0, r), bevel=0.01)
    return _fim(b, 'placa_direcao')


def k_bigorna():
    b = B(); b.cyl('madeira', (0, 0, 0.3), 0.3, 0.6, seg=12)
    b.box('ferro', (0, 0, 0.7), (0.25, 0.5, 0.2)); b.box('ferro', (0, 0, 0.85), (0.3, 0.75, 0.12), bevel=0.02)
    b.cyl('ferro', (0, 0.48, 0.86), 0.06, 0.25, seg=8, r2=0.0, rot=(-math.pi / 2, 0, 0))
    return _fim(b, 'bigorna')


def k_cocho():
    b = B(); b.box('madeira_cl', (0, 0, 0.35), (1.6, 0.6, 0.5), bevel=0.02); b.box('agua', (0, 0, 0.56), (1.45, 0.45, 0.05))
    return _fim(b, 'cocho')


def k_vasos():
    import ph_plantas; importlib.reload(ph_plantas); return ph_plantas.k_vasos()   # vasos escaneados + plantas Poly Haven


def k_vasos_geometrico():
    b = B(); rnd = random.Random(4)
    for i, (x, y, r) in enumerate(((0, 0, 0.3), (0.5, 0.15, 0.22), (0.25, 0.45, 0.18))):
        b.cyl('ceramica', (x, y, r * 0.9), r, r * 1.8, seg=12, r2=r * 0.75)
        T.blob(b, 'folha', (x, y, r * 1.9 + 0.12), r * 0.8, n=3, seed=i, sub=1)
        for k in range(3): b.sphere(rnd.choice(('flor_verm', 'flor_amar', 'flor_rosa')), (x + rnd.uniform(-.15, .15), y + rnd.uniform(-.15, .15), r * 1.9 + 0.3), 0.06, sub=1)
    return _fim(b, 'vasos')


# ------------------------------------------------------------------ NATUREZA
def k_arvore(nome, s=1.0, seed=0):
    b = B(); rnd = random.Random(seed)
    b.cyl('tronco', (0, 0, 1.4 * s), 0.22 * s, 2.8 * s, seg=10, r2=0.16 * s)
    for i in range(3):
        a = rnd.uniform(0, 6.28); b.cyl('tronco', (math.cos(a) * 0.35 * s, math.sin(a) * 0.35 * s, 2.6 * s), 0.08 * s, 1.2 * s, seg=6, rot=(math.cos(a) * 0.6, math.sin(a) * 0.6, 0))
    T.blob(b, 'copa', (0, 0, 3.6 * s), 1.9 * s, n=7, seed=seed, sub=3, wob=0.16)
    return _fim(b, nome, raio=2.0 * s)


def k_pinheiro(nome, s=1.0, seed=0):
    b = B()
    b.cyl('tronco', (0, 0, 0.8 * s), 0.2 * s, 1.6 * s, seg=8)
    for j in range(4):
        b.cyl('pinho', (0, 0, (1.4 + 1.25 * j) * s), (1.9 - 0.4 * j) * s, 2.0 * s, seg=12, r2=0.15 * s, smooth=False)
    return _fim(b, nome, raio=1.9 * s)


def k_arbusto(nome, s=1.0, seed=0, flores=True):
    b = B(); rnd = random.Random(seed)
    T.blob(b, 'arbusto', (0, 0, 0.45 * s), 0.7 * s, n=4, seed=seed, sub=3, wob=0.18, flat=0.8)
    if flores:
        f = rnd.choice(('flor_verm', 'flor_rosa', 'flor_amar'))
        for k in range(10):
            a = rnd.uniform(0, 6.28); e = rnd.uniform(0.2, 1.2)
            b.sphere(f, (math.cos(a) * 0.65 * s * math.sin(e), math.sin(a) * 0.55 * s * math.sin(e), (0.45 + 0.5 * math.cos(e)) * s), 0.07 * s, sub=1)
    return _fim(b, nome, raio=0.9 * s)


def k_rocha(nome, s=1.0, seed=0):
    b = B(); b.sphere('rocha', (0, 0, 0.25 * s), 0.6 * s, sub=2, scale=(1.2, 1.0, 0.7), wob=0.35, seed=seed)
    b.sphere('musgo', (0.1 * s, 0.05 * s, 0.55 * s), 0.35 * s, sub=1, scale=(1.2, 1.0, 0.35), wob=0.3, seed=seed + 1)
    return _fim(b, nome, raio=0.8 * s)


# ------------------------------------------------------------------ PREDIOS ESPECIAIS
def _taverna_extra(b, i):
    w, d, rnd = i['w'], i['d'], i['rnd']; y0 = -d / 2
    # varanda de madeira com cobertura
    b.box('madeira_cl', (0, y0 - 1.2, 0.3), (w + 0.4, 2.4, 0.18), bevel=0.02)
    for k in range(6):
        b.box('madeira', (-w / 2 + 0.2 + k * (w - 0.4) / 5, y0 - 2.3, 1.55), (0.18, 0.18, 2.5), bevel=0.02)
    b.box('viga', (0, y0 - 2.3, 2.85), (w + 0.4, 0.2, 0.22))
    b.box('telha_lar', (0, y0 - 1.25, 3.25), (w + 0.8, 2.9, 0.12), rot=(-0.3, 0, 0), bevel=0.02)
    for k in range(9):
        b.box('telha_lar', (0, y0 - 2.55 + k * 0.32, 3.62 - k * 0.095 + 0.05), (w + 0.8, 0.36, 0.06), rot=(-0.3, 0, 0))
    for k in range(5):
        b.box('madeira', (-w / 2 + 0.2 + k * (w - 0.4) / 5 + (w - 0.4) / 10, y0 - 2.3, 1.0), (0.06, 0.06, 0.7))
    b.box('madeira_cl', (0, y0 - 2.3, 1.35), (w + 0.2, 0.08, 0.1))
    # placa da caneca
    bc = Vector((w / 2 - 0.4, y0 - 2.5, 3.4))
    b.box('ferro', bc + Vector((0.6, 0, 0.2)), (1.4, 0.05, 0.06))
    b.box('placa', bc + Vector((0.9, 0, -0.45)), (1.0, 0.08, 0.8), bevel=0.04)
    b.cyl('madeira_cl', bc + Vector((0.85, -0.08, -0.48)), 0.22, 0.45, seg=12)
    b.box('reboco', bc + Vector((0.85, -0.2, -0.36)), (0.4, 0.06, 0.12))
    b.cyl('madeira_cl', bc + Vector((1.12, -0.08, -0.48)), 0.12, 0.06, seg=10, rot=(0, math.pi / 2, 0))
    # barris e bancos
    for k, x in enumerate((-w / 2 + 0.6, -w / 2 + 1.35, w / 2 - 0.6)):
        barril(b, (x, y0 - 3.0, 0.0))
    b.box('madeira_cl', (-1.2, y0 - 1.5, 0.85), (1.6, 0.4, 0.07)); b.box('madeira_cl', (1.6, y0 - 1.5, 0.85), (1.6, 0.4, 0.07))
    for x in (-1.9, -0.5, 0.9, 2.3): b.box('madeira', (x, y0 - 1.5, 0.6), (0.08, 0.35, 0.5))
    b.box('lanterna', (-1.0, y0 - 2.3, 2.5), (0.22, 0.22, 0.3), bevel=0.01)


def k_taverna():
    ob = K.casa('KIT_taverna', w=10.0, d=9.0, andares=2, terreo='pedra', telha='telha_lar', oitao_frente=False, mansardas=2,
                chamine=True, floreira=0.9, seed=21, extra=_taverna_extra)
    K.para_colecao(ob, 'taverna'); ob['luz'] = (-1.0, -4.5 - 2.3, 2.5); return ob


def _ferraria_extra(b, i):
    w, d = i['w'], i['d']; y0 = -d / 2
    # alpendre aberto ao lado com forja
    x0 = w / 2 + 2.0
    b.box('pedra_base', (x0, 0, 0.1), (4.0, d, 0.2))
    for sx in (-1.9, 1.9):
        for sy in (-d / 2 + 0.2, d / 2 - 0.2): b.box('viga', (x0 + sx, sy, 1.6), (0.22, 0.22, 3.2), bevel=0.02)
    b.box('telha_verm', (x0, 0, 3.55), (4.6, d + 0.6, 0.12), rot=(0, -0.3, 0))
    for k in range(10): b.box('telha_verm', (x0 - 2.1 + k * 0.45, 0, 3.95 - k * 0.135), (0.5, d + 0.6, 0.06), rot=(0, 0.3 * 0 - 0.3, 0))
    b.box('pedra', (x0 + 0.8, 1.0, 0.6), (1.8, 1.6, 1.2), bevel=0.04)
    b.box('brasa', (x0 + 0.8, 1.0, 1.21), (1.2, 1.0, 0.04))
    T.blob(b, 'fogo', (x0 + 0.8, 1.0, 1.35), 0.25, n=4, seed=2, sub=1, wob=0.3)
    b.box('pedra', (x0 + 0.8, 1.6, 3.0), (1.0, 0.8, 3.6), taper=(0.7, 0.7))
    b.cyl('madeira', (x0 - 0.6, -0.8, 0.3), 0.3, 0.6, seg=12); b.box('ferro', (x0 - 0.6, -0.8, 0.72), (0.3, 0.75, 0.14), bevel=0.02)
    b.box('ferro', (x0 - 0.6, -0.8, 0.62), (0.22, 0.45, 0.2))
    barril(b, (x0 - 1.4, 1.5, 0)); b.box('agua', (x0 - 1.4, 1.5, 0.88), (0.45, 0.45, 0.02))
    for k in range(4): b.box('ferro', (x0 + 1.95, -1.5 + k * 0.4, 1.8), (0.04, 0.05, 0.9))


def k_ferraria():
    ob = K.casa('KIT_ferraria', w=5.6, d=6.5, andares=2, terreo='pedra', telha='telha_verm', oitao_frente=True, balanco=0.2,
                chamine=False, floreira=0.2, seed=22, extra=_ferraria_extra)
    K.para_colecao(ob, 'ferraria'); ob['luz'] = (5.6 / 2 + 2.8, 1.0, 1.6); return ob


def k_igreja():
    b = B(); w, d, h = 9.0, 18.0, 8.0
    b.box('pedra_base', (0, 0, 0.25), (w + 0.4, d + 0.4, 0.5), bevel=0.05)
    b.box('pedra', (0, 0, h / 2), (w, d, h))
    K.telhado(b, 'ardosia', 0, -d / 2, d / 2, -w / 2, w / 2, h, math.radians(55), ov=0.5, ridge_y=True)
    hr = (w / 2) * math.tan(math.radians(55))
    for yy, sg in ((-d / 2, -1), (d / 2, 1)): K.oitao(b, 0, yy, w, h, hr, sg, mat='pedra', vigas=False)
    for i in range(5):  # contrafortes e janelas ogivais
        y = -d / 2 + 2.5 + i * 3.2
        for sx in (-1, 1):
            b.box('pedra', (sx * (w / 2 + 0.4), y + 1.6, 3.0), (0.8, 0.9, 6.0), taper=(0.6, 1.0), bevel=0.04)
            o, u, nrm = Vector((sx * w / 2, y - 0.6, 0)), Vector((0, 1, 0)), Vector((sx, 0, 0))
            K.janela(b, o, u, nrm, 0.6, 4.5, ww=0.9, wh=2.6, moldura='pedra_lisa', venez=False)
    # torre do sino na frente
    tw = 4.6; th = 17.0; ty = -d / 2 - tw / 2 + 0.3
    b.box('pedra', (0, ty, th / 2), (tw, tw, th), bevel=0.05)
    for z in (5.5, 11.0): b.box('pedra_lisa', (0, ty, z), (tw + 0.3, tw + 0.3, 0.3), bevel=0.04)
    for (o, u, nrm) in ((Vector((-tw / 2, ty - tw / 2, 0)), Vector((1, 0, 0)), Vector((0, -1, 0))), (Vector((tw / 2, ty - tw / 2, 0)), Vector((0, 1, 0)), Vector((1, 0, 0))),
                        (Vector((-tw / 2, ty + tw / 2, 0)), Vector((0, -1, 0)), Vector((-1, 0, 0)))):
        K._face_box(b, 'ferro', o, u, nrm, tw / 2, 14.5, (1.4, 0.05, 2.2), off=-0.02)
        K._face_box(b, 'pedra_lisa', o, u, nrm, tw / 2, 15.7, (1.8, 0.12, 0.25))
    b.cyl('ferro', (0, ty, 14.4), 0.55, 0.9, seg=12, r2=0.3)
    b.cyl('ardosia', (0, ty, th + 3.5), tw * 0.78, 7.0, seg=4, r2=0.05, rot=(0, 0, math.pi / 4), smooth=False)
    b.cyl('ferro', (0, ty, th + 7.5), 0.05, 1.4, seg=6); b.box('ferro', (0, ty, th + 7.7), (0.6, 0.06, 0.06))
    # rosacea e porta
    o, u, nrm = Vector((-tw / 2, ty - tw / 2, 0)), Vector((1, 0, 0)), Vector((0, -1, 0))
    K.porta(b, o, u, nrm, tw / 2, dw=1.8, dh=3.0, moldura='pedra_lisa')
    b.cyl('vidro', (0, ty - tw / 2 - 0.02, 7.5), 1.0, 0.1, seg=20, rot=(math.pi / 2, 0, 0))
    b.cyl('pedra_lisa', (0, ty - tw / 2 - 0.03, 7.5), 1.15, 0.08, seg=20, rot=(math.pi / 2, 0, 0))
    for k in range(6): b.box('pedra_lisa', (0, ty - tw / 2 - 0.08, 7.5), (2.0, 0.05, 0.08), rot=(0, k * math.pi / 6, 0))
    return _fim(b, 'igreja', pegada=(w + 1.6, d + tw))


# ------------------------------------------------------------------ FORTIFICACAO (folha muralha_2)
def ameias(b, L, z, esp, n=None, mat='pedra_cinza', y=0.0):
    n = n or max(2, int(L / 1.6))
    for k in range(n):
        x = -L / 2 + (k + 0.5) * L / n
        b.box(mat, (x, y, z + 0.55), (L / n * 0.55, esp, 1.1), bevel=0.04)


def k_muralha(L=10.0, H=8.0, E=3.2, nome='muralha'):
    """trecho reto: frente (lado de fora) em -Y. Passarela de madeira atras das ameias."""
    b = B()
    b.box('pedra_cinza', (0, 0, H / 2), (L, E, H))
    b.box('pedra_base', (0, -E / 2 - 0.15, 0.6), (L, 0.5, 1.2), taper=(1.0, 0.5), bevel=0.05)
    b.box('pedra_lisa', (0, -E / 2 + 0.1, H + 0.12), (L, 0.75, 0.24))
    ameias(b, L, H + 0.24, 0.6, y=-E / 2 + 0.3)
    b.box('pedra_cinza', (0, E / 2 - 0.25, H + 0.45), (L, 0.5, 0.9))
    for k in range(int(L / 0.45)):
        b.box('madeira_cl', (-L / 2 + (k + 0.5) * L / int(L / 0.45), 0.1, H + 0.04), (L / int(L / 0.45) * 0.92, E - 1.3, 0.08))
    # seteiras e musgo na base
    for k in range(max(1, int(L / 4))):
        b.box('ferro', (-L / 2 + (k + 0.5) * L / max(1, int(L / 4)), -E / 2 - 0.01, H * 0.62), (0.18, 0.04, 1.0))
    rnd = random.Random(int(L * 10))
    for k in range(int(L / 2.5)):
        b.sphere('musgo', (rnd.uniform(-L / 2, L / 2), -E / 2 - 0.1, 0.25), rnd.uniform(0.3, 0.6), sub=1, scale=(1.6, 0.5, 0.6), wob=0.3, seed=k)
    return _fim(b, nome, comprimento=L)


def torre(b, c=(0, 0, 0), r=3.4, h=13.0, cone=True, flag=True, seed=0):
    x, y, z = c; rnd = random.Random(seed)
    b.cyl('pedra_base', (x, y, z + 0.6), r + 0.35, 1.2, seg=24, r2=r + 0.05)
    b.cyl('pedra_cinza', (x, y, z + h / 2), r, h, seg=24)
    b.cyl('pedra_lisa', (x, y, z + h + 0.2), r + 0.4, 0.4, seg=24)
    n = 10
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        b.box('pedra_cinza', (x + (r + 0.15) * math.cos(a), y + (r + 0.15) * math.sin(a), z + h + 0.9), (0.6, 1.2, 1.1), rot=(0, 0, a), bevel=0.04)
    for k in range(3):
        a = rnd.uniform(0, 6.28); zz = z + h * rnd.uniform(0.35, 0.75)
        b.box('ferro', (x + r * math.cos(a), y + r * math.sin(a), zz), (0.08, 0.2, 1.0), rot=(0, 0, a))
    if cone:
        b.cyl('pedra_cinza', (x, y, z + h + 1.2), r - 0.3, 2.4, seg=24)
        b.cyl('azul_torre', (x, y, z + h + 2.4 + r * 0.95), r + 0.5, r * 1.9, seg=24, r2=0.08, smooth=True)
        if flag:
            top = z + h + 2.4 + r * 1.9
            b.cyl('ferro', (x, y, top + 0.9), 0.05, 1.8, seg=6)
            _FLAGS.append((x, y, top + 1.5))
    return z + h


def k_torre(nome='torre', r=3.4, h=13.0, cone=True):
    b = B(); torre(b, (0, 0, 0), r, h, cone, seed=len(nome)); return _fim(b, nome, raio=r + 0.5)


def arco(b, c, w, h, esp, mat='pedra_lisa', n=9, yaw=0.0):
    """arco de pedra (aduelas) com vao w e altura total h (centro da base em c), no plano XZ."""
    x, y, z = c; r = w / 2; zc = z + h - r
    for k in range(n):
        a = math.pi * (k + 0.5) / n
        b.box(mat, (x + (r + 0.3) * math.cos(a), y, zc + (r + 0.3) * math.sin(a)), (0.6, esp, 0.55 * math.pi * (r + 0.3) / n * 1.9), rot=(0, -(a - math.pi / 2), 0), bevel=0.03)


def k_portao():
    """gatehouse: 2 torres redondas + bloco central com arco, grade levantada, portas abertas, estandartes."""
    b = B(); W, D, H = 9.0, 7.0, 11.0; vw, vh = 4.4, 5.6
    # bloco central em 3 partes (pilares + verga) deixando o vao
    pw = (W - vw) / 2
    for sx in (-1, 1): b.box('pedra_cinza', (sx * (vw / 2 + pw / 2), 0, H / 2), (pw, D, H))
    b.box('pedra_cinza', (0, 0, (vh + H) / 2), (vw, D, H - vh))
    arco(b, (0, -D / 2 - 0.15, 0), vw, vh, 0.5); arco(b, (0, D / 2 + 0.15, 0), vw, vh, 0.5)
    # preenche o topo do vao em arco (fundo)
    b.box('pedra_cinza', (0, 0, vh - 0.6), (vw, D - 0.4, 1.2))
    b.box('pedra_lisa', (0, 0, 0.03), (vw, D, 0.06))
    ameias(b, W, H, 0.7, y=-D / 2 + 0.35); ameias(b, W, H, 0.7, y=D / 2 - 0.35)
    b.box('pedra_lisa', (0, 0, H + 0.1), (W + 0.4, D + 0.4, 0.2))
    for sx in (-1, 1):
        torre(b, (sx * (W / 2 + 2.2), -0.6, 0), 3.8, 15.0, True, True, seed=sx + 5)
    # grade (portcullis) meio levantada
    for k in range(9):
        b.box('ferro', (-vw / 2 + 0.25 + k * (vw - 0.5) / 8, -D / 2 + 0.9, vh - 1.2), (0.1, 0.1, 2.4))
    for k in range(4):
        b.box('ferro', (0, -D / 2 + 0.9, vh - 2.3 + k * 0.6), (vw - 0.3, 0.1, 0.1))
    for k in range(9): b.cyl('ferro', (-vw / 2 + 0.25 + k * (vw - 0.5) / 8, -D / 2 + 0.9, vh - 2.5), 0.07, 0.25, seg=6, r2=0.0)
    # portas de madeira abertas para dentro
    for sx in (-1, 1):
        c = Vector((sx * (vw / 2 - 0.15), D / 2 - 1.0 + 1.0, vh * 0.45))
        b.box('porta', (sx * (vw / 2 - 0.1), D / 2 - 1.2, vh * 0.42), (0.18, 2.1, vh * 0.84), rot=(0, 0, 0), bevel=0.02)
        for zz in (1.0, 3.5): b.box('ferro', (sx * (vw / 2 - 0.22), D / 2 - 1.2, zz), (0.05, 2.0, 0.12))
    # estandartes pendurados na frente
    for sx in (-1, 1):
        b.box('bandeira', (sx * (vw / 2 + 1.2), -D / 2 - 0.08, H - 2.6), (1.2, 0.05, 3.6))
        b.box('ferro', (sx * (vw / 2 + 1.2), -D / 2 - 0.12, H - 0.75), (1.5, 0.08, 0.08))
        for k in range(3): b.box('bandeira', (sx * (vw / 2 + 1.2) + (k - 1) * 0.4, -D / 2 - 0.09, H - 4.55), (0.38, 0.05, 0.3), rot=(0, 0.785, 0))
    # tochas na entrada
    for sx in (-1, 1):
        b.box('ferro', (sx * (vw / 2 + 0.45), -D / 2 - 0.25, 3.2), (0.08, 0.4, 0.08))
        b.sphere('fogo', (sx * (vw / 2 + 0.45), -D / 2 - 0.45, 3.55), 0.15, sub=1, scale=(0.9, 0.9, 1.6), wob=0.3)
    return _fim(b, 'portao', vao=(vw, vh), largura=W + 2 * 6.0, luzes=[(-(vw / 2 + 0.45), -D / 2 - 0.45, 3.6), ((vw / 2 + 0.45), -D / 2 - 0.45, 3.6)])


def k_castelo():
    """castelo do morro: torre de menagem + torres de canto + muralha propria + torres finas com cones (aerea_1)."""
    b = B(); S = 26.0; Hm = 9.0
    for (cx, cy, L, rot) in ((0, -S / 2, S, 0), (0, S / 2, S, 0), (-S / 2, 0, S, 1), (S / 2, 0, S, 1)):
        if rot:
            b.box('pedra_cinza', (cx, cy, Hm / 2), (3.0, L, Hm))
            for k in range(int(L / 1.6)):
                b.box('pedra_cinza', (cx - 1.2 * (1 if cx < 0 else -1), cy - L / 2 + (k + 0.5) * L / int(L / 1.6), Hm + 0.55), (0.6, L / int(L / 1.6) * 0.55, 1.1), bevel=0.04)
        else:
            b.box('pedra_cinza', (cx, cy, Hm / 2), (L, 3.0, Hm))
            for k in range(int(L / 1.6)):
                b.box('pedra_cinza', (cx - L / 2 + (k + 0.5) * L / int(L / 1.6), cy - 1.2 * (1 if cy < 0 else -1), Hm + 0.55), (L / int(L / 1.6) * 0.55, 0.6, 1.1), bevel=0.04)
    for sx in (-1, 1):
        for sy in (-1, 1): torre(b, (sx * S / 2, sy * S / 2, 0), 3.2, 14.0, True, True, seed=sx * 3 + sy)
    # portao do castelo (frente -Y)
    b.box('pedra_cinza', (0, -S / 2 - 0.5, 6.0), (6.0, 4.0, 12.0)); arco(b, (0, -S / 2 - 2.6, 0), 3.0, 4.5, 0.4)
    b.box('porta', (0, -S / 2 - 2.55, 1.8), (2.6, 0.2, 3.6))
    ameias(b, 6.0, 12.0, 0.6, y=-S / 2 - 2.2)
    # torre de menagem
    kw, kh = 12.0, 24.0
    b.box('pedra_cinza', (0, 3.0, kh / 2), (kw, kw, kh), bevel=0.06)
    for z in (8.0, 16.0): b.box('pedra_lisa', (0, 3.0, z), (kw + 0.4, kw + 0.4, 0.35))
    for (o, u, nrm) in ((Vector((-kw / 2, 3 - kw / 2, 0)), Vector((1, 0, 0)), Vector((0, -1, 0))), (Vector((kw / 2, 3 - kw / 2, 0)), Vector((0, 1, 0)), Vector((1, 0, 0))),
                        (Vector((-kw / 2, 3 + kw / 2, 0)), Vector((0, -1, 0)), Vector((-1, 0, 0)))):
        for zz in (11.5, 19.5):
            for t in (kw * 0.25, kw * 0.75): K.janela(b, o, u, nrm, t, zz, ww=0.9, wh=1.8, moldura='pedra_lisa', venez=False)
    b.prism('azul_torre', (0, 3.0, kh), kw + 1.0, kw + 1.0, 7.0)
    for sx in (-1, 1):
        for sy in (-1, 1): torre(b, (sx * kw / 2, 3 + sy * kw / 2, kh - 10.0), 2.2, 13.0, True, True, seed=11 + sx + 2 * sy)
    torre(b, (-kw / 2 - 2.5, 3 + 1.0, 0), 2.6, 30.0, True, True, seed=40)
    b.box('bandeira', (0, 3.0 - kw / 2 - 0.1, kh - 5.0), (2.2, 0.06, 6.0))
    for k in range(3): b.box('bandeira', ((k - 1) * 0.73, 3.0 - kw / 2 - 0.11, kh - 8.1), (0.7, 0.05, 0.5), rot=(0, 0.785, 0))
    return _fim(b, 'castelo', pegada=(S + 8, S + 8))


def k_moinho():
    b = B()
    b.cyl('pedra', (0, 0, 3.5), 3.0, 7.0, seg=18, r2=2.4)
    b.cyl('palha', (0, 0, 8.4), 2.9, 3.4, seg=18, r2=0.3)
    b.cyl('madeira', (0, -2.9, 7.0), 0.35, 1.2, seg=10, rot=(math.pi / 2, 0, 0))
    for k in range(4):
        a = k * math.pi / 2 + 0.3
        c = Vector((math.cos(a) * 3.6, -3.4, 7.0 + math.sin(a) * 3.6))
        b.box('madeira', c, (7.2, 0.12, 0.18), rot=(0, -a, 0))
        cc = Vector((math.cos(a) * 4.2, -3.45, 7.0 + math.sin(a) * 4.2)) + Vector((-math.sin(a), 0, math.cos(a))) * 0.6
        b.box('reboco', cc, (5.0, 0.05, 1.1), rot=(0, -a, 0))
        for j in range(5):
            b.box('madeira_cl', cc + Vector((math.cos(a), 0, math.sin(a))) * (-2.4 + j * 1.2), (0.06, 0.07, 1.15), rot=(0, -a, 0))
    o, u, nrm = Vector((-2.9, -2.9, 0)), Vector((1, 0, 0)), Vector((0, -1, 0))
    b.box('porta', (0, -2.85, 1.2), (1.2, 0.2, 2.3)); b.box('madeira', (0, -2.95, 2.45), (1.5, 0.2, 0.2))
    return _fim(b, 'moinho', raio=3.2)


def k_ponte(L=13.0, W=4.6):
    """ponte de madeira da estrada sobre o riacho (ao longo de Y), levemente arqueada, como na ref prado_1."""
    b = B(); z = lambda t: 0.05 + 0.5 * math.sin(math.pi * t)
    n = int(L / 0.32)
    for k in range(n):
        t = (k + 0.5) / n; y = -L / 2 + t * L; dz = 0.5 * math.pi * math.cos(math.pi * t) / L
        b.box('madeira_cl' if k % 3 else 'madeira', (random.uniform(-0.05, 0.05), y, z(t)), (W + random.uniform(-0.1, 0.15), 0.29, 0.1), rot=(math.atan(dz), 0, 0), bevel=0.015)
    for sx in (-1, 1):  # vigas laterais sob o deck
        for k in range(8):
            t = (k + 0.5) / 8; y = -L / 2 + t * L; dz = 0.5 * math.pi * math.cos(math.pi * t) / L
            b.box('madeira', (sx * (W / 2 - 0.25), y, z(t) - 0.17), (0.22, L / 8 + 0.05, 0.24), rot=(math.atan(dz), 0, 0))
    ts = (0.0, 0.25, 0.5, 0.75, 1.0)
    for sx in (-1, 1):
        for t in ts:  # postes (descem ate a agua) e corrimao
            y = -L / 2 + t * L; b.box('madeira', (sx * (W / 2 + 0.05), y, z(t) - 0.4), (0.18, 0.18, 2.6), bevel=0.02)
            b.box('madeira', (sx * (W / 2 + 0.05), y, z(t) + 0.95), (0.24, 0.24, 0.1), bevel=0.02)
        for a, c_ in zip(ts, ts[1:]):
            ya, yb = -L / 2 + a * L, -L / 2 + c_ * L; za, zb = z(a), z(c_); ln = math.hypot(yb - ya, zb - za); ang = math.atan2(zb - za, yb - ya)
            for hz, th in ((0.88, 0.12), (0.45, 0.08)):
                b.box('madeira_cl', (sx * (W / 2 + 0.05), (ya + yb) / 2, (za + zb) / 2 + hz), (0.09, ln + 0.1, th), rot=(ang, 0, 0), bevel=0.01)
    for t in (0.33, 0.67):  # cavaletes dentro d'agua
        y = -L / 2 + t * L
        for sx in (-0.6, 0.6): b.box('madeira', (sx * W / 2, y, -0.6), (0.2, 0.2, 1.6))
        b.box('madeira', (0, y, z(t) - 0.35), (W, 0.2, 0.18))
    return _fim(b, 'ponte', comprimento=L)


def k_ponte_madeira(L=6.0, W=1.6):
    b = B()
    for k in range(int(L / 0.25)):
        b.box('madeira_cl', (0, -L / 2 + k * 0.25 + 0.12, 0.6), (W, 0.22, 0.08), bevel=0.01)
    for sy in (-L / 2, 0, L / 2):
        for sx in (-1, 1): b.box('madeira', (sx * W / 2, sy, 0.6), (0.12, 0.12, 1.8))
    for sx in (-1, 1): b.box('madeira_cl', (sx * W / 2, 0, 1.4), (0.08, L, 0.1))
    return _fim(b, 'ponte_madeira', comprimento=L)


def k_nuvem(nome, s=30.0, seed=0):
    b = B(); rnd = random.Random(seed)
    for j in range(3):
        T.blob(b, 'nuvem', ((j - 1) * s * 1.2, rnd.uniform(-0.2, 0.2) * s, rnd.uniform(-0.1, 0.2) * s), s * rnd.uniform(0.7, 1.0), n=6, seed=seed * 10 + j, sub=3, wob=0.12, flat=0.6)
    return _fim(b, nome)


# ------------------------------------------------------------------ TUDO
def gerar_tudo():
    import time; t = time.time(); feitos = []
    for f in (lambda: k_muralha(12.0), k_barril, k_barris, k_caixotes, k_carrinho, lambda: k_carroca(True), k_poste_lanterna, k_tocha, k_banco, k_poco, k_fonte,
              k_feno, k_cerca, k_placa_direcao, k_bigorna, k_cocho, k_vasos, k_moinho, k_ponte, k_ponte_madeira,
              lambda: k_barraca('toldo_verm', 1), lambda: k_barraca('toldo_azul', 2),
              lambda: k_arvore('arvore_g', 1.3, 1), lambda: k_arvore('arvore_m', 1.0, 2), lambda: k_arvore('arvore_p', 0.75, 3),
              lambda: k_pinheiro('pinheiro_g', 1.4, 4), lambda: k_pinheiro('pinheiro_m', 1.0, 5),
              lambda: k_arbusto('arbusto_a', 1.0, 6), lambda: k_arbusto('arbusto_b', 1.3, 7, False),
              lambda: k_rocha('rocha_a', 1.0, 8), lambda: k_rocha('rocha_b', 1.8, 9),
              k_taverna, k_ferraria, k_igreja, k_torre, k_portao, k_castelo,
              lambda: k_nuvem('nuvem_a', 30, 1), lambda: k_nuvem('nuvem_b', 40, 2), lambda: k_nuvem('nuvem_c', 24, 3)):
        ob = f(); feitos.append((ob.name, len(ob.data.polygons)))
    import ph_veg; importlib.reload(ph_veg); veg = ph_veg.aplicar()   # arvores/arbustos/rochas Poly Haven no lugar das geometricas
    return {'veg': veg, 'n': len(feitos), 's': round(time.time() - t, 1), 'polys': sum(p for _, p in feitos), 'maiores': sorted(feitos, key=lambda x: -x[1])[:5]}
