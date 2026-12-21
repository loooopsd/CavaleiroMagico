# kit_interior.py — kit de moveis/objetos e os 5 interiores do video 02 (slime). Mesmo estilo da cidade aprovada.
# Refs: biblioteca\refs\video02_flow\int_*.png (salas) e obj_cozinha.png / obj_loja.png (objetos).
# Materiais: paleta do kit da cidade (k_*, com as mesmas texturas Poly Haven; o luz_real converte em PBR) + especiais
# PBR diretos (ki_*: vidro, latao, giz, cera, chama, brilho de slime).
# Cada sala: sala_<nome>() num arquivo vazio -> colecao INT_<nome> (estatico juntado) + objetos de acao separados
# (INT_<nome>_<obj>, animaveis) + luzes + CAM_<nome> (1080x1920). luz(sala) liga a luz real + luzes da sala.
import bpy, bmesh, math, random, sys, importlib, os
from mathutils import Vector, Matrix, Euler
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import toon_lib as T
import kit_cidade as K

DIR = r'D:\medieval\biblioteca\cenarios\interiores'
B = T.Builder

def lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def hexcol(h): h = h.lstrip('#'); return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)

# ------------------------------------------------------------------ materiais
EXTRA_TEX = {
    'k_piso_tabua': dict(id='weathered_planks', escala=1.4, forca=0.85, croma=0.1, bump=0.45),
    'k_madeira_escura': dict(id='medieval_wood', escala=1.6, forca=0.85, croma=0.1, bump=0.4),
    'k_reboco_int': dict(id='plastered_wall_04', escala=2.0, forca=0.85, croma=0.0, bump=0.3),
    'k_pedra_int': dict(id='old_stone_wall', escala=1.8, forca=0.95, croma=0.2, bump=0.6),
    'k_pedra_piso': dict(id='monastery_stone_floor', escala=0.9, forca=0.9, croma=0.15, bump=0.5),
    'k_pano_tapete': dict(id='rough_linen', escala=0.6, forca=0.6, croma=0.0, bump=0.3),
    'k_saco_juta': dict(id='rough_linen', escala=0.5, forca=0.7, croma=0.0, bump=0.4),
}
for _n in ('azul', 'verm', 'amar', 'creme'): EXTRA_TEX['k_pano_tapete_' + _n] = dict(id='rough_linen', escala=0.6, forca=0.55, croma=0.0, bump=0.35)
for _i in range(7): EXTRA_TEX[f'k_pano_livro{_i}'] = dict(id='rough_linen', escala=0.3, forca=0.4, croma=0.0, bump=0.2)

def pmat(nome, hexc, rough=0.5, metal=0.0, coat=0.0, emit=None, transm=0.0, alpha=None, ior=1.45):
    m = bpy.data.materials.get(nome)
    if m: return m
    m = bpy.data.materials.new(nome); m.use_nodes = True; b = m.node_tree.nodes.get('Principled BSDF')
    def S(k, v):
        try: b.inputs[k].default_value = v
        except Exception: pass
    S('Base Color', hexcol(hexc)); S('Roughness', rough); S('Metallic', metal); S('Coat Weight', coat); S('IOR', ior)
    S('Transmission Weight', transm)
    if emit: S('Emission Color', hexcol(emit[0])); S('Emission Strength', emit[1])
    if alpha is not None: S('Alpha', alpha)
    if transm or alpha is not None:
        for a, v in (('use_raytrace_refraction', True), ('surface_render_method', 'DITHERED')):
            try: setattr(m, a, v)
            except Exception: pass
    m.diffuse_color = hexcol(hexc); return m

def mats():
    for k, v in EXTRA_TEX.items(): K.TEXMAP[k] = v
    M = dict(K.mats())
    t = K.toon_tex
    M['piso'] = t('k_piso_tabua', '#A8774A', pattern='madeira', pat={'escala': 1.5})
    M['madeira_esc'] = t('k_madeira_escura', '#5E3C22', pattern='madeira')
    M['reboco_int'] = t('k_reboco_int', '#EBD9B6', pattern='reboco')
    M['pedra_int'] = t('k_pedra_int', '#9C8F7E', pattern='pedra', pat={'junta': '#4E453C'})
    M['pedra_piso'] = t('k_pedra_piso', '#A08B70', pattern='pedra', pat={'junta': '#5E5348'})
    M['tapete'] = t('k_pano_tapete', '#A8342C', pattern='listras', pat={'cor2': '#E8B44A', 'larg': 0.25})
    M['juta'] = t('k_saco_juta', '#C2A676')
    M['livro'] = t('k_pano_livro', '#8C2F2A', vary=['#8C2F2A', '#2F4F8C', '#3E7A3A', '#7A4A1E', '#5B3A7A', '#B88A2E'], brush=0.03)
    for i, cc in enumerate(['#8C2F2A', '#2F4F8C', '#3E7A3A', '#7A4A1E', '#5B3A7A', '#B88A2E', '#2E6E6A']):
        M[f'livro{i}'] = t(f'k_pano_livro{i}', cc, brush=0.03)
    for i, cc in enumerate(['#C8683E', '#B9874E', '#8E5A3A', '#D9A35E']): M[f'cer{i}'] = t(f'k_ceramica{i}', cc, brush=0.0)
    M['tapete_azul'] = t('k_pano_tapete_azul', '#3A5578'); M['tapete_verm'] = t('k_pano_tapete_verm', '#9E3B2C')
    M['tapete_amar'] = t('k_pano_tapete_amar', '#C99A48'); M['tapete_creme'] = t('k_pano_tapete_creme', '#E9D6A8')
    M['papel'] = t('k_pergaminho_papel', '#EBDDB5', brush=0.0); M['globo'] = t('k_globo', '#C9B27A', brush=0.15, brush_scale=3)
    M['queijo'] = t('k_queijo', '#F2C14E', brush=0.0); M['linguica'] = t('k_linguica', '#9A3A26', brush=0.0)
    M['pepino'] = t('k_repolho_pepino', '#3F8A2E', brush=0.0); M['frango'] = t('k_pao_frango', '#C9752E', brush=0.0)
    M['ensopado'] = t('k_pao_ensopado', '#A0552A', brush=0.0); M['alho'] = t('k_pao_alho', '#F1E6CF', brush=0.0)
    M['erva'] = t('k_folha_erva', '#5E8E35', brush=0.0); M['sal'] = t('k_reboco_sal', '#FAFAF6', brush=0.0)
    M['corda'] = t('k_saco_corda', '#A88A5A')
    M['escudo'] = t('k_placa_escudo', '#2F5FC4', vary=['#2F5FC4', '#C23A30', '#3E8A4A'], pattern='madeira')
    M['ki_pocao_roxo'] = pmat('ki_pocao_roxo', '#9A4FD0', 0.1, transm=0.6, coat=1.0); M['ki_pocao_verm'] = pmat('ki_pocao_verm', '#D0384A', 0.1, transm=0.6, coat=1.0)
    M['ki_pocao_azul'] = pmat('ki_pocao_azul', '#3F7AE0', 0.1, transm=0.6, coat=1.0)
    M['ki_vidro'] = pmat('ki_vidro', '#DFF2EC', 0.05, coat=1.0, alpha=0.28)
    M['ki_vidro_verde'] = pmat('ki_vidro_verde', '#9BD8A8', 0.03, transm=0.95, ior=1.45)
    M['ki_latao'] = pmat('ki_latao', '#D8A946', 0.22, 1.0)
    M['ki_ouro'] = pmat('ki_ouro', '#F2C24A', 0.18, 1.0)
    M['ki_aco'] = pmat('ki_aco', '#C9CED4', 0.2, 1.0)
    M['ki_estanho'] = pmat('ki_estanho', '#A9ADB2', 0.32, 1.0)
    M['ki_giz'] = pmat('ki_giz', '#F4F4EE', 0.95, emit=('#FFFFFF', 0.15))
    M['ki_lousa'] = pmat('ki_lousa', '#253229', 0.85)
    M['ki_cera'] = pmat('ki_cera', '#F3E6C8', 0.45, coat=0.2)
    M['ki_chama'] = pmat('ki_chama', '#FFB347', 0.5, emit=('#FFB04A', 4.5))
    M['ki_brasa'] = pmat('ki_brasa', '#FF6A1E', 0.6, emit=('#FF5A14', 3.0))
    M['ki_slime_luz'] = pmat('ki_slime_luz', '#7CF03A', 0.2, emit=('#7CF03A', 8.0), transm=0.0)
    M['ki_espuma'] = pmat('ki_espuma', '#FFF4DA', 0.7)
    M['ki_teia'] = pmat('ki_teia', '#E8ECEE', 0.6, alpha=0.35)
    M['ki_ceramica_bco'] = pmat('ki_ceramica_bco', '#EFE8DA', 0.35, coat=0.3)
    M['ki_meia_verm'] = pmat('ki_meia_verm', '#D23A36', 0.85); M['ki_meia_bco'] = pmat('ki_meia_bco', '#F4F0E8', 0.85)
    M['ki_couro_bota'] = pmat('ki_couro_bota', '#6A4022', 0.55, coat=0.15)
    return M

def coll(nome, pai=None):
    c = bpy.data.collections.get(nome) or bpy.data.collections.new(nome)
    p = pai or bpy.context.scene.collection
    if c.name not in [x.name for x in p.children]: p.children.link(c)
    return c

def fim(b, nome, C, M, loc=(0, 0, 0)):
    ob = b.obj(nome, C, M); ob.location = loc
    for p in ob.data.polygons: p.use_smooth = p.use_smooth
    return ob

# ------------------------------------------------------------------ props (desenham num Builder; c = ponto no chao/apoio)
def mesa(b, c, L=1.8, W=0.9, H=0.78, mat='madeira', redonda=False):
    x, y, z = c
    if redonda:
        b.cyl(mat, (x, y, z + H - 0.03), L / 2, 0.06, seg=24); b.cyl(mat, (x, y, z + H / 2), 0.07, H, seg=10)
        b.cyl(mat, (x, y, z + 0.03), 0.32, 0.06, seg=16); return
    b.box(mat, (x, y, z + H - 0.035), (L, W, 0.07), bevel=0.012)
    for sx in (-1, 1):
        for sy in (-1, 1): b.box(mat, (x + sx * (L / 2 - 0.09), y + sy * (W / 2 - 0.09), z + (H - 0.07) / 2), (0.08, 0.08, H - 0.07))
    b.box(mat, (x, y, z + 0.18), (L - 0.2, 0.05, 0.05))

def cadeira(b, c, rot=0.0, mat='madeira'):
    x, y, z = c; R = Matrix.Rotation(rot, 3, 'Z')
    def P(dx, dy, dz): v = R @ Vector((dx, dy, dz)); return (x + v.x, y + v.y, z + v.z)
    b.box(mat, P(0, 0, 0.46), (0.44, 0.42, 0.05), rot=(0, 0, rot), bevel=0.01)
    for sx in (-1, 1):
        for sy in (-1, 1): b.box(mat, P(sx * 0.18, sy * 0.17, 0.22), (0.05, 0.05, 0.44), rot=(0, 0, rot))
        b.box(mat, P(sx * 0.18, 0.18, 0.72), (0.05, 0.05, 0.52), rot=(0, 0, rot))
    b.box(mat, P(0, 0.18, 0.86), (0.42, 0.04, 0.14), rot=(0, 0, rot)); b.box(mat, P(0, 0.18, 0.66), (0.42, 0.04, 0.08), rot=(0, 0, rot))

def banquinho(b, c, mat='madeira'):
    x, y, z = c; b.cyl(mat, (x, y, z + 0.47), 0.2, 0.06, seg=16)
    for k in range(3):
        a = k * 2.094; b.cyl(mat, (x + 0.12 * math.cos(a), y + 0.12 * math.sin(a), z + 0.22), 0.025, 0.46, seg=6, rot=(0.12 * math.sin(a), -0.12 * math.cos(a), 0))

def banco(b, c, L=1.6, rot=0.0, mat='madeira'):
    x, y, z = c; R = Matrix.Rotation(rot, 3, 'Z')
    b.box(mat, (x, y, z + 0.45), (L, 0.32, 0.06), rot=(0, 0, rot), bevel=0.01)
    for s in (-1, 1):
        v = R @ Vector((s * (L / 2 - 0.15), 0, 0)); b.box(mat, (x + v.x, y + v.y, z + 0.21), (0.06, 0.28, 0.42), rot=(0, 0, rot))

def balcao(b, c, L=2.4, W=0.6, H=1.0, rot=0.0):
    x, y, z = c
    b.box('madeira_esc', (x, y, z + H / 2), (L, W, H) if rot == 0 else (W, L, H), bevel=0.02)
    b.box('madeira', (x, y, z + H + 0.03), ((L + 0.12, W + 0.12, 0.06) if rot == 0 else (W + 0.12, L + 0.12, 0.06)), bevel=0.015)

def prateleira(b, c, L=2.0, niveis=3, H=2.0, P=0.35, mat='madeira', parede_y=True):
    """estante encostada na parede (fundo em +y se parede_y, senao em +x)."""
    x, y, z = c
    if parede_y:
        for s in (-1, 1): b.box(mat, (x + s * L / 2, y, z + H / 2), (0.05, P, H))
        for i in range(niveis + 1): b.box(mat, (x, y, z + 0.1 + i * (H - 0.15) / niveis), (L, P, 0.04))
    else:
        for s in (-1, 1): b.box(mat, (x, y + s * L / 2, z + H / 2), (P, 0.05, H))
        for i in range(niveis + 1): b.box(mat, (x, y, z + 0.1 + i * (H - 0.15) / niveis), (P, L, 0.04))
    return [z + 0.1 + i * (H - 0.15) / niveis + 0.02 for i in range(niveis)]

def livros(b, c, L=1.0, eixo='x', seed=0):
    rnd = random.Random(seed); x, y, z = c; pos = -L / 2
    while pos < L / 2 - 0.05:
        w = rnd.uniform(0.035, 0.07); h = rnd.uniform(0.2, 0.3); d = rnd.uniform(0.17, 0.24); inc = rnd.choice((0, 0, 0, 0.18))
        cc = (x + pos + w / 2, y, z + h / 2) if eixo == 'x' else (x, y + pos + w / 2, z + h / 2)
        size = (w, d, h) if eixo == 'x' else (d, w, h)
        b.box(f'livro{rnd.randrange(7)}', cc, size, rot=((0, inc, 0) if eixo == 'x' else (inc, 0, 0)), bevel=0.004); pos += w + 0.004

def pote(b, c, r=0.1, h=0.22, mat='ceramica', seed=0):
    x, y, z = c
    b.sphere(mat, (x, y, z + h * 0.45), r, sub=2, scale=(1, 1, h / (2 * r) * 1.1))
    b.cyl(mat, (x, y, z + h * 0.92), r * 0.5, h * 0.18, seg=14)

def jarra(b, c, s=1.0, mat='ceramica'):
    x, y, z = c
    b.sphere(mat, (x, y, z + 0.13 * s), 0.11 * s, sub=2, scale=(1, 1, 1.25)); b.cyl(mat, (x, y, z + 0.28 * s), 0.05 * s, 0.1 * s, r2=0.065 * s, seg=12)
    b.box(mat, (x + 0.12 * s, y, z + 0.2 * s), (0.03 * s, 0.025 * s, 0.13 * s))

def caneca(b, c, s=1.0, mat='madeira', espuma=True):
    x, y, z = c
    b.cyl(mat, (x, y, z + 0.08 * s), 0.055 * s, 0.16 * s, seg=14)
    b.box(mat, (x + 0.07 * s, y, z + 0.08 * s), (0.025 * s, 0.02 * s, 0.1 * s))
    for dz in (0.03, 0.13): b.cyl('ferro', (x, y, z + dz * s), 0.058 * s, 0.015 * s, seg=14)
    if espuma: b.sphere('ki_espuma', (x, y, z + 0.165 * s), 0.055 * s, sub=1, scale=(1, 1, 0.45), wob=0.2)

def prato(b, c, comida=None, seed=0):
    x, y, z = c
    b.cyl('ki_ceramica_bco', (x, y, z + 0.012), 0.13, 0.024, seg=20, r2=0.15)
    if comida == 'frango':
        b.sphere('frango', (x, y, z + 0.06), 0.07, sub=2, scale=(1.3, 1, 0.7), wob=0.15, seed=seed)
        b.cyl('alho', (x + 0.08, y + 0.02, z + 0.05), 0.012, 0.08, rot=(0, 1.2, 0.3))
    elif comida == 'pao':
        b.sphere('pao', (x, y, z + 0.06), 0.08, sub=2, scale=(1.2, 1, 0.6), wob=0.1, seed=seed)
    elif comida == 'ensopado':
        b.cyl('ki_ceramica_bco', (x, y, z + 0.05), 0.09, 0.08, seg=18, r2=0.11); b.cyl('ensopado', (x, y, z + 0.085), 0.095, 0.01, seg=18)

def garfo(b, c, s=1.0, rot=0.0):
    x, y, z = c; R = Matrix.Rotation(rot, 3, 'Z')
    v = R @ Vector((0.08 * s, 0, 0)); b.box('ki_aco', (x - v.x, y - v.y, z + 0.006), (0.16 * s, 0.012 * s, 0.008), rot=(0, 0, rot))
    for k in (-1.5, -0.5, 0.5, 1.5):
        w = R @ Vector((0.03 * s, k * 0.008 * s, 0)); b.box('ki_aco', (x + w.x, y + w.y, z + 0.006), (0.06 * s, 0.004 * s, 0.006), rot=(0, 0, rot))

def faca(b, c, rot=0.0):
    x, y, z = c; R = Matrix.Rotation(rot, 3, 'Z'); v = R @ Vector((0.07, 0, 0))
    b.box('ki_aco', (x + v.x, y + v.y, z + 0.006), (0.14, 0.028, 0.006), rot=(0, 0, rot)); b.box('madeira_esc', (x - v.x, y - v.y, z + 0.012), (0.1, 0.024, 0.022), rot=(0, 0, rot), bevel=0.005)

def vela(b, c, h=0.16, castical=True):
    x, y, z = c
    if castical: b.cyl('ki_latao', (x, y, z + 0.01), 0.06, 0.02, seg=16); b.cyl('ki_latao', (x, y, z + 0.03), 0.025, 0.03, seg=12)
    z0 = z + (0.045 if castical else 0)
    b.cyl('ki_cera', (x, y, z0 + h / 2), 0.022, h, seg=12)
    b.sphere('ki_cera', (x + 0.018, y, z0 + h * 0.8), 0.008, sub=1, scale=(1, 1, 3))
    b.sphere('ki_chama', (x, y, z0 + h + 0.025), 0.013, sub=2, scale=(1, 1, 2.2))
    return (x, y, z0 + h + 0.03)

def saco(b, c, s=1.0, aberto=False, seed=0, mat='juta'):
    x, y, z = c
    b.sphere(mat, (x, y, z + 0.27 * s), 0.27 * s, sub=2, scale=(1, 0.9, 1.15), wob=0.12, seed=seed)
    if aberto:
        b.ring(mat, (x, y, z + 0.5 * s), 0.17 * s, 0.13 * s, 0.08 * s, seg=16)
        b.sphere('sal', (x, y, z + 0.52 * s), 0.15 * s, sub=2, scale=(1, 1, 0.35), wob=0.1)
    else:
        b.cyl(mat, (x, y, z + 0.58 * s), 0.07 * s, 0.12 * s, seg=8); b.cyl('corda', (x, y, z + 0.55 * s), 0.08 * s, 0.025 * s, seg=8)

def monte_sal(b, c, r=0.25):
    x, y, z = c; b.sphere('sal', (x, y, z), r, sub=2, scale=(1, 1, 0.3), wob=0.2)

def barril(b, c, s=1.0, aberto=False, deitado=False):
    x, y, z = c
    rot = (math.pi / 2, 0, 0) if deitado else (0, 0, 0)
    cz = z + (0.34 * s if deitado else 0.45 * s)
    b.cyl('madeira_cl', (x, y, cz), 0.3 * s, 0.9 * s, seg=16, rot=rot); b.cyl('madeira_cl', (x, y, cz), 0.34 * s, 0.4 * s, seg=16, rot=rot)
    for dz in (-0.33, 0.33):
        if deitado: b.cyl('ferro', (x, y + dz * s, cz), 0.32 * s, 0.05 * s, seg=16, rot=rot)
        else: b.cyl('ferro', (x, y, cz + dz * s), 0.32 * s, 0.05 * s, seg=16)
    if aberto and not deitado: b.cyl('madeira_esc', (x, y, z + 0.86 * s), 0.27 * s, 0.02 * s, seg=16)

def caixote(b, c, s=0.5, rot=0.0):
    x, y, z = c
    b.box('madeira_cl', (x, y, z + s / 2), (s, s, s), rot=(0, 0, rot), bevel=0.015)
    for dz in (0.05, s - 0.05): b.box('madeira', (x, y, z + dz), (s + 0.02, s + 0.02, 0.06), rot=(0, 0, rot))
    b.box('madeira', (x, y, z + s / 2), (s * 1.3, s + 0.025, 0.06), rot=(0.0, 0.785, rot))

def pendurados(b, c, tipo='alho', n=5, L=1.2, eixo='x', seed=0):
    rnd = random.Random(seed); x, y, z = c
    b.cyl('madeira', (x, y, z), 0.025, L, seg=8, rot=((0, math.pi / 2, 0) if eixo == 'x' else (math.pi / 2, 0, 0)))
    for i in range(n):
        t = -L / 2 + L * (i + 0.5) / n; px, py = (x + t, y) if eixo == 'x' else (x, y + t)
        dl = rnd.uniform(0.15, 0.35); b.cyl('corda', (px, py, z - dl / 2), 0.006, dl, seg=4)
        if tipo == 'alho':
            for k in range(3): b.sphere('alho', (px + rnd.uniform(-0.04, 0.04), py + rnd.uniform(-0.04, 0.04), z - dl - 0.04 * k), 0.045, sub=1, scale=(1, 1, 0.85))
        elif tipo == 'erva': b.sphere('erva', (px, py, z - dl - 0.08), 0.08, sub=1, scale=(0.6, 0.6, 1.5), wob=0.4, seed=i)
        elif tipo == 'linguica':
            for k in range(3): b.cyl('linguica', (px, py, z - dl - 0.07 - 0.15 * k), 0.03, 0.14, seg=8)
        elif tipo == 'queijo': b.cyl('queijo', (px, py, z - dl - 0.07), 0.13, 0.12, seg=18, rot=(math.pi / 2, 0, 0))
        elif tipo == 'panela':
            b.cyl('ferro', (px, py, z - dl - 0.1), 0.12, 0.08, seg=16, rot=(math.pi / 2, 0, 0))

def lareira(b, c, w=1.8, h=1.6, rot_y=True, fogo=True):
    """lareira de pedra na parede do fundo (abertura para -y)."""
    x, y, z = c
    for s in (-1, 1): b.box('pedra_base', (x + s * (w / 2 - 0.2), y, z + h / 2), (0.4, 0.6, h), bevel=0.03)
    b.box('pedra_base', (x, y, z + h - 0.15), (w, 0.62, 0.3), bevel=0.03); b.box('madeira_esc', (x, y - 0.32, z + h + 0.04), (w + 0.2, 0.3, 0.1))
    b.box('pedra_base', (x, y + 0.2, z + h + 0.9), (w * 0.7, 0.5, 1.8), taper=(0.7, 0.9))
    b.box('pedra_piso', (x, y - 0.1, z + 0.05), (w, 0.8, 0.1))
    b.box('ferro', (x, y + 0.22, z + h / 2), (w - 0.6, 0.06, h - 0.2))   # fundo de fuligem
    for s_ in (-1, 1): b.box('ferro', (x + s_ * (w / 2 - 0.42), y, z + h / 2 - 0.1), (0.03, 0.5, h - 0.4))
    if fogo:
        for k in range(3): b.cyl('tronco', (x - 0.2 + 0.2 * k, y, z + 0.15), 0.07, 0.6, rot=(0, math.pi / 2, 0.4 * (k - 1)))
        for k in range(5):
            b.sphere('ki_chama', (x - 0.25 + 0.12 * k, y - 0.02, z + 0.35), 0.1, sub=2, scale=(0.7, 0.6, 2.0 - 0.3 * abs(k - 2)), wob=0.3, seed=k)
        b.sphere('ki_brasa', (x, y, z + 0.15), 0.3, sub=2, scale=(1.3, 0.6, 0.3), wob=0.3)
    return (x, y - 0.1, z + 0.5)

def caldeirao(b, c):
    x, y, z = c
    b.sphere('ferro', (x, y, z + 0.32), 0.3, sub=3, scale=(1, 1, 0.85)); b.cyl('ensopado', (x, y, z + 0.5), 0.24, 0.02, seg=20)
    b.ring('ferro', (x, y, z + 0.48), 0.27, 0.24, 0.05, seg=24)
    for k in range(3): b.cyl('ferro', (x + 0.75 * 0.2 * math.cos(k * 2.09), y + 0.15 * math.sin(k * 2.09), z + 0.06), 0.03, 0.14, seg=6)

def quadro_giz(b, c, w=1.8, h=1.1, parede_y=True):
    """lousa na parede do fundo (x centro, y = face da parede, z centro)."""
    x, y, z = c
    b.box('madeira_esc', (x, y - 0.03, z), (w + 0.14, 0.05, h + 0.14), bevel=0.01)
    b.box('ki_lousa', (x, y - 0.06, z), (w, 0.02, h))
    b.box('madeira_esc', (x, y - 0.12, z - h / 2 - 0.06), (w * 0.8, 0.12, 0.04))
    b.box('ki_giz', (x + 0.3, y - 0.14, z - h / 2 - 0.03), (0.08, 0.02, 0.02))

def desenho_slime(C, c, M, escala=0.5):
    """desenho de giz do slime (curvas grossas) na lousa: c = centro, voltado para -y."""
    cu = bpy.data.curves.new('INT_desenho_slime', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.012 * escala / 0.5; cu.bevel_resolution = 1
    def linha(pts, fechado=False):
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for i, (px, pz) in enumerate(pts): sp.points[i].co = (px * escala, 0, pz * escala, 1)
        sp.use_cyclic_u = fechado
    dome = [(math.cos(a) * 0.62, 0.05 + math.sin(a) * 0.75) for a in [math.pi * k / 24 for k in range(25)]]
    linha([(-0.66, 0.0)] + dome[::-1][:-1] + [(0.66, 0.0)] + [(-0.66, 0.0)])
    for sx in (-0.2, 0.2): linha([(sx + 0.05 * math.cos(a), 0.42 + 0.08 * math.sin(a)) for a in [6.283 * k / 10 for k in range(11)]])
    linha([(-0.15, 0.22), (-0.05, 0.16), (0.05, 0.16), (0.15, 0.22)])
    linha([(0.55, 0.25), (0.9, 0.45)]); linha([(0.9, 0.45), (0.82, 0.43)]); linha([(0.9, 0.45), (0.86, 0.37)])   # seta
    ob = bpy.data.objects.new('INT_desenho_slime', cu); C.objects.link(ob); ob.location = c; cu.materials.append(M['ki_giz'])
    return ob

def balanca(b, c, s=1.0):
    x, y, z = c
    b.cyl('ki_latao', (x, y, z + 0.015 * s), 0.09 * s, 0.03 * s, seg=16); b.cyl('ki_latao', (x, y, z + 0.22 * s), 0.012 * s, 0.4 * s, seg=8)
    b.box('ki_latao', (x, y, z + 0.42 * s), (0.5 * s, 0.02 * s, 0.02 * s))
    for sx in (-1, 1):
        for k in range(3):
            a = k * 2.094; b.cyl('ki_latao', (x + sx * 0.25 * s + 0.05 * s * math.cos(a), y + 0.05 * s * math.sin(a), z + 0.33 * s), 0.002, 0.18 * s, seg=4)
        b.cyl('ki_latao', (x + sx * 0.25 * s, y, z + 0.24 * s), 0.09 * s, 0.03 * s, seg=18, r2=0.06 * s)

def moedas(b, c, n=3, espalhadas=False, seed=0):
    rnd = random.Random(seed); x, y, z = c
    for i in range(n):
        if espalhadas: px, py, pz = x + rnd.uniform(-0.1, 0.1), y + rnd.uniform(-0.08, 0.08), z
        else: px, py, pz = x + rnd.uniform(-0.004, 0.004), y + rnd.uniform(-0.004, 0.004), z + i * 0.012
        b.cyl('ki_ouro', (px, py, pz + 0.006), 0.035, 0.012, seg=18)

def pote_vidro(b, c, r=0.08, h=0.2, brilho=True):
    x, y, z = c
    b.cyl('ki_vidro', (x, y, z + h / 2), r, h, seg=16); b.cyl('madeira_cl', (x, y, z + h + 0.015), r * 0.85, 0.03, seg=16)
    if brilho: b.sphere('ki_slime_luz', (x, y, z + r * 0.6), r * 0.82, sub=2, scale=(1, 1, 0.8))

def escada(b, c, n=10, larg=1.0, deg_h=0.24, deg_p=0.3, mat='pedra_int'):
    """degraus descendo em +y (o topo em c)."""
    x, y, z = c
    for i in range(n):
        zz = z - i * deg_h; b.box(mat, (x, y + i * deg_p, zz - deg_h / 2 - 0.0), (larg, deg_p + 0.02, deg_h), bevel=0.02)
        b.box(mat, (x, y + i * deg_p, (zz - deg_h + (z - n * deg_h)) / 2 - deg_h / 2), (larg, deg_p, max(0.01, zz - deg_h - (z - n * deg_h))))

def teia(C, M, c, s=0.5, rot=(0, 0, 0)):
    me = bpy.data.meshes.new('teia'); bm = bmesh.new(); cen = bm.verts.new((0, 0, 0)); raios = []
    for k in range(7):
        a = k / 6 * math.pi / 2; raios.append([bm.verts.new((math.cos(a) * s * r, 0, -math.sin(a) * s * r)) for r in (0.25, 0.5, 0.75, 1.0)])
    for k in range(6):
        for j in range(3):
            v = [raios[k][j], raios[k][j + 1], raios[k + 1][j + 1], raios[k + 1][j]]; bm.faces.new(v)
    bm.to_mesh(me); bm.free(); me.materials.append(M['ki_teia'])
    ob = bpy.data.objects.new('INT_teia', me); C.objects.link(ob); ob.location = c; ob.rotation_euler = rot
    w = ob.modifiers.new('fios', 'WIREFRAME'); w.thickness = 0.004; return ob

def texto(C, M, txt, c, tam=0.18, mat='madeira_esc', rot=(math.pi / 2, 0, 0), prof=0.01):
    fonte = None
    for f in (r'C:\Windows\Fonts\georgiab.ttf', r'C:\Windows\Fonts\timesbd.ttf'):
        if os.path.exists(f): fonte = bpy.data.fonts.load(f, check_existing=True); break
    cu = bpy.data.curves.new('INT_texto_' + txt, 'FONT'); cu.body = txt; cu.size = tam; cu.extrude = prof; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    if fonte: cu.font = fonte
    ob = bpy.data.objects.new('INT_texto_' + txt, cu); C.objects.link(ob); ob.location = c; ob.rotation_euler = rot
    cu.materials.append(M[mat]); return ob

def placa_sal(C, M, c):
    """placa pendurada 'SAL 3' + 3 moedas desenhadas, voltada para -y."""
    b = B(); x, y, z = c
    b.box('placa', (x, y, z), (0.9, 0.05, 0.42), bevel=0.02)
    for s in (-1, 1): b.cyl('corda', (x + s * 0.35, y, z + 0.4), 0.008, 0.4, seg=6)
    for k in range(3): b.cyl('ki_ouro', (x + 0.12 + k * 0.1, y - 0.03, z - 0.08), 0.035, 0.01, seg=16, rot=(math.pi / 2, 0, 0))
    ob = b.obj('INT_mercearia_placa', C, M)
    t = texto(C, M, 'SAL 3', (x - 0.12, y - 0.03, z + 0.05), 0.2, 'madeira_esc'); t.parent = ob; t.matrix_parent_inverse = ob.matrix_world.inverted()
    return ob

def tapete(b, c, w=2.4, d=1.6):
    x, y, z = c; b.box('tapete', (x, y, z + 0.006), (w, d, 0.012), bevel=0.004)

def globo(b, c, alto=0.0):
    x, y, z = c
    if alto:
        for k in range(3):
            a = k * 2.094; b.cyl('madeira_esc', (x + 0.12 * math.cos(a), y + 0.12 * math.sin(a), z + alto / 2), 0.02, alto, seg=6, rot=(-0.25 * math.sin(a), 0.25 * math.cos(a), 0))
        z += alto
    b.cyl('madeira_esc', (x, y, z + 0.03), 0.1, 0.06, seg=16); b.cyl('ki_latao', (x, y, z + 0.17), 0.012, 0.24, seg=6)
    b.sphere('globo', (x, y, z + 0.32), 0.15, sub=3); b.ring('ki_latao', (x, y, z + 0.32), 0.165, 0.155, 0.012, seg=32)

def garrafas(b, c, n=5, seed=0):
    rnd = random.Random(seed); x, y, z = c
    cores = ['ki_slime_luz', 'ki_vidro_verde', 'ki_vidro', 'ceramica']
    for i in range(n):
        px = x + (i - n / 2) * 0.11; h = rnd.uniform(0.14, 0.24); m = rnd.choice(cores)
        b.sphere(m, (px, y, z + h * 0.35), 0.05, sub=2, scale=(1, 1, 1.2)); b.cyl(m, (px, y, z + h * 0.8), 0.016, h * 0.4, seg=8)
        b.cyl('madeira_cl', (px, y, z + h + 0.01), 0.018, 0.03, seg=8)

def pergaminhos(b, c, n=4, seed=0):
    rnd = random.Random(seed); x, y, z = c
    for i in range(n): b.cyl('ki_cera', (x + rnd.uniform(-0.25, 0.25), y + rnd.uniform(-0.1, 0.1), z + 0.03 + 0.05 * (i % 2)), 0.03, 0.32, seg=10, rot=(0, math.pi / 2, rnd.uniform(-0.6, 0.6)))

def lustre(b, c, r=0.6, n=6):
    x, y, z = c; b.ring('ferro', (x, y, z), r, r - 0.04, 0.04, seg=32)
    for k in range(4):
        a = k * math.pi / 2; b.cyl('ferro', (x + r / 2 * math.cos(a), y + r / 2 * math.sin(a), z + 0.45), 0.008, 1.0, seg=4, rot=(0.5 * math.sin(a), -0.5 * math.cos(a), 0))
    pts = []
    for k in range(n):
        a = k * 2 * math.pi / n; pts.append(vela(b, (x + r * math.cos(a), y + r * math.sin(a), z + 0.02), 0.12, castical=False))
    return pts

def lanterna_parede(b, c, nrm=(0, -1, 0)):
    x, y, z = c; nx, ny = nrm[0] * 0.18, nrm[1] * 0.18
    b.box('ferro', (x + nx / 2, y + ny / 2, z + 0.15), (0.04 + abs(nx), 0.04 + abs(ny), 0.03))
    b.box('ferro', (x + nx, y + ny, z), (0.16, 0.16, 0.22), bevel=0.01)
    b.sphere('ki_chama', (x + nx, y + ny, z - 0.01), 0.04, sub=2, scale=(1, 1, 1.6))
    return (x + nx * 1.3, y + ny * 1.3, z)

def escudo_parede(b, c, s=0.35):
    x, y, z = c; b.cyl('escudo', (x, y, z), s, 0.04, seg=24, rot=(math.pi / 2, 0, 0)); b.cyl('ferro', (x, y - 0.03, z), s * 0.25, 0.04, seg=16, rot=(math.pi / 2, 0, 0))

def pepino(b, c, rot=0.0):
    x, y, z = c; b.cyl('pepino', (x, y, z + 0.025), 0.025, 0.2, seg=12, rot=(0, math.pi / 2, rot))
    for s in (-1, 1):
        v = Matrix.Rotation(rot, 3, 'Z') @ Vector((s * 0.1, 0, 0)); b.sphere('pepino', (x + v.x, y + v.y, z + 0.025), 0.025, sub=1)

def tabua_corte(b, c, rot=0.0):
    x, y, z = c; b.box('madeira_cl', (x, y, z + 0.015), (0.45, 0.28, 0.03), rot=(0, 0, rot), bevel=0.008); return (x, y, z + 0.03)

def maca(b, c, mordida=False):
    x, y, z = c; b.sphere('maca', (x, y, z + 0.045), 0.045, sub=2, scale=(1, 1, 0.92))
    b.cyl('tronco', (x, y, z + 0.095), 0.004, 0.025, seg=4)
    if mordida: b.sphere('alho', (x + 0.035, y - 0.01, z + 0.05), 0.022, sub=1)

def bota(b, c, rot=0.0):
    x, y, z = c; R = Matrix.Rotation(rot, 3, 'Z'); v = R @ Vector((0.07, 0, 0))
    b.cyl('ki_couro_bota', (x, y, z + 0.16), 0.055, 0.3, seg=14); b.box('ki_couro_bota', (x + v.x, y + v.y, z + 0.04), (0.22, 0.1, 0.08), rot=(0, 0, rot), bevel=0.03)
    b.cyl('ki_couro_bota', (x, y, z + 0.31), 0.065, 0.04, seg=14)

def meia(b, c):
    """meia listrada (vermelho/branco) em pe."""
    x, y, z = c
    for i in range(8): b.cyl('ki_meia_verm' if i % 2 == 0 else 'ki_meia_bco', (x, y, z + 0.03 + i * 0.035), 0.045, 0.035, seg=12)
    b.sphere('ki_meia_verm', (x + 0.06, y, z + 0.03), 0.045, sub=2, scale=(1.6, 0.9, 0.7))

def pao(b, c): x, y, z = c; b.sphere('pao', (x, y, z + 0.06), 0.11, sub=2, scale=(1.15, 1, 0.6), wob=0.08)

def tapete_ornado(b, c, w=2.6, d=1.8):
    """tapete oriental: borda azul, campo vermelho, losango amarelo, medalhao e franjas."""
    x, y, z = c
    b.box('tapete_azul', (x, y, z + 0.005), (w, d, 0.01))
    b.box('tapete_amar', (x, y, z + 0.008), (w - 0.16, d - 0.16, 0.01))
    b.box('tapete_verm', (x, y, z + 0.011), (w - 0.26, d - 0.26, 0.01))
    k = min(w, d) * 0.5
    b.box('tapete_amar', (x, y, z + 0.014), (k, k, 0.01), rot=(0, 0, math.pi / 4))
    b.box('tapete_azul', (x, y, z + 0.017), (k * 0.7, k * 0.7, 0.01), rot=(0, 0, math.pi / 4))
    b.cyl('tapete_verm', (x, y, z + 0.02), k * 0.28, 0.01, seg=24); b.cyl('tapete_amar', (x, y, z + 0.023), k * 0.12, 0.01, seg=16)
    for sx in (-1, 1):
        for sy in (-1, 1): b.box('tapete_azul', (x + sx * (w / 2 - 0.4), y + sy * (d / 2 - 0.35), z + 0.014), (0.22, 0.22, 0.01), rot=(0, 0, math.pi / 4))
    for sx in (-1, 1):
        for k_ in range(int(d / 0.06)): b.box('tapete_creme', (x + sx * (w / 2 + 0.04), y - d / 2 + 0.03 + k_ * 0.06, z + 0.004), (0.08, 0.015, 0.008))

def janela_redonda(C, M, nome, c, r=0.5, parede_y=True):
    """tampa a abertura quadrada com reboco e deixa um oculo redondo com moldura de madeira e raios (voltado para -y)."""
    b = B()
    b.ring('viga', (0, 0, 0.1), r + 0.08, r - 0.02, 0.06, seg=48)
    b.ring('madeira', (0, 0, -0.03), r * 0.42, r * 0.34, 0.05, seg=32)
    for k in range(8):
        a = k * math.pi / 4; rm = (r * 0.38 + r) / 2
        b.box('madeira', (rm * math.cos(a), rm * math.sin(a), 0.0), (r - r * 0.38, 0.04, 0.05), rot=(0, 0, a))
    ob = b.obj(nome, C, M); ob.location = c; ob.rotation_euler = (math.pi / 2, 0, 0)
    return ob

def enxaimel(b, xs, y, h, diag=()):
    """postes de madeira na parede do fundo (x em xs) + escoras diagonais (pares x0,x1)."""
    for x in xs: b.box('viga', (x, y, h / 2), (0.16, 0.12, h))
    for x0, x1 in diag:
        L = math.hypot(x1 - x0, h * 0.45); a = math.atan2(h * 0.45, x1 - x0)
        b.box('viga', ((x0 + x1) / 2, y, h - 0.25 - h * 0.225), (L, 0.1, 0.12), rot=(0, -a, 0))

def barril_rolos(b, c):
    x, y, z = c; barril(b, (x, y, z), 0.6, aberto=True)
    for k in range(4):
        a = k * 1.6; b.cyl('papel', (x + 0.08 * math.cos(a), y + 0.08 * math.sin(a), z + 0.6), 0.035, 0.45, seg=10, rot=(0.15 * math.cos(a), 0.15 * math.sin(a), 0))

def pocoes(b, c, n=3, seed=0):
    rnd = random.Random(seed); x, y, z = c
    for k in range(n):
        m = rnd.choice(['ki_pocao_roxo', 'ki_pocao_verm', 'ki_vidro_verde', 'ki_pocao_azul']); r = rnd.uniform(0.04, 0.06); px = x + (k - (n - 1) / 2) * 0.14
        b.sphere(m, (px, y, z + r), r, sub=2); b.cyl('ki_vidro', (px, y, z + 2 * r + 0.03), r * 0.35, 0.07, seg=10); b.cyl('madeira_cl', (px, y, z + 2 * r + 0.075), r * 0.32, 0.025, seg=8)

# ------------------------------------------------------------------ sala (casca)
def casca(C, M, w, d, h, parede='reboco_int', piso='piso', vigas=True, janelas=(), portas=(), base_pedra=True):
    """paredes do fundo (+y), esquerda (-x), direita (+x), piso e teto. Parede da frente (-y) invisivel a camera (so bloqueia luz).
    janelas/portas: (parede 'fundo'|'esq'|'dir', posicao ao longo, z centro, largura, altura). Aberturas = buracos reais."""
    b = B()
    b.box(piso, (0, 0, -0.05), (w + 0.4, d + 0.4, 0.1))
    b.box('grama', (0, 0, -0.16), (60, 60, 0.1))   # chao de fora visto pelas janelas
    b.box('viga', (0, 0, h + 0.06), (w + 0.4, d + 0.4, 0.12))
    def fazer_parede(qual):
        abs_ = [a for a in list(janelas) + list(portas) if a[0] == qual]
        L = w if qual in ('fundo', 'frente') else d
        # quebra a parede em blocos em volta das aberturas (no eixo ao longo e na altura)
        cortes = sorted([(a[1] - a[3] / 2, a[1] + a[3] / 2, a[2] - a[4] / 2, a[2] + a[4] / 2) for a in abs_])
        segs = []; x0 = -L / 2
        for a0, a1, z0, z1 in cortes:
            segs.append((x0, a0, 0, h)); segs.append((a0, a1, 0, z0)); segs.append((a0, a1, z1, h)); x0 = a1
        segs.append((x0, L / 2, 0, h))
        for u0, u1, z0, z1 in segs:
            if u1 - u0 < 0.01 or z1 - z0 < 0.01: continue
            u, zc, lu, lz = (u0 + u1) / 2, (z0 + z1) / 2, u1 - u0, z1 - z0
            if qual == 'fundo': cc, sz = (u, d / 2 + 0.1, zc), (lu, 0.2, lz)
            elif qual == 'frente': cc, sz = (u, -d / 2 - 0.1, zc), (lu, 0.2, lz)
            elif qual == 'esq': cc, sz = (-w / 2 - 0.1, u, zc), (0.2, lu, lz)
            else: cc, sz = (w / 2 + 0.1, u, zc), (0.2, lu, lz)
            b.box(parede, cc, sz)
            if base_pedra and parede != 'pedra_int' and z0 < 0.01:
                off = {'fundo': (0, -0.1), 'frente': (0, 0.1), 'esq': (0.1, 0), 'dir': (-0.1, 0)}[qual]
                b.box('pedra_base', (cc[0] + off[0], cc[1] + off[1], 0.22), (sz[0] if qual in ('fundo', 'frente') else 0.06, sz[1] if qual in ('esq', 'dir') else 0.06, 0.44))
        for a in abs_:   # molduras (oculo redondo tem moldura propria)
            if len(a) > 5: continue
            _, p, zc, lw, lh = a
            if qual == 'fundo': o, du, nr = Vector((p, d / 2 - 0.02, 0)), Vector((1, 0, 0)), Vector((0, -1, 0))
            elif qual == 'esq': o, du, nr = Vector((-w / 2 + 0.02, p, 0)), Vector((0, 1, 0)), Vector((1, 0, 0))
            elif qual == 'dir': o, du, nr = Vector((w / 2 - 0.02, p, 0)), Vector((0, -1, 0)), Vector((-1, 0, 0))
            else: continue
            for s in (-1, 1):
                q = o + du * s * (lw / 2 + 0.05); b.box('viga', (q.x, q.y, zc), (0.1 if qual == 'fundo' else 0.12, 0.12 if qual == 'fundo' else 0.1, lh + 0.2))
            for s in (-1, 1):
                q = o; b.box('viga', (q.x, q.y, zc + s * (lh / 2 + 0.05)), ((lw + 0.3) if qual == 'fundo' else 0.12, 0.12 if qual == 'fundo' else (lw + 0.3), 0.1))
    for q in ('fundo', 'esq', 'dir'): fazer_parede(q)
    if vigas:
        n = max(2, int(w / 1.4))
        for i in range(n): b.box('viga', (-w / 2 + (i + 0.5) * w / n, 0, h - 0.1), (0.16, d, 0.2))
        for qx in (-w / 2 + 0.08, w / 2 - 0.08):
            for k in range(3): b.box('viga', (qx, -d / 2 + (k + 0.5) * d / 3, h / 2), (0.14, 0.14, h))
        b.box('viga', (0, d / 2 - 0.06, h - 0.25), (w, 0.14, 0.14))
    casc = b.obj('INT_casca', C, M)
    for a in janelas:   # oculos redondos: tampa quadrada (caixa simples) com furo redondo por boolean
        if len(a) > 5 and a[0] == 'fundo':
            bt = B(); bt.box(parede, (0, 0, 0), (a[3] + 0.02, 0.2, a[4] + 0.02)); tampa = bt.obj('INT_oculo_tampa', C, M)
            tampa.location = (a[1], d / 2 + 0.1, a[2])
            bc = B(); bc.cyl('viga', (0, 0, 0), min(a[3], a[4]) / 2 - 0.01, 1.0, seg=48); cut = bc.obj('_corte', C, M)
            cut.location = tampa.location; cut.rotation_euler = (math.pi / 2, 0, 0); bpy.context.view_layer.update()
            mo = tampa.modifiers.new('furo', 'BOOLEAN'); mo.object = cut; mo.operation = 'DIFFERENCE'; mo.solver = 'EXACT'
            with bpy.context.temp_override(object=tampa, active_object=tampa): bpy.ops.object.modifier_apply(modifier='furo')
            bpy.data.objects.remove(cut)
    bf = B(); bf.box(parede, (0, -d / 2 - 0.15, h / 2), (w + 0.4, 0.2, h + 0.2)); fr = bf.obj('INT_parede_frente', C, M)
    fr.visible_camera = False; fr.visible_glossy = False
    return casc

# ------------------------------------------------------------------ luzes
def luz_pontual(C, nome, loc, cor='#FFB25A', e=60.0, r=0.05):
    d = bpy.data.lights.new(nome, 'POINT'); d.energy = e; d.color = hexcol(cor)[:3]; d.shadow_soft_size = r
    o = bpy.data.objects.new(nome, d); C.objects.link(o); o.location = loc; return o

def luz_area(C, nome, loc, alvo, cor='#FFF1DC', e=200.0, tam=(1.0, 1.0)):
    d = bpy.data.lights.new(nome, 'AREA'); d.energy = e; d.color = hexcol(cor)[:3]; d.shape = 'RECTANGLE'; d.size, d.size_y = tam
    o = bpy.data.objects.new(nome, d); C.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

def camera(C, nome, loc, alvo, lente=24, shift_y=0.0):
    cd = bpy.data.cameras.new('CAM_' + nome); cd.lens = lente; cd.clip_start = 0.05; cd.shift_y = shift_y
    cam = bpy.data.objects.new('CAM_' + nome, cd); C.objects.link(cam); cam.location = loc
    cam.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = cam
    return cam

def sol_pela_janela(jan, alvo, forca=None):
    """aponta o SOL_REAL do ceu HDRI para entrar pela janela e bater em alvo."""
    o = bpy.data.objects.get('SOL_REAL')
    if not o: return
    d = (Vector(alvo) - Vector(jan)).normalized(); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if forca: o.data.energy = forca

def ligar_luz_real(amostras=64, vol=0.0, mundo=1.0):
    import luz_real as LR
    LR.converter_materiais(); LR.ceu('dia'); LR.render('dia', amostras); LR.comp('dia', None, None)
    w = bpy.context.scene.world; st = w.node_tree.nodes.get('FORCA')
    if st:
        for s in st.inputs:
            if s.identifier == 'A_Float': s.default_value *= mundo
    sc = bpy.context.scene; r = sc.render; r.resolution_x, r.resolution_y = 1080, 1920
    try: sc.eevee.fast_gi_distance = 4.0; sc.eevee.use_volumetric_shadows = True
    except Exception: pass
    if vol:
        cam = sc.camera; LR.volume(vol, cam, raio=12.0, altura=6.0)
    return LR

def render_prev(nome, pct=50, amostras=48):
    sc = bpy.context.scene; os.makedirs(os.path.join(DIR, nome), exist_ok=True)
    sc.render.resolution_percentage = pct; sc.eevee.taa_render_samples = amostras
    sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = os.path.join(DIR, nome, f'preview_{nome}.png')
    import time; t = time.time(); bpy.ops.render.render(write_still=True); return round(time.time() - t, 1)

def salvar(nome):
    os.makedirs(os.path.join(DIR, nome), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR, nome, f'{nome}.blend'))


# ================================================================== SALAS
def _base(nome):
    sc = bpy.context.scene; M = mats(); C = coll('INT_' + nome); CL = coll('INT_' + nome + '_luzes')
    sc.render.fps = 30
    return sc, M, C, CL

def sala_gabinete():
    """ref int_gabinete.png: lousa a esquerda, estante no meio, oculo redondo, globo, mesa do sabio com o pote do slime."""
    sc, M, C, CL = _base('gabinete'); w, d, h = 6.0, 5.0, 3.2
    casca(C, M, w, d, h, janelas=[('fundo', 1.1, 2.0, 1.04, 1.04, 'redonda'), ('dir', 0.2, 1.7, 0.8, 1.0)])
    janela_redonda(C, M, 'INT_gabinete_oculo', (1.1, d / 2 + 0.1, 2.0), 0.5)
    b = B()
    enxaimel(b, (-2.75, -0.75, 0.25, 2.0), d / 2 - 0.06, h, diag=((-0.75, 0.25),))
    quadro_giz(b, (-1.75, d / 2, 1.75), 1.6, 1.05)
    tapete_ornado(b, (0.5, 0.5, 0), 2.3, 1.6)
    # estante alta no meio do fundo
    alt = prateleira(b, (-0.25, d / 2 - 0.22, 0), 0.9, 5, 2.4)
    for i, z in enumerate(alt):
        if i == 2: pocoes(b, (-0.25, d / 2 - 0.22, z), 4, seed=i)
        else: livros(b, (-0.25, d / 2 - 0.22, z), 0.82, seed=i)
    pergaminhos(b, (-0.25, d / 2 - 0.22, 2.42), 2, seed=1)
    # estante baixa sob o oculo
    alt = prateleira(b, (1.1, d / 2 - 0.22, 0), 1.1, 2, 1.0)
    for i, z in enumerate(alt): livros(b, (1.1, d / 2 - 0.22, z), 1.0, seed=20 + i)
    pocoes(b, (1.0, d / 2 - 0.22, 1.0), 3, seed=4); livros(b, (1.5, d / 2 - 0.25, 1.0), 0.15, seed=31)
    globo(b, (2.15, d / 2 - 0.65, 0), 0.6)
    for k in range(4): livros(b, (2.3, 1.5, 0.05 * k), 0.0, seed=k) if False else b.box(f'livro{k}', (2.4, 1.3, 0.04 + 0.08 * k), (0.32, 0.24, 0.07), rot=(0, 0, 0.2 * k))
    # parede direita: prateleira de velas + mesa com mapa
    b.box('madeira', (w / 2 - 0.15, 0.6, 1.75), (0.3, 1.2, 0.05))
    vs = [vela(b, (w / 2 - 0.15, 0.3 + 0.25 * k, 1.78), 0.12 + 0.05 * (k % 2), castical=False) for k in range(3)]
    mesa(b, (w / 2 - 0.5, -0.9, 0), 0.7, 1.4, 0.8)
    b.box('papel', (w / 2 - 0.5, -0.9, 0.81), (0.5, 0.6, 0.005), rot=(0, 0, 0.1)); pocoes(b, (w / 2 - 0.55, -1.4, 0.8), 2, seed=9)
    livros(b, (w / 2 - 0.5, -0.45, 0.8), 0.3, seed=5)
    # mesa do sabio (frente esquerda) com o pote do slime, livros, pena e tinteiro
    balcao(b, (-1.35, 0.7, 0), 1.6, 0.7, 0.95)
    b.box('livro1', (-1.95, 0.65, 1.02), (0.36, 0.28, 0.07)); b.box('livro0', (-1.95, 0.65, 1.09), (0.34, 0.26, 0.07), rot=(0, 0, 0.1))
    pergaminhos(b, (-1.6, 0.85, 1.01), 2, seed=3)
    b.cyl('ki_lousa', (-1.0, 0.85, 1.03), 0.05, 0.07, seg=12); b.box('papel', (-0.97, 0.85, 1.17), (0.01, 0.06, 0.22), rot=(0.3, 0, 0))
    barril_rolos(b, (-2.4, 0.0, 0))
    for k in range(5): b.box(f'livro{(k + 3) % 7}', (1.5, -1.25, 0.04 + 0.08 * k), (0.34 - 0.02 * k, 0.26, 0.075), rot=(0, 0, 0.25 * k - 0.4))
    banquinho(b, (-1.0, 0.0, 0))
    vls = lustre(b, (0.4, 0.5, 2.7), 0.45, 5)
    fim(b, 'INT_gabinete_estatico', C, M)
    bp = B(); pote_vidro(bp, (0, 0, 0), 0.17, 0.36, brilho=True); fim(bp, 'INT_gabinete_pote', C, M, (-1.05, 0.7, 1.0))
    bv = B(); bv.cyl('madeira_cl', (0, 0, 0.45), 0.012, 0.9, seg=6); vr = fim(bv, 'INT_gabinete_vareta', C, M, (-2.75, d / 2 - 0.2, 0.0)); vr.rotation_euler = (0.25, 0, 0)
    desenho_slime(C, (-1.75, d / 2 - 0.08, 1.7), M, 0.38)
    luz_area(CL, 'JANELA_dir', (w / 2 + 0.3, 0.2, 1.7), (0, 0.2, 0.4), '#DDEBFF', 140, (0.8, 1.0))
    luz_area(CL, 'OCULO', (1.1, d / 2 + 0.4, 2.0), (0.4, 0, 0.2), '#FFE9C8', 160, (1.0, 1.0))
    for i, p in enumerate(vs + vls[:2]): luz_pontual(CL, f'VELA_{i}', p, '#FFB25A', 22)
    luz_area(CL, 'PREENCHE', (0.4, -2.3, 2.6), (0, 1.5, 1.0), '#FFE6C8', 90, (1.5, 1.0))
    return camera(C, 'gabinete', (0.3, -2.35, 1.55), (0.0, d / 2, 1.2), 18, -0.05)

def sala_taverna():
    """ref int_taverna.png: balcao a esquerda com barris e garrafas, porta aberta no fundo, lareira com caldeirao a direita, mesas redondas."""
    sc, M, C, CL = _base('taverna'); w, d, h = 8.0, 7.0, 3.6
    casca(C, M, w, d, h, piso='pedra_piso', janelas=[('fundo', -2.3, 1.9, 0.8, 0.8), ('dir', -0.8, 1.8, 0.9, 1.0)], portas=[('fundo', -0.4, 1.25, 1.3, 2.5)])
    b = B()
    enxaimel(b, (-1.4, 0.6, 1.3), d / 2 - 0.06, h, diag=((0.6, 1.3),))
    # parede esquerda: barris deitados + prateleiras de garrafas e canecas
    b.box('madeira_esc', (-w / 2 + 0.4, 0.2, 0.45), (0.8, 4.0, 0.9))
    for k in range(4): barril(b, (-w / 2 + 0.42, -1.4 + k * 1.05, 0.95), 0.8, deitado=True)
    alt = prateleira(b, (-w / 2 + 0.2, 0.2, 1.75), 4.0, 2, 1.2, parede_y=False)
    for i, z in enumerate(alt):
        if i == 1:
            for k in range(8): caneca(b, (-w / 2 + 0.2, -1.6 + k * 0.45, z), 0.9, espuma=False)
        else:
            for k in range(6): garrafas(b, (-w / 2 + 0.2, -1.5 + k * 0.6, z), 3, seed=i * 10 + k)
    balcao(b, (-2.5, 0.0, 0), 3.4, 0.7, 1.1, rot=1)
    for k in range(5): caneca(b, (-2.5, -1.2 + k * 0.5, 1.13), 1.0, espuma=(k % 2 == 0))
    jarra(b, (-2.5, 1.3, 1.13)); garrafas(b, (-2.5, 0.9, 1.13), 1, seed=3)
    for k in range(4): banquinho(b, (-1.85, -1.2 + k * 0.8, 0))
    for (x, y) in ((0.7, -0.4), (2.6, 0.9), (0.9, 2.2), (2.9, -1.6)):
        mesa(b, (x, y, 0), 1.1, redonda=True)
        for k in range(3):
            a = k * 2.09 + 0.4; cadeira(b, (x + 0.8 * math.cos(a), y + 0.8 * math.sin(a), 0), a - math.pi / 2)
        caneca(b, (x + 0.15, y, 0.78)); caneca(b, (x - 0.2, y + 0.15, 0.78), espuma=False); prato(b, (x, y - 0.2, 0.78), 'pao'); vela(b, (x - 0.1, y - 0.05, 0.78), 0.1)
    fogo = lareira(b, (2.4, d / 2 - 0.3, 0), 1.9, 1.7); caldeirao(b, (2.4, d / 2 - 0.35, 0.1))
    barril(b, (w / 2 - 0.5, d / 2 - 0.5, 0), 0.9); caixote(b, (-1.6, d / 2 - 0.4, 0), 0.55); caixote(b, (-1.6, d / 2 - 0.4, 0.55), 0.45, 0.3)
    lants = [lanterna_parede(b, (-w / 2 + 0.02, -1.9, 2.4), (1, 0, 0)), lanterna_parede(b, (w / 2 - 0.02, 0.6, 2.2), (-1, 0, 0)),
             lanterna_parede(b, (0.6, d / 2 - 0.02, 2.3), (0, -1, 0)), lanterna_parede(b, (-1.4, d / 2 - 0.02, 2.3), (0, -1, 0))]
    escudo_parede(b, (-2.3, d / 2 - 0.04, 2.8)); escudo_parede(b, (1.0, d / 2 - 0.04, 2.8)); escudo_parede(b, (w / 2 - 0.04, -1.9, 2.4))
    pendurados(b, (-2.5, 0.0, 3.1), 'linguica', 5, 2.4, eixo='y', seed=1)
    vls = lustre(b, (0.9, 0.4, 2.9), 0.7, 6)
    fim(b, 'INT_taverna_estatico', C, M)
    luz_area(CL, 'PORTA', (-0.4, d / 2 + 0.6, 1.4), (-0.4, 0, 0.5), '#FFF2DA', 220, (1.3, 2.4))
    luz_area(CL, 'JANELA_d', (w / 2 + 0.3, -0.8, 1.8), (0, -0.8, 0.6), '#E4EEFF', 90, (0.9, 1.0))
    luz_pontual(CL, 'FOGO', (fogo[0], fogo[1] - 0.05, 0.45), '#FF8A33', 60, 0.2)
    for i, p in enumerate(lants + vls[:3]): luz_pontual(CL, f'LANT_{i}', p, '#FFAA50', 35)
    luz_area(CL, 'PREENCHE', (1.5, -3.3, 2.8), (0, 2, 1.0), '#FFE0BC', 90, (2.0, 1.0))
    return camera(C, 'taverna', (1.9, -3.25, 1.65), (-0.8, d / 2, 1.15), 17, -0.05)

def sala_cozinha():
    """ref int_cozinha.png: lareira com caldeirao (fundo esq), armario de pratos, janela com venezianas abertas (fundo dir) onde o
    slime gigante encosta a cara, mesa de jantar com bancos, bancada da frente com tabua/pepino/faca/sal."""
    sc, M, C, CL = _base('cozinha'); w, d, h = 7.0, 6.0, 3.2
    casca(C, M, w, d, h, janelas=[('fundo', 1.3, 1.75, 1.6, 1.1)])
    b = B()
    enxaimel(b, (-0.35, 2.55, 3.4), d / 2 - 0.06, h, diag=((2.55, 3.4),))
    fogo = lareira(b, (-2.2, d / 2 - 0.3, 0), 1.7, 1.5); caldeirao(b, (-2.2, d / 2 - 0.4, 0.1))
    for k in range(5): b.cyl('tronco', (-3.1, d / 2 - 0.9, 0.08 + 0.12 * (k % 2)), 0.06, 0.5, seg=8, rot=(math.pi / 2, 0, 0.1 * k))
    # armario de pratos ao lado da lareira
    b.box('madeira', (-0.9, d / 2 - 0.3, 0.45), (1.0, 0.55, 0.9), bevel=0.02); b.box('madeira_cl', (-0.9, d / 2 - 0.3, 0.92), (1.08, 0.6, 0.05))
    alt = prateleira(b, (-0.9, d / 2 - 0.15, 0.95), 1.0, 3, 1.2, P=0.25)
    for i, z in enumerate(alt):
        for k in range(4):
            px = -1.25 + k * 0.23
            if i == 0: b.cyl('ki_ceramica_bco', (px, d / 2 - 0.12, z + 0.11), 0.1, 0.015, seg=20, rot=(1.35, 0, 0))
            else: pote(b, (px, d / 2 - 0.15, z), 0.06 + 0.015 * (k % 2), 0.15, f'cer{(k + i) % 4}')
    b.box('pedra_base', (1.3, d / 2 - 0.12, 1.17), (1.8, 0.3, 0.06))   # peitoril
    # venezianas abertas
    for sx in (-1, 1): b.box('porta', (1.3 + sx * 1.15, d / 2 - 0.2, 1.75), (0.7, 0.05, 1.1), rot=(0, 0, sx * 0.5))
    pendurados(b, (-1.2, 1.0, 2.9), 'erva', 4, 1.6, seed=3); pendurados(b, (2.4, 1.2, 2.9), 'alho', 4, 1.2, seed=2)
    pendurados(b, (-2.2, d / 2 - 0.9, 2.2), 'panela', 3, 1.2, seed=4)
    alt = prateleira(b, (w / 2 - 0.2, 0.9, 1.2), 1.6, 2, 1.0, P=0.3, parede_y=False)
    for i, z in enumerate(alt):
        for k in range(4): pote(b, (w / 2 - 0.2, 0.35 + k * 0.38, z), 0.07, 0.18, f'cer{(k + i) % 4}')
    barril(b, (w / 2 - 0.5, 2.3, 0), 0.9); caixote(b, (w / 2 - 0.5, -0.6, 0), 0.5); saco(b, (w / 2 - 0.5, -0.6, 0.5), 0.6, seed=2)
    for k in range(2): saco(b, (0.1 + k * 0.5, d / 2 - 0.45, 0), 0.8, aberto=(k == 0), seed=k)
    fim(b, 'INT_cozinha_estatico', C, M)
    # mesa de jantar sob a janela (acao: familia come)
    bm_ = B(); mesa(bm_, (0, 0, 0), 1.9, 0.9, 0.78); fim(bm_, 'INT_cozinha_mesa_jantar', C, M, (1.4, 1.2, 0))
    bj = B()
    for (x, y, cmd) in ((-0.6, -0.25, 'ensopado'), (0.0, -0.28, 'ensopado'), (0.6, -0.25, 'ensopado'), (-0.6, 0.25, 'ensopado'), (0.6, 0.25, 'ensopado')):
        prato(bj, (x, y, 0.78), cmd, seed=int(x * 10)); garfo(bj, (x + 0.17, y, 0.78), 1.0, 1.57)
    bj.sphere('frango', (0, 0.12, 0.88), 0.16, sub=2, scale=(1.3, 1, 0.75), wob=0.1); prato(bj, (0, 0.12, 0.78))
    jarra(bj, (0.3, 0.28, 0.78)); pao(bj, (-0.3, 0.1, 0.78)); vela(bj, (0.0, -0.05, 0.78)); caneca(bj, (0.35, -0.05, 0.78), espuma=False)
    fim(bj, 'INT_cozinha_jantar', C, M, (1.4, 1.2, 0))
    bc = B(); banco(bc, (0, -0.75, 0), 1.8); banco(bc, (0, 0.75, 0), 1.8)
    fim(bc, 'INT_cozinha_bancos', C, M, (1.4, 1.2, 0))
    # bancada da frente (acao: cozinheira corta o pepino, salga)
    bt = B(); mesa(bt, (0, 0, 0), 1.5, 0.75, 0.9, 'madeira_cl'); fim(bt, 'INT_cozinha_bancada', C, M, (-0.9, -0.7, 0))
    bb = B(); p = tabua_corte(bb, (0, 0, 0.9), 0.1); pepino(bb, p, 0.1); faca(bb, (0.28, -0.14, 0.9), 0.4)
    bb.cyl('madeira', (-0.45, 0.1, 0.94), 0.08, 0.08, seg=16); monte_sal(bb, (-0.45, 0.1, 0.98), 0.065)
    pao(bb, (0.5, 0.15, 0.9)); bb.cyl('ki_ceramica_bco', (-0.55, -0.2, 0.94), 0.11, 0.08, seg=20, r2=0.14)
    fim(bb, 'INT_cozinha_tabua', C, M, (-0.9, -0.7, 0))
    # fora da janela: gramado, cerca e duas casas da vila
    bo = B(); bo.box('grama', (1.3, d / 2 + 9, -0.05), (30, 18, 0.1)); bo.box('terra', (1.3, d / 2 + 4.2, -0.03), (30, 1.6, 0.1))
    for k in range(10): bo.box('madeira', (-4 + k * 1.2, d / 2 + 2.5, 0.5), (0.1, 0.1, 1.0))
    bo.box('madeira', (1.4, d / 2 + 2.5, 0.75), (11, 0.06, 0.1)); bo.box('madeira', (1.4, d / 2 + 2.5, 0.4), (11, 0.06, 0.1))
    for (hx, hy, hw) in ((-1.0, d / 2 + 6.5, 3.6), (4.2, d / 2 + 8.0, 4.0)):
        bo.box('reboco', (hx, hy, 2.2), (hw, 3.5, 4.4)); [bo.box('viga', (hx + u * hw / 2.2, hy - 1.76, 2.2), (0.18, 0.06, 4.4)) for u in (-1, 0, 1)]; bo.prism('telha_verm', (hx, hy, 4.4), hw + 0.4, 3.9, 2.0)
        for k in range(2): bo.box('veneziana', (hx - hw / 4 + k * hw / 2, hy - 1.76, 2.6), (0.7, 0.05, 0.9))
        bo.box('porta', (hx, hy - 1.76, 1.0), (0.9, 0.05, 2.0))
    fim(bo, 'INT_cozinha_fora', C, M)
    luz_area(CL, 'JANELA', (1.3, d / 2 + 0.4, 1.75), (1.3, 0, 0.6), '#FFF1DC', 160, (1.6, 1.1))
    luz_pontual(CL, 'FOGO', (fogo[0], fogo[1] - 0.05, 0.45), '#FF8A33', 45, 0.2)
    luz_pontual(CL, 'VELA_mesa', (1.4, 1.15, 1.05), '#FFB25A', 18)
    luz_area(CL, 'PREENCHE', (0.4, -2.8, 2.7), (0, 1.5, 1.0), '#FFE0BC', 100, (2.0, 1.0))
    return camera(C, 'cozinha', (0.1, -2.75, 1.6), (0.0, d / 2, 1.2), 17, -0.05)

def sala_mercearia():
    """ref int_mercearia.png: janela com venezianas na parede esquerda (o heroi enfia a cabeca), balcao com balanca e moedas,
    placa SAL 3 pendurada, estantes de potes e sacos de sal a direita, queijos/linguicas/ervas pendurados, barris e caixotes."""
    sc, M, C, CL = _base('mercearia'); w, d, h = 6.0, 5.0, 3.2
    casca(C, M, w, d, h, janelas=[('esq', 0.4, 1.6, 1.1, 1.1), ('fundo', -1.4, 1.9, 0.8, 0.9)])
    b = B()
    enxaimel(b, (-0.6, 0.3, 2.85), d / 2 - 0.06, h, diag=((-0.6, 0.3),))
    for sy in (-1, 1): b.box('porta', (-w / 2 + 0.35, 0.4 + sy * 0.85, 1.6), (0.05, 0.62, 1.1), rot=(0, 0, sy * 0.55))
    b.box('pedra_base', (-w / 2 + 0.12, 0.4, 1.02), (0.3, 1.3, 0.06))
    balcao(b, (-1.0, 0.4, 0), 2.2, 0.7, 1.0)
    # estantes do fundo e da direita
    alt = prateleira(b, (0.9, d / 2 - 0.2, 0), 1.6, 4, 2.4)
    for j, z in enumerate(alt):
        for k in range(4):
            px = 0.9 - 0.6 + k * 0.4; t_ = (k + j) % 3
            if t_ == 0: saco(b, (px, d / 2 - 0.2, z), 0.32, aberto=True, seed=k)
            elif t_ == 1: pote(b, (px, d / 2 - 0.2, z), 0.09, 0.22, f'cer{(k + j) % 4}')
            else: pote_vidro(b, (px, d / 2 - 0.2, z), 0.07, 0.18, brilho=False); b.sphere('sal', (px, d / 2 - 0.2, z + 0.06), 0.06, sub=1)
    alt = prateleira(b, (w / 2 - 0.2, 0.6, 0), 2.4, 4, 2.4, parede_y=False)
    for j, z in enumerate(alt):
        for k in range(5):
            py = 0.6 - 0.95 + k * 0.48
            if j == 0: saco(b, (w / 2 - 0.2, py, z), 0.42, aberto=True, seed=k)
            elif j == 1: pote_vidro(b, (w / 2 - 0.2, py, z), 0.08, 0.2, brilho=False); b.sphere('sal' if k % 2 else 'cer1', (w / 2 - 0.2, py, z + 0.07), 0.065, sub=1)
            else: pote(b, (w / 2 - 0.2, py, z), 0.08, 0.2, f'cer{(k + j) % 4}')
    # chao: sacos de sal abertos, barris, caixotes, cestas de frutas
    for (x, y, s_) in ((-2.4, -0.6, 1.0), (-1.9, -0.9, 0.8), (1.3, -0.8, 0.9)):
        saco(b, (x, y, 0), s_, aberto=True, seed=int(x * 7)); monte_sal(b, (x, y, 0.55 * s_), 0.12 * s_)
    barril(b, (2.3, -0.9, 0), 0.9, aberto=True); monte_sal(b, (2.3, -0.9, 0.84), 0.2)
    caixote(b, (1.7, 1.7, 0), 0.55); caixote(b, (2.4, 1.9, 0), 0.5, 0.3); barril(b, (-0.1, d / 2 - 0.5, 0), 0.8)
    for (x, y, m) in ((0.1, 1.5, 'maca'), (0.65, 1.4, 'repolho')):
        b.cyl('palha', (x, y, 0.1), 0.24, 0.2, seg=16, r2=0.28)
        for k in range(6): b.sphere(m, (x + 0.12 * math.cos(k), y + 0.12 * math.sin(k), 0.24), 0.07, sub=2)
    pendurados(b, (1.6, 1.2, 2.95), 'queijo', 3, 1.2, seed=1); pendurados(b, (2.3, 0.2, 2.95), 'linguica', 4, 1.0, eixo='y', seed=2)
    pendurados(b, (-1.6, 0.8, 2.95), 'erva', 2, 0.6, seed=3); pendurados(b, (-0.9, 0.8, 2.95), 'alho', 2, 0.5, seed=4)
    for k in range(4): b.sphere('arbusto', (-w / 2 - 2.5 - k * 0.3, -1.2 + k * 1.1, 0.5), 0.8, sub=2, wob=0.2, seed=k)
    b.box('reboco', (-w / 2 - 7, 0.8, 2.2), (3.5, 5.0, 4.4)); b.prism('telha_verm', (-w / 2 - 7, 0.8, 4.4), 3.9, 5.4, 2.0)
    fim(b, 'INT_mercearia_estatico', C, M)
    bb = B(); balanca(bb, (0, 0, 0), 1.0); fim(bb, 'INT_mercearia_balanca', C, M, (-1.5, 0.4, 1.06))
    bm_ = B(); moedas(bm_, (0, 0, 0), 3); fim(bm_, 'INT_mercearia_moedas', C, M, (-0.9, 0.3, 1.06))
    bpt = B(); pote(bpt, (0, 0, 0), 0.09, 0.22); fim(bpt, 'INT_mercearia_pote_janela', C, M, (-w / 2 + 0.12, 0.85, 1.05))
    bs = B(); saco(bs, (0, 0, 0), 0.6, seed=11); fim(bs, 'INT_mercearia_saco_sal', C, M, (-0.4, 0.45, 1.06))
    placa_sal(C, M, (0.6, 1.2, 2.35))
    luz_area(CL, 'JANELA_esq', (-w / 2 - 0.3, 0.4, 1.6), (0, 0.4, 0.6), '#FFF1DC', 120, (1.1, 1.1))
    luz_area(CL, 'JANELA_fundo', (-1.4, d / 2 + 0.3, 1.9), (-1.4, 0, 0.8), '#E4EEFF', 90, (0.8, 0.9))
    luz_area(CL, 'TETO', (0.3, 0.6, h - 0.15), (0.3, 0.6, 0), '#FFE2B8', 90, (2.0, 1.0))
    luz_area(CL, 'PREENCHE', (0.5, -2.3, 2.6), (0, 1.5, 1.0), '#FFE6C8', 90, (1.8, 1.0))
    return camera(C, 'mercearia', (1.75, -2.25, 1.6), (-1.3, d / 2, 1.2), 17, -0.05)

def sala_porao():
    sc, M, C, CL = _base('porao'); w, d, h = 6.0, 6.0, 2.8
    casca(C, M, w, d, h, parede='pedra_int', piso='pedra_piso', base_pedra=False, janelas=[('fundo', 1.5, 2.4, 0.6, 0.35)])
    b = B()
    escada(b, (-2.35, -1.6, h - 0.05), 10, 1.1, 0.27, 0.32)
    b.box('madeira_esc', (-1.75, 0.0, 1.9), (0.06, 3.4, 0.06), rot=(-0.70, 0, 0))   # corrimao
    for x in (-1.1, 2.4): b.box('viga', (x, d / 2 - 0.2, h / 2), (0.22, 0.22, h))
    for x in (-1.1,): b.box('viga', (x, 0.0, h / 2), (0.22, 0.22, h))
    b.box('viga', (0.65, d / 2 - 0.2, h - 0.15), (3.8, 0.24, 0.24)); b.box('viga', (-1.1, 1.5, h - 0.15), (0.24, 3.0, 0.24))
    for sx in (-1, 1): b.box('viga', (0.65 + sx * 1.45, d / 2 - 0.2, h - 0.5), (0.9, 0.16, 0.16), rot=(0, sx * 0.7, 0))
    for k in range(3): saco(b, (-0.7 + k * 0.35, -0.2 - k * 0.3, 0), 0.6, seed=k)
    for k in range(4): b.cyl('tronco', (2.6, 1.3, 0.08 + k * 0.1), 0.05, 0.7, seg=8, rot=(math.pi / 2, 0, 0.15 * k))
    alt = prateleira(b, (0.6, d / 2 - 0.2, 0), 3.4, 4, 2.4)
    alt2 = prateleira(b, (w / 2 - 0.2, 0.4, 0), 3.0, 4, 2.4, parede_y=False)
    fim(b, 'INT_porao_estatico', C, M)
    bp = B(); gl = []
    for j, z in enumerate(alt):
        for k in range(7):
            px = 0.6 - 1.5 + k * 0.5; r = 0.07 + 0.02 * ((k + j) % 3); pote_vidro(bp, (px, d / 2 - 0.2, z), r, r * 2.6); gl.append((px, d / 2 - 0.35, z + r))
    for j, z in enumerate(alt2):
        for k in range(6):
            py = 0.4 - 1.25 + k * 0.5; r = 0.07 + 0.02 * ((k + j) % 3); pote_vidro(bp, (w / 2 - 0.2, py, z), r, r * 2.6); gl.append((w / 2 - 0.35, py, z + r))
    fim(bp, 'INT_porao_potes', C, M)
    bb = B(); barril(bb, (0, 0, 0), 1.0, aberto=True); bb.cyl('ki_slime_luz', (0, 0, 0.84), 0.26, 0.03, seg=20); fim(bb, 'INT_porao_barril', C, M, (0.3, 0.9, 0))
    bx = B(); caixote(bx, (-0.6, 0.6, 0), 0.5); v = vela(bx, (-0.6, 0.6, 0.5), 0.12)
    for k in range(3): caixote(bx, (2.1 - k * 0.1, -1.6 + k * 0.6, 0), 0.5, 0.3 * k)
    barril(bx, (-1.6, 2.4, 0), 0.9); barril(bx, (-0.9, 2.5, 0), 0.8)
    fim(bx, 'INT_porao_caixas', C, M)
    for (c, r) in (((-w / 2 + 0.05, d / 2 - 0.05, h - 0.05), (0, 0, math.pi * 0.75)), ((w / 2 - 0.05, d / 2 - 0.05, h - 0.05), (0, 0, -math.pi * 0.75)), ((w / 2 - 0.05, -1.5, h - 0.05), (0, 0, -math.pi / 2))):
        teia(C, M, c, 0.6, r)
    luz_area(CL, 'LUA', (1.5, d / 2 + 0.4, 2.4), (0.6, 0.2, 0), '#8FB4FF', 120, (0.6, 0.35))
    luz_pontual(CL, 'VELA', v, '#FFB25A', 70, 0.08)
    luz_pontual(CL, 'BARRIL', (0.3, 0.9, 1.1), '#7CF03A', 40, 0.2)
    for i, p in enumerate(gl[::4]): luz_pontual(CL, f'POTES_{i}', p, '#7CF03A', 5, 0.1)
    luz_area(CL, 'PREENCHE', (0.4, -2.6, 2.3), (0, 1.5, 0.8), '#9FB8FF', 35, (2.0, 1.0))
    luz_area(CL, 'ESCADA', (-2.3, -1.5, h + 0.5), (-2.3, 0, 0), '#8FB4FF', 60, (1.0, 1.5))
    return camera(C, 'porao', (1.3, -2.6, 1.45), (-0.7, d / 2, 1.0), 16, -0.08)

SALAS = {'gabinete': (sala_gabinete, (1.8, 2.0), 1.0), 'taverna': (sala_taverna, None, 0.6), 'cozinha': (sala_cozinha, (0.9, 1.7), 1.0),
         'mercearia': (sala_mercearia, None, 1.0), 'porao': (sala_porao, None, 0.08)}

def montar(nome, amostras=64):
    """num arquivo vazio: constroi a sala, liga a luz real, aponta o sol pela janela principal e salva."""
    fn, _, mundo = SALAS[nome]
    cam = fn()
    ligar_luz_real(amostras, 0.0, mundo)
    sol = bpy.data.objects.get('SOL_REAL')
    jan = {'gabinete': ((1.1, 2.6, 2.0), (0.4, 0.2, 0.0)), 'taverna': ((-0.4, 3.6, 1.6), (-0.3, -0.5, 0.0)),
           'cozinha': ((1.3, 3.0, 1.75), (0.6, 0.2, 0.0)), 'mercearia': ((-3.0, 0.4, 1.6), (-0.6, 0.2, 0.0)), 'porao': ((1.5, 3.0, 2.4), (0.6, 0.6, 0.0))}[nome]
    sol_pela_janela(jan[0], jan[1], 0.6 if nome == 'porao' else None)
    if nome == 'porao' and sol: sol.data.color = (0.6, 0.72, 1.0)
    salvar(nome)
    return cam.name


# ================================================================== FOLHA DE OBJETOS (refs obj_cozinha.png e obj_loja.png)
OBJ_DIR = r'D:\medieval\biblioteca\objetos\video02'

def _mats_obj(M):
    t = K.toon_tex
    M['cenoura'] = t('k_pao_cenoura', '#E8792A', brush=0.0); M['pepino_int'] = t('k_repolho_pepino_int', '#CDE6A0', brush=0.0)
    M['carvao'] = t('k_pedra_carvao', '#2A2522', brush=0.0); M['bigorna'] = pmat('ki_bigorna', '#3A3D44', 0.45, 0.9)
    M['folha'] = M.get('folha') or t('k_folha', '#3E9A35')
    return M

def _bool(ob, cut, op='DIFFERENCE'):
    mo = ob.modifiers.new('b', 'BOOLEAN'); mo.object = cut; mo.operation = op; mo.solver = 'EXACT'
    try: mo.material_mode = 'TRANSFER'
    except Exception: pass
    bpy.context.view_layer.update()
    with bpy.context.temp_override(object=ob, active_object=ob): bpy.ops.object.modifier_apply(modifier='b')
    bpy.data.objects.remove(cut)

def o_maca(C, M):
    b = B(); b.sphere('maca', (0, 0, 0.045), 0.046, sub=3, scale=(1, 1, 0.9)); b.cyl('tronco', (0.003, 0, 0.095), 0.004, 0.03, seg=6, rot=(0, 0.2, 0))
    b.sphere('folha', (0.02, 0, 0.1), 0.02, sub=2, scale=(1.3, 0.5, 0.15)); ob = fim(b, 'OBJ_maca', C, M)
    bc = B(); bc.sphere('pepino_int', (0.045, -0.012, 0.05), 0.026, sub=2, scale=(1, 1, 1.3)); _bool(ob, fim(bc, '_corte', C, M)); return ob

def o_tabua(C, M):
    b = B(); b.box('madeira_cl', (0, 0, 0.015), (0.42, 0.24, 0.03), bevel=0.01); b.box('madeira_cl', (0.25, 0.04, 0.015), (0.12, 0.08, 0.03), bevel=0.01)
    b.cyl('pepino', (-0.05, 0.03, 0.06), 0.028, 0.16, seg=14, rot=(0, math.pi / 2, 0.2)); b.cyl('pepino_int', (0.031, 0.047, 0.06), 0.026, 0.004, seg=14, rot=(0, math.pi / 2, 0.2))
    for k in range(3):
        px = 0.07 + k * 0.045; b.cyl('pepino', (px, -0.05, 0.035 + 0.003 * k), 0.027, 0.007, seg=14); b.cyl('pepino_int', (px, -0.05, 0.039 + 0.003 * k), 0.022, 0.002, seg=14)
    faca(b, (-0.05, -0.07, 0.03), -0.25); return fim(b, 'OBJ_tabua_pepino_faca', C, M)

def o_tigela_sal(C, M):
    b = B(); b.cyl('madeira', (0, 0, 0.045), 0.1, 0.09, seg=24, r2=0.075); b.sphere('sal', (0, 0, 0.088), 0.085, sub=2, scale=(1, 1, 0.3), wob=0.15)
    return fim(b, 'OBJ_tigela_sal', C, M)

def o_pao(C, M):
    b = B(); b.sphere('pao', (0, 0, 0.07), 0.14, sub=3, scale=(1.05, 1, 0.62), wob=0.05)
    for r_ in (0.6, -0.6): b.box('ensopado', (0, 0, 0.152), (0.2, 0.012, 0.012), rot=(0, 0, r_))
    return fim(b, 'OBJ_pao', C, M)

def o_frango(C, M):
    b = B(); b.cyl('madeira', (0, 0, 0.012), 0.2, 0.024, seg=28, r2=0.22)
    b.sphere('frango', (0, 0, 0.08), 0.1, sub=3, scale=(1.3, 1, 0.75), wob=0.06)
    for s in (-1, 1):
        b.sphere('frango', (0.1, s * 0.07, 0.07), 0.045, sub=2, scale=(1.5, 1, 1), wob=0.05); b.cyl('alho', (0.17, s * 0.08, 0.08), 0.01, 0.05, seg=8, rot=(0, 1.3, 0))
        b.sphere('alho', (0.195, s * 0.08, 0.087), 0.014, sub=1)
    for k in range(4):
        a = 2.2 + k * 0.55; b.cyl('cenoura', (0.16 * math.cos(a), 0.16 * math.sin(a), 0.035), 0.014, 0.07, seg=8, r2=0.004, rot=(0, math.pi / 2, a))
        b.sphere('folha', (0.15 * math.cos(a + 0.25), 0.15 * math.sin(a + 0.25), 0.035), 0.022, sub=1, scale=(1, 1, 0.5))
    return fim(b, 'OBJ_frango_prato', C, M)

def o_ensopado(C, M):
    b = B(); b.cyl('ceramica', (0, 0, 0.05), 0.12, 0.1, seg=24, r2=0.085); b.cyl('ensopado', (0, 0, 0.098), 0.11, 0.01, seg=24)
    for k in range(6): b.box('cenoura' if k % 2 else 'frango', (0.06 * math.cos(k), 0.06 * math.sin(k), 0.104), (0.025, 0.025, 0.012), rot=(0, 0, k))
    b.cyl('ki_aco', (0.06, 0.02, 0.16), 0.007, 0.18, seg=6, rot=(0, -0.8, 0)); b.sphere('ki_aco', (0.0, 0.02, 0.1), 0.025, sub=2, scale=(1, 0.8, 0.3))
    return fim(b, 'OBJ_ensopado', C, M)

def o_garfo(C, M):
    b = B(); b.box('ki_aco', (-0.06, 0, 0.005), (0.16, 0.022, 0.008), bevel=0.003); b.ring('madeira_esc', (-0.12, 0, 0.0), 0.012, 0.006, 0.01, seg=12)
    b.box('ki_aco', (0.035, 0, 0.005), (0.03, 0.036, 0.008))
    for k in (-1.5, -0.5, 0.5, 1.5): b.box('ki_aco', (0.075, k * 0.0095, 0.005), (0.06, 0.005, 0.007))
    return fim(b, 'OBJ_garfo', C, M)

def o_caneca_estanho(C, M):
    b = B(); b.cyl('ki_estanho', (0, 0, 0.08), 0.06, 0.16, seg=20, r2=0.055); b.cyl('ki_estanho', (0, 0, 0.005), 0.065, 0.01, seg=20)
    b.ring('ki_estanho', (0.075, 0, 0.08), 0.04, 0.028, 0.015, seg=16) if False else b.box('ki_estanho', (0.08, 0, 0.09), (0.03, 0.02, 0.1), bevel=0.008)
    b.sphere('ki_espuma', (0, 0, 0.165), 0.06, sub=2, scale=(1, 1, 0.5), wob=0.25); b.sphere('ki_espuma', (0.04, -0.02, 0.15), 0.025, sub=1, scale=(1, 1, 1.6))
    return fim(b, 'OBJ_caneca_estanho', C, M)

def o_caneca_madeira(C, M):
    b = B(); caneca(b, (0, 0, 0), 1.0, espuma=False); return fim(b, 'OBJ_caneca_madeira', C, M)

def o_jarra(C, M):
    b = B(); b.sphere('cer1', (0, 0, 0.1), 0.085, sub=3, scale=(1, 1, 1.15)); b.cyl('cer1', (0, 0, 0.22), 0.04, 0.08, seg=16, r2=0.05)
    b.cyl('cer1', (0, 0, 0.265), 0.055, 0.015, seg=16); b.cyl('cer1', (-0.05, 0, 0.27), 0.012, 0.04, seg=8, rot=(0, -1.1, 0))
    b.ring('cer1', (0, 0, 0.0), 0.05, 0.035, 0.015, seg=16) if False else None
    b.cyl('cer1', (0.085, 0, 0.17), 0.012, 0.13, seg=8, rot=(0, -0.35, 0)); b.cyl('cer1', (0.06, 0, 0.235), 0.012, 0.06, seg=8, rot=(0, 1.2, 0))
    b.cyl('cer3', (0, 0, 0.13), 0.096, 0.02, seg=24); b.cyl('cer3', (0, 0, 0.07), 0.093, 0.015, seg=24)
    return fim(b, 'OBJ_jarra', C, M)

def o_cadeira(C, M):
    b = B(); cadeira(b, (0, 0, 0)); return fim(b, 'OBJ_cadeira', C, M)

def o_banquinho(C, M):
    b = B(); banquinho(b, (0, 0, 0)); return fim(b, 'OBJ_banquinho', C, M)

def o_caldeirao(C, M):
    b = B()
    for k in range(9):
        a = k * 2 * math.pi / 9; b.sphere('pedra_base', (0.28 * math.cos(a), 0.28 * math.sin(a), 0.05), 0.08, sub=1, scale=(1.2, 1, 0.7), wob=0.2, seed=k)
    for k in range(3): b.cyl('tronco', (0, 0, 0.06), 0.03, 0.4, seg=8, rot=(math.pi / 2, 0, k * 1.05))
    b.sphere('ki_brasa', (0, 0, 0.05), 0.15, sub=2, scale=(1, 1, 0.3)); b.sphere('ki_chama', (0, 0, 0.13), 0.08, sub=2, scale=(1, 1, 1.6), wob=0.3)
    for s in (-1, 1): b.cyl('ferro', (s * 0.4, 0, 0.45), 0.012, 0.9, seg=6)
    b.cyl('ferro', (0, 0, 0.88), 0.012, 0.82, seg=6, rot=(0, math.pi / 2, 0))
    caldeirao(b, (0, 0, 0.18)); b.cyl('ferro', (0, 0, 0.7), 0.005, 0.36, seg=4)
    return fim(b, 'OBJ_caldeirao_fogo', C, M)

def o_vela(C, M):
    b = B(); vela(b, (0, 0, 0), 0.14); b.ring('ki_latao', (0.07, 0, 0.012), 0.025, 0.017, 0.01, seg=12)
    return fim(b, 'OBJ_vela', C, M)

def o_saco(C, M):
    b = B(); saco(b, (0, 0, 0), 0.8, seed=3); return fim(b, 'OBJ_saco_sal', C, M)

def o_saco_aberto(C, M):
    b = B(); b.sphere('juta', (0, 0, 0.16), 0.2, sub=2, scale=(1.4, 1, 0.8), wob=0.1, seed=5)
    b.ring('juta', (0.27, 0, 0.13), 0.12, 0.1, 0.05, seg=16) if False else b.cyl('juta', (0.27, 0, 0.14), 0.12, 0.08, seg=16, rot=(0, math.pi / 2, 0))
    for k in range(5): b.sphere('sal', (0.38 + 0.06 * k, 0.03 * math.sin(k * 2), 0.02), 0.09 - 0.012 * k, sub=2, scale=(1.2, 1, 0.35), wob=0.2, seed=k)
    return fim(b, 'OBJ_saco_derramado', C, M)

def o_placa(C, M):
    b = B(); b.box('madeira_cl', (0, 0, 0.5), (0.6, 0.04, 0.42), bevel=0.02)
    for s in (-1, 1): b.box('madeira', (s * 0.24, 0.08, 0.3), (0.05, 0.05, 0.62), rot=(-0.25, 0, 0)); b.box('madeira', (s * 0.24, -0.08, 0.3), (0.05, 0.05, 0.62), rot=(0.25, 0, 0))
    for k in range(3): b.cyl('ki_ouro', (-0.1 + k * 0.1, -0.025, 0.4), 0.035, 0.01, seg=16, rot=(math.pi / 2, 0, 0))
    ob = fim(b, 'OBJ_placa_sal3', C, M)
    tx = texto(C, M, 'SAL 3', (0, -0.03, 0.53), 0.16, 'ki_giz'); tx.data.align_x = 'CENTER'; tx.parent = ob
    return ob

def o_moedas(C, M):
    b = B()
    for k in range(5): b.cyl('ki_ouro', (0, 0, 0.004 + k * 0.009), 0.03, 0.008, seg=20, rot=(0.03 * k, 0, 0))
    for (x, y) in ((0.07, 0.02), (0.04, -0.06), (-0.06, -0.04)): b.cyl('ki_ouro', (x, y, 0.004), 0.03, 0.008, seg=20)
    return fim(b, 'OBJ_moedas', C, M)

def o_balanca(C, M):
    b = B(); balanca(b, (0, 0, 0), 1.3); return fim(b, 'OBJ_balanca', C, M)

def o_barril_sal(C, M):
    b = B(); barril(b, (0, 0, 0), 0.75, aberto=True); monte_sal(b, (0, 0, 0.7), 0.17)
    b.cyl('madeira', (-0.33, -0.05, 0.26), 0.25, 0.03, seg=24, rot=(0, -1.35, 0)); b.box('ferro', (-0.31, -0.05, 0.26), (0.02, 0.04, 0.4), rot=(0, -0.2, 0))
    return fim(b, 'OBJ_barril_sal', C, M)

def o_potes_slime(C, M):
    b = B(); b.box('madeira', (0, 0, 0.1), (0.55, 0.15, 0.03), bevel=0.005)
    for s in (-1, 1): b.box('madeira', (s * 0.22, 0, 0.05), (0.03, 0.12, 0.1))
    for k in range(3): pote_vidro(b, (-0.17 + k * 0.17, 0, 0.115), 0.06 + 0.005 * (k % 2), 0.15 + 0.02 * (k % 2), brilho=True)
    return fim(b, 'OBJ_potes_slime', C, M)

def o_temperos(C, M):
    b = B(); pote(b, (-0.08, 0.03, 0), 0.07, 0.2, 'cer0'); pote(b, (-0.16, -0.05, 0), 0.06, 0.14, 'cer2')
    for k, m in enumerate(('cenoura', 'ensopado', 'erva')):
        x = 0.04 + k * 0.08; b.cyl('ki_vidro', (x, -0.03, 0.06), 0.032, 0.12, seg=12); b.cyl(m, (x, -0.03, 0.04), 0.028, 0.08, seg=12); b.cyl('madeira_cl', (x, -0.03, 0.125), 0.024, 0.02, seg=10)
    return fim(b, 'OBJ_potes_temperos', C, M)

def o_lousa(C, M):
    b = B(); b.box('madeira_esc', (0, 0, 0.55), (0.6, 0.04, 0.45), bevel=0.01); b.box('ki_lousa', (0, -0.022, 0.55), (0.52, 0.01, 0.37))
    for s in (-1, 1): b.box('madeira', (s * 0.24, 0.05, 0.38), (0.04, 0.04, 0.8), rot=(-0.12, 0, 0))
    b.box('madeira', (0, 0.17, 0.38), (0.04, 0.04, 0.8), rot=(0.4, 0, 0))
    ob = fim(b, 'OBJ_lousa_cavalete', C, M)
    d = desenho_slime(C, (0, -0.03, 0.53), M, 0.16)
    if d: d.parent = ob
    return ob

def o_vareta(C, M):
    b = B(); b.cyl('madeira_cl', (0, 0, 0.012), 0.008, 0.6, seg=8, r2=0.005, rot=(0, math.pi / 2, 0.3)); return fim(b, 'OBJ_vareta', C, M)

def o_lanca(C, M):
    b = B(); b.cyl('madeira', (0, 0, 0.02), 0.014, 1.4, seg=10, rot=(0, math.pi / 2, 0.4))
    v = Vector((math.cos(0.4), math.sin(0.4), 0)); p = v * 0.78
    b.sphere('ki_aco', (p.x, p.y, 0.02), 0.04, sub=2, scale=(3.0, 0.9, 0.25)) if False else b.cyl('ki_aco', (p.x, p.y, 0.02), 0.035, 0.18, seg=4, r2=0.001, rot=(0, math.pi / 2, 0.4))
    q = v * 0.66; b.cyl('corda', (q.x, q.y, 0.02), 0.018, 0.05, seg=8, rot=(0, math.pi / 2, 0.4)); q = -v * 0.7; b.cyl('ferro', (q.x, q.y, 0.02), 0.016, 0.03, seg=8, rot=(0, math.pi / 2, 0.4))
    return fim(b, 'OBJ_lanca', C, M)

def o_botas(C, M):
    b = B()
    for s in (-1, 1):
        x = s * 0.1; b.cyl('ki_couro_bota', (x, 0.03, 0.12), 0.055, 0.2, seg=16); b.sphere('ki_couro_bota', (x, -0.07, 0.045), 0.06, sub=2, scale=(0.95, 1.9, 0.7))
        b.box('madeira_esc', (x, -0.04, 0.012), (0.12, 0.3, 0.025), bevel=0.01); b.cyl('ki_couro_bota', (x, 0.03, 0.235), 0.07, 0.06, seg=16, r2=0.08)
        b.box('ferro', (x, -0.026, 0.1), (0.05, 0.01, 0.02))
    return fim(b, 'OBJ_botas', C, M)

def o_meias(C, M):
    b = B()
    for s in (-1, 1): meia(b, (s * 0.08, 0, 0))
    return fim(b, 'OBJ_meias', C, M)

def o_forja(C, M):
    b = B(); b.box('pedra_base', (0, 0.1, 0.4), (0.8, 0.6, 0.8), bevel=0.04); b.box('pedra_base', (0, 0.2, 1.05), (0.4, 0.35, 0.6), taper=(0.8, 0.8))
    b.box('carvao', (0, -0.05, 0.45), (0.4, 0.4, 0.3)); b.sphere('ki_brasa', (0, -0.15, 0.42), 0.15, sub=2, scale=(1.2, 0.6, 0.4), wob=0.3)
    b.cyl('tronco', (-0.5, -0.45, 0.2), 0.16, 0.4, seg=14); b.box('bigorna', (-0.5, -0.45, 0.46), (0.26, 0.13, 0.12), bevel=0.01)
    b.cyl('bigorna', (-0.66, -0.45, 0.48), 0.05, 0.14, seg=10, r2=0.005, rot=(0, -math.pi / 2, 0)); b.box('bigorna', (-0.5, -0.45, 0.38), (0.12, 0.09, 0.08))
    return fim(b, 'OBJ_forja_bigorna', C, M)

OBJETOS = [o_maca, o_tabua, o_tigela_sal, o_pao, o_frango, o_ensopado, o_garfo, o_caneca_estanho, o_caneca_madeira, o_jarra, o_vela,
           o_cadeira, o_banquinho, o_caldeirao, o_saco, o_saco_aberto, o_placa, o_moedas, o_balanca, o_barril_sal, o_potes_slime,
           o_temperos, o_lousa, o_vareta, o_lanca, o_botas, o_meias, o_forja]

def folha_objetos(colunas=7, cel=1.0):
    """constroi todos os objetos (escala real) em grade; guarda a escala de exibicao em ob['vis'] para a folha."""
    M = _mats_obj(mats()); C = coll('OBJETOS'); obs = []
    for i, fn in enumerate(OBJETOS):
        ob = fn(C, M); r, c = divmod(i, colunas)
        ob.location = ((c - (colunas - 1) / 2) * cel * 1.15, -(r - 1.5) * cel * 1.55, 0)
        bpy.context.view_layer.update(); dim = max(ob.dimensions); ob['vis'] = min(6.0, 0.62 / max(dim, 0.05))
        obs.append(ob)
    return obs

def render_folha_objetos(obs, path):
    sc = bpy.context.scene
    for ob in obs: ob.scale = (ob['vis'],) * 3
    me = bpy.data.meshes.new('chao_folha'); h = 30; me.from_pydata([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], [], [[0, 1, 2, 3]])
    me.materials.append(pmat('ki_chao_folha', '#C9C3B8', 0.85)); ch = bpy.data.objects.new('chao_folha', me); sc.collection.objects.link(ch)
    ligar_luz_real(48, 0.0, 1.0); sol_pela_janela((3, 6, 8), (0, 0, 0))
    cd = bpy.data.cameras.new('CAM_folha'); cd.type = 'ORTHO'; cd.ortho_scale = 8.9
    cam = bpy.data.objects.new('CAM_folha', cd); sc.collection.objects.link(cam); cam.location = (0, -9, 7.2)
    cam.rotation_euler = (Vector((0, -0.1, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = cam
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
    r.filepath = path; bpy.ops.render.render(write_still=True)
    for ob in obs: ob.scale = (1, 1, 1)
    bpy.data.objects.remove(cam); bpy.data.objects.remove(ch)
