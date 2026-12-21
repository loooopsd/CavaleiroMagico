# build_covil.py — cenario "covil_dragao_rei" a partir de biblioteca\cenarios\covil_dragao_rei\ref.jpg (Flow, opcao 3)
# Regras (FLUXO_CANAL.md 8.1): materiais que REAGEM a luz (ouro polido, pocas espelhadas, rocha molhada, ferro oxidado
# com bordas gastas, lava emissiva que ilumina), relevo real, moedas 3D de verdade (instancias), luz motivada + haze.
# Layout (metros; -Y = camera; heroi na MARCA_heroi):
#   corredor de laje molhada no centro; montes de ouro a esquerda/direita; pilar quadrado com corrente a esquerda;
#   ao fundo altar em degraus com 2 braseiros, 2 colunas redondas acorrentadas e cascata de lava descendo os degraus;
#   teto de rocha em arco com fenda no topo -> feixe frio azulado atravessando a fumaca; brasas flutuando.
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix, noise as mnoise

sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import importlib, build_heroi as BH
importlib.reload(BH)
hexcol, _noise, _maprange, metal_mat, fabric_mat, leather_mat, lathe = (
    BH.hexcol, BH._noise, BH._maprange, BH.metal_mat, BH.fabric_mat, BH.leather_mat, BH.lathe)

R = random.Random(7)
FPS = 30

# ================= helpers de nos =================
def _nm(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree
    return m, nt.nodes, nt.links, nt.nodes.get('Principled BSDF')

def _set(b, k, v):
    try: b.inputs[k].default_value = v
    except Exception: pass

def _math(n, op, a=None, b=None, loc=(0, 0)):
    m = n.new('ShaderNodeMath'); m.operation = op; m.location = loc
    if a is not None and not hasattr(a, 'links'): m.inputs[0].default_value = a
    if b is not None and not hasattr(b, 'links'): m.inputs[1].default_value = b
    return m

def _mixc(n, l, fac, a, b, loc=(0, 0), blend='MIX'):
    """mix RGBA; fac/a/b podem ser socket ou valor."""
    x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = blend; x.location = loc
    for idx, v in ((0, fac), (6, a), (7, b)):
        if hasattr(v, 'links') or hasattr(v, 'is_linked'): l.new(v, x.inputs[idx])
        else: x.inputs[idx].default_value = v
    return x

def _mixf(n, l, fac, a, b, loc=(0, 0)):
    x = n.new('ShaderNodeMix'); x.data_type = 'FLOAT'; x.location = loc
    for idx, v in ((0, fac), (2, a), (3, b)):
        if hasattr(v, 'is_linked'): l.new(v, x.inputs[idx])
        else: x.inputs[idx].default_value = v
    return x  # output 0

def _ramp(n, l, src, lo, hi, loc=(0, 0)):
    r = n.new('ShaderNodeMapRange'); r.location = loc; r.clamp = True
    r.inputs[1].default_value = lo; r.inputs[2].default_value = hi; r.inputs[3].default_value = 0; r.inputs[4].default_value = 1
    l.new(src, r.inputs[0]); return r

def _tc(n, kind='Object', loc=(-1400, 0), scale=None):
    tc = n.new('ShaderNodeTexCoord'); tc.location = loc
    if scale is None: return tc.outputs[kind]
    mp = n.new('ShaderNodeMapping'); mp.location = (loc[0] + 200, loc[1]); mp.inputs['Scale'].default_value = scale
    n.id_data.links.new(tc.outputs[kind], mp.inputs['Vector']); return mp.outputs[0]

def _anim_offset(socket_owner_node, speed):
    """anima o Location de um Mapping (deslocamento linear e infinito)."""
    mp = socket_owner_node
    mp.inputs['Location'].default_value = (0, 0, 0)
    mp.inputs['Location'].keyframe_insert('default_value', frame=1)
    mp.inputs['Location'].default_value = speed
    mp.inputs['Location'].keyframe_insert('default_value', frame=1 + FPS)
    nt = mp.id_data
    ad = nt.animation_data
    if ad and ad.action:
        for fc in _fcurves(ad.action):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
            fc.extrapolation = 'LINEAR'

def _fcurves(action):
    try:
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags: out.extend(cb.fcurves)
        if out: return out
    except Exception: pass
    try: return list(action.fcurves)
    except Exception: return []

# ================= MATERIAIS DO CENARIO =================
MT = {}

def rock_mat(name='rocha_lava', veins=True, wet=0.5):
    """Basalto escuro: relevo em 2 escalas, rugosidade variando, escorridos molhados (reflexo), veios de lava emissivos."""
    if name in MT: return MT[name]
    m, n, l, b = _nm(name)
    co = _tc(n)
    big = _noise(n, 0.9, 10, 0.62, -1000, 300); l.new(co, big.inputs['Vector'])
    fine = _noise(n, 9, 8, 0.7, -1000, 0); l.new(co, fine.inputs['Vector'])
    vo = n.new('ShaderNodeTexVoronoi'); vo.location = (-1000, -300); vo.inputs['Scale'].default_value = 2.2
    l.new(co, vo.inputs['Vector'])
    # cor: basalto com manchas avermelhadas de oxido e fuligem
    c1 = _mixc(n, l, big.outputs['Fac'], hexcol('#0E0D0C'), hexcol('#2E2926'), (-700, 300))
    c2 = _mixc(n, l, fine.outputs['Fac'], c1.outputs[2], hexcol('#121010'), (-500, 300), 'MULTIPLY')
    c2.inputs[0].default_value = 0.0; l.new(fine.outputs['Fac'], c2.inputs[0])
    # escorridos molhados: ruido esticado em Z
    wst = _tc(n, 'Object', (-1400, -600), (3.0, 3.0, 0.25))
    wn = _noise(n, 1.6, 6, 0.6, -1000, -600); l.new(wst, wn.inputs['Vector'])
    wmask = _ramp(n, l, wn.outputs['Fac'], 0.58 - wet * 0.1, 0.68 - wet * 0.1, (-750, -600))
    rough = _mixf(n, l, wmask.outputs[0], 0.82, 0.08, (-500, -400))
    l.new(rough.outputs[0], b.inputs['Roughness'])
    _set(b, 'Specular IOR Level', 0.6)
    # relevo
    h = _math(n, 'MULTIPLY_ADD', loc=(-700, 0)); l.new(fine.outputs['Fac'], h.inputs[0]); h.inputs[1].default_value = 0.5
    l.new(big.outputs['Fac'], h.inputs[2])
    h2 = _math(n, 'ADD', loc=(-550, -100)); l.new(h.outputs[0], h2.inputs[0]); l.new(vo.outputs['Distance'], h2.inputs[1])
    bp = n.new('ShaderNodeBump'); bp.location = (-300, -150); bp.inputs['Strength'].default_value = 0.8
    bp.inputs['Distance'].default_value = 0.06; l.new(h2.outputs[0], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    if veins:
        ve = n.new('ShaderNodeTexVoronoi'); ve.location = (-1000, -900); ve.feature = 'DISTANCE_TO_EDGE'
        ve.inputs['Scale'].default_value = 0.55
        warp = _noise(n, 1.2, 4, 0.5, -1200, -900); l.new(co, warp.inputs['Vector'])
        wv = _mixc(n, l, 0.35, (0, 0, 0, 1), (0, 0, 0, 1), (-1100, -1000), 'LINEAR_LIGHT')
        l.new(co, wv.inputs[6]); l.new(warp.outputs['Color'], wv.inputs[7]); l.new(wv.outputs[2], ve.inputs['Vector'])
        core = _ramp(n, l, ve.outputs['Distance'], 0.016, 0.0, (-750, -900))
        glow = _ramp(n, l, ve.outputs['Distance'], 0.05, 0.0, (-750, -1050))
        gate_n = _noise(n, 0.35, 3, 0.5, -1000, -1200); l.new(co, gate_n.inputs['Vector'])
        gate = _ramp(n, l, gate_n.outputs['Fac'], 0.58, 0.62, (-750, -1200))
        cg = _math(n, 'MULTIPLY', loc=(-550, -950)); l.new(core.outputs[0], cg.inputs[0]); l.new(gate.outputs[0], cg.inputs[1])
        gg = _math(n, 'MULTIPLY', loc=(-550, -1100)); l.new(glow.outputs[0], gg.inputs[0]); l.new(gate.outputs[0], gg.inputs[1])
        # pulsacao lenta da lava (W animado)
        pul = n.new('ShaderNodeTexNoise'); pul.noise_dimensions = '4D'; pul.location = (-1000, -1400)
        pul.inputs['Scale'].default_value = 1.5; l.new(co, pul.inputs['Vector'])
        pul.inputs['W'].default_value = 0.0; pul.inputs['W'].keyframe_insert('default_value', frame=1)
        pul.inputs['W'].default_value = 0.25; pul.inputs['W'].keyframe_insert('default_value', frame=1 + FPS)
        pm = _ramp(n, l, pul.outputs['Fac'], 0.3, 0.7, (-750, -1400))
        pmm = _math(n, 'MULTIPLY_ADD', loc=(-550, -1400)); l.new(pm.outputs[0], pmm.inputs[0]); pmm.inputs[1].default_value = 0.7; pmm.inputs[2].default_value = 0.6
        e1 = _math(n, 'MULTIPLY', loc=(-400, -950)); l.new(cg.outputs[0], e1.inputs[0]); e1.inputs[1].default_value = 12.0
        e2 = _math(n, 'MULTIPLY_ADD', loc=(-250, -1000)); l.new(gg.outputs[0], e2.inputs[0]); e2.inputs[1].default_value = 0.6
        l.new(e1.outputs[0], e2.inputs[2])
        e3 = _math(n, 'MULTIPLY', loc=(-100, -1000)); l.new(e2.outputs[0], e3.inputs[0]); l.new(pmm.outputs[0], e3.inputs[1])
        ecol = _mixc(n, l, core.outputs[0], hexcol('#B32004'), hexcol('#FF9A2A'), (-250, -1200))
        l.new(ecol.outputs[2], b.inputs['Emission Color']); l.new(e3.outputs[0], b.inputs['Emission Strength'])
        # rocha em volta do veio fica avermelhada/queimada
        c3 = _mixc(n, l, gg.outputs[0], (0, 0, 0, 1), hexcol('#5A1A08'), (-300, 300))
        l.new(c2.outputs[2], c3.inputs[6]); l.new(c3.outputs[2], b.inputs['Base Color'])
        _anim_fcurves_linear(n.id_data)
    else:
        l.new(c2.outputs[2], b.inputs['Base Color'])
    m.diffuse_color = hexcol('#2A2421'); MT[name] = m; return m

def _anim_fcurves_linear(nt):
    ad = nt.animation_data
    if ad and ad.action:
        for fc in _fcurves(ad.action):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
            fc.extrapolation = 'LINEAR'

def floor_mat(name='laje_molhada'):
    """Laje de pedra irregular: juntas fundas, cor por pedra, rachaduras, POCAS espelhadas (roughness ~0, sem relevo)."""
    if name in MT: return MT[name]
    m, n, l, b = _nm(name)
    co = _tc(n)
    wn = _noise(n, 1.3, 3, 0.5, -1250, 400); l.new(co, wn.inputs['Vector'])
    wv = _mixc(n, l, 0.1, (0, 0, 0, 1), (0, 0, 0, 1), (-1150, 300), 'LINEAR_LIGHT'); l.new(co, wv.inputs[6]); l.new(wn.outputs['Color'], wv.inputs[7])
    br = n.new('ShaderNodeTexBrick'); br.location = (-1000, 300); br.offset = 0.5; br.offset_frequency = 1; br.squash = 1.0
    br.inputs['Scale'].default_value = 1.45; br.inputs['Mortar Size'].default_value = 0.018; br.inputs['Mortar Smooth'].default_value = 0.3
    br.inputs['Brick Width'].default_value = 0.72; [setattr(x, 'default_value', 0.46) for x in br.inputs if x.name.replace(' ', '') == 'RowHeight']
    br.inputs['Color1'].default_value = (0.2, 0.2, 0.2, 1); br.inputs['Color2'].default_value = (0.9, 0.9, 0.9, 1); br.inputs['Bias'].default_value = 0.0
    l.new(wv.outputs[2], br.inputs['Vector'])
    crk = n.new('ShaderNodeTexVoronoi'); crk.location = (-1000, -200); crk.feature = 'DISTANCE_TO_EDGE'
    crk.inputs['Scale'].default_value = 6.0; l.new(co, crk.inputs['Vector'])
    fine = _noise(n, 14, 10, 0.7, -1000, -500); l.new(co, fine.inputs['Vector'])
    pud = _noise(n, 0.45, 4, 0.55, -1000, -800); l.new(co, pud.inputs['Vector'])
    # cor por laje
    sep = n.new('ShaderNodeSeparateColor'); sep.location = (-850, 600); l.new(br.outputs['Color'], sep.inputs[0])
    c1 = _mixc(n, l, sep.outputs[0], hexcol('#151312'), hexcol('#2C2724'), (-600, 450))
    c2 = _mixc(n, l, fine.outputs['Fac'], c1.outputs[2], hexcol('#1E1B1A'), (-450, 450), 'MULTIPLY')
    c2.inputs[0].default_value = 0.8
    joint = _ramp(n, l, br.outputs['Fac'], 0.0, 1.0, (-750, 100))
    crack = _ramp(n, l, crk.outputs['Distance'], 0.0, 0.012, (-750, -200))
    gate = _noise(n, 0.8, 2, 0.5, -1000, -1050); l.new(co, gate.inputs['Vector'])
    gt = _ramp(n, l, gate.outputs['Fac'], 0.56, 0.6, (-750, -1050))
    crack_inv = _math(n, 'SUBTRACT', 1.0, loc=(-600, -200)); l.new(crack.outputs[0], crack_inv.inputs[1])
    crack_g = _math(n, 'MULTIPLY', loc=(-500, -250)); l.new(crack_inv.outputs[0], crack_g.inputs[0]); l.new(gt.outputs[0], crack_g.inputs[1])
    # altura: lajes abauladas, juntas fundas, rachaduras
    hgt = _math(n, 'MULTIPLY_ADD', loc=(-400, 0)); l.new(fine.outputs['Fac'], hgt.inputs[0]); hgt.inputs[1].default_value = 0.15
    l.new(joint.outputs[0], hgt.inputs[2])
    hgt2 = _math(n, 'SUBTRACT', loc=(-280, 0)); l.new(hgt.outputs[0], hgt2.inputs[0]); l.new(crack_g.outputs[0], hgt2.inputs[1])
    # pocas: nas partes baixas (ruido) e nas juntas
    pm = _ramp(n, l, pud.outputs['Fac'], 0.52, 0.55, (-750, -800))
    jw = _math(n, 'SUBTRACT', 1.0, loc=(-600, 0)); l.new(joint.outputs[0], jw.inputs[1])
    jwm = _math(n, 'MULTIPLY', loc=(-500, -50)); l.new(jw.outputs[0], jwm.inputs[0]); jwm.inputs[1].default_value = 0.6
    wet = _math(n, 'MAXIMUM', loc=(-400, -800)); l.new(pm.outputs[0], wet.inputs[0]); l.new(jwm.outputs[0], wet.inputs[1])
    # cor final: junta escura, poca escurece e satura
    c3 = _mixc(n, l, joint.outputs[0], hexcol('#0C0A09'), (0, 0, 0, 1), (-250, 450)); l.new(c2.outputs[2], c3.inputs[7])
    c4 = _mixc(n, l, wet.outputs[0], (0, 0, 0, 1), hexcol('#0E0C0B'), (-100, 450)); l.new(c3.outputs[2], c4.inputs[6])
    l.new(c4.outputs[2], b.inputs['Base Color'])
    rgh_dry = _ramp(n, l, fine.outputs['Fac'], 0.3, 0.7, (-400, -400)); rgh_dry.inputs[3].default_value = 0.68; rgh_dry.inputs[4].default_value = 0.95
    rg = _mixf(n, l, wet.outputs[0], 0.6, 0.015, (-200, -400)); l.new(rgh_dry.outputs[0], rg.inputs[2])
    l.new(rg.outputs[0], b.inputs['Roughness'])
    # relevo some dentro da poca (agua nivelada)
    flat = _math(n, 'SUBTRACT', 1.0, loc=(-250, -650)); l.new(pm.outputs[0], flat.inputs[1])
    bp = n.new('ShaderNodeBump'); bp.location = (-80, -200); bp.inputs['Distance'].default_value = 0.03
    l.new(flat.outputs[0], bp.inputs['Strength']); l.new(hgt2.outputs[0], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    _set(b, 'Specular IOR Level', 0.4)
    m.diffuse_color = hexcol('#36302C'); MT[name] = m; return m

def stone_mat(name='pedra_coluna', hexc='#5A524B'):
    """Pedra lavrada antiga: blocos, lascas, fuligem embaixo, rugosa."""
    if name in MT: return MT[name]
    m, n, l, b = _nm(name)
    co = _tc(n)
    fine = _noise(n, 7, 10, 0.68, -1000, 0); l.new(co, fine.inputs['Vector'])
    big = _noise(n, 1.1, 6, 0.6, -1000, 300); l.new(co, big.inputs['Vector'])
    crk = n.new('ShaderNodeTexVoronoi'); crk.location = (-1000, -300); crk.feature = 'DISTANCE_TO_EDGE'; crk.inputs['Scale'].default_value = 2.5
    l.new(co, crk.inputs['Vector'])
    cr = _ramp(n, l, crk.outputs['Distance'], 0.0, 0.015, (-750, -300))
    gate = _noise(n, 0.9, 2, 0.5, -1000, -550); l.new(co, gate.inputs['Vector'])
    gt = _ramp(n, l, gate.outputs['Fac'], 0.55, 0.6, (-750, -550))
    ci = _math(n, 'SUBTRACT', 1.0, loc=(-600, -300)); l.new(cr.outputs[0], ci.inputs[1])
    cg = _math(n, 'MULTIPLY', loc=(-500, -350)); l.new(ci.outputs[0], cg.inputs[0]); l.new(gt.outputs[0], cg.inputs[1])
    # fuligem: escurece por baixo (Z do objeto) e manchas
    sepz = n.new('ShaderNodeSeparateXYZ'); sepz.location = (-1000, 600)
    l.new(_tc(n, 'Generated', (-1250, 600)), sepz.inputs[0])
    soot = _ramp(n, l, sepz.outputs['Z'], 0.35, 0.0, (-750, 600))
    c1 = _mixc(n, l, big.outputs['Fac'], hexcol(hexc), hexcol('#2B2622'), (-600, 300))
    c2 = _mixc(n, l, soot.outputs[0], (0, 0, 0, 1), hexcol('#151210'), (-400, 300)); l.new(c1.outputs[2], c2.inputs[6])
    c3 = _mixc(n, l, cg.outputs[0], (0, 0, 0, 1), hexcol('#0B0908'), (-250, 300)); l.new(c2.outputs[2], c3.inputs[6])
    l.new(c3.outputs[2], b.inputs['Base Color'])
    rr = _ramp(n, l, fine.outputs['Fac'], 0.3, 0.7, (-400, -100)); rr.inputs[3].default_value = 0.55; rr.inputs[4].default_value = 0.95
    l.new(rr.outputs[0], b.inputs['Roughness'])
    h = _math(n, 'MULTIPLY_ADD', loc=(-400, 0)); l.new(fine.outputs['Fac'], h.inputs[0]); h.inputs[1].default_value = 0.4; l.new(big.outputs['Fac'], h.inputs[2])
    h2 = _math(n, 'SUBTRACT', loc=(-250, 0)); l.new(h.outputs[0], h2.inputs[0]); l.new(cg.outputs[0], h2.inputs[1])
    bp = n.new('ShaderNodeBump'); bp.location = (-80, -200); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 0.03
    l.new(h2.outputs[0], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = hexcol(hexc); MT[name] = m; return m

def gold_mat(name='ouro'):
    """Ouro polido: reflexo forte, leve variacao de rugosidade e tom (ouro velho x ouro novo), micro-batidas."""
    if name in MT: return MT[name]
    m, n, l, b = _nm(name)
    co = _tc(n)
    nz = _noise(n, 30, 6, 0.6, -900, 0); l.new(co, nz.inputs['Vector'])
    big = _noise(n, 2.5, 3, 0.5, -900, 300); l.new(co, big.inputs['Vector'])
    c = _mixc(n, l, big.outputs['Fac'], hexcol('#E0A93A'), hexcol('#FFD36B'), (-500, 300))
    l.new(c.outputs[2], b.inputs['Base Color'])
    rr = _ramp(n, l, nz.outputs['Fac'], 0.35, 0.65, (-500, 0)); rr.inputs[3].default_value = 0.08; rr.inputs[4].default_value = 0.3
    l.new(rr.outputs[0], b.inputs['Roughness'])
    _set(b, 'Metallic', 1.0); _set(b, 'Coat Weight', 0.25); _set(b, 'Coat Roughness', 0.05)
    bp = n.new('ShaderNodeBump'); bp.location = (-250, -200); bp.inputs['Strength'].default_value = 0.15; bp.inputs['Distance'].default_value = 0.002
    l.new(nz.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = hexcol('#F0B848'); m.metallic = 1.0; MT[name] = m; return m

def rust_iron_mat(name='ferro_oxidado'):
    """Ferro com ferrugem em manchas (fosca, alaranjada) e metal exposto nas bordas/batidas (reflexo)."""
    if name in MT: return MT[name]
    m, n, l, b = _nm(name)
    co = _tc(n)
    rn = _noise(n, 6, 10, 0.7, -900, 0); l.new(co, rn.inputs['Vector'])
    rm = _ramp(n, l, rn.outputs['Fac'], 0.45, 0.6, (-650, 0))
    gm = n.new('ShaderNodeNewGeometry'); gm.location = (-900, -300)
    edge = _ramp(n, l, gm.outputs['Pointiness'], 0.5, 0.56, (-650, -300))
    rust = _math(n, 'MULTIPLY', loc=(-450, -100)); l.new(rm.outputs[0], rust.inputs[0])
    ei = _math(n, 'SUBTRACT', 1.0, loc=(-550, -300)); l.new(edge.outputs[0], ei.inputs[1]); l.new(ei.outputs[0], rust.inputs[1])
    c = _mixc(n, l, rust.outputs[0], hexcol('#55514D'), hexcol('#6B3416'), (-300, 200))
    l.new(c.outputs[2], b.inputs['Base Color'])
    me = _mixf(n, l, rust.outputs[0], 1.0, 0.0, (-300, 0)); l.new(me.outputs[0], b.inputs['Metallic'])
    rg = _mixf(n, l, rust.outputs[0], 0.28, 0.92, (-300, -150)); l.new(rg.outputs[0], b.inputs['Roughness'])
    bp = n.new('ShaderNodeBump'); bp.location = (-150, -300); bp.inputs['Strength'].default_value = 0.4; bp.inputs['Distance'].default_value = 0.004
    l.new(rn.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = hexcol('#5A3A28'); MT[name] = m; return m

def bone_mat(name='osso'):
    if name in MT: return MT[name]
    m, n, l, b = _nm(name)
    co = _tc(n)
    nz = _noise(n, 12, 8, 0.65, -900, 0); l.new(co, nz.inputs['Vector'])
    big = _noise(n, 2, 4, 0.5, -900, 300); l.new(co, big.inputs['Vector'])
    c = _mixc(n, l, big.outputs['Fac'], hexcol('#D8CBB0'), hexcol('#8C7A5C'), (-500, 300))
    l.new(c.outputs[2], b.inputs['Base Color'])
    _set(b, 'Roughness', 0.62); _set(b, 'Subsurface Weight', 0.15); _set(b, 'Subsurface Radius', (0.02, 0.012, 0.008))
    bp = n.new('ShaderNodeBump'); bp.location = (-250, -200); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.003
    l.new(nz.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = hexcol('#CBBB9C'); MT[name] = m; return m

def wood_mat(name='madeira_velha'):
    if name in MT: return MT[name]
    m, n, l, b = _nm(name)
    co = _tc(n, 'Object', (-1300, 0), (1.0, 1.0, 10.0))
    w = n.new('ShaderNodeTexWave'); w.location = (-900, 0); w.wave_type = 'BANDS'; w.bands_direction = 'Z'
    w.inputs['Scale'].default_value = 3; w.inputs['Distortion'].default_value = 8; w.inputs['Detail'].default_value = 6
    l.new(co, w.inputs['Vector'])
    c = _mixc(n, l, w.outputs['Fac'], hexcol('#3B2414'), hexcol('#1C110A'), (-500, 200))
    l.new(c.outputs[2], b.inputs['Base Color']); _set(b, 'Roughness', 0.75)
    bp = n.new('ShaderNodeBump'); bp.location = (-250, -200); bp.inputs['Strength'].default_value = 0.3; bp.inputs['Distance'].default_value = 0.004
    l.new(w.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = hexcol('#2E1C10'); MT[name] = m; return m

def lava_mat(name='lava'):
    """Lava liquida: crosta escura rachada boiando sobre nucleo amarelo-laranja, fluxo animado (Mapping em Y)."""
    if name in MT: return MT[name]
    m, n, l, b = _nm(name)
    tc = n.new('ShaderNodeTexCoord'); tc.location = (-1400, 0)
    mp = n.new('ShaderNodeMapping'); mp.location = (-1200, 0); l.new(tc.outputs['Object'], mp.inputs['Vector'])
    mp.inputs['Scale'].default_value = (1.2, 0.7, 1.2)
    vo = n.new('ShaderNodeTexVoronoi'); vo.location = (-900, 0); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 3.5
    l.new(mp.outputs[0], vo.inputs['Vector'])
    nz = _noise(n, 4, 6, 0.6, -900, -300); l.new(mp.outputs[0], nz.inputs['Vector'])
    hot = _ramp(n, l, vo.outputs['Distance'], 0.08, 0.0, (-650, 0))
    nzr = _ramp(n, l, nz.outputs['Fac'], 0.5, 0.7, (-650, -300))
    hh = _math(n, 'MAXIMUM', loc=(-450, -100)); l.new(hot.outputs[0], hh.inputs[0]); l.new(nzr.outputs[0], hh.inputs[1])
    col = n.new('ShaderNodeValToRGB'); col.location = (-300, 100); l.new(hh.outputs[0], col.inputs[0])
    e = col.color_ramp.elements; e[0].position = 0.0; e[0].color = hexcol('#3A0600'); e[1].position = 1.0; e[1].color = hexcol('#FFA41C')
    mid = e.new(0.45); mid.color = hexcol('#FF3A00')
    l.new(col.outputs['Color'], b.inputs['Emission Color'])
    es = _math(n, 'MULTIPLY_ADD', loc=(-150, -100)); l.new(hh.outputs[0], es.inputs[0]); es.inputs[1].default_value = 7.0; es.inputs[2].default_value = 0.3
    l.new(es.outputs[0], b.inputs['Emission Strength'])
    crust = _mixc(n, l, hh.outputs[0], hexcol('#140806'), hexcol('#3A0A02'), (-150, 300))
    l.new(crust.outputs[2], b.inputs['Base Color'])
    rg = _mixf(n, l, hh.outputs[0], 0.7, 0.25, (-150, -300)); l.new(rg.outputs[0], b.inputs['Roughness'])
    bp = n.new('ShaderNodeBump'); bp.location = (-150, -450); bp.inputs['Strength'].default_value = 0.5; bp.inputs['Distance'].default_value = 0.03
    inv = _math(n, 'SUBTRACT', 1.0, loc=(-300, -450)); l.new(hh.outputs[0], inv.inputs[1]); l.new(inv.outputs[0], bp.inputs['Height'])
    l.new(bp.outputs['Normal'], b.inputs['Normal'])
    _anim_offset(mp, (0.0, -0.35, 0.0))
    m.diffuse_color = hexcol('#FF6A10'); MT[name] = m; return m

def emit_mat(name, hexc, strength):
    if name in MT: return MT[name]
    m, n, l, b = _nm(name)
    _set(b, 'Base Color', (0, 0, 0, 1)); _set(b, 'Emission Color', hexcol(hexc)); _set(b, 'Emission Strength', strength)
    m.diffuse_color = hexcol(hexc); MT[name] = m; return m

def fire_mat(name='fogo'):
    """Chama: emissao com ruido 4D animado e transparencia nas bordas (formas de lingua de fogo)."""
    if name in MT: return MT[name]
    m, n, l, b = _nm(name)
    out = n.get('Material Output')
    n.remove(b)
    tc = n.new('ShaderNodeTexCoord'); tc.location = (-1200, 0)
    nz = n.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.location = (-900, 0)
    nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 4
    mp = n.new('ShaderNodeMapping'); mp.location = (-1050, 0); mp.inputs['Scale'].default_value = (1, 1, 0.5)
    l.new(tc.outputs['Object'], mp.inputs['Vector']); l.new(mp.outputs[0], nz.inputs['Vector'])
    nz.inputs['W'].default_value = 0; nz.inputs['W'].keyframe_insert('default_value', frame=1)
    nz.inputs['W'].default_value = 2.0; nz.inputs['W'].keyframe_insert('default_value', frame=1 + FPS)
    gr = n.new('ShaderNodeSeparateXYZ'); gr.location = (-900, -300); l.new(tc.outputs['Generated'], gr.inputs[0])
    hz = _ramp(n, l, gr.outputs['Z'], 1.0, 0.0, (-700, -300))
    f = _math(n, 'MULTIPLY', loc=(-550, -100)); l.new(nz.outputs['Fac'], f.inputs[0]); l.new(hz.outputs[0], f.inputs[1])
    a = _ramp(n, l, f.outputs[0], 0.22, 0.42, (-400, -100))
    col = n.new('ShaderNodeValToRGB'); col.location = (-400, 150); l.new(f.outputs[0], col.inputs[0])
    e = col.color_ramp.elements; e[0].position = 0.2; e[0].color = hexcol('#C2300A'); e[1].position = 0.6; e[1].color = hexcol('#FFE08A')
    em = n.new('ShaderNodeEmission'); em.location = (-150, 150); em.inputs['Strength'].default_value = 18
    l.new(col.outputs['Color'], em.inputs['Color'])
    tr = n.new('ShaderNodeBsdfTransparent'); tr.location = (-150, -50)
    mx = n.new('ShaderNodeMixShader'); mx.location = (50, 0)
    l.new(a.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs['Surface'])
    for attr, v in (('surface_render_method', 'BLENDED'), ('use_backface_culling', False)):
        try: setattr(m, attr, v)
        except Exception: pass
    _anim_fcurves_linear(n.id_data)
    m.diffuse_color = hexcol('#FF8A2A'); MT[name] = m; return m

def haze_mat(name='fumaca'):
    """Fumaca/haze: densidade baixa com fiapos (ruido), mais densa perto do chao, anisotropia p/ feixe."""
    if name in MT: return MT[name]
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    n, l = m.node_tree.nodes, m.node_tree.links
    for x in list(n):
        if x.type != 'OUTPUT_MATERIAL': n.remove(x)
    out = n.get('Material Output')
    pv = n.new('ShaderNodeVolumePrincipled'); pv.location = (0, 0)
    pv.inputs['Color'].default_value = hexcol('#8A8580'); pv.inputs['Anisotropy'].default_value = 0.55
    tc = n.new('ShaderNodeTexCoord'); tc.location = (-1100, 0)
    nz = n.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.location = (-850, 0)
    nz.inputs['Scale'].default_value = 0.35; nz.inputs['Detail'].default_value = 3
    l.new(tc.outputs['Object'], nz.inputs['Vector'])
    nz.inputs['W'].default_value = 0; nz.inputs['W'].keyframe_insert('default_value', frame=1)
    nz.inputs['W'].default_value = 0.05; nz.inputs['W'].keyframe_insert('default_value', frame=1 + FPS)
    wisp = _ramp(n, l, nz.outputs['Fac'], 0.35, 0.75, (-600, 0)); wisp.inputs[3].default_value = 0.25; wisp.inputs[4].default_value = 1.0
    sz = n.new('ShaderNodeSeparateXYZ'); sz.location = (-850, -250); l.new(tc.outputs['Generated'], sz.inputs[0])
    hz = _ramp(n, l, sz.outputs['Z'], 0.0, 0.55, (-600, -250)); hz.inputs[3].default_value = 1.6; hz.inputs[4].default_value = 0.55
    d = _math(n, 'MULTIPLY', loc=(-400, -100)); l.new(wisp.outputs[0], d.inputs[0]); l.new(hz.outputs[0], d.inputs[1])
    d2 = _math(n, 'MULTIPLY', loc=(-250, -100)); l.new(d.outputs[0], d2.inputs[0]); d2.inputs[1].default_value = 0.03
    l.new(d2.outputs[0], pv.inputs['Density'])
    l.new(pv.outputs[0], out.inputs['Volume'])
    _anim_fcurves_linear(m.node_tree)
    MT[name] = m; return m

# ================= GEOMETRIA =================
def coll(name, parent=None):
    c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c); return c

def obj_from_bm(name, bm, m, c, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if m is not None: me.materials.append(m)
    ob = bpy.data.objects.new(name, me); c.objects.link(ob); return ob

def displace(ob, strength, size, mid=0.5, depth=4, subdiv=0, name='disp'):
    if subdiv:
        sm = ob.modifiers.new('subd', 'SUBSURF'); sm.levels = subdiv; sm.render_levels = subdiv; sm.subdivision_type = 'SIMPLE'
    t = bpy.data.textures.new(name + '_' + ob.name, 'CLOUDS'); t.noise_scale = size; t.noise_depth = depth; t.noise_basis = 'BLENDER_ORIGINAL'
    d = ob.modifiers.new(name, 'DISPLACE'); d.texture = t; d.strength = strength; d.mid_level = mid; d.texture_coords = 'GLOBAL'
    return d

def box(name, size, loc, m, c, bevel=0.0, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    ob = obj_from_bm(name, bm, m, c, smooth=False); ob.location = loc; ob.rotation_euler = rot
    if bevel:
        bv = ob.modifiers.new('bevel', 'BEVEL'); bv.width = bevel; bv.segments = 3; bv.limit_method = 'ANGLE'
    return ob

def cyl(name, r, h, loc, m, c, seg=48, rot=(0, 0, 0), r2=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    ob = obj_from_bm(name, bm, m, c); ob.location = loc; ob.rotation_euler = rot
    ob.modifiers.new('ws', 'WEIGHTED_NORMAL') if False else None
    return ob

def uvsphere(name, r, loc, m, c, scale=(1, 1, 1), seg=32, rings=16):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    ob = obj_from_bm(name, bm, m, c); ob.location = loc; ob.scale = scale; return ob

def tunnel(name, m, c, half_w=6.0, height=11.5, y0=-4.0, y1=27.0, nu=150, nv=140, crack=(6.2, 9.6, 0.2)):
    """Caverna em arco (secao eliptica deformada), com fenda no topo entre y=crack[0..1] (meia-largura angular crack[2])."""
    bm = bmesh.new(); grid = []
    for j in range(nv + 1):
        y = y0 + (y1 - y0) * j / nv; row = []
        for i in range(nu + 1):
            a = math.pi * i / nu
            # paredes quase verticais embaixo e arco no alto; leve estreitamento no fundo
            k = 1.0 - 0.18 * max(0.0, (y - 14) / (y1 - 14))
            x = -math.cos(a) * half_w * k * (1.0 + 0.12 * math.sin(a * 2))
            z = math.sin(a) ** 0.75 * height * (0.9 + 0.1 * k)
            if i in (0, nu): z = -0.3
            nzv = mnoise.noise(Vector((x * 0.25, y * 0.25, z * 0.25))) * 0.8
            row.append(bm.verts.new((x + nzv * (-math.cos(a)), y, z + nzv * 0.4 * math.sin(a))))
        grid.append(row)
    for j in range(nv):
        y = y0 + (y1 - y0) * (j + 0.5) / nv
        for i in range(nu):
            a = math.pi * (i + 0.5) / nu
            ang_c = crack[2] * (1.0 - abs((y - (crack[0] + crack[1]) / 2) / ((crack[1] - crack[0]) / 2)) ** 2)
            if crack[0] < y < crack[1] and abs(a - math.pi / 2) < max(ang_c, 0.0) + 0.07 * mnoise.noise(Vector((y * 0.8, a * 3, 0))):
                continue
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.normal_flip()  # normais para dentro
    ob = obj_from_bm(name, bm, m, c)
    displace(ob, 2.2, 2.6, depth=5, subdiv=1, name='d1')
    displace(ob, 0.45, 0.6, depth=4, name='d2')
    return ob

def vor_displace(ob, strength, size):
    """relevo facetado (lascas de rocha) com textura Voronoi."""
    t = bpy.data.textures.new('vor_' + ob.name, 'VORONOI'); t.noise_scale = size; t.distance_metric = 'DISTANCE'
    t.noise_intensity = 1.0
    d = ob.modifiers.new('vor', 'DISPLACE'); d.texture = t; d.strength = strength; d.mid_level = 0.5; d.texture_coords = 'GLOBAL'
    return d

def base_ouro_mat(name='ouro_base'):
    if name in MT: return MT[name]
    m, n, l, b = _nm(name)
    co = _tc(n); nz = _noise(n, 18, 6, 0.6, -700, 0); l.new(co, nz.inputs['Vector'])
    c = _mixc(n, l, nz.outputs['Fac'], hexcol('#140C03'), hexcol('#4A3208'), (-400, 200)); l.new(c.outputs[2], b.inputs['Base Color'])
    _set(b, 'Metallic', 0.8); _set(b, 'Roughness', 0.6)
    m.diffuse_color = hexcol('#6A4A12'); MT[name] = m; return m

def mound(name, center, rx, ry, h, m, c, seg=64):
    """Monte (base do tesouro): calota achatada, irregular."""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1.0)
    for v in list(bm.verts):
        if v.co.z < -0.02: bm.verts.remove(v)
    for v in bm.verts:
        z = max(v.co.z, 0.0)
        w = mnoise.noise(Vector((v.co.x * 2 + center[0], v.co.y * 2 + center[1], 0))) * 0.18
        v.co = Vector((v.co.x * rx * (1 + w), v.co.y * ry * (1 + w), (z ** 1.4) * h * (1 + w * 0.6)))
    ob = obj_from_bm(name, bm, m, c); ob.location = center
    return ob

# ---------- moedas 3D via Geometry Nodes ----------
def coin_mesh():
    if 'moeda' in bpy.data.objects: return bpy.data.objects['moeda']
    c = bpy.data.collections.get('_instancias') or coll('_instancias')
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.032, radius2=0.032, depth=0.005)
    ob = obj_from_bm('moeda', bm, gold_mat(), c)
    bv = ob.modifiers.new('bevel', 'BEVEL'); bv.width = 0.0012; bv.segments = 2
    # relevo da cara da moeda (anel + cara) feito no material de ouro via bump ja da reflexo variado
    c.hide_render = True; c.hide_viewport = True
    try: bpy.context.view_layer.layer_collection.children['_instancias'].exclude = True
    except Exception: pass
    return ob

def scatter_gn(name, inst_obj, density, scale=(0.85, 1.2), tilt=0.22, seed=0, mask_attr=None):
    """Grupo GN: distribui instancias na superficie com rotacao alinhada a normal + inclinacao aleatoria."""
    gname = f'GN_{name}'
    g = bpy.data.node_groups.new(gname, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n, l = g.nodes, g.links
    gi = n.new('NodeGroupInput'); go = n.new('NodeGroupOutput')
    dp = n.new('GeometryNodeDistributePointsOnFaces'); dp.distribute_method = 'POISSON'
    dp.inputs['Distance Min'].default_value = 0.05; dp.inputs['Density Max'].default_value = density
    dp.inputs['Seed'].default_value = seed
    l.new(gi.outputs[0], dp.inputs['Mesh'])
    oi = n.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = inst_obj; oi.transform_space = 'ORIGINAL'
    rv = n.new('FunctionNodeRandomValue'); rv.data_type = 'FLOAT_VECTOR'
    rv.inputs['Min'].default_value = (-tilt, -tilt, -math.pi); rv.inputs['Max'].default_value = (tilt, tilt, math.pi)
    rv.inputs['Seed'].default_value = seed + 11
    al = n.new('FunctionNodeAlignRotationToVector'); al.axis = 'Z'
    l.new(dp.outputs['Normal'], al.inputs['Vector'])
    rr = n.new('FunctionNodeRotateRotation'); rr.rotation_space = 'LOCAL'
    l.new(al.outputs['Rotation'], rr.inputs['Rotation'])
    er = n.new('FunctionNodeEulerToRotation'); l.new(rv.outputs[0], er.inputs['Euler'])
    l.new(er.outputs['Rotation'], rr.inputs['Rotate By'])
    rs = n.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'
    rs.inputs['Min'].default_value = scale[0]; rs.inputs['Max'].default_value = scale[1]; rs.inputs['Seed'].default_value = seed + 23
    ip = n.new('GeometryNodeInstanceOnPoints')
    l.new(dp.outputs['Points'], ip.inputs['Points']); l.new(oi.outputs['Geometry'], ip.inputs['Instance'])
    l.new(rr.outputs['Rotation'], ip.inputs['Rotation']); l.new(rs.outputs[0], ip.inputs['Scale'])
    jg = n.new('GeometryNodeJoinGeometry')
    l.new(gi.outputs[0], jg.inputs[0]); l.new(ip.outputs['Instances'], jg.inputs[0])
    l.new(jg.outputs[0], go.inputs[0])
    return g

def add_scatter(ob, inst, density, seed, tilt=0.22, scale=(0.85, 1.2)):
    g = scatter_gn(ob.name, inst, density, scale, tilt, seed)
    md = ob.modifiers.new('moedas', 'NODES'); md.node_group = g
    return md

# ---------- props ----------
def goblet(name, loc, c, s=1.0, rot=(0, 0, 0)):
    prof = [(0, 0), (0.05, 0), (0.052, 0.006), (0.012, 0.02), (0.01, 0.09), (0.018, 0.1), (0.05, 0.13), (0.058, 0.2), (0.055, 0.205), (0.05, 0.15), (0.0, 0.135)]
    prof = [(r * s, h * s) for r, h in prof]
    ob = lathe(name, prof, loc, gold_mat(), c, seg=32); ob.rotation_euler = rot; return ob

def crown(name, loc, c, r=0.11, rot=(0, 0, 0)):
    bm = bmesh.new(); seg = 48; h = 0.06; spikes = 8
    ring_lo, ring_hi, ring_lo_i, ring_hi_i = [], [], [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        t = (i % (seg // spikes)) / (seg // spikes); peak = h + 0.07 * max(0.0, 1 - abs(t - 0.5) * 4)
        ring_lo.append(bm.verts.new((r * math.cos(a), r * math.sin(a), 0)))
        ring_hi.append(bm.verts.new((r * math.cos(a), r * math.sin(a), peak)))
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((ring_lo[i], ring_lo[j], ring_hi[j], ring_hi[i]))
    ob = obj_from_bm(name, bm, gold_mat(), c); ob.location = loc; ob.rotation_euler = rot
    so = ob.modifiers.new('esp', 'SOLIDIFY'); so.thickness = 0.008
    # gemas
    for k in range(spikes):
        a = 2 * math.pi * (k + 0.5) / spikes
        g = uvsphere(f'{name}_gema{k}', 0.012, (0, 0, 0), gem_mat(['#C0102A', '#1E5BD8', '#15A050'][k % 3]), c, seg=12, rings=8)
        g.parent = ob; g.location = (r * 1.02 * math.cos(a), r * 1.02 * math.sin(a), 0.03)
    return ob

def gem_mat(hexc):
    name = 'gema_' + hexc
    if name in MT: return MT[name]
    m, n, l, b = _nm(name)
    _set(b, 'Base Color', hexcol(hexc)); _set(b, 'Roughness', 0.0); _set(b, 'Transmission Weight', 0.6); _set(b, 'IOR', 1.77)
    _set(b, 'Coat Weight', 1.0); _set(b, 'Emission Color', hexcol(hexc)); _set(b, 'Emission Strength', 0.4)
    m.diffuse_color = hexcol(hexc); MT[name] = m; return m

def sword(name, loc, c, rot=(0, 0, 0), L=1.0):
    st = metal_mat('aco_espada', '#B8BCC2', rough=0.18, bump=0.15)
    root = bpy.data.objects.new(name, None); c.objects.link(root); root.location = loc; root.rotation_euler = rot
    bm = bmesh.new(); hw, th = 0.035, 0.006
    pts = [(-hw, 0), (hw, 0), (hw * 0.8, 0.85 * L), (0, L), (-hw * 0.8, 0.85 * L)]
    top = [bm.verts.new((x, th, z)) for x, z in pts]; bot = [bm.verts.new((x, -th, z)) for x, z in pts]
    mid = [bm.verts.new((0, 0, z * 1.0)) for _, z in pts]
    bm.faces.new(top); bm.faces.new(bot[::-1])
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((top[i], top[j], bot[j], bot[i]))
    for v in mid: bm.verts.remove(v)
    bl = obj_from_bm(name + '_lamina', bm, st, c, smooth=False); bl.parent = root
    gd = box(name + '_guarda', (0.24, 0.04, 0.03), (0, 0, -0.015), metal_mat('latao', '#B08A3E', 0.25), c, bevel=0.006); gd.parent = root
    gp = cyl(name + '_cabo', 0.018, 0.18, (0, 0, -0.12), leather_mat('couro_cabo', '#3A2216'), c, seg=16); gp.parent = root
    pm = uvsphere(name + '_pomo', 0.03, (0, 0, -0.22), gold_mat(), c, seg=16, rings=8); pm.parent = root
    return root

def shield(name, loc, c, r=0.42, rot=(0, 0, 0)):
    prof = [(0, 0.06), (0.08, 0.058), (r * 0.6, 0.035), (r, 0.0), (r, -0.02), (0, -0.01)]
    ob = lathe(name, prof, loc, rust_iron_mat(), c, seg=48); ob.rotation_euler = rot
    boss = uvsphere(name + '_umbo', 0.08, (0, 0, 0.05), metal_mat('ferro_polido', '#8C8E92', 0.2), c, scale=(1, 1, 0.6), seg=24, rings=12)
    boss.parent = ob
    return ob

def helmet(name, loc, c, rot=(0, 0, 0)):
    prof = [(0, 0.24), (0.06, 0.235), (0.12, 0.2), (0.15, 0.14), (0.16, 0.05), (0.165, 0.0), (0.17, -0.005)]
    ob = lathe(name, prof, loc, rust_iron_mat(), c, seg=40); ob.rotation_euler = rot
    so = ob.modifiers.new('esp', 'SOLIDIFY'); so.thickness = 0.008
    return ob

def chest(name, loc, c, rot=(0, 0, 0)):
    root = bpy.data.objects.new(name, None); c.objects.link(root); root.location = loc; root.rotation_euler = rot
    b0 = box(name + '_caixa', (0.8, 0.5, 0.42), (0, 0, 0.21), wood_mat(), c, bevel=0.01); b0.parent = root
    lid = cyl(name + '_tampa', 0.25, 0.8, (0, -0.05, 0.42), wood_mat(), c, seg=24, rot=(0, math.pi / 2, 0)); lid.parent = root
    lid.scale = (1, 1, 1); lid.rotation_euler = (math.radians(-35), math.pi / 2, 0)
    for k, x in enumerate((-0.3, 0.0, 0.3)):
        bd = box(f'{name}_faixa{k}', (0.05, 0.52, 0.44), (x, 0, 0.21), rust_iron_mat(), c, bevel=0.004); bd.parent = root
    # ouro transbordando do bau
    g = mound(name + '_ouro', (0, 0, 0.36), 0.36, 0.22, 0.14, gold_mat(), c, seg=32); g.parent = root
    return root, g

def skull(name, loc, c, s=1.0, rot=(0, 0, 0)):
    """Cranio estilizado (parcialmente enterrado no ouro): calota + face + mandibula, orbitas fundas."""
    root = bpy.data.objects.new(name, None); c.objects.link(root); root.location = loc; root.rotation_euler = rot; root.scale = (s, s, s)
    bm_ = bone_mat()
    cr = uvsphere(name + '_cranio', 0.1, (0, 0.02, 0.1), bm_, c, scale=(0.9, 1.1, 0.95), seg=32, rings=16); cr.parent = root
    fc = uvsphere(name + '_face', 0.07, (0, -0.06, 0.05), bm_, c, scale=(1.0, 0.8, 1.0), seg=24, rings=12); fc.parent = root
    jw = uvsphere(name + '_mand', 0.055, (0, -0.07, -0.01), bm_, c, scale=(1.0, 0.85, 0.5), seg=24, rings=12); jw.parent = root
    dark = emit_mat('orbita', '#000000', 0.0) if False else _dark_mat()
    for sx in (-1, 1):
        e = uvsphere(f'{name}_orb{sx}', 0.028, (0.035 * sx, -0.115, 0.075), dark, c, scale=(1, 0.6, 1.1), seg=16, rings=8); e.parent = root
    ns = uvsphere(name + '_nariz', 0.014, (0, -0.125, 0.035), dark, c, scale=(0.8, 0.5, 1.3), seg=12, rings=6); ns.parent = root
    for k in range(6):
        t = box(f'{name}_dente{k}', (0.012, 0.01, 0.016), (-0.03 + 0.012 * k, -0.118, 0.012), bm_, c); t.parent = root
    return root

def _dark_mat():
    if 'cavidade' in MT: return MT['cavidade']
    m, n, l, b = _nm('cavidade'); _set(b, 'Base Color', hexcol('#060404')); _set(b, 'Roughness', 1.0)
    MT['cavidade'] = m; return m

def bone(name, loc, c, L=0.5, r=0.025, rot=(0, 0, 0)):
    root = bpy.data.objects.new(name, None); c.objects.link(root); root.location = loc; root.rotation_euler = rot
    sh = cyl(name + '_haste', r, L, (0, 0, 0), bone_mat(), c, seg=16); sh.parent = root
    for sz in (-1, 1):
        for sx in (-1, 1):
            k = uvsphere(f'{name}_n{sz}{sx}', r * 1.35, (r * 0.8 * sx, 0, sz * L / 2), bone_mat(), c, seg=12, rings=8); k.parent = root
    return root

def chain(name, pts, c, link_r=0.05, thick=0.012):
    """Corrente de elos de verdade ao longo de uma curva (array + curve)."""
    cu = bpy.data.curves.new(name + '_curva', 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for p, co in zip(sp.bezier_points, pts):
        p.co = co; p.handle_left_type = p.handle_right_type = 'AUTO'
    cob = bpy.data.objects.new(name + '_curva', cu); c.objects.link(cob); cob.hide_render = True
    bm = bmesh.new(); bmesh.ops.create_circle(bm, segments=1, radius=1) if False else None
    me_link = _link_mesh(link_r, thick)
    lk = bpy.data.objects.new(name, me_link); c.objects.link(lk)
    ar = lk.modifiers.new('array', 'ARRAY'); ar.fit_type = 'FIT_CURVE'; ar.curve = cob
    ar.use_relative_offset = True; ar.relative_offset_displace = (0, 0, 0); ar.relative_offset_displace[0] = 0.0
    ar.use_constant_offset = True; ar.constant_offset_displace = (link_r * 2.6, 0, 0); ar.use_relative_offset = False
    cm = lk.modifiers.new('curva', 'CURVE'); cm.object = cob; cm.deform_axis = 'POS_X'
    return lk

def _link_mesh(r, t):
    """2 elos ovais perpendiculares (um par) — array repete o par."""
    if f'elo_{r}' in bpy.data.meshes: return bpy.data.meshes[f'elo_{r}']
    bm = bmesh.new()
    def torus(ox, rotx):
        segs, ts = 20, 8
        rings = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            cx, cy = math.cos(a) * r * 1.4, math.sin(a) * r * 0.8
            ring = []
            for j in range(ts):
                b = 2 * math.pi * j / ts
                nx, ny = math.cos(a), math.sin(a)
                p = Vector((cx + nx * math.cos(b) * t, cy + ny * math.cos(b) * t, math.sin(b) * t))
                if rotx: p = Vector((p.x, -p.z, p.y))
                ring.append(bm.verts.new((p.x + ox, p.y, p.z)))
            rings.append(ring)
        for i in range(segs):
            for j in range(ts):
                bm.faces.new((rings[i][j], rings[(i + 1) % segs][j], rings[(i + 1) % segs][(j + 1) % ts], rings[i][(j + 1) % ts]))
    torus(0.0, False); torus(r * 1.3, True)
    me = bpy.data.meshes.new(f'elo_{r}'); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(rust_iron_mat())
    return me

def brazier(name, loc, c):
    root = bpy.data.objects.new(name, None); c.objects.link(root); root.location = loc
    prof = [(0, 0.0), (0.14, 0.0), (0.12, 0.05), (0.05, 0.12), (0.045, 0.5), (0.08, 0.55), (0.3, 0.68), (0.34, 0.78), (0.31, 0.8), (0.0, 0.7)]
    bw = lathe(name + '_bacia', prof, (0, 0, 0), rust_iron_mat(), c, seg=40); bw.parent = root
    coal = uvsphere(name + '_brasa', 0.28, (0, 0, 0.75), emit_mat('carvao_brasa', '#FF4A0A', 6.0), c, scale=(1, 1, 0.25)); coal.parent = root
    displace(coal, 0.05, 0.05, name='d')
    for k in range(3):
        fl = uvsphere(f'{name}_chama{k}', 0.16, (0.05 * math.cos(k * 2.1), 0.05 * math.sin(k * 2.1), 0.95 + 0.05 * k), fire_mat(), c,
                      scale=(1, 1, 2.6 - 0.4 * k), seg=24, rings=12)
        fl.parent = root
        dd = displace(fl, 0.07, 0.12, name='d')
    lt = bpy.data.lights.new(name + '_luz', 'POINT'); lt.energy = 450; lt.color = (1.0, 0.5, 0.18); lt.shadow_soft_size = 0.25
    lo = bpy.data.objects.new(name + '_luz', lt); c.objects.link(lo); lo.parent = root; lo.location = (0, 0, 1.15)
    flicker(lt, 450, 0.25, seed=hash(name) % 1000)
    return root

def flicker(light_data, base, amp, seed=0):
    light_data.energy = base
    light_data.keyframe_insert('energy', frame=1)
    ad = light_data.animation_data
    for fc in _fcurves(ad.action):
        if fc.data_path == 'energy':
            md = fc.modifiers.new('NOISE'); md.scale = 4.0; md.strength = base * amp; md.phase = seed; md.depth = 1

def lava_ribbon(name, pts, width, c):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for p, co in zip(sp.bezier_points, pts):
        p.co = co; p.handle_left_type = p.handle_right_type = 'AUTO'
    cu.extrude = 0.0; cu.bevel_depth = 0.0
    prof = bpy.data.curves.new(name + '_perfil', 'CURVE'); ps = prof.splines.new('POLY'); ps.points.add(1)
    ps.points[0].co = (-width / 2, 0, 0, 1); ps.points[1].co = (width / 2, 0, 0, 1)
    po = bpy.data.objects.new(name + '_perfil', prof); c.objects.link(po); po.hide_render = True; po.hide_viewport = True
    cu.bevel_mode = 'OBJECT'; cu.bevel_object = po; cu.use_fill_caps = False
    cu.resolution_u = 24
    ob = bpy.data.objects.new(name, cu); c.objects.link(ob); cu.materials.append(lava_mat())
    try: cu.use_auto_texspace = True
    except Exception: pass
    return ob

def banner(name, loc, c, w=0.9, h=2.4, hexc='#5C1412', rot=(0, 0, 0)):
    bm = bmesh.new(); nx, nz = 12, 24; vs = []
    for j in range(nz + 1):
        row = []
        for i in range(nx + 1):
            x = (i / nx - 0.5) * w; z = -j / nz * h
            if j == nz: z -= R.uniform(0, 0.35) * h * 0.4  # barra rasgada
            y = 0.05 * math.sin(x * 7 + z * 2) * (j / nz)
            row.append(bm.verts.new((x, y, z)))
        vs.append(row)
    for j in range(nz):
        for i in range(nx): bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    ob = obj_from_bm(name, bm, fabric_mat('estandarte_' + hexc, hexc, rough=0.9, sheen=0.4, weave=180), c)
    ob.location = loc; ob.rotation_euler = rot
    so = ob.modifiers.new('esp', 'SOLIDIFY'); so.thickness = 0.01
    return ob

# ================= MONTAGEM =================
def build(out_blend=None):
    sc = bpy.context.scene
    sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = 150
    root = coll('CENARIO_covil')
    cG = coll('covil_geo', root); cO = coll('covil_ouro', root); cP = coll('covil_props', root)
    cL = coll('covil_luzes', root); cF = coll('covil_fx', root)

    # --- chao, caverna, fundo ---
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=300, size=1.0)
    fl = bpy.context.active_object; fl.name = 'chao'; fl.data.transform(Matrix.Diagonal((11, 32, 1, 1))); fl.location = (0, 11.5, 0)
    for cc in fl.users_collection: cc.objects.unlink(fl)
    cG.objects.link(fl); bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    fl.data.materials.append(floor_mat())
    fl.data.polygons.foreach_set('use_smooth', [True] * len(fl.data.polygons))
    d = displace(fl, 0.06, 0.6, depth=2, name='ondul')

    tunnel('caverna', rock_mat(), cG)
    bw = box('parede_fundo', (14, 1.0, 14), (0, 26.5, 6.5), rock_mat(), cG)
    displace(bw, 1.2, 1.2, depth=5, subdiv=5, name='d')
    # ceu visto pela fenda (frio)
    sky = box('ceu_fenda', (30.0, 30.0, 0.1), (0, 8.0, 24.0), emit_mat('ceu_frio', '#B8D4FF', 1.2), cG)

    # --- altar em degraus ao fundo (centro) ---
    stp = stone_mat('pedra_altar', '#4E4740')
    for k, (w, dpt) in enumerate(((6.0, 3.0), (4.6, 2.4), (3.4, 1.8))):
        s = box(f'degrau{k}', (w, dpt, 0.38), (0, 13.6 + k * 0.45, 0.19 + k * 0.38), stp, cG, bevel=0.03)
        displace(s, 0.03, 0.1, subdiv=3, name='d')
    alt = box('altar', (1.6, 1.0, 0.9), (0, 15.0, 1.14 + 0.45), stp, cG, bevel=0.03)

    # --- colunas (enquadradas: meia-largura visivel ~ 0.5 x distancia ate a camera em y=-2.4) ---
    col_m = stone_mat('pedra_coluna', '#5A524B')
    for nm_, x, y, rr, hh in (('coluna_esq', -2.1, 7.0, 0.62, 13.0), ('coluna_dir', 2.7, 9.5, 0.6, 13.0),
                              ('coluna_fundo_esq', -1.6, 15.2, 0.42, 7.0), ('coluna_fundo_dir', 1.9, 15.6, 0.42, 7.0)):
        z0, kk = 0.9, 0
        while z0 < hh - 0.5:
            dh = min(R.uniform(0.7, 1.0), hh - 0.5 - z0)
            dr = rr * R.uniform(0.94, 1.03)
            dm = cyl(f'{nm_}_tambor{kk}', dr, dh - 0.03, (x + R.uniform(-0.03, 0.03), y + R.uniform(-0.03, 0.03), z0 + dh / 2), col_m, cG, seg=40,
                     rot=(R.uniform(-0.015, 0.015), R.uniform(-0.015, 0.015), R.uniform(0, 6)))
            bv = dm.modifiers.new('bevel', 'BEVEL'); bv.width = 0.035; bv.segments = 3; bv.limit_method = 'ANGLE'
            displace(dm, 0.05, 0.12, subdiv=2, name='d')
            z0 += dh; kk += 1
        for zz in (0.25, hh - 0.25):
            box(f'{nm_}_cap{zz:.0f}', (rr * 2.6, rr * 2.6, 0.5), (x, y, zz), col_m, cG, bevel=0.05)
        if hh > 8:
            box(f'{nm_}_base', (rr * 3.0, rr * 3.0, 0.9), (x, y, 0.45), col_m, cG, bevel=0.06)
        sx = 1 if x > 0 else -1
        chain(f'corrente_{nm_}', [(x - rr * sx, y - rr * 1.1, hh * 0.6), (x + rr * 0.3 * sx, y - rr * 1.15, hh * 0.45),
                                  (x - rr * 0.8 * sx, y - rr * 1.1, hh * 0.3), (x + rr * 1.1 * sx, y - rr * 0.6, hh * 0.12)], cP,
              0.07 if hh > 8 else 0.05, 0.016 if hh > 8 else 0.012)
    # pedregulhos ao longo das paredes (quebram a parede lisa e enquadram)
    for k, (x, y, r_) in enumerate(((-3.4, 1.5, 1.3), (-3.8, 4.5, 1.6), (3.5, 2.5, 1.2), (3.9, 6.5, 1.8), (-4.0, 10.5, 1.5),
                                     (3.8, 12.5, 1.6), (-3.2, 17.0, 1.4), (3.3, 18.5, 1.4))):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r_)
        bo = obj_from_bm(f'pedregulho{k}', bm, rock_mat('rocha_seca', veins=True, wet=-1.5), cG); bo.location = (x, y, r_ * 0.35)
        bo.scale = (1.0, 1.3, 0.9); displace(bo, r_ * 0.7, r_ * 0.9, depth=3, name='d'); vor_displace(bo, r_ * 0.6, r_ * 0.35); displace(bo, r_ * 0.25, r_ * 0.3, depth=5, name='m'); displace(bo, r_ * 0.08, r_ * 0.1, depth=4, name='e')
    # --- lava: cascata descendo os degraus pela direita e rio no fundo ---
    lava_ribbon('lava_cascata', [(1.3, 25.5, 4.5), (1.2, 20.0, 2.2), (1.15, 16.5, 1.6), (1.1, 15.2, 1.15), (1.1, 14.4, 0.42),
                                 (1.0, 13.0, 0.05), (0.75, 11.6, 0.03), (0.6, 10.9, 0.03)], 0.8, cF)
    lava_ribbon('lava_rio_esq', [(-4.5, 24.0, 0.05), (-3.0, 20.0, 0.05), (-2.4, 17.0, 0.05), (-3.3, 14.5, 0.05)], 0.7, cF)
    pool = cyl('lava_poca', 0.9, 0.04, (0.55, 10.5, 0.02), lava_mat(), cF, seg=48); pool.scale = (1.0, 0.55, 1)

    # --- ouro ---
    coin = coin_mesh()
    gm = gold_mat()
    piles = [('ouro_esq', (-2.3, 4.6, 0), 1.9, 1.7, 1.15, 1000),
             ('ouro_dir', (2.2, 5.4, 0), 1.8, 1.7, 0.95, 1000),
             ('ouro_fundo_esq', (-1.9, 10.5, 0), 1.4, 1.2, 0.75, 1000),
             ('ouro_fundo_dir', (1.6, 11.6, 0), 1.2, 1.0, 0.55, 1000),
             ('ouro_frente_esq', (-1.25, 0.5, 0), 0.7, 0.55, 0.2, 1000),
             ('ouro_frente_dir', (1.25, 0.8, 0), 0.75, 0.6, 0.24, 1000)]
    for k, (nm_, c3, rx, ry, h, dens) in enumerate(piles):
        mo = mound(nm_, c3, rx, ry, h, base_ouro_mat(), cO)
        displace(mo, h * 0.22, max(rx * 0.35, 0.15), depth=3, subdiv=1, name='d')
        add_scatter(mo, coin, dens, seed=k * 3)
    # moedas soltas pelo chao (faixa central, mais nas bordas dos montes)
    sp = bpy.data.meshes.new('moedas_soltas_base')
    bm = bmesh.new()
    for _ in range(70):
        x = R.uniform(-3.2, 3.2); y = R.uniform(-0.5, 11)
        if abs(x) < 0.7 and y < 4: continue
        r_ = R.uniform(0.15, 0.4)
        ring = [bm.verts.new((x + r_ * math.cos(a), y + r_ * math.sin(a), 0.006)) for a in [2 * math.pi * i / 8 for i in range(8)]]
        bm.faces.new(ring)
    bm.to_mesh(sp); bm.free()
    so = bpy.data.objects.new('moedas_soltas', sp); cO.objects.link(so)
    sp.materials.append(_invisible_mat())
    add_scatter(so, coin, 120, seed=99, tilt=0.25)

    # --- props ---
    ch, _ = chest('bau', (-2.3, 3.6, 0.35), cP, rot=(0, 0, math.radians(25)))
    for k, (p, r) in enumerate((((-1.3, 0.25, 0.12), (0.3, 0.2, 0.5)), ((1.75, 1.0, 0.18), (0, 0, 0.2)), ((-2.0, 5.0, 0.95), (0, 0.4, 0)),
                                  ((2.0, 4.6, 0.7), (0.5, 0, 1)), ((0.9, 7.0, 0.0), (math.pi / 2, 0, 0.8)), ((-1.1, 9.6, 0.55), (0, 0, 0)))):
        goblet(f'calice{k}', p, cP, s=1.2, rot=r)
    crown('coroa0', (1.2, 0.75, 0.2), cP, rot=(0.25, 0.1, 0))
    crown('coroa1', (-2.3, 6.3, 1.05), cP, r=0.13, rot=(0.3, 0, 0.5))
    sword('espada0', (-3.1, 6.6, 0.9), cP, rot=(math.radians(-12), math.radians(18), 0), L=1.1)
    sword('espada1', (2.9, 5.6, 0.6), cP, rot=(math.radians(15), math.radians(-25), 0.5), L=1.0)
    sword('espada2', (-1.4, 3.2, 0.02), cP, rot=(math.radians(90), 0, math.radians(70)), L=1.0)
    shield('escudo0', (2.2, 3.9, 0.35), cP, rot=(math.radians(-60), math.radians(10), 0.3))
    shield('escudo1', (-2.0, 3.8, 0.4), cP, r=0.36, rot=(math.radians(-70), math.radians(-15), -0.4))
    helmet('elmo0', (-1.9, 4.3, 0.12), cP, rot=(0.3, 0.2, 0))
    helmet('elmo1', (2.0, 7.6, 0.1), cP, rot=(-0.4, 0, 1))
    skull('cranio0', (2.4, 5.0, 0.82), cP, s=2.2, rot=(0.2, 0, math.radians(-30)))
    skull('cranio1', (-1.5, 4.6, 0.25), cP, s=1.4, rot=(0, 0.2, math.radians(20)))
    skull('cranio2', (-2.0, 9.8, 0.6), cP, s=1.8, rot=(0.1, 0, math.radians(15)))
    for k in range(7):
        bone(f'osso{k}', (R.uniform(-2.6, 2.6), R.uniform(2.0, 9.0), 0.04), cP, L=R.uniform(0.35, 0.7),
             rot=(math.pi / 2, 0, R.uniform(0, math.pi)))
    brazier('braseiro_esq', (-1.5, 13.4, 0.38), cP)
    brazier('braseiro_dir', (2.1, 13.5, 0.38), cP)
    banner('estandarte_esq', (-2.7, 12.0, 7.0), cP, rot=(0, 0, 0))
    banner('estandarte_fundo', (0.0, 16.0, 4.5), cP, w=1.2, h=2.0, hexc='#3A1A0E')

    # --- luzes ---
    # feixe frio da fenda (atravessa a fumaca): spot alto apontando p/ centro-esquerda do corredor
    sd = bpy.data.lights.new('feixe_fenda', 'SPOT'); sd.energy = 60000; sd.color = (0.72, 0.84, 1.0)
    sd.spot_size = math.radians(28); sd.spot_blend = 0.35; sd.shadow_soft_size = 0.6
    so_ = bpy.data.objects.new('feixe_fenda', sd); cL.objects.link(so_); so_.location = (0.3, 8.5, 15.5)
    so_.rotation_euler = (Vector((-0.6, 4.2, 0)) - so_.location).to_track_quat('-Z', 'Y').to_euler()
    # luz da lava (area alaranjada rente ao chao, segue a cascata e o rio)
    for k, (p, e, s) in enumerate((((0.6, 11.0, 1.3), 700, 1.0), ((2.2, 14.2, 2.4), 500, 1.0), ((0.55, 10.2, 0.9), 500, 1.0),
                                    ((-3.0, 18.0, 0.6), 1000, 2.5), ((1.4, 22.0, 3.0), 1500, 3.0))):
        ld = bpy.data.lights.new(f'luz_lava{k}', 'POINT'); ld.energy = e; ld.color = (1.0, 0.36, 0.08); ld.shadow_soft_size = s
        lo = bpy.data.objects.new(f'luz_lava{k}', ld); cL.objects.link(lo); lo.location = p
        flicker(ld, e, 0.12, seed=k * 7)
    # veios das paredes: luz vermelha baixa de cada lado
    for sx in (-1, 1):
        ld = bpy.data.lights.new(f'luz_veios{sx}', 'AREA'); ld.energy = 160; ld.color = (1.0, 0.3, 0.07); ld.size = 6; ld.shape = 'RECTANGLE'; ld.size_y = 3
        lo = bpy.data.objects.new(f'luz_veios{sx}', ld); cL.objects.link(lo); lo.location = (sx * 3.6, 7.0, 4.0)
        lo.rotation_euler = (Vector((sx * 5.5, 7.0, 4.0)) - lo.location).to_track_quat('-Z', 'Y').to_euler()
    # preenchimento quente fraco por tras da camera (manter legivel, regra L*>=35)
    fd = bpy.data.lights.new('preench', 'AREA'); fd.energy = 140; fd.size = 5; fd.color = (1.0, 0.62, 0.38)
    fo = bpy.data.objects.new('preench', fd); cL.objects.link(fo); fo.location = (0, -5.0, 3.0)
    fo.rotation_euler = (Vector((0, 4, 0.5)) - fo.location).to_track_quat('-Z', 'Y').to_euler()
    # contraluz fria fraca vinda do fundo (recorta o heroi contra a fumaca)
    rd = bpy.data.lights.new('recorte_frio', 'AREA'); rd.energy = 500; rd.size = 3; rd.color = (0.6, 0.75, 1.0)
    ro = bpy.data.objects.new('recorte_frio', rd); cL.objects.link(ro); ro.location = (0.5, 6.0, 4.5)
    ro.rotation_euler = (Vector((0, 1.5, 1.0)) - ro.location).to_track_quat('-Z', 'Y').to_euler()

    # brilho quente do fundo (lava + braseiros acendendo a fumaca, como na ref)
    gd = bpy.data.lights.new('brilho_fundo', 'AREA'); gd.energy = 2500; gd.size = 6; gd.color = (1.0, 0.38, 0.1)
    go = bpy.data.objects.new('brilho_fundo', gd); cL.objects.link(go); go.location = (0.5, 19.0, 2.0)
    go.rotation_euler = (Vector((0, 10, 2.5)) - go.location).to_track_quat('-Z', 'Y').to_euler()
    flicker(gd, 2500, 0.08, seed=5)
    # --- haze / fumaca ---
    hz = box('haze', (11.5, 31, 15), (0, 11.5, 7.4), haze_mat(), cF)
    hz.display_type = 'BOUNDS'
    # --- brasas flutuando (particulas) ---
    embers(cF)

    # --- mundo, camera, marca do heroi ---
    w = bpy.data.worlds.new('mundo_covil'); sc.world = w
    try: w.use_nodes = True
    except Exception: pass
    bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = hexcol('#0B0807'); bg.inputs[1].default_value = 0.4
    mk = bpy.data.objects.new('MARCA_heroi', None); root.objects.link(mk); mk.location = (-0.45, 1.6, 0); mk.empty_display_size = 0.4
    mk.empty_display_type = 'SINGLE_ARROW'
    cd = bpy.data.cameras.new('cam_covil'); cd.lens = 20; cd.sensor_fit = 'AUTO'; cd.sensor_width = 36
    cd.dof.use_dof = True; cd.dof.focus_object = mk; cd.dof.aperture_fstop = 4.0
    cam = bpy.data.objects.new('cam_covil', cd); root.objects.link(cam); sc.camera = cam
    cam.location = (0.0, -2.4, 1.15)
    cam.rotation_euler = (math.radians(101), 0, 0)

    # --- render ---
    r = sc.render; r.resolution_x = 1080; r.resolution_y = 1920; r.resolution_percentage = 100
    try: r.engine = 'BLENDER_EEVEE'
    except Exception: r.engine = 'BLENDER_EEVEE_NEXT'
    ee = sc.eevee
    for a, v in (('use_raytracing', True), ('taa_render_samples', 64), ('use_shadows', True), ('volumetric_tile_size', '4'),
                 ('volumetric_samples', 96), ('volumetric_end', 40.0), ('use_volumetric_shadows', True), ('volumetric_shadow_samples', 32),
                 ('use_bloom', True), ('use_fast_gi', True)):
        try: setattr(ee, a, v)
        except Exception: pass
    try:
        ee.ray_tracing_options.resolution_scale = '1'; ee.ray_tracing_method = 'SCREEN'
    except Exception: pass
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    sc.view_settings.exposure = 0.0
    r.image_settings.media_type = 'IMAGE'; r.image_settings.file_format = 'PNG'
    # Cycles pronto para comparacao
    try:
        sc.cycles.samples = 256; sc.cycles.use_denoising = True; sc.cycles.device = 'GPU'
        sc.cycles.volume_step_rate = 4.0; sc.cycles.max_bounces = 8
    except Exception: pass
    if out_blend: bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    return {'objs': len(bpy.data.objects)}

def _invisible_mat():
    if 'invisivel' in MT: return MT['invisivel']
    m = bpy.data.materials.new('invisivel')
    try: m.use_nodes = True
    except Exception: pass
    n, l = m.node_tree.nodes, m.node_tree.links
    for x in list(n):
        if x.type != 'OUTPUT_MATERIAL': n.remove(x)
    tr = n.new('ShaderNodeBsdfTransparent'); l.new(tr.outputs[0], n.get('Material Output').inputs['Surface'])
    for attr, v in (('surface_render_method', 'DITHERED'),):
        try: setattr(m, attr, v)
        except Exception: pass
    MT['invisivel'] = m; return m

def embers(c):
    """Brasas: particulas emissivas que sobem devagar com turbulencia (gravidade negativa leve + browniano)."""
    em = box('emissor_brasas', (8, 16, 0.1), (0, 10, 0.3), _invisible_mat(), c)
    em.hide_render = False
    inst_c = bpy.data.collections.get('_instancias') or coll('_instancias')
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.012)
    e = obj_from_bm('brasa', bm, emit_mat('brasa_emit', '#FF7A1E', 60.0), inst_c)
    ps_mod = em.modifiers.new('brasas', 'PARTICLE_SYSTEM'); ps = ps_mod.particle_system; st = ps.settings
    st.count = 900; st.frame_start = -200; st.frame_end = 150; st.lifetime = 160; st.lifetime_random = 0.5
    st.emit_from = 'FACE'; st.normal_factor = 0.4; st.factor_random = 0.3
    st.effector_weights.gravity = -0.04; st.brownian_factor = 0.25; st.drag_factor = 0.1
    st.render_type = 'OBJECT'; st.instance_object = e; st.particle_size = 1.0; st.size_random = 0.7
    st.use_rotations = False
    em.show_instancer_for_render = False; em.show_instancer_for_viewport = False
    ps.seed = 3
    return em

# ================= STILL COM O HEROI =================
def com_heroi(expr='determinado', frame=60):
    """Append do HEROI (base + figurino + acessorios) na MARCA_heroi, virado para a camera (Locked Track)."""
    import heroi_anim as HA; importlib.reload(HA)
    with bpy.data.libraries.load(r'D:\medieval\biblioteca\personagens\heroi\heroi_master.blend', link=False) as (src, dst):
        dst.collections = ['HEROI']
    h = dst.collections[0]; bpy.context.scene.collection.children.link(h)
    rig = bpy.data.objects['HEROI_rig']; mk = bpy.data.objects['MARCA_heroi']; cam = bpy.data.objects['cam_covil']
    rig.location = mk.location
    lt = rig.constraints.new('LOCKED_TRACK'); lt.target = cam; lt.track_axis = 'TRACK_NEGATIVE_Y'; lt.lock_axis = 'LOCK_Z'
    HA.set_expressao(expr, frame - 20, dur=6)
    bpy.context.scene.frame_set(frame)
    return rig
