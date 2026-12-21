# build_dragao.py — DRAGAO REI (2.5D, mesmo esquema do heroi) a partir de biblioteca\personagens\dragao_rei\ref.jpg (opcao 3, 756x1344)
# Pecas planas com relevo (mk3d do heroi) + tinta, materiais realistas (escamas, placas com fogo, membrana translucida, chifre, garra),
# rosto com shape keys (olhos, sobrancelhas, boca), rig de ossos (corpo, pescoco, cabeca, asas, bracos, cauda),
# controle rig['respirar'] (0..1) que infla peito/barriga e acende as rachaduras.
# Escala: dragao sentado ~5.5 m (chifres -> pes), heroi 1.865 m. -Y = em direcao a camera.
import bpy, bmesh, math, sys, importlib
from mathutils import Vector, Matrix
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import build_heroi as BH
importlib.reload(BH)

S = 5.5 / 475.0          # m/px (chifres y=375 -> pes y=850)
OX, OY = 420, 850         # origem: entre os pes
NE, NB, NM = 40, 14, 24

def setup():
    BH.S, BH.OX, BH.OY = S, OX, OY
    BH.INK_T = 0.05; BH.INKD = 0.012; BH.INK_SHIFT = (0.008, -0.012)
    BH.MAT_INK = BH.mat('tinta_dragao', '#0B0606', 1.0)

P = lambda x, y: BH.P(x, y)
PS = lambda pts: BH.PS(pts)
hexcol = BH.hexcol

# ================= MATERIAIS =================
MT = {}
def _nm(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    n, l = m.node_tree.nodes, m.node_tree.links
    return m, n, l, n.get('Principled BSDF'), n.get('Material Output')

def _co(n, l, scale=(1, 1, 1), x=-1500):
    tc = n.new('ShaderNodeTexCoord'); tc.location = (x, 0)
    mp = n.new('ShaderNodeMapping'); mp.location = (x + 200, 0); mp.inputs['Scale'].default_value = scale
    l.new(tc.outputs['Object'], mp.inputs['Vector']); return mp.outputs[0]

def _mr(n, l, src, a, b, c=0.0, d=1.0, loc=(0, 0)):
    if isinstance(c, tuple): loc, c, d = c, 0.0, 1.0
    r = n.new('ShaderNodeMapRange'); r.location = loc; r.inputs[1].default_value = a; r.inputs[2].default_value = b
    r.inputs[3].default_value = c; r.inputs[4].default_value = d; l.new(src, r.inputs[0]); return r.outputs[0]

def _mix(n, l, fac, a, b, loc=(0, 0), mode='MIX'):
    m = n.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = mode; m.location = loc
    if isinstance(fac, float): m.inputs[0].default_value = fac
    else: l.new(fac, m.inputs[0])
    for k, v in ((6, a), (7, b)):
        if isinstance(v, tuple): m.inputs[k].default_value = v
        else: l.new(v, m.inputs[k])
    return m.outputs[2]

def _math(n, l, op, a, b=None, loc=(0, 0)):
    m = n.new('ShaderNodeMath'); m.operation = op; m.location = loc
    for k, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): m.inputs[k].default_value = v
        else: l.new(v, m.inputs[k])
    return m.outputs[0]

def escamas_mat(name, c1, c2, scale=7.0, bump=0.7):
    """Escamas reais: cada celula e uma escama abaulada, borda escura funda, cor variando por escama, brilho de couro."""
    if name in MT: return MT[name]
    m, n, l, b, out = _nm(name)
    co = _co(n, l, (scale, scale * 0.7, scale * 1.35))
    v1 = n.new('ShaderNodeTexVoronoi'); v1.location = (-1100, 200); v1.inputs['Randomness'].default_value = 0.8; l.new(co, v1.inputs['Vector'])
    ve = n.new('ShaderNodeTexVoronoi'); ve.location = (-1100, -100); ve.feature = 'DISTANCE_TO_EDGE'; ve.inputs['Randomness'].default_value = 0.8
    l.new(co, ve.inputs['Vector'])
    sep = n.new('ShaderNodeSeparateColor'); sep.location = (-900, 300); l.new(v1.outputs['Color'], sep.inputs[0])
    base = _mix(n, l, sep.outputs[0], hexcol(c1), hexcol(c2), (-700, 300))
    nz = n.new('ShaderNodeTexNoise'); nz.location = (-1100, -400); nz.inputs['Scale'].default_value = 12; nz.inputs['Detail'].default_value = 6
    l.new(co, nz.inputs['Vector'])
    grime = _mr(n, l, nz.outputs['Fac'], 0.3, 0.7, 0.8, 1.1, (-900, -400))
    base = _mix(n, l, 1.0, base, grime, (-550, 300), 'MULTIPLY')
    edge = _mr(n, l, ve.outputs['Distance'], 0.0, 0.14, (-900, -100))     # 0 na borda -> 1 no meio
    # telha: dentro de cada escama, parte de cima escura (coberta pela escama de cima), borda de baixo clara
    dv = n.new('ShaderNodeVectorMath'); dv.operation = 'SUBTRACT'; dv.location = (-950, 500); l.new(co, dv.inputs[0]); l.new(v1.outputs['Position'], dv.inputs[1])
    sz = n.new('ShaderNodeSeparateXYZ'); sz.location = (-800, 500); l.new(dv.outputs[0], sz.inputs[0])
    telha = _mr(n, l, sz.outputs['Z'], -0.11, 0.11, 1.25, 0.35, (-650, 500))
    base = _mix(n, l, 1.0, base, telha, (-450, 450), 'MULTIPLY')
    col = _mix(n, l, edge, (0.03, 0.015, 0.012, 1), base, (-350, 300))
    l.new(col, b.inputs['Base Color'])
    dome = _math(n, l, 'MULTIPLY', _math(n, l, 'POWER', edge, 0.5, (-750, -200)), telha, (-650, -200))
    h = _math(n, l, 'MULTIPLY_ADD', nz.outputs['Fac'], 0.15, (-500, -250)); l.new(dome, h.node.inputs[2])
    bp = n.new('ShaderNodeBump'); bp.location = (-300, -250); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.03
    l.new(h, bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal']); l.new(bp.outputs['Normal'], b.inputs['Coat Normal'])
    rr = _mr(n, l, nz.outputs['Fac'], 0.3, 0.7, 0.38, 0.62, (-500, 0)); l.new(rr, b.inputs['Roughness'])
    b.inputs['Coat Weight'].default_value = 0.25; b.inputs['Coat Roughness'].default_value = 0.35
    m.diffuse_color = hexcol(c1); MT[name] = m; return m

def barriga_mat():
    """Placas do peito em V (chevron) com sulcos fundos e rachaduras de fogo. Node 'brilho' (Value) = intensidade (respirar)."""
    if 'dragao_barriga' in MT: return MT['dragao_barriga']
    m, n, l, b, out = _nm('dragao_barriga')
    tc = n.new('ShaderNodeTexCoord'); tc.location = (-1700, 0)
    sp = n.new('ShaderNodeSeparateXYZ'); sp.location = (-1500, 0); l.new(tc.outputs['Object'], sp.inputs[0])
    ax = _math(n, l, 'ABSOLUTE', sp.outputs['X'], None, (-1350, 100))
    w = _math(n, l, 'MULTIPLY_ADD', ax, 0.45, (-1200, 50)); l.new(sp.outputs['Z'], w.node.inputs[2])
    w = _math(n, l, 'DIVIDE', w, 0.42, (-1050, 50))
    fr = _math(n, l, 'FRACT', w, None, (-900, 50)); inv = _math(n, l, 'SUBTRACT', 1.0, fr, (-900, -50))
    dd = _math(n, l, 'MINIMUM', fr, inv, (-750, 0))
    sulco = _mr(n, l, dd, 0.0, 0.06, (-600, 0))             # 0 no sulco -> 1 na placa
    nz = n.new('ShaderNodeTexNoise'); nz.location = (-1200, -300); nz.inputs['Scale'].default_value = 9; nz.inputs['Detail'].default_value = 8
    l.new(tc.outputs['Object'], nz.inputs['Vector'])
    base = _mix(n, l, _mr(n, l, nz.outputs['Fac'], 0.35, 0.65, (-900, -300)), hexcol('#6E5A50'), hexcol('#9C8576'), (-600, 300))
    col = _mix(n, l, sulco, (0.06, 0.035, 0.03, 1), base, (-400, 300))
    # rachaduras: voronoi de borda, so em parte das placas e mais nos sulcos
    vr = n.new('ShaderNodeTexVoronoi'); vr.location = (-1200, -600); vr.feature = 'DISTANCE_TO_EDGE'; vr.inputs['Scale'].default_value = 3.2
    l.new(tc.outputs['Object'], vr.inputs['Vector'])
    cr = _mr(n, l, vr.outputs['Distance'], 0.0, 0.025, 1.0, 0.0, (-950, -600))
    gt = _mr(n, l, nz.outputs['Fac'], 0.56, 0.6, (-950, -750))
    sul_inv = _mr(n, l, dd, 0.0, 0.02, 1.0, 0.0, (-950, -850))
    crack = _math(n, l, 'MAXIMUM', _math(n, l, 'MULTIPLY', cr, gt, (-750, -650)), _math(n, l, 'MULTIPLY', sul_inv, 0.2, (-750, -850)), (-600, -700))
    br = n.new('ShaderNodeValue'); br.name = 'brilho'; br.label = 'brilho'; br.location = (-600, -950); br.outputs[0].default_value = 0.6
    em = _math(n, l, 'MULTIPLY', crack, br.outputs[0], (-450, -700)); em = _math(n, l, 'MULTIPLY', em, 9.0, (-300, -700))
    l.new(em, b.inputs['Emission Strength']); b.inputs['Emission Color'].default_value = hexcol('#FF6A12')
    col = _mix(n, l, crack, col, hexcol('#5A1404'), (-250, 300))
    l.new(col, b.inputs['Base Color'])
    h = _math(n, l, 'MULTIPLY_ADD', nz.outputs['Fac'], 0.2, (-450, -250)); l.new(sulco, h.node.inputs[2])
    bp = n.new('ShaderNodeBump'); bp.location = (-250, -250); bp.inputs['Strength'].default_value = 0.8; bp.inputs['Distance'].default_value = 0.04
    l.new(h, bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.55; b.inputs['Coat Weight'].default_value = 0.15
    m.diffuse_color = hexcol('#8A7366'); MT['dragao_barriga'] = m; return m

def membrana_mat():
    """Membrana de couro fino: veias, rugas, translucida (a lava atras acende a asa)."""
    if 'dragao_membrana' in MT: return MT['dragao_membrana']
    m, n, l, b, out = _nm('dragao_membrana')
    co = _co(n, l, (1.0, 1.0, 1.0))
    nz = n.new('ShaderNodeTexNoise'); nz.location = (-1100, 300); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 6
    l.new(co, nz.inputs['Vector'])
    vv = n.new('ShaderNodeTexVoronoi'); vv.location = (-1100, 0); vv.feature = 'DISTANCE_TO_EDGE'; vv.inputs['Scale'].default_value = 1.6
    wm = _mix(n, l, 0.4, co, nz.outputs['Color'], (-1250, 0), 'LINEAR_LIGHT'); l.new(wm, vv.inputs['Vector'])
    vein = _mr(n, l, vv.outputs['Distance'], 0.0, 0.02, 1.0, 0.0, (-900, 0))
    fine = n.new('ShaderNodeTexWave'); fine.location = (-1100, -300); fine.inputs['Scale'].default_value = 6; fine.inputs['Distortion'].default_value = 6
    l.new(co, fine.inputs['Vector'])
    base = _mix(n, l, _mr(n, l, nz.outputs['Fac'], 0.3, 0.7, (-900, 300)), hexcol('#6E3329'), hexcol('#A25A47'), (-650, 300))
    col = _mix(n, l, vein, base, hexcol('#3A1612'), (-450, 300))
    l.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.6
    hh = _math(n, l, 'MULTIPLY_ADD', fine.outputs['Fac'], 0.3, (-650, -250)); l.new(vein, hh.node.inputs[2])
    bp = n.new('ShaderNodeBump'); bp.location = (-400, -250); bp.inputs['Strength'].default_value = 0.4; bp.inputs['Distance'].default_value = 0.02
    l.new(hh, bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    tr = n.new('ShaderNodeBsdfTranslucent'); tr.location = (-200, -400); tr.inputs['Color'].default_value = hexcol('#E0703A')
    ms = n.new('ShaderNodeMixShader'); ms.location = (100, 0); ms.inputs[0].default_value = 0.3
    l.new(b.outputs[0], ms.inputs[1]); l.new(tr.outputs[0], ms.inputs[2]); l.new(ms.outputs[0], out.inputs['Surface'])
    m.diffuse_color = hexcol('#8E4A3C'); MT['dragao_membrana'] = m; return m

def chifre_mat():
    if 'dragao_chifre' in MT: return MT['dragao_chifre']
    m, n, l, b, out = _nm('dragao_chifre')
    co = _co(n, l, (1, 1, 1))
    wv = n.new('ShaderNodeTexWave'); wv.location = (-1100, 0); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
    wv.inputs['Scale'].default_value = 9; wv.inputs['Distortion'].default_value = 3; wv.inputs['Detail'].default_value = 4; l.new(co, wv.inputs['Vector'])
    nz = n.new('ShaderNodeTexNoise'); nz.location = (-1100, 300); nz.inputs['Scale'].default_value = 25; nz.inputs['Detail'].default_value = 8; l.new(co, nz.inputs['Vector'])
    base = _mix(n, l, _mr(n, l, nz.outputs['Fac'], 0.3, 0.7, (-850, 300)), hexcol('#8C7658'), hexcol('#D6C3A0'), (-600, 300))
    col = _mix(n, l, 1.0, base, _mr(n, l, wv.outputs['Fac'], 0.0, 0.25, 0.6, 1.0, (-850, 0)), (-400, 300), 'MULTIPLY')
    l.new(col, b.inputs['Base Color'])
    bp = n.new('ShaderNodeBump'); bp.location = (-300, -250); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 0.01
    hh = _math(n, l, 'ADD', wv.outputs['Fac'], nz.outputs['Fac'], (-550, -250)); l.new(hh, bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.42; b.inputs['Coat Weight'].default_value = 0.3
    m.diffuse_color = hexcol('#C2AE8A'); MT['dragao_chifre'] = m; return m

def garra_mat():
    if 'dragao_garra' in MT: return MT['dragao_garra']
    m, n, l, b, out = _nm('dragao_garra')
    co = _co(n, l, (1, 1, 1))
    nz = n.new('ShaderNodeTexNoise'); nz.location = (-1100, 0); nz.inputs['Scale'].default_value = 30; nz.inputs['Detail'].default_value = 8; l.new(co, nz.inputs['Vector'])
    l.new(_mix(n, l, _mr(n, l, nz.outputs['Fac'], 0.3, 0.7, (-850, 0)), hexcol('#2A201B'), hexcol('#6B5A4A'), (-600, 200)), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.32; b.inputs['Coat Weight'].default_value = 0.5
    bp = n.new('ShaderNodeBump'); bp.location = (-300, -250); bp.inputs['Strength'].default_value = 0.3; l.new(nz.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = hexcol('#3A2C25'); MT['dragao_garra'] = m; return m

# ================= GEOMETRIA =================
def path_smooth(pts, n=40):
    """Catmull-Rom aberto em px."""
    P_ = [Vector(p) for p in pts]; P_ = [P_[0]] + P_ + [P_[-1]]; out = []
    seg = len(P_) - 3
    for i in range(n):
        t = i / (n - 1) * seg; k = min(int(t), seg - 1); u = t - k
        p0, p1, p2, p3 = P_[k], P_[k + 1], P_[k + 2], P_[k + 3]
        q = 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
        out.append((q.x, q.y))
    return out

def spike(p0, pc, p1, w):
    """Espinho/chifre/garra afinando ate a ponta (px)."""
    return BH.stroke(BH.bez(p0, pc, p1, NB), BH.widths3(NB, w, w * 0.55, 0.6))

def peca(name, px_poly, y, m, c, depth, n=120, perfil='parabola', step=None, smooth_it=1):
    name = 'DR_' + name
    pts = PS(BH.chaikin(px_poly, smooth_it) if smooth_it else px_poly)
    xs = [p[0] for p in pts]; zs = [p[1] for p in pts]
    size = min(max(xs) - min(xs), max(zs) - min(zs))
    st = step or max(0.012, size / 45)
    return BH.mk3d(name, pts, y, m, c, depth, n=n, perfil=perfil, step=st)

def lid(pts, c, top, slope):
    """Palpebra reta inclinada (px): corta o topo do olho (y menor = mais alto)."""
    return [(x, max(y, c[1] - top + slope * (x - c[0]))) for x, y in pts]

def eye_shapes(c, rx, ry, inner_sign):
    """inner_sign: +1 se o canto interno (nariz) fica a direita. Basis = bravo (palpebra inclinada descendo p/ dentro)."""
    E = lambda cc, a, b_: BH.ellipse(cc, a, b_, NE, a0=math.pi)
    sl = 0.45 * inner_sign
    def parts(scl, pup): return [BH.offset(BH.ccw(scl), 3.0), scl, pup]
    pc = (c[0] + 3 * inner_sign, c[1] + 1)
    return {
        'Basis':   parts(lid(E(c, rx, ry), c, ry * 0.45, sl), lid(E(pc, rx * 0.34, ry * 0.55), c, ry * 0.45, sl)),
        'aberto':  parts(E(c, rx * 1.08, ry * 1.25), E((c[0], c[1]), rx * 0.32, ry * 0.5)),
        'fechado': parts(E((c[0], c[1] + ry * 0.3), rx, 0.9), E((c[0], c[1] + ry * 0.3), 0.6, 0.4)),
        'dor':     parts(lid(E((c[0], c[1] + 2), rx, ry * 0.5), c, ry * 0.15, -sl), E((c[0], c[1] + 2), rx * 0.25, ry * 0.25)),
        'olhar_x': parts(lid(E(c, rx, ry), c, ry * 0.45, sl), lid(E((pc[0] + rx * 0.45, pc[1]), rx * 0.34, ry * 0.55), c, ry * 0.45, sl)),
    }

def brow_shapes(D):
    return {k: [BH.stroke(BH.bez(*pts, NB), BH.widths3(NB, 9, 13, 8))] for k, pts in D.items()}

def mouth_shapes():
    def st(p0, pc, p1, w): return [BH.stroke(BH.bez(p0, pc, p1, NM), BH.widths3(NM, *w))]
    def ell(c, rx, ry):
        bot = [(c[0] + rx * math.cos(a), c[1] + ry * math.sin(a)) for a in [math.pi - math.pi * i / (NM - 1) for i in range(NM)]]
        top = [(c[0] + rx * math.cos(a), c[1] - ry * 0.4 * math.sin(a)) for a in [math.pi * i / (NM - 1) for i in range(NM)]]
        return [bot + top]
    return {'Basis':    st((316, 530), (382, 544), (452, 522), (4, 6, 4)),
            'careta':   st((316, 542), (382, 526), (452, 540), (5, 8, 5)),
            'aberto':   ell((385, 540), 50, 26),
            'ofegante': ell((385, 538), 34, 12)}

# ================= MONTAGEM =================
def coll(name, parent):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in [x.name for x in parent.children]: parent.children.link(c)
    return c

def build(out_blend=None):
    setup()
    sc = bpy.context.scene
    C = coll('DRAGAO', sc.collection); CB = coll('DRAGAO_corpo', C); CR = coll('DRAGAO_rosto', C)
    M_ESC = escamas_mat('dragao_escamas', '#4A3030', '#6A423D', scale=3.0)
    M_ESC2 = escamas_mat('dragao_escamas_asa', '#553532', '#74463F', scale=4.5)
    M_BAR = barriga_mat(); M_MEM = membrana_mat(); M_CHI = chifre_mat(); M_GAR = garra_mat()
    M_BR = BH.mat('dragao_olho', '#F1ECE2', 0.35); M_INK = BH.MAT_INK
    parts = {}   # nome -> (objetos, osso)
    def add(key, obs, bone): parts[key] = (obs, bone)

    # ---- asas (atras de tudo) ----
    asaR = [(470, 622), (480, 585), (497, 550), (515, 520), (530, 498), (548, 512), (590, 548), (630, 590), (665, 640), (690, 690), (706, 758),
            (690, 742), (676, 712), (664, 724), (650, 700), (632, 712), (616, 688), (598, 700), (585, 680), (565, 690), (540, 672), (515, 662), (495, 652)]
    add('asaR_mem', peca('asa.R_membrana', asaR, 0.62, M_MEM, CB, 0.08, n=160), 'asa.R')
    for k, (p0, pc, p1, w) in enumerate((((472, 622), (495, 552), (530, 498), 22), ((530, 498), (625, 600), (706, 758), 13),
                                          ((530, 498), (602, 598), (650, 702), 11), ((530, 498), (575, 598), (597, 692), 10),
                                          ((530, 498), (538, 560), (545, 672), 9))):
        add(f'asaR_osso{k}', peca(f'asa.R_osso{k}', BH.stroke(path_smooth([p0, pc, p1], NB), BH.widths3(NB, w, w * 0.8, w * 0.5)), 0.55, M_ESC2, CB, 0.06, n=90, smooth_it=0), 'asa.R')
    add('asaR_garra', peca('asa.R_garra', spike((532, 502), (522, 486), (527, 470), 12), 0.54, M_GAR, CB, 0.05, n=60, smooth_it=0), 'asa.R')
    asaL = [(334, 604), (312, 592), (284, 578), (291, 600), (287, 640), (284, 700), (291, 760), (302, 805), (316, 770), (326, 712), (332, 660)]
    add('asaL_mem', peca('asa.L_membrana', asaL, 0.62, M_MEM, CB, 0.06, n=120), 'asa.L')
    add('asaL_osso', peca('asa.L_osso', BH.stroke(path_smooth([(334, 610), (305, 590), (283, 578)], NB), BH.widths3(NB, 15, 11, 7)), 0.55, M_ESC2, CB, 0.05, n=80, smooth_it=0), 'asa.L')
    add('asaL_garra', peca('asa.L_garra', spike((284, 580), (272, 572), (268, 558), 10), 0.54, M_GAR, CB, 0.04, n=60, smooth_it=0), 'asa.L')

    # ---- cauda ----
    cpath = path_smooth([(552, 772), (615, 784), (665, 806), (690, 838), (672, 863), (610, 871), (540, 875), (468, 884)], 48)
    cws = [64 - 46 * (i / 47) ** 0.8 for i in range(48)]
    add('cauda', peca('cauda', BH.stroke(cpath, cws), 0.36, M_ESC, CB, 0.2, n=200, smooth_it=0), 'cauda')
    for k, i in enumerate(range(4, 44, 5)):
        p = Vector(cpath[i]); d = (Vector(cpath[i + 1]) - Vector(cpath[i - 1])).normalized(); nr = Vector((d.y, -d.x))
        if nr.y > 0 and i < 20: nr = -nr
        base = p + nr * cws[i] * 0.42; tip = base + nr * (14 - k * 0.8)
        add(f'cauda_esp{k}', peca(f'cauda_espinho{k}', spike(tuple(base), tuple(base.lerp(tip, 0.5) + d * 3), tuple(tip + d * 4), 10 - k * 0.6), 0.4, M_CHI, CB, 0.03, n=40, smooth_it=0), 'cauda')

    # ---- coxa e pe direito (atras do corpo) ----
    add('coxa', peca('coxa.R', BH.ellipse((548, 742), 54, 64, 64), 0.16, M_ESC, CB, 0.28, n=120, perfil='esfera', smooth_it=0), 'raiz')
    add('pe', peca('pe.R', [(512, 798), (560, 792), (600, 803), (612, 828), (592, 842), (540, 845), (508, 836)], 0.0, M_ESC, CB, 0.12), 'raiz')
    for k, cx in enumerate((520, 545, 570, 596)):
        add(f'pe_g{k}', peca(f'pe.R_garra{k}', spike((cx, 832), (cx + 4, 842), (cx + 1, 853), 9), -0.14, M_GAR, CB, 0.03, n=40, smooth_it=0), 'raiz')

    # ---- espinhos do pescoco (atras do corpo) ----
    for k, (a, t) in enumerate((((474, 510), (494, 501)), ((477, 532), (498, 528)), ((481, 557), (502, 557)), ((485, 582), (505, 586)), ((489, 608), (508, 616)))):
        add(f'esp_pesc{k}', peca(f'pescoco_espinho{k}', spike(a, ((a[0] + t[0]) / 2, (a[1] + t[1]) / 2 - 2), t, 13), 0.05, M_CHI, CB, 0.03, n=40, smooth_it=0), 'pescoco')

    # ---- corpo + pescoco ----
    corpo = [(352, 548), (372, 556), (400, 560), (430, 556), (462, 545), (476, 562), (482, 600), (492, 640), (505, 680), (510, 730), (505, 780),
             (490, 815), (460, 835), (420, 842), (380, 838), (345, 825), (325, 795), (318, 750), (320, 700), (326, 650), (336, 600), (344, 570)]
    add('corpo', peca('corpo', corpo, 0.0, M_ESC, CB, 0.38, n=180), 'corpo')
    bar = [(358, 566), (395, 573), (432, 570), (452, 592), (462, 640), (466, 700), (458, 760), (440, 805), (410, 822), (380, 815), (358, 790),
           (345, 740), (342, 690), (344, 630), (350, 590)]
    add('barriga', peca('barriga', bar, -0.39, M_BAR, CB, 0.14, n=160), 'corpo')

    # ---- bracos ----
    bL = [(325, 690), (345, 700), (352, 760), (347, 800), (362, 815), (357, 836), (330, 832), (300, 840), (284, 832), (290, 810), (310, 800), (313, 760), (315, 722)]
    add('bracoL', peca('braco.L', bL, -0.56, M_ESC, CB, 0.18, n=140), 'braco.L')
    for k, cx in enumerate((292, 310, 330, 350)):
        add(f'bL_g{k}', peca(f'braco.L_garra{k}', spike((cx, 828), (cx - 5, 840), (cx - 2, 852), 9), -0.76, M_GAR, CB, 0.03, n=40, smooth_it=0), 'braco.L')
    bR = [(465, 640), (495, 660), (510, 710), (505, 770), (495, 800), (520, 815), (516, 845), (490, 851), (460, 849), (440, 841), (445, 815), (468, 800),
          (472, 760), (470, 700), (458, 662)]
    add('bracoR', peca('braco.R', bR, -0.56, M_ESC, CB, 0.18, n=140), 'braco.R')
    for k, cx in enumerate((450, 470, 492, 512)):
        add(f'bR_g{k}', peca(f'braco.R_garra{k}', spike((cx, 842), (cx + 3, 852), (cx + 1, 863), 9), -0.76, M_GAR, CB, 0.03, n=40, smooth_it=0), 'braco.R')

    # ---- cabeca ----
    for k, (p0, pc, p1, w) in enumerate((((340, 454), (302, 432), (330, 392), 30), ((440, 450), (474, 420), (457, 375), 32),
                                          ((462, 470), (485, 461), (505, 458), 15), ((464, 490), (486, 489), (504, 496), 13),
                                          ((306, 472), (293, 462), (284, 450), 13), ((303, 494), (290, 499), (282, 506), 11),
                                          ((354, 446), (352, 432), (357, 420), 13), ((380, 440), (380, 425), (388, 412), 14),
                                          ((406, 436), (410, 425), (418, 415), 13), ((427, 438), (433, 428), (441, 420), 11))):
        add(f'chifre{k}', peca(f'chifre{k}', spike(p0, pc, p1, w), -0.46, M_CHI, CB, 0.08 if k < 2 else 0.04, n=80 if k < 2 else 50, smooth_it=0), 'cabeca')
    for k, (p0, pc, p1, w) in enumerate((((362, 556), (358, 572), (357, 590), 13), ((388, 562), (388, 578), (391, 594), 13), ((416, 560), (418, 573), (422, 586), 11))):
        add(f'barba{k}', peca(f'barba{k}', spike(p0, pc, p1, w), -0.5, M_CHI, CB, 0.03, n=40, smooth_it=0), 'cabeca')
    cab = [(300, 478), (318, 455), (345, 441), (380, 433), (415, 431), (448, 441), (468, 463), (475, 495), (471, 525), (459, 548), (437, 562),
           (410, 568), (385, 567), (360, 561), (338, 551), (318, 541), (305, 526), (298, 505)]
    add('cabeca', peca('cabeca', cab, -0.6, M_ESC, CB, 0.36, n=160), 'cabeca')
    add('focinho', peca('focinho', BH.ellipse((333, 514), 34, 25, 48), -0.92, M_ESC, CB, 0.14, n=90, perfil='esfera', smooth_it=0), 'cabeca')
    for k, (c, rx, ry) in enumerate((((318, 512), 5, 3.5), ((344, 507), 5, 3.5))):
        add(f'narina{k}', BH.mk(f'DR_narina{k}', PS(BH.ellipse(c, rx, ry, 20)), -1.08, M_INK, CR, ink=False), 'cabeca')
    for k, (p0, pc, p1, w) in enumerate((((340, 534), (342, 545), (344, 556), 8), ((372, 539), (373, 547), (374, 553), 6), ((430, 528), (431, 536), (433, 542), 6))):
        add(f'presa{k}', peca(f'presa{k}', spike(p0, pc, p1, w), -0.99, M_BR, CR, 0.01, n=30, smooth_it=0), 'cabeca')

    # ---- rosto com shape keys ----
    yf = -1.02
    add('olhoL', [BH.face_part('DR_olho.L', eye_shapes((322, 492), 13, 10, +1), yf, [M_INK, M_BR], [0, 1, 0], [0.012, 0.0, -0.012], CR)], 'cabeca')
    add('olhoR', [BH.face_part('DR_olho.R', eye_shapes((398, 490), 17, 11, -1), yf, [M_INK, M_BR], [0, 1, 0], [0.012, 0.0, -0.012], CR)], 'cabeca')
    add('sobL', [BH.face_part('DR_sobrancelha.L', brow_shapes({
        'Basis': ((297, 476), (318, 477), (340, 490)), 'neutro': ((297, 472), (318, 468), (340, 474)),
        'dor': ((297, 484), (318, 474), (340, 464)), 'erguido': ((297, 468), (318, 458), (340, 466))}), yf - 0.02, [M_INK], [0], [0.0], CR)], 'cabeca')
    add('sobR', [BH.face_part('DR_sobrancelha.R', brow_shapes({
        'Basis': ((376, 489), (399, 478), (425, 467)), 'neutro': ((376, 476), (399, 470), (425, 472)),
        'dor': ((376, 465), (399, 473), (425, 482)), 'erguido': ((376, 466), (399, 456), (425, 462))}), yf - 0.02, [M_INK], [0], [0.0], CR)], 'cabeca')
    add('boca', [BH.face_part('DR_boca', mouth_shapes(), yf, [M_INK], [0], [0.0], CR)], 'cabeca')

    # ---- rig ----
    arm = bpy.data.armatures.new('DRAGAO_rig'); rig = bpy.data.objects.new('DRAGAO_rig', arm); C.objects.link(rig)
    arm.display_type = 'STICK'; rig.show_in_front = True
    bpy.context.view_layer.objects.active = rig
    for o in bpy.context.selected_objects: o.select_set(False)
    rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
    B = {}
    def bone(nm, h, t, par=None):
        eb = arm.edit_bones.new(nm); hx, hz = P(*h); tx, tz = P(*t); eb.head = (hx, 0, hz); eb.tail = (tx, 0, tz)
        eb.roll = 0.0
        if par: eb.parent = arm.edit_bones[par]
        B[nm] = eb
    bone('raiz', (420, 850), (420, 760)); bone('corpo', (420, 800), (420, 610), 'raiz'); bone('pescoco', (420, 610), (405, 560), 'corpo')
    bone('cabeca', (405, 560), (390, 450), 'pescoco'); bone('asa.R', (472, 622), (530, 498), 'corpo'); bone('asa.L', (334, 610), (283, 578), 'corpo')
    bone('braco.R', (468, 650), (482, 805), 'corpo'); bone('braco.L', (330, 690), (322, 805), 'corpo'); bone('cauda', (552, 772), (665, 806), 'raiz')
    bpy.ops.object.mode_set(mode='OBJECT')
    for key, (obs, bn) in parts.items():
        b_ = arm.bones[bn]
        pm = rig.matrix_world @ b_.matrix_local @ Matrix.Translation((0, b_.length, 0))
        for o in (obs if isinstance(obs, list) else [obs]):
            mw = o.matrix_world.copy()
            o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = bn; o.matrix_parent_inverse = pm.inverted()
    # ---- respirar: peito/barriga inflam + rachaduras acendem ----
    rig['respirar'] = 0.0
    rig.id_properties_ui('respirar').update(min=0.0, max=1.0)
    for nm_, k_ in (('DR_corpo', 0.05), ('DR_barriga', 0.08)):
        o = bpy.data.objects[nm_]
        if not o.data.shape_keys: o.shape_key_add(name='Basis', from_mix=False)
        kb = o.shape_key_add(name='inflar', from_mix=False); kb.value = 0.0
        cx, cz = P(400, 690)
        for i, v in enumerate(o.data.vertices):
            co = v.co; w = max(0.0, 1.0 - abs(co.z - cz) / 1.6)
            kb.data[i].co = Vector((cx + (co.x - cx) * (1 + k_ * w), co.y - k_ * 2.5 * w * (0.4 + 0.6 * (co.y < -0.3)), cz + (co.z - cz) * (1 + k_ * 0.7 * w)))
        fc = kb.driver_add('value'); dv = fc.driver; dv.type = 'AVERAGE'
        var = dv.variables.new(); var.name = 'r'; var.targets[0].id = rig; var.targets[0].data_path = '["respirar"]'
    br = M_BAR.node_tree.nodes['brilho']
    fc = br.outputs[0].driver_add('default_value'); dv = fc.driver; dv.type = 'SCRIPTED'; dv.expression = '0.45 + 1.6 * r'
    var = dv.variables.new(); var.name = 'r'; var.targets[0].id_type = 'OBJECT'; var.targets[0].id = rig; var.targets[0].data_path = '["respirar"]'
    for o in C.all_objects:
        if o.type == 'MESH' and o.name.endswith('_tinta'): o.visible_shadow = True
    if out_blend: bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    return rig

def set_expressao(expr, frame=None):
    """bravo (Basis) | dor | surpreso | sono | ofegante | careta"""
    T = {'bravo': {}, 'dor': {'olho': 'dor', 'sob': 'dor', 'boca': 'careta'}, 'surpreso': {'olho': 'aberto', 'sob': 'erguido', 'boca': 'ofegante'},
         'sono': {'olho': 'fechado', 'sob': 'neutro'}, 'ofegante': {'olho': 'dor', 'sob': 'neutro', 'boca': 'aberto'},
         'careta': {'olho': 'dor', 'sob': 'dor', 'boca': 'careta'}, 'neutro': {'sob': 'neutro'}}[expr]
    for ob_n, grp in (('DR_olho.L', 'olho'), ('DR_olho.R', 'olho'), ('DR_sobrancelha.L', 'sob'), ('DR_sobrancelha.R', 'sob'), ('DR_boca', 'boca')):
        ob = bpy.data.objects.get(ob_n)
        if not ob or not ob.data.shape_keys: continue
        for kb in ob.data.shape_keys.key_blocks[1:]:
            kb.value = 1.0 if T.get(grp) == kb.name else 0.0
            if frame is not None: kb.keyframe_insert('value', frame=frame)

def no_covil(loc=(1.3, 6.3, 0.7), cam_name='cam_covil'):
    """Coloca o dragao no covil (aberto), sobre um monte de moedas proprio, virado para a camera."""
    import build_covil_v2 as B2
    rig = bpy.data.objects['DRAGAO_rig']; rig.location = loc
    cam = bpy.data.objects.get(cam_name)
    if cam:
        lt = rig.constraints.new('LOCKED_TRACK'); lt.target = cam; lt.track_axis = 'TRACK_NEGATIVE_Y'; lt.lock_axis = 'LOCK_Z'
    cO = bpy.data.collections.get('covil_ouro') or bpy.context.scene.collection
    if 'ouro_dragao' not in bpy.data.objects:
        B2.coin_pile('ouro_dragao', (loc[0] + 0.1, loc[1] + 0.2, 0), 2.6, 1.7, 0.75, cO, dens=700, seed=9)
    # luz motivada: lava/braseiro quente da frente-direita (baixo) + feixe frio raspando o topo da cabeca
    cL = bpy.data.collections.get('covil_luzes') or bpy.context.scene.collection
    tgt = Vector((loc[0], loc[1], loc[2] + 2.6))
    for nm_, e, col, pos, size in (('luz_dragao_quente', 1000, (1.0, 0.45, 0.16), (loc[0] + 2.6, loc[1] - 3.2, 1.0), 3.0),
                                   ('luz_dragao_fria', 900, (0.65, 0.78, 1.0), (loc[0] - 2.2, loc[1] - 1.5, 7.5), 2.0)):
        if nm_ in bpy.data.objects: continue
        ld = bpy.data.lights.new(nm_, 'AREA'); ld.energy = e; ld.color = col; ld.size = size
        lo = bpy.data.objects.new(nm_, ld); cL.objects.link(lo); lo.location = pos
        lo.rotation_euler = (tgt - lo.location).to_track_quat('-Z', 'Y').to_euler()
    return rig
