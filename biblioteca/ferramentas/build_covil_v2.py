# build_covil_v2.py — covil_dragao_rei v2: TEXTURAS DE OBJETOS REAIS (feedback do usuario 2026-12-09, FLUXO 8.1)
#  - PBR escaneado CC0 (Poly Haven, biblioteca\texturas\): cor + rugosidade + displacement REAL (Cycles) + bump
#  - montes feitos so de moedas (3 camadas sobrepostas), moeda com borda e relevo
#  - chao de lajes com profundidade real + POCAS de agua de verdade (plano de agua que enche juntas e baixios)
#  - pedregulhos densos com textura de rocha rachada real (sem facetas low-poly)
#  - fenda do teto por boolean organico (sem grade), rocha com espessura
#  - lava com volume (perfil abaulado, largura irregular, quedas nos degraus, poca espalhada), crosta + nucleo
#  - feixe nasce dentro da fenda; render em Cycles (sem o quadriculado da volumetria do EEVEE)
import bpy, bmesh, math, random, sys, os, importlib
from mathutils import Vector, Matrix, noise as mnoise

sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import build_covil as BC
importlib.reload(BC)
hexcol = BC.hexcol
TEX = r'D:\medieval\biblioteca\texturas'
R = random.Random(11)
MT = {}

# ================= PBR =================
def _img(path, color=True):
    im = bpy.data.images.load(path, check_existing=True)
    if not color:
        try: im.colorspace_settings.name = 'Non-Color'
        except Exception: pass
    return im

def pbr(name, tex, size, disp, proj='BOX', tint=None, sat=1.0, val=1.0, rough=(0.0, 1.0), bump=0.7, metal=0.0, true_disp=True):
    """Material PBR escaneado. size = metros cobertos por 1 repeticao; disp = altura (m) do displacement real.
    Retorna (material, nodes dict) para extensoes (veios, molhado...)."""
    if name in MT: return MT[name]
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n.get('Principled BSDF'); out = n.get('Material Output')
    tc = n.new('ShaderNodeTexCoord'); tc.location = (-1500, 0)
    mp = n.new('ShaderNodeMapping'); mp.location = (-1300, 0); mp.inputs['Scale'].default_value = (1 / size,) * 3
    l.new(tc.outputs['Object'], mp.inputs['Vector'])
    def it(kind, color, y):
        t = n.new('ShaderNodeTexImage'); t.location = (-1000, y)
        t.image = _img(os.path.join(TEX, tex, f'{tex}_{kind}_2k.' + ('png' if kind == 'disp' else 'jpg')), color)
        t.projection = proj; t.projection_blend = 0.35 if proj == 'BOX' else 0.0
        l.new(mp.outputs[0], t.inputs['Vector']); return t
    di = it('diff', True, 300); ro = it('rough', False, 0); dp = it('disp', False, -300)
    col = di.outputs['Color']
    hs = n.new('ShaderNodeHueSaturation'); hs.location = (-700, 300)
    hs.inputs['Saturation'].default_value = sat; hs.inputs['Value'].default_value = val
    l.new(col, hs.inputs['Color']); col = hs.outputs['Color']
    if tint is not None:
        mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.location = (-500, 300)
        mx.inputs[0].default_value = 1.0; l.new(col, mx.inputs[6]); mx.inputs[7].default_value = hexcol(tint)
        col = mx.outputs[2]
    rr = n.new('ShaderNodeMapRange'); rr.location = (-700, 0); rr.inputs[3].default_value = rough[0]; rr.inputs[4].default_value = rough[1]
    l.new(ro.outputs['Color'], rr.inputs[0])
    bp = n.new('ShaderNodeBump'); bp.location = (-400, -300); bp.inputs['Strength'].default_value = bump
    bp.inputs['Distance'].default_value = max(disp * 0.5, 0.002)
    l.new(dp.outputs['Color'], bp.inputs['Height'])
    l.new(col, b.inputs['Base Color']); l.new(rr.outputs[0], b.inputs['Roughness']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Metallic'].default_value = metal
    if true_disp:
        dn = n.new('ShaderNodeDisplacement'); dn.location = (-200, -500)
        dn.inputs['Midlevel'].default_value = 0.5; dn.inputs['Scale'].default_value = disp
        l.new(dp.outputs['Color'], dn.inputs['Height']); l.new(dn.outputs[0], out.inputs['Displacement'])
        for attr in ('displacement_method',):
            try: setattr(m, attr, 'BOTH')
            except Exception: pass
        try: m.cycles.displacement_method = 'BOTH'
        except Exception: pass
    m.diffuse_color = (0.15, 0.13, 0.12, 1)
    nd = dict(n=n, l=l, b=b, out=out, col=col, rough=rr, bump=bp, disp=dp, co=tc.outputs['Object'])
    MT[name] = (m, nd); return MT[name]

def add_wet(nd, scale=0.45, lo=0.53, hi=0.56, dark=0.45):
    """Mancha molhada: escurece a cor e baixa a rugosidade (mesmo ruido das pocas de agua)."""
    n, l, b = nd['n'], nd['l'], nd['b']
    nz = n.new('ShaderNodeTexNoise'); nz.location = (-1000, -700); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 4
    l.new(nd['co'], nz.inputs['Vector'])
    mr = n.new('ShaderNodeMapRange'); mr.location = (-800, -700); mr.inputs[1].default_value = lo - 0.04; mr.inputs[2].default_value = hi
    l.new(nz.outputs['Fac'], mr.inputs[0])
    cm = n.new('ShaderNodeMix'); cm.data_type = 'RGBA'; cm.blend_type = 'MULTIPLY'; cm.location = (-300, 300)
    l.new(mr.outputs[0], cm.inputs[0]); l.new(nd['col'], cm.inputs[6]); cm.inputs[7].default_value = (dark, dark, dark, 1)
    l.new(cm.outputs[2], b.inputs['Base Color'])
    rm = n.new('ShaderNodeMix'); rm.data_type = 'FLOAT'; rm.location = (-300, 0)
    l.new(mr.outputs[0], rm.inputs[0]); l.new(nd['rough'].outputs[0], rm.inputs[2]); rm.inputs[3].default_value = 0.12
    l.new(rm.outputs[0], b.inputs['Roughness'])
    return mr

def add_veins(nd, scale=0.55, gate=(0.6, 0.64), strength=12.0):
    """Veios de lava emissivos (pulsando) seguindo rachaduras, com rocha queimada em volta."""
    n, l, b, co = nd['n'], nd['l'], nd['b'], nd['co']
    warp = n.new('ShaderNodeTexNoise'); warp.location = (-1300, -1000); warp.inputs['Scale'].default_value = 1.2; l.new(co, warp.inputs['Vector'])
    wv = n.new('ShaderNodeMix'); wv.data_type = 'RGBA'; wv.blend_type = 'LINEAR_LIGHT'; wv.location = (-1150, -1000)
    wv.inputs[0].default_value = 0.35; l.new(co, wv.inputs[6]); l.new(warp.outputs['Color'], wv.inputs[7])
    ve = n.new('ShaderNodeTexVoronoi'); ve.location = (-1000, -1000); ve.feature = 'DISTANCE_TO_EDGE'; ve.inputs['Scale'].default_value = scale
    l.new(wv.outputs[2], ve.inputs['Vector'])
    def rmap(src, a, c, loc):
        r = n.new('ShaderNodeMapRange'); r.location = loc; r.inputs[1].default_value = a; r.inputs[2].default_value = c; l.new(src, r.inputs[0]); return r
    core = rmap(ve.outputs['Distance'], 0.014, 0.0, (-800, -1000)); glow = rmap(ve.outputs['Distance'], 0.06, 0.0, (-800, -1150))
    gn = n.new('ShaderNodeTexNoise'); gn.location = (-1000, -1300); gn.inputs['Scale'].default_value = 0.35; l.new(co, gn.inputs['Vector'])
    gt = rmap(gn.outputs['Fac'], gate[0], gate[1], (-800, -1300))
    def mul(a, c, loc):
        x = n.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; x.location = loc; l.new(a, x.inputs[0])
        if isinstance(c, float): x.inputs[1].default_value = c
        else: l.new(c, x.inputs[1])
        return x
    cg = mul(core.outputs[0], gt.outputs[0], (-600, -1000)); gg = mul(glow.outputs[0], gt.outputs[0], (-600, -1150))
    pul = n.new('ShaderNodeTexNoise'); pul.noise_dimensions = '4D'; pul.location = (-1000, -1500); pul.inputs['Scale'].default_value = 1.5
    l.new(co, pul.inputs['Vector'])
    pul.inputs['W'].default_value = 0.0; pul.inputs['W'].keyframe_insert('default_value', frame=1)
    pul.inputs['W'].default_value = 0.25; pul.inputs['W'].keyframe_insert('default_value', frame=31)
    pm = rmap(pul.outputs['Fac'], 0.3, 0.7, (-800, -1500)); pm.inputs[3].default_value = 0.6; pm.inputs[4].default_value = 1.3
    e1 = mul(cg.outputs[0], strength, (-450, -1000))
    e2 = n.new('ShaderNodeMath'); e2.operation = 'MULTIPLY_ADD'; e2.location = (-300, -1050)
    l.new(gg.outputs[0], e2.inputs[0]); e2.inputs[1].default_value = 0.5; l.new(e1.outputs[0], e2.inputs[2])
    e3 = mul(e2.outputs[0], pm.outputs[0], (-150, -1050))
    ec = n.new('ShaderNodeMix'); ec.data_type = 'RGBA'; ec.location = (-300, -1250)
    l.new(core.outputs[0], ec.inputs[0]); ec.inputs[6].default_value = hexcol('#B32004'); ec.inputs[7].default_value = hexcol('#FF9A2A')
    l.new(ec.outputs[2], b.inputs['Emission Color']); l.new(e3.outputs[0], b.inputs['Emission Strength'])
    burn = n.new('ShaderNodeMix'); burn.data_type = 'RGBA'; burn.location = (-150, 300)
    l.new(gg.outputs[0], burn.inputs[0]); l.new(nd['col'], burn.inputs[6]); burn.inputs[7].default_value = hexcol('#4A1406')
    l.new(burn.outputs[2], b.inputs['Base Color']); nd['col'] = burn.outputs[2]
    BC._anim_fcurves_linear(nd['n'].id_data)

# ================= MATERIAIS v2 =================
def rocha_parede():
    m, nd = pbr('rocha_parede', 'dark_rock', 3.0, 0.18, tint='#9A8E86', sat=0.7, val=1.1, rough=(0.35, 0.95), bump=0.8)
    if 'veios' not in nd:
        add_veins(nd); add_wet(nd, scale=0.25, lo=0.6, hi=0.66, dark=0.7); nd['veios'] = True
    return m

def rocha_pedregulho():
    m, nd = pbr('rocha_pedregulho', 'rock_boulder_cracked', 1.6, 0.07, tint='#4C4642', sat=0.25, val=0.55, rough=(0.5, 1.0), bump=0.9)
    if 'veios' not in nd:
        add_veins(nd, scale=0.8, gate=(0.64, 0.68), strength=8.0); nd['veios'] = True
    return m

def pedra_coluna():
    m, nd = pbr('pedra_coluna', 'dark_rock', 1.8, 0.03, tint='#C8BDB2', sat=0.5, val=1.6, rough=(0.5, 0.95), bump=0.8)
    return m

def pedra_alvenaria():
    m, nd = pbr('pedra_alvenaria', 'castle_wall_varriation', 2.2, 0.035, tint='#8C8278', sat=0.5, val=0.75, rough=(0.55, 0.95), bump=0.9)
    return m

def chao_lajes():
    m, nd = pbr('chao_lajes', 'monastery_stone_floor', 2.6, 0.07, proj='FLAT', tint='#9A9088', sat=0.45, val=0.7, rough=(0.45, 0.95), bump=1.0)
    if 'wet' not in nd:
        add_wet(nd, scale=0.45, lo=0.53, hi=0.56, dark=0.45); nd['wet'] = True
    return m

def ferro_oxidado():
    if 'ferro_oxidado_v2' in MT: return MT['ferro_oxidado_v2'][0]
    m, nd = pbr('ferro_oxidado_v2', 'rust_coarse_01', 0.8, 0.004, rough=(0.55, 1.0), bump=0.8, true_disp=False)
    n, l, b = nd['n'], nd['l'], nd['b']
    gm = n.new('ShaderNodeNewGeometry'); gm.location = (-800, -500)
    ed = n.new('ShaderNodeMapRange'); ed.location = (-600, -500); ed.inputs[1].default_value = 0.5; ed.inputs[2].default_value = 0.56
    l.new(gm.outputs['Pointiness'], ed.inputs[0])
    cm = n.new('ShaderNodeMix'); cm.data_type = 'RGBA'; cm.location = (-200, 300)
    l.new(ed.outputs[0], cm.inputs[0]); l.new(nd['col'], cm.inputs[6]); cm.inputs[7].default_value = hexcol('#8A8680')
    l.new(cm.outputs[2], b.inputs['Base Color'])
    l.new(ed.outputs[0], b.inputs['Metallic'])
    rm = n.new('ShaderNodeMix'); rm.data_type = 'FLOAT'; rm.location = (-200, 0)
    l.new(ed.outputs[0], rm.inputs[0]); l.new(nd['rough'].outputs[0], rm.inputs[2]); rm.inputs[3].default_value = 0.25
    l.new(rm.outputs[0], b.inputs['Roughness'])
    return m

def madeira_velha():
    m, nd = pbr('madeira_velha_v2', 'rough_wood', 0.6, 0.004, tint='#7A5A40', sat=1.0, val=0.6, rough=(0.6, 0.95), bump=0.9, true_disp=False)
    return m

def ouro():
    """Ouro de moeda: tom real (nao amarelo-limao), rugosidade variando, micro-riscos, sujeira escura nos baixos."""
    if 'ouro_v2' in MT: return MT['ouro_v2']
    m = bpy.data.materials.new('ouro_v2')
    try: m.use_nodes = True
    except Exception: pass
    n, l = m.node_tree.nodes, m.node_tree.links; b = n.get('Principled BSDF')
    tc = n.new('ShaderNodeTexCoord'); tc.location = (-1200, 0)
    nz = n.new('ShaderNodeTexNoise'); nz.location = (-900, 0); nz.inputs['Scale'].default_value = 60; nz.inputs['Detail'].default_value = 8
    l.new(tc.outputs['Object'], nz.inputs['Vector'])
    big = n.new('ShaderNodeTexNoise'); big.location = (-900, 300); big.inputs['Scale'].default_value = 4; l.new(tc.outputs['Generated'], big.inputs['Vector'])
    c = n.new('ShaderNodeMix'); c.data_type = 'RGBA'; c.location = (-500, 300)
    l.new(big.outputs['Fac'], c.inputs[0]); c.inputs[6].default_value = hexcol('#C8902E'); c.inputs[7].default_value = hexcol('#F2C468')
    l.new(c.outputs[2], b.inputs['Base Color'])
    rr = n.new('ShaderNodeMapRange'); rr.location = (-500, 0); rr.inputs[1].default_value = 0.35; rr.inputs[2].default_value = 0.65
    rr.inputs[3].default_value = 0.1; rr.inputs[4].default_value = 0.35; l.new(nz.outputs['Fac'], rr.inputs[0]); l.new(rr.outputs[0], b.inputs['Roughness'])
    b.inputs['Metallic'].default_value = 1.0
    sc = n.new('ShaderNodeTexVoronoi'); sc.location = (-900, -300); sc.feature = 'DISTANCE_TO_EDGE'; sc.inputs['Scale'].default_value = 90
    l.new(tc.outputs['Object'], sc.inputs['Vector'])
    ad = n.new('ShaderNodeMath'); ad.operation = 'ADD'; ad.location = (-600, -200); l.new(nz.outputs['Fac'], ad.inputs[0]); l.new(sc.outputs['Distance'], ad.inputs[1])
    bp = n.new('ShaderNodeBump'); bp.location = (-300, -250); bp.inputs['Strength'].default_value = 0.2; bp.inputs['Distance'].default_value = 0.0005
    l.new(ad.outputs[0], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = hexcol('#E0A848'); m.metallic = 1.0
    MT['ouro_v2'] = m; return m

def ouro_base():
    if 'ouro_base_v2' in MT: return MT['ouro_base_v2']
    m = bpy.data.materials.new('ouro_base_v2')
    try: m.use_nodes = True
    except Exception: pass
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = hexcol('#5A3E10'); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.35
    MT['ouro_base_v2'] = m; return m

def agua_poca():
    """Agua parada: espelho escuro (IOR 1.33), so onde o ruido de 'molhado' passa do limiar (mesmo ruido do chao)."""
    if 'agua_poca' in MT: return MT['agua_poca']
    m = bpy.data.materials.new('agua_poca')
    try: m.use_nodes = True
    except Exception: pass
    n, l = m.node_tree.nodes, m.node_tree.links; b = n.get('Principled BSDF'); out = n.get('Material Output')
    b.inputs['Base Color'].default_value = hexcol('#1A1714'); b.inputs['Roughness'].default_value = 0.015; b.inputs['IOR'].default_value = 1.33
    b.inputs['Transmission Weight'].default_value = 0.9
    tc = n.new('ShaderNodeTexCoord'); tc.location = (-1000, 0)
    nz = n.new('ShaderNodeTexNoise'); nz.location = (-800, 0); nz.inputs['Scale'].default_value = 0.45; nz.inputs['Detail'].default_value = 4
    l.new(tc.outputs['Object'], nz.inputs['Vector'])
    mr = n.new('ShaderNodeMapRange'); mr.location = (-600, 0); mr.inputs[1].default_value = 0.535; mr.inputs[2].default_value = 0.545
    l.new(nz.outputs['Fac'], mr.inputs[0])
    rip = n.new('ShaderNodeTexNoise'); rip.location = (-800, -300); rip.inputs['Scale'].default_value = 40
    l.new(tc.outputs['Object'], rip.inputs['Vector'])
    bp = n.new('ShaderNodeBump'); bp.location = (-400, -300); bp.inputs['Strength'].default_value = 0.03; l.new(rip.outputs['Fac'], bp.inputs['Height'])
    l.new(bp.outputs['Normal'], b.inputs['Normal'])
    tr = n.new('ShaderNodeBsdfTransparent'); tr.location = (-200, 200)
    mx = n.new('ShaderNodeMixShader'); mx.location = (100, 0)
    l.new(mr.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(b.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs['Surface'])
    MT['agua_poca'] = m; return m

def lava_v2():
    """Lava liquida: nucleo amarelo-laranja, crosta escura em placas que se partem e boiam (2 velocidades), relevo real."""
    if 'lava_v2' in MT: return MT['lava_v2']
    m = bpy.data.materials.new('lava_v2')
    try: m.use_nodes = True
    except Exception: pass
    n, l = m.node_tree.nodes, m.node_tree.links; b = n.get('Principled BSDF'); out = n.get('Material Output')
    tc = n.new('ShaderNodeTexCoord'); tc.location = (-1600, 0)
    def flow(speed, y):
        mp = n.new('ShaderNodeMapping'); mp.location = (-1400, y); l.new(tc.outputs['Object'], mp.inputs['Vector'])
        BC._anim_offset(mp, speed); return mp
    f1 = flow((0.0, -0.30, -0.05), 0); f2 = flow((0.0, -0.18, -0.03), -400)
    plates = n.new('ShaderNodeTexVoronoi'); plates.location = (-1100, 0); plates.feature = 'DISTANCE_TO_EDGE'; plates.inputs['Scale'].default_value = 5.0
    wn = n.new('ShaderNodeTexNoise'); wn.location = (-1250, 200); wn.inputs['Scale'].default_value = 2.0; l.new(f1.outputs[0], wn.inputs['Vector'])
    wm = n.new('ShaderNodeMix'); wm.data_type = 'RGBA'; wm.blend_type = 'LINEAR_LIGHT'; wm.location = (-1150, 150); wm.inputs[0].default_value = 0.25
    l.new(f1.outputs[0], wm.inputs[6]); l.new(wn.outputs['Color'], wm.inputs[7]); l.new(wm.outputs[2], plates.inputs['Vector'])
    hot_n = n.new('ShaderNodeTexNoise'); hot_n.location = (-1100, -400); hot_n.inputs['Scale'].default_value = 3.0; hot_n.inputs['Detail'].default_value = 6
    l.new(f2.outputs[0], hot_n.inputs['Vector'])
    def rmap(src, a, c, loc):
        r = n.new('ShaderNodeMapRange'); r.location = loc; r.inputs[1].default_value = a; r.inputs[2].default_value = c; l.new(src, r.inputs[0]); return r
    crack = rmap(plates.outputs['Distance'], 0.05, 0.0, (-850, 0))
    open_ = rmap(hot_n.outputs['Fac'], 0.52, 0.68, (-850, -400))
    hot = n.new('ShaderNodeMath'); hot.operation = 'MAXIMUM'; hot.location = (-650, -150); l.new(crack.outputs[0], hot.inputs[0]); l.new(open_.outputs[0], hot.inputs[1])
    ramp = n.new('ShaderNodeValToRGB'); ramp.location = (-450, 100); l.new(hot.outputs[0], ramp.inputs[0])
    e = ramp.color_ramp.elements; e[0].position = 0.0; e[0].color = hexcol('#2A0400'); e[1].position = 1.0; e[1].color = hexcol('#FF8A1A')
    e2 = e.new(0.45); e2.color = hexcol('#FF3A00')
    l.new(ramp.outputs['Color'], b.inputs['Emission Color'])
    es = n.new('ShaderNodeMath'); es.operation = 'POWER'; es.location = (-450, -200); l.new(hot.outputs[0], es.inputs[0]); es.inputs[1].default_value = 1.6
    es2 = n.new('ShaderNodeMath'); es2.operation = 'MULTIPLY'; es2.location = (-300, -200); l.new(es.outputs[0], es2.inputs[0]); es2.inputs[1].default_value = 5.0
    l.new(es2.outputs[0], b.inputs['Emission Strength'])
    cr = n.new('ShaderNodeMix'); cr.data_type = 'RGBA'; cr.location = (-300, 350)
    l.new(hot.outputs[0], cr.inputs[0]); cr.inputs[6].default_value = hexcol('#120806'); cr.inputs[7].default_value = hexcol('#3A0A02')
    l.new(cr.outputs[2], b.inputs['Base Color'])
    rg = n.new('ShaderNodeMix'); rg.data_type = 'FLOAT'; rg.location = (-300, 0); l.new(hot.outputs[0], rg.inputs[0])
    rg.inputs[2].default_value = 0.8; rg.inputs[3].default_value = 0.3; l.new(rg.outputs[0], b.inputs['Roughness'])
    inv = n.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.location = (-450, -500); inv.inputs[0].default_value = 1.0; l.new(hot.outputs[0], inv.inputs[1])
    dn = n.new('ShaderNodeDisplacement'); dn.location = (-200, -500); dn.inputs['Scale'].default_value = 0.04; dn.inputs['Midlevel'].default_value = 0.3
    l.new(inv.outputs[0], dn.inputs['Height']); l.new(dn.outputs[0], out.inputs['Displacement'])
    try: m.displacement_method = 'BOTH'
    except Exception: pass
    BC._anim_fcurves_linear(m.node_tree)
    m.diffuse_color = hexcol('#FF6A10')
    MT['lava_v2'] = m; return m

# patch dos props do v1 para usar os materiais reais
BC.rust_iron_mat = lambda name='ferro_oxidado': ferro_oxidado()
BC.wood_mat = lambda name='madeira_velha': madeira_velha()
BC.gold_mat = lambda name='ouro': ouro()

# ================= GEOMETRIA v2 =================
def coin_obj():
    """Moeda real: disco com borda saliente e campo rebaixado (le como moeda de perto)."""
    if 'moeda_v2' in bpy.data.objects: return bpy.data.objects['moeda_v2']
    c = bpy.data.collections.get('_instancias') or BC.coll('_instancias')
    prof = [(0, -0.0018), (0.025, -0.0018), (0.0275, -0.0028), (0.0305, -0.0028), (0.032, -0.0016), (0.032, 0.0016),
            (0.0305, 0.0028), (0.0275, 0.0028), (0.025, 0.0018), (0.0, 0.0018)]
    ob = BC.lathe('moeda_v2', prof, (0, 0, 0), ouro(), c, seg=28)
    c.hide_render = True; c.hide_viewport = True
    return ob

def tunnel_v2(c, half_w=6.0, height=11.5, y0=-4.0, y1=27.0, nu=150, nv=140):
    bm = bmesh.new(); grid = []
    for j in range(nv + 1):
        y = y0 + (y1 - y0) * j / nv; row = []
        for i in range(nu + 1):
            a = math.pi * i / nu
            k = 1.0 - 0.18 * max(0.0, (y - 14) / (y1 - 14))
            x = -math.cos(a) * half_w * k * (1.0 + 0.12 * math.sin(a * 2))
            z = math.sin(a) ** 0.75 * height * (0.9 + 0.1 * k)
            if i in (0, nu): z = -0.4
            nzv = mnoise.noise(Vector((x * 0.25, y * 0.25, z * 0.25))) * 0.8
            row.append(bm.verts.new((x + nzv * (-math.cos(a)), y, z + nzv * 0.4 * math.sin(a))))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = BC.obj_from_bm('caverna', bm, rocha_parede(), c)
    BC.displace(ob, 2.2, 2.6, depth=5, subdiv=2, name='d1')
    BC.displace(ob, 0.45, 0.6, depth=4, name='d2')
    # aplicar (malha densa ~5 cm) e abrir a fenda apagando faces dentro de um elipsoide com contorno de ruido (organico)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear(); old = ob.data; ob.data = me; bpy.data.meshes.remove(old)
    cc, ax = Vector((0.2, 7.9, 11.0)), Vector((1.25, 3.0, 3.2))
    bm2 = bmesh.new(); bm2.from_mesh(me)
    kill = []
    for f in bm2.faces:
        p = f.calc_center_median(); q = p - cc
        rot = Matrix.Rotation(-0.18, 3, 'Z') @ q
        d = (rot.x / ax.x) ** 2 + (rot.y / ax.y) ** 2 + (rot.z / ax.z) ** 2
        lim = 1.0 + 0.45 * mnoise.noise(p * 0.9) + 0.15 * mnoise.noise(p * 3.1) + 0.05 * mnoise.noise(p * 9.0)
        if d < lim: kill.append(f)
    bmesh.ops.delete(bm2, geom=kill, context='FACES')
    # espessura da rocha so na borda da fenda: extrudar as arestas de borda do buraco para cima (sem solidify: dava espinhos)
    bm2.edges.ensure_lookup_table()
    # alisar o contorno (tira os degraus da grade): suaviza so os vertices da borda, muitas vezes
    bv_ = [v for v in bm2.verts if v.is_boundary and v.co.z > 7.0]
    for _ in range(40):
        bmesh.ops.smooth_vert(bm2, verts=bv_, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bnd = [e for e in bm2.edges if e.is_boundary and (e.verts[0].co.z + e.verts[1].co.z) / 2 > 7.0]
    ex = bmesh.ops.extrude_edge_only(bm2, edges=bnd)
    nv = [g for g in ex['geom'] if isinstance(g, bmesh.types.BMVert)]
    for v in nv:
        v.co += Vector((0, 0, 1.3)) + Vector((v.co.x - cc.x, (v.co.y - cc.y) * 0.3, 0)).normalized() * 0.35
    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    # tirar ilhas soltas pequenas que sobram dentro da fenda
    bm2.to_mesh(me); bm2.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    ob['fenda_faces_removidas'] = len(kill)
    return ob

def boulder(name, loc, r, c, sc=(1.0, 1.3, 0.85)):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=r)
    ob = BC.obj_from_bm(name, bm, rocha_pedregulho(), c); ob.location = loc; ob.scale = sc
    BC.displace(ob, r * 0.55, r * 0.85, depth=3, name='forma')
    BC.displace(ob, r * 0.18, r * 0.25, depth=5, name='lascas')
    return ob

def lava_flow(name, pts, widths, c, height=0.14):
    """Rio de lava com volume: curva com perfil abaulado (bevel object) e largura irregular (taper)."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for p, co in zip(sp.bezier_points, pts):
        p.co = co; p.handle_left_type = p.handle_right_type = 'AUTO'
    prof = bpy.data.curves.new(name + '_perfil', 'CURVE'); ps = prof.splines.new('POLY'); N = 14; ps.points.add(N)
    for i in range(N + 1):
        t = i / N; x = (t - 0.5); z = height * (1 - (2 * x) ** 4) ** 0.5
        ps.points[i].co = (x, z, 0, 1)
    po = bpy.data.objects.new(name + '_perfil', prof); c.objects.link(po); po.hide_render = True; po.hide_viewport = True
    tp = bpy.data.curves.new(name + '_largura', 'CURVE'); ts = tp.splines.new('POLY'); ts.points.add(len(widths) - 1)
    for i, w in enumerate(widths):
        ts.points[i].co = (i / (len(widths) - 1), w, 0, 1)
    to = bpy.data.objects.new(name + '_largura', tp); c.objects.link(to); to.hide_render = True; to.hide_viewport = True
    cu.bevel_mode = 'OBJECT'; cu.bevel_object = po; cu.taper_object = to; cu.use_fill_caps = True
    try: cu.taper_radius_mode = 'OVERRIDE'
    except Exception: pass
    cu.resolution_u = 32; cu.twist_mode = 'Z_UP'
    ob = bpy.data.objects.new(name, cu); c.objects.link(ob); cu.materials.append(lava_v2())
    # converter em malha densa (displacement real da crosta)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    mo = bpy.data.objects.new(name, me); c.objects.link(mo); bpy.data.objects.remove(ob)
    me.name = name; mo.name = name
    sb = mo.modifiers.new('subd', 'SUBSURF'); sb.levels = 1; sb.render_levels = 2
    return mo

def lava_pool(name, loc, rx, ry, c):
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=64, radius=1.0)
    for v in bm.verts:
        a = math.atan2(v.co.y, v.co.x); w = 1 + 0.25 * mnoise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, 3.0)))
        v.co = Vector((v.co.x * rx * w, v.co.y * ry * w, 0))
    ob = BC.obj_from_bm(name, bm, lava_v2(), c); ob.location = loc
    sb = ob.modifiers.new('subd', 'SUBSURF'); sb.levels = 2; sb.render_levels = 4
    bv = ob.modifiers.new('borda', 'SOLIDIFY'); bv.thickness = 0.06
    return ob

def coin_pile(name, center, rx, ry, h, c, dens=650, seed=0):
    """Monte SO de moedas: base escondida + 3 cascas de moedas sobrepostas (de dentro para fora)."""
    coin = coin_obj()
    base = BC.mound(name, center, rx, ry, h, ouro_base(), c)
    BC.displace(base, h * 0.2, max(rx * 0.35, 0.15), depth=3, subdiv=1, name='d')
    for k, (s, tilt, d) in enumerate(((0.93, 0.7, dens * 0.8), (0.97, 0.55, dens), (1.0, 0.35, dens))):
        sh = base.copy(); sh.data = base.data; c.objects.link(sh); sh.name = f'{name}_camada{k}'
        sh.scale = (s, s, s); sh.location = (center[0], center[1], center[2] + h * 0.02 * k)
        sh.modifiers.clear()
        for md in base.modifiers:
            if md.type == 'DISPLACE':
                nmd = sh.modifiers.new(md.name, 'DISPLACE'); nmd.texture = md.texture; nmd.strength = md.strength; nmd.mid_level = md.mid_level; nmd.texture_coords = 'GLOBAL'
            elif md.type == 'SUBSURF':
                nmd = sh.modifiers.new(md.name, 'SUBSURF'); nmd.levels = md.levels; nmd.render_levels = md.render_levels; nmd.subdivision_type = md.subdivision_type
        g = BC.scatter_gn(sh.name, coin, d, (0.9, 1.1), tilt, seed * 10 + k)
        for nd_ in g.nodes:
            if nd_.bl_idname == 'GeometryNodeDistributePointsOnFaces': nd_.inputs['Distance Min'].default_value = 0.034
            if nd_.bl_idname == 'GeometryNodeJoinGeometry':
                # so as moedas (a casca nao aparece)
                for lk in list(nd_.inputs[0].links):
                    if lk.from_node.bl_idname == 'NodeGroupInput': g.links.remove(lk)
        md = sh.modifiers.new('moedas', 'NODES'); md.node_group = g
    return base

# ================= MONTAGEM v2 =================
def build(out_blend=None):
    sc = bpy.context.scene
    sc.render.fps = 30; sc.frame_start = 1; sc.frame_end = 150
    coll = BC.coll; box = BC.box; cyl = BC.cyl
    root = coll('CENARIO_covil')
    cG = coll('covil_geo', root); cO = coll('covil_ouro', root); cP = coll('covil_props', root)
    cL = coll('covil_luzes', root); cF = coll('covil_fx', root)

    # --- chao de lajes com profundidade real ---
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=640, size=1.0)
    fl = bpy.context.active_object; fl.name = 'chao'; fl.data.transform(Matrix.Diagonal((11, 32, 1, 1))); fl.location = (0, 11.5, 0)
    for cc in fl.users_collection: cc.objects.unlink(fl)
    cG.objects.link(fl); bpy.ops.object.select_all(action='DESELECT')
    fl.data.materials.append(chao_lajes()); fl.data.polygons.foreach_set('use_smooth', [True] * len(fl.data.polygons))
    BC.displace(fl, 0.05, 0.8, depth=2, name='ondul')
    sb = fl.modifiers.new('subd', 'SUBSURF'); sb.subdivision_type = 'SIMPLE'; sb.levels = 0; sb.render_levels = 1
    # pocas: plano de agua logo abaixo do nivel medio -> enche juntas e baixios onde o ruido "molhado" passa do limiar
    bpy.ops.mesh.primitive_plane_add(size=1.0)
    wa = bpy.context.active_object; wa.name = 'agua_pocas'; wa.data.transform(Matrix.Diagonal((11, 32, 1, 1))); wa.location = (0, 11.5, -0.004)
    for cc in wa.users_collection: cc.objects.unlink(wa)
    cG.objects.link(wa); wa.data.materials.append(agua_poca())

    # --- caverna com fenda organica, parede do fundo, ceu ---
    tunnel_v2(cG)
    bw = box('parede_fundo', (14, 1.0, 14), (0, 26.5, 6.5), rocha_parede(), cG)
    BC.displace(bw, 1.2, 1.2, depth=5, subdiv=5, name='d')
    sky = box('ceu_fenda', (30.0, 30.0, 0.1), (0, 8.0, 22.0), BC.emit_mat('ceu_frio', '#B8D4FF', 3.0), cG)

    # --- altar em degraus (alvenaria real) ---
    stp = pedra_alvenaria()
    for k, (w, dpt) in enumerate(((6.0, 3.0), (4.6, 2.4), (3.4, 1.8))):
        s = box(f'degrau{k}', (w, dpt, 0.38), (0, 13.6 + k * 0.45, 0.19 + k * 0.38), stp, cG, bevel=0.04)
        s.modifiers.new('subd', 'SUBSURF').render_levels = 3
    alt = box('altar', (1.6, 1.0, 0.9), (0, 15.0, 1.14 + 0.45), stp, cG, bevel=0.04)
    alt.modifiers.new('subd', 'SUBSURF').render_levels = 3

    # --- colunas em tambores (pedra real) ---
    col_m = pedra_coluna()
    for nm_, x, y, rr, hh in (('coluna_esq', -2.1, 7.0, 0.62, 13.0), ('coluna_dir', 2.7, 9.5, 0.6, 13.0),
                              ('coluna_fundo_esq', -1.6, 15.2, 0.42, 7.0), ('coluna_fundo_dir', 1.9, 15.6, 0.42, 7.0)):
        z0, kk = 0.9, 0
        while z0 < hh - 0.5:
            dh = min(R.uniform(0.7, 1.0), hh - 0.5 - z0); dr = rr * R.uniform(0.94, 1.03)
            dm = cyl(f'{nm_}_tambor{kk}', dr, dh - 0.03, (x + R.uniform(-0.03, 0.03), y + R.uniform(-0.03, 0.03), z0 + dh / 2), col_m, cG, seg=48,
                     rot=(R.uniform(-0.015, 0.015), R.uniform(-0.015, 0.015), R.uniform(0, 6)))
            bv = dm.modifiers.new('bevel', 'BEVEL'); bv.width = 0.04; bv.segments = 3; bv.limit_method = 'ANGLE'
            sbd = dm.modifiers.new('subd', 'SUBSURF'); sbd.subdivision_type = 'SIMPLE'; sbd.levels = 1; sbd.render_levels = 3
            BC.displace(dm, 0.05, 0.12, name='d')
            z0 += dh; kk += 1
        for zz in (0.25, hh - 0.25):
            cp = box(f'{nm_}_cap{zz:.0f}', (rr * 2.6, rr * 2.6, 0.5), (x, y, zz), stp, cG, bevel=0.05)
            cp.modifiers.new('subd', 'SUBSURF').render_levels = 3
        if hh > 8:
            bb = box(f'{nm_}_base', (rr * 3.0, rr * 3.0, 0.9), (x, y, 0.45), stp, cG, bevel=0.06)
            bb.modifiers.new('subd', 'SUBSURF').render_levels = 3
        sx = 1 if x > 0 else -1
        BC.chain(f'corrente_{nm_}', [(x - rr * sx, y - rr * 1.1, hh * 0.6), (x + rr * 0.3 * sx, y - rr * 1.15, hh * 0.45),
                                     (x - rr * 0.8 * sx, y - rr * 1.1, hh * 0.3), (x + rr * 1.1 * sx, y - rr * 0.6, hh * 0.12)], cP,
                 0.07 if hh > 8 else 0.05, 0.016 if hh > 8 else 0.012)

    # --- pedregulhos (rocha rachada real) ---
    for k, (x, y, r_) in enumerate(((-3.4, 1.5, 1.3), (-3.8, 4.5, 1.6), (3.5, 2.5, 1.2), (3.9, 6.5, 1.8), (-4.0, 10.5, 1.5),
                                     (3.8, 12.5, 1.6), (-3.2, 17.0, 1.4), (3.3, 18.5, 1.4))):
        boulder(f'pedregulho{k}', (x, y, r_ * 0.3), r_, cG)

    # --- lava: nasce no fundo, escorre pelo degrau de cima, cai degrau a degrau e se espalha numa poca ---
    lava_flow('lava_cascata',
              [(1.5, 26.0, 5.0), (1.35, 24.2, 3.3), (1.5, 21.0, 1.7), (1.2, 18.6, 1.2), (1.35, 16.4, 1.17), (1.2, 14.3, 1.16),
               (1.25, 13.62, 1.0), (1.3, 13.4, 0.78), (1.2, 13.0, 0.77), (1.25, 12.86, 0.58), (1.3, 12.6, 0.4),
               (1.2, 12.2, 0.39), (1.15, 12.06, 0.2), (1.05, 11.7, 0.03), (0.8, 11.1, 0.02)],
              [0.55, 0.7, 0.62, 0.8, 0.95, 0.85, 0.7, 0.75, 0.95, 0.8, 0.85, 1.05, 0.9, 1.2, 1.4, 1.5, 1.6], cF)
    lava_flow('lava_rio_esq', [(-4.6, 24.0, 0.05), (-3.6, 21.5, 0.04), (-2.7, 19.0, 0.04), (-2.5, 17.0, 0.04), (-3.3, 14.6, 0.04)],
              [0.5, 0.75, 0.6, 0.9, 0.7, 0.55], cF, height=0.1)
    lava_pool('lava_poca', (0.6, 10.6, 0.02), 1.0, 0.6, cF)

    # --- ouro: montes so de moedas ---
    for k, (nm_, c3, rx, ry, h) in enumerate((('ouro_esq', (-2.3, 4.6, 0), 1.9, 1.7, 1.15), ('ouro_dir', (2.2, 5.4, 0), 1.8, 1.7, 0.95),
                                               ('ouro_fundo_esq', (-1.9, 10.5, 0), 1.4, 1.2, 0.75), ('ouro_fundo_dir', (1.6, 11.6, 0), 1.2, 1.0, 0.55),
                                               ('ouro_frente_esq', (-1.25, 0.5, 0), 0.7, 0.55, 0.2), ('ouro_frente_dir', (1.25, 0.8, 0), 0.75, 0.6, 0.24))):
        coin_pile(nm_, c3, rx, ry, h, cO, dens=700, seed=k)
    # moedas espalhadas em volta dos montes (densidade cai com a distancia)
    sp = bpy.data.meshes.new('moedas_soltas_base'); bm = bmesh.new()
    for (cx, cy, rx, ry) in ((-2.3, 4.6, 1.9, 1.7), (2.2, 5.4, 1.8, 1.7), (-1.25, 0.5, 0.7, 0.55), (1.25, 0.8, 0.75, 0.6), (-1.9, 10.5, 1.4, 1.2)):
        for _ in range(14):
            a = R.uniform(0, 2 * math.pi); d = R.uniform(1.0, 1.5)
            x = cx + math.cos(a) * rx * d; y = cy + math.sin(a) * ry * d; r_ = R.uniform(0.08, 0.25)
            ring = [bm.verts.new((x + r_ * math.cos(b), y + r_ * math.sin(b), 0.035)) for b in [2 * math.pi * i / 8 for i in range(8)]]
            bm.faces.new(ring)
    bm.to_mesh(sp); bm.free()
    so = bpy.data.objects.new('moedas_soltas', sp); cO.objects.link(so); sp.materials.append(BC._invisible_mat())
    g = BC.scatter_gn('moedas_soltas', coin_obj(), 260, (0.9, 1.1), 0.15, 99)
    for nd_ in g.nodes:
        if nd_.bl_idname == 'GeometryNodeDistributePointsOnFaces': nd_.inputs['Distance Min'].default_value = 0.05
    so.modifiers.new('moedas', 'NODES').node_group = g

    # --- props (v1 com materiais reais) ---
    BC.chest('bau', (-2.3, 3.6, 0.35), cP, rot=(0, 0, math.radians(25)))
    for k, (p, r) in enumerate((((-1.3, 0.25, 0.12), (0.3, 0.2, 0.5)), ((1.75, 1.0, 0.18), (0, 0, 0.2)), ((-2.0, 5.0, 0.95), (0, 0.4, 0)),
                                  ((2.0, 4.6, 0.7), (0.5, 0, 1)), ((0.9, 7.0, 0.0), (math.pi / 2, 0, 0.8)), ((-1.1, 9.6, 0.55), (0, 0, 0)))):
        BC.goblet(f'calice{k}', p, cP, s=1.2, rot=r)
    BC.crown('coroa0', (1.2, 0.75, 0.22), cP, rot=(0.25, 0.1, 0))
    BC.crown('coroa1', (-2.3, 6.3, 1.05), cP, r=0.13, rot=(0.3, 0, 0.5))
    BC.sword('espada0', (-3.1, 6.6, 0.9), cP, rot=(math.radians(-12), math.radians(18), 0), L=1.1)
    BC.sword('espada1', (2.9, 5.6, 0.6), cP, rot=(math.radians(15), math.radians(-25), 0.5), L=1.0)
    BC.sword('espada2', (-1.4, 3.2, 0.04), cP, rot=(math.radians(90), 0, math.radians(70)), L=1.0)
    BC.shield('escudo0', (2.2, 3.9, 0.35), cP, rot=(math.radians(-60), math.radians(10), 0.3))
    BC.shield('escudo1', (-2.0, 3.8, 0.4), cP, r=0.36, rot=(math.radians(-70), math.radians(-15), -0.4))
    BC.helmet('elmo0', (-1.9, 4.3, 0.12), cP, rot=(0.3, 0.2, 0))
    BC.helmet('elmo1', (2.0, 7.6, 0.1), cP, rot=(-0.4, 0, 1))
    BC.skull('cranio0', (2.3, 4.85, 0.9), cP, s=2.0, rot=(-0.1, 0.1, math.radians(-25)))
    BC.skull('cranio1', (-1.5, 4.6, 0.25), cP, s=1.4, rot=(0, 0.2, math.radians(20)))
    BC.skull('cranio2', (-1.9, 9.7, 0.68), cP, s=1.8, rot=(0.15, 0, math.radians(15)))
    for k in range(7):
        BC.bone(f'osso{k}', (R.uniform(-2.6, 2.6), R.uniform(2.0, 9.0), 0.05), cP, L=R.uniform(0.35, 0.7), rot=(math.pi / 2, 0, R.uniform(0, math.pi)))
    BC.brazier('braseiro_esq', (-1.5, 13.4, 0.38), cP)
    BC.brazier('braseiro_dir', (2.1, 13.5, 0.38), cP)
    BC.banner('estandarte_esq', (-2.7, 12.0, 7.0), cP)
    BC.banner('estandarte_fundo', (0.0, 16.0, 4.5), cP, w=1.2, h=2.0, hexc='#3A1A0E')

    # --- luzes ---
    # feixe: a luz fica DENTRO da fenda e desce em diagonal (nasce visivelmente no teto)
    sd = bpy.data.lights.new('feixe_fenda', 'SPOT'); sd.energy = 90000; sd.color = (0.72, 0.84, 1.0)
    sd.spot_size = math.radians(24); sd.spot_blend = 0.5; sd.shadow_soft_size = 0.4
    so_ = bpy.data.objects.new('feixe_fenda', sd); cL.objects.link(so_); so_.location = (0.4, 9.0, 14.0)
    so_.rotation_euler = (Vector((-0.8, 4.2, 0)) - so_.location).to_track_quat('-Z', 'Y').to_euler()
    for k, (p, e, s) in enumerate((((0.7, 11.2, 1.0), 600, 0.8), ((1.6, 13.4, 1.6), 500, 0.8), ((0.6, 10.4, 0.8), 500, 0.8),
                                    ((-3.0, 18.0, 0.8), 900, 1.5), ((1.4, 22.0, 3.0), 1300, 2.0))):
        ld = bpy.data.lights.new(f'luz_lava{k}', 'POINT'); ld.energy = e; ld.color = (1.0, 0.36, 0.08); ld.shadow_soft_size = s
        lo = bpy.data.objects.new(f'luz_lava{k}', ld); cL.objects.link(lo); lo.location = p
        BC.flicker(ld, e, 0.12, seed=k * 7)
    fd = bpy.data.lights.new('preench', 'AREA'); fd.energy = 90; fd.size = 4; fd.color = (1.0, 0.62, 0.38)
    fo = bpy.data.objects.new('preench', fd); cL.objects.link(fo); fo.location = (-2.5, -4.0, 1.2)
    fo.rotation_euler = (Vector((0, 4, 0.5)) - fo.location).to_track_quat('-Z', 'Y').to_euler()
    gd = bpy.data.lights.new('brilho_fundo', 'AREA'); gd.energy = 2000; gd.size = 6; gd.color = (1.0, 0.38, 0.1)
    go = bpy.data.objects.new('brilho_fundo', gd); cL.objects.link(go); go.location = (0.5, 19.0, 2.0)
    go.rotation_euler = (Vector((0, 10, 2.5)) - go.location).to_track_quat('-Z', 'Y').to_euler()
    BC.flicker(gd, 2000, 0.08, seed=5)

    # --- haze (Cycles) e brasas ---
    hm = BC.haze_mat()
    for nd_ in hm.node_tree.nodes:
        if nd_.type == 'MATH' and nd_.operation == 'MULTIPLY' and abs(nd_.inputs[1].default_value - 0.03) < 1e-6:
            nd_.inputs[1].default_value = 0.018
    hz = box('haze', (11.5, 31, 15), (0, 11.5, 7.4), hm, cF); hz.display_type = 'BOUNDS'
    BC.embers(cF)

    # --- mundo, camera, marca do heroi ---
    w = bpy.data.worlds.new('mundo_covil'); sc.world = w
    try: w.use_nodes = True
    except Exception: pass
    bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = hexcol('#0B0807'); bg.inputs[1].default_value = 0.3
    mk = bpy.data.objects.new('MARCA_heroi', None); root.objects.link(mk); mk.location = (-0.45, 1.6, 0); mk.empty_display_size = 0.4
    cd = bpy.data.cameras.new('cam_covil'); cd.lens = 20; cd.sensor_fit = 'AUTO'; cd.sensor_width = 36
    cd.dof.use_dof = True; cd.dof.focus_object = mk; cd.dof.aperture_fstop = 4.0
    cam = bpy.data.objects.new('cam_covil', cd); root.objects.link(cam); sc.camera = cam
    cam.location = (0.0, -2.4, 1.15); cam.rotation_euler = (math.radians(101), 0, 0)

    # --- render: Cycles GPU ---
    r = sc.render; r.resolution_x = 1080; r.resolution_y = 1920; r.resolution_percentage = 100
    r.engine = 'CYCLES'
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        for t in ('OPTIX', 'CUDA'):
            try:
                pr.compute_device_type = t; pr.get_devices()
                if any(d.type == t for d in pr.devices): break
            except Exception: pass
        for d in pr.devices: d.use = (d.type != 'CPU')
        sc.cycles.device = 'GPU'
    except Exception: pass
    cy = sc.cycles
    for a, v in (('samples', 128), ('use_denoising', True), ('max_bounces', 6), ('diffuse_bounces', 3), ('glossy_bounces', 4),
                 ('transmission_bounces', 6), ('volume_bounces', 1), ('volume_step_rate', 2.0), ('volume_max_steps', 256),
                 ('caustics_reflective', False), ('caustics_refractive', False), ('use_light_tree', True), ('blur_glossy', 1.0),
                 ('feature_set', 'SUPPORTED')):
        try: setattr(cy, a, v)
        except Exception: pass
    try: cy.denoiser = 'OPTIX'
    except Exception: pass
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    r.image_settings.media_type = 'IMAGE'; r.image_settings.file_format = 'PNG'
    if out_blend: bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    return {'objs': len(bpy.data.objects)}

com_heroi = BC.com_heroi

# ================= CRANIO v2 (organico: metaballs fundidas -> malha, cavidades negativas) =================
def osso_sujo():
    if 'osso_sujo' in MT: return MT['osso_sujo']
    m = bpy.data.materials.new('osso_sujo')
    try: m.use_nodes = True
    except Exception: pass
    n, l = m.node_tree.nodes, m.node_tree.links; b = n.get('Principled BSDF')
    tc = n.new('ShaderNodeTexCoord'); tc.location = (-1400, 0)
    mp = n.new('ShaderNodeMapping'); mp.location = (-1250, 0); l.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = n.new('ShaderNodeTexNoise'); nz.location = (-1050, 200); nz.inputs['Scale'].default_value = 25; nz.inputs['Detail'].default_value = 10; nz.inputs['Roughness'].default_value = 0.7
    l.new(mp.outputs[0], nz.inputs['Vector'])
    big = n.new('ShaderNodeTexNoise'); big.location = (-1050, 450); big.inputs['Scale'].default_value = 5; l.new(mp.outputs[0], big.inputs['Vector'])
    ao = n.new('ShaderNodeAmbientOcclusion'); ao.location = (-1050, -100); ao.inputs['Distance'].default_value = 0.04; ao.samples = 16
    c1 = n.new('ShaderNodeMix'); c1.data_type = 'RGBA'; c1.location = (-800, 400)
    l.new(big.outputs['Fac'], c1.inputs[0]); c1.inputs[6].default_value = hexcol('#D9C9A6'); c1.inputs[7].default_value = hexcol('#A48A62')
    aor = n.new('ShaderNodeMapRange'); aor.location = (-800, -100); aor.inputs[1].default_value = 0.35; aor.inputs[2].default_value = 0.95
    l.new(ao.outputs['AO'], aor.inputs[0])
    c2 = n.new('ShaderNodeMix'); c2.data_type = 'RGBA'; c2.location = (-550, 300)
    l.new(aor.outputs[0], c2.inputs[0]); c2.inputs[6].default_value = hexcol('#2A1C10'); l.new(c1.outputs[2], c2.inputs[7])
    # rachaduras finas
    vr = n.new('ShaderNodeTexVoronoi'); vr.location = (-1050, -400); vr.feature = 'DISTANCE_TO_EDGE'; vr.inputs['Scale'].default_value = 9
    l.new(mp.outputs[0], vr.inputs['Vector'])
    crk = n.new('ShaderNodeMapRange'); crk.location = (-800, -400); crk.inputs[1].default_value = 0.012; crk.inputs[2].default_value = 0.0
    l.new(vr.outputs['Distance'], crk.inputs[0])
    gate = n.new('ShaderNodeMapRange'); gate.location = (-800, -600); gate.inputs[1].default_value = 0.55; gate.inputs[2].default_value = 0.6
    l.new(big.outputs['Fac'], gate.inputs[0])
    cm = n.new('ShaderNodeMath'); cm.operation = 'MULTIPLY'; cm.location = (-600, -450); l.new(crk.outputs[0], cm.inputs[0]); l.new(gate.outputs[0], cm.inputs[1])
    c3 = n.new('ShaderNodeMix'); c3.data_type = 'RGBA'; c3.location = (-350, 300)
    l.new(cm.outputs[0], c3.inputs[0]); l.new(c2.outputs[2], c3.inputs[6]); c3.inputs[7].default_value = hexcol('#1A120A')
    l.new(c3.outputs[2], b.inputs['Base Color'])
    rr = n.new('ShaderNodeMapRange'); rr.location = (-550, 0); rr.inputs[3].default_value = 0.5; rr.inputs[4].default_value = 0.85
    l.new(nz.outputs['Fac'], rr.inputs[0]); l.new(rr.outputs[0], b.inputs['Roughness'])
    b.inputs['Subsurface Weight'].default_value = 0.08; b.inputs['Subsurface Radius'].default_value = (0.01, 0.006, 0.004)
    hb = n.new('ShaderNodeMath'); hb.operation = 'SUBTRACT'; hb.location = (-550, -250); l.new(nz.outputs['Fac'], hb.inputs[0]); l.new(cm.outputs[0], hb.inputs[1])
    bp = n.new('ShaderNodeBump'); bp.location = (-300, -250); bp.inputs['Strength'].default_value = 0.5; bp.inputs['Distance'].default_value = 0.0015
    l.new(hb.outputs[0], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = hexcol('#C8B48E')
    MT['osso_sujo'] = m; return m

def _meta_mesh(name, elems, c, res=0.0022, smooth_it=12):
    """Uniao organica de elipsoides (voxel remesh) menos cavidades (boolean) + suavizacao que funde as juncoes.
    elems: (tipo, co, raio, (sx,sy,sz), rot_euler, negativo); CAPSULE -> elipsoide alongado em X."""
    from mathutils import Euler
    def build(sel, nm):
        bm = bmesh.new()
        for t, co, r, sz, rot, neg in sel:
            rx, ry, rz = (sz[0] + r, r, r) if t == 'CAPSULE' else (r * sz[0], r * sz[1], r * sz[2])
            g = bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
            M = Matrix.Translation(Vector(co)) @ (Euler(rot).to_matrix().to_4x4() if rot else Matrix.Identity(4)) @ Matrix.Diagonal((rx, ry, rz, 1))
            bmesh.ops.transform(bm, matrix=M, verts=g['verts'])
        me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(nm, me); c.objects.link(o); return o
    def apply_all(o):
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); old = o.data; o.data = me; bpy.data.meshes.remove(old)
    pos = build([e for e in elems if not e[5]], name)
    rm = pos.modifiers.new('uniao', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = res * 1.4
    sm = pos.modifiers.new('funde', 'LAPLACIANSMOOTH'); sm.iterations = smooth_it; sm.lambda_factor = 0.8; sm.use_volume_preserve = True
    apply_all(pos)
    negs = [e for e in elems if e[5]]
    if negs:
        cut = build(negs, name + '_cut')
        rc = cut.modifiers.new('uniao', 'REMESH'); rc.mode = 'VOXEL'; rc.voxel_size = res * 1.4
        apply_all(cut)
        bo = pos.modifiers.new('cavidades', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = cut
        try: bo.solver = 'EXACT'
        except Exception: pass
        rm2 = pos.modifiers.new('re', 'REMESH'); rm2.mode = 'VOXEL'; rm2.voxel_size = res
        sm2 = pos.modifiers.new('borda', 'LAPLACIANSMOOTH'); sm2.iterations = 6; sm2.lambda_factor = 0.6; sm2.use_volume_preserve = True
        apply_all(pos); bpy.data.objects.remove(cut)
    pos.data.polygons.foreach_set('use_smooth', [True] * len(pos.data.polygons))
    return pos

def _tooth_mesh():
    if 'dente_v2' in bpy.data.meshes: return bpy.data.meshes['dente_v2']
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=1.0)
    for v in bm.verts:
        z = v.co.z; v.co.x *= 0.0045; v.co.y *= 0.0038; v.co.z = z * 0.0075 * (1.0 if z < 0 else 0.7)
    me = bpy.data.meshes.new('dente_v2'); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(osso_sujo())
    return me

def _path_balls(pts, r, n_per=12, sym=False):
    """Bolas ao longo de uma polilinha (vira tubo organico apos o remesh). sym=True espelha em X."""
    out = []
    for side in ((1, -1) if sym else (1,)):
        P = [Vector((x * side, y, z)) for x, y, z in pts]
        for i in range(len(P) - 1):
            for k in range(n_per):
                q = P[i].lerp(P[i + 1], k / n_per)
                out.append(('BALL', tuple(q), r if not callable(r) else r(i, k), (1, 1, 1), None, False))
        out.append(('BALL', tuple(P[-1]), r if not callable(r) else r(len(P) - 1, 0), (1, 1, 1), None, False))
    return out

def skull_v2(name, loc, c, s=1.0, rot=(0, 0, 0)):
    """Cranio humano anatomico (~0.19 m) parcialmente enterrado. Frente = -Y, origem ~ base do cranio."""
    root = bpy.data.objects.new(name, None); c.objects.link(root); root.location = loc; root.rotation_euler = rot; root.scale = (s * 0.72,) * 3
    E = 'ELLIPSOID'
    def ell(co, rad, neg=False, rot_=None): return (E, co, 1.0, rad, rot_, neg)
    parts = [ell((0, 0.01, 0.11), (0.068, 0.09, 0.075)),         # calota
             ell((0, -0.05, 0.1), (0.058, 0.04, 0.05)),           # testa
             ell((0, 0.07, 0.075), (0.05, 0.035, 0.045)),         # occipital
             ell((0, 0.0, 0.06), (0.055, 0.06, 0.04)),            # base
             ell((0, -0.072, 0.035), (0.036, 0.028, 0.04)),       # maxila
             ell((0, -0.075, 0.005), (0.03, 0.025, 0.012)),       # rebordo alveolar
             ell((0.042, -0.07, 0.05), (0.014, 0.016, 0.015)),     # macas
             ell((-0.042, -0.07, 0.05), (0.014, 0.016, 0.015))]
    parts += _path_balls([(-0.05, -0.082, 0.087), (0, -0.09, 0.083), (0.05, -0.082, 0.087)], 0.009)          # arco superciliar
    parts += _path_balls([(0.05, -0.056, 0.048), (0.063, -0.02, 0.05), (0.06, 0.006, 0.05)], 0.0075, sym=True)  # arco zigomatico
    parts += _path_balls([(0.02, -0.094, 0.05), (0.028, -0.09, 0.067)], 0.007, sym=True)                       # borda medial da orbita
    parts += [ell((0.027, -0.097, 0.068), (0.019, 0.036, 0.018), True),       # orbitas fundas
              ell((-0.027, -0.097, 0.068), (0.019, 0.036, 0.018), True),
              ell((0, -0.1, 0.04), (0.009, 0.03, 0.016), True),               # abertura nasal (pera)
              ell((0, -0.1, 0.031), (0.012, 0.028, 0.009), True),
              ell((0.071, 0.0, 0.082), (0.01, 0.035, 0.025), True),         # fossas temporais
              ell((-0.071, 0.0, 0.082), (0.01, 0.035, 0.025), True)]
    cr = _meta_mesh(name + '_cranio', parts, c); cr.parent = root
    cr.data.materials.clear(); cr.data.materials.append(osso_sujo())
    BC.displace(cr, 0.0015, 0.02, depth=4, name='poros')
    mand = _path_balls([(0.0, -0.088, -0.012), (0.025, -0.08, -0.01), (0.042, -0.06, -0.005), (0.05, -0.035, -0.002),
                        (0.052, -0.012, -0.002), (0.054, -0.008, 0.015), (0.056, -0.004, 0.03), (0.057, 0.0, 0.042)],
                       lambda i, k: 0.0095 if i < 4 else 0.0072, sym=True)
    mand += [ell((0, -0.09, -0.017), (0.016, 0.011, 0.01))]                      # queixo
    md = _meta_mesh(name + '_mandibula', mand, c, smooth_it=8); md.parent = root
    md.data.materials.clear(); md.data.materials.append(osso_sujo())
    md.location = (0.002, 0.0, -0.004); md.rotation_euler = (0.14, 0.03, 0.03)
    tm = _tooth_mesh(); rr_ = random.Random(sum(map(ord, name)))
    for row, (zc, par, flip) in enumerate(((0.0, None, False), (-0.004, md, True))):
        for k in range(14):
            if rr_.random() < 0.12: continue
            a = math.pi * (0.08 + 0.84 * k / 13)
            x = math.cos(a) * 0.027; y = -0.06 - math.sin(a) * 0.026
            t = bpy.data.objects.new(f'{name}_dente{row}_{k}', tm); c.objects.link(t)
            t.parent = root if par is None else par
            t.location = (x, y, zc); t.rotation_euler = ((math.pi if flip else 0) + rr_.uniform(-0.12, 0.12), 0, a - math.pi / 2)
            t.scale = (rr_.uniform(0.85, 1.1),) * 3
    return root

BC.skull = skull_v2
