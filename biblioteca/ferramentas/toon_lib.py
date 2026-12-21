# toon_lib.py — materiais toon v2 do canal (estilo "frame C"), base da biblioteca de cenarios.
#  - Grupo global TOON_GLOBAL: um lugar so para trocar dia / tarde / noite (nevoa, exposicao, tintas de sombra/luz,
#    quanto a cor da luz tinge a cena, janelas acesas). luz_modo() em build_cidade.py mexe so aqui + luzes.
#  - toon(): albedo (fixo, sorteado por objeto ou com padrao: pedra, paralelepipedo, telha, madeira, palha, reboco,
#    listras, grama) x degraus de luz (3) x cor da luz (lanternas laranja / lua azul) + nevoa por distancia. Saida = emissao.
#  - Builder: junta varias primitivas num unico objeto com varios materiais (menos objetos, instancia barata).
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler, noise


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexcol(h):
    h = h.lstrip('#'); return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


def coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    p = parent or bpy.context.scene.collection
    if c.name not in [x.name for x in p.children]:
        p.children.link(c)
    return c


def new_mat(name):
    m = bpy.data.materials.get(name)
    if m: bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    return m, m.node_tree.nodes, m.node_tree.links


# ------------------------------------------------------------------ GRUPO GLOBAL
GLOBAL_DEF = {  # nome: (tipo, valor do dia)
    'Haze': ('RGB', '#CFE4F6'), 'HazeMul': ('VALUE', 1.0), 'Exposure': ('VALUE', 1.0), 'Mult': ('VALUE', 1.0),
    'TintAmt': ('VALUE', 0.35), 'SombraTint': ('RGB', '#AEB0CC'), 'LuzTint': ('RGB', '#FFF8EC'), 'Noite': ('VALUE', 0.0),
}


def toon_global():
    g = bpy.data.node_groups.get('TOON_GLOBAL')
    if g: return g
    g = bpy.data.node_groups.new('TOON_GLOBAL', 'ShaderNodeTree')
    go = g.nodes.new('NodeGroupOutput')
    for k, (t, v) in GLOBAL_DEF.items():
        g.interface.new_socket(k, in_out='OUTPUT', socket_type='NodeSocketColor' if t == 'RGB' else 'NodeSocketFloat')
        nd = g.nodes.new('ShaderNodeRGB' if t == 'RGB' else 'ShaderNodeValue'); nd.name = nd.label = k
        nd.outputs[0].default_value = hexcol(v) if t == 'RGB' else v
        g.links.new(nd.outputs[0], go.inputs[k])
    return g


def set_global(**kw):
    g = toon_global()
    for k, v in kw.items():
        nd = g.nodes[k]
        nd.outputs[0].default_value = (hexcol(v) if isinstance(v, str) else v) if GLOBAL_DEF[k][0] == 'RGB' else v


# ------------------------------------------------------------------ TOON
class _N:
    """atalho para criar nos e ligar"""
    def __init__(s, m): s.n, s.l = m.node_tree.nodes, m.node_tree.links
    def __call__(s, t, **inp):
        nd = s.n.new(t)
        for k, v in inp.items(): s.set(nd, k, v)
        return nd
    def set(s, nd, k, v):
        sock = nd.inputs[k] if isinstance(k, int) else nd.inputs.get(k) or nd.inputs[k]
        if hasattr(v, 'is_output'): s.l.new(v, sock)
        else:
            if isinstance(v, tuple) and hasattr(sock.default_value, '__len__') and len(sock.default_value) != len(v):
                v = (tuple(v) + (1.0,))[:len(sock.default_value)]
            sock.default_value = v
    def math(s, op, a, b=None, clamp=False):
        nd = s.n.new('ShaderNodeMath'); nd.operation = op; nd.use_clamp = clamp
        s.set(nd, 0, a)
        if b is not None: s.set(nd, 1, b)
        return nd.outputs[0]
    def vmath(s, op, a, b=None):
        nd = s.n.new('ShaderNodeVectorMath'); nd.operation = op; s.set(nd, 0, a)
        if b is not None: s.set(nd, 1 if op != 'SCALE' else 'Scale', b)
        return nd.outputs[0]
    def mix(s, f, a, b):
        nd = s.n.new('ShaderNodeMix'); nd.data_type = 'RGBA'; s.set(nd, 0, f); s.set(nd, 6, a); s.set(nd, 7, b); return nd.outputs[2]
    def maprange(s, v, a, b, c, d, clamp=True):
        nd = s.n.new('ShaderNodeMapRange'); nd.clamp = clamp; s.set(nd, 0, v)
        for i, x in zip((1, 2, 3, 4), (a, b, c, d)): s.set(nd, i, x)
        return nd.outputs[0]
    def ramp(s, v, stops, const=True):
        nd = s.n.new('ShaderNodeValToRGB'); cr = nd.color_ramp; cr.interpolation = 'CONSTANT' if const else 'LINEAR'
        s.set(nd, 0, v); els = cr.elements
        col = lambda c: hexcol(c) if isinstance(c, str) else c
        els[0].position = stops[0][0]; els[0].color = col(stops[0][1])
        if len(stops) > 1:
            els[1].position = stops[-1][0]; els[1].color = col(stops[-1][1])
            for p_, c_ in stops[1:-1]:
                e = els.new(p_); e.color = col(c_)
        return nd.outputs[0]


def _coord(N, kind='object'):
    tc = N('ShaderNodeTexCoord'); return tc.outputs['Object' if kind == 'object' else 'Generated']


def _wallvec(N, sx=1.0, sz=1.0):
    """coordenada 2D para paredes: (x+y, z) — serve para faces viradas em X ou Y"""
    co = _coord(N); sep = N('ShaderNodeSeparateXYZ'); N.l.new(co, sep.inputs[0])
    h = N.math('ADD', sep.outputs[0], sep.outputs[1])
    cmb = N('ShaderNodeCombineXYZ'); N.set(cmb, 0, N.math('MULTIPLY', h, sx)); N.set(cmb, 1, N.math('MULTIPLY', sep.outputs[2], sz))
    return cmb.outputs[0]


TEX_DIR = r'D:\medieval\biblioteca\texturas'
_TEX_MEDIAS = None


def _tex_info(tid):
    global _TEX_MEDIAS
    if _TEX_MEDIAS is None:
        import json, os
        _TEX_MEDIAS = json.load(open(os.path.join(TEX_DIR, '_medias.json'), encoding='utf-8'))
    return _TEX_MEDIAS[tid]


def _img(path, cor=True):
    import os
    nm = os.path.basename(path); im = bpy.data.images.get(nm)
    if not im:
        im = bpy.data.images.load(path, check_existing=True)
    if not cor:
        try: im.colorspace_settings.name = 'Non-Color'
        except Exception: pass
    return im


def _tex_albedo(N, alb, normal, t):
    """textura Poly Haven como DETALHE do albedo (a paleta toon continua mandando na cor):
    t = {'id': pasta em biblioteca\\texturas, 'escala': metros por repeticao, 'forca': 0..1 (contraste do detalhe),
         'croma': 0..1 (quanto da variacao de cor da foto entra), 'bump': forca do relevo, 'cor': 0..1 (mistura a cor da foto)}"""
    import os
    info = _tex_info(t['id']); d = os.path.join(TEX_DIR, t['id'])
    mp = N('ShaderNodeMapping'); N.l.new(_coord(N), mp.inputs['Vector']); sc = 1.0 / t.get('escala', 2.0)
    mp.inputs['Scale'].default_value = (sc, sc, sc)
    if t.get('rot'): mp.inputs['Rotation'].default_value = (0, 0, t['rot'])
    it = N('ShaderNodeTexImage'); it.image = _img(os.path.join(d, info['diff'])); it.projection = 'BOX'; it.projection_blend = 0.3
    N.l.new(mp.outputs[0], it.inputs['Vector'])
    med = info['media']; lm = 0.2126 * med[0] + 0.7152 * med[1] + 0.0722 * med[2]
    bw = N('ShaderNodeRGBToBW'); N.l.new(it.outputs['Color'], bw.inputs[0])
    lr = N.math('DIVIDE', bw.outputs[0], max(lm, 1e-3))
    lum = N('ShaderNodeCombineXYZ'); [N.l.new(lr, lum.inputs[i]) for i in range(3)]
    cr = N.vmath('DIVIDE', it.outputs['Color'], tuple(max(c, 1e-3) for c in med))
    det = N.mix(t.get('croma', 0.3), lum.outputs[0], cr)
    det = N.mix(t.get('forca', 0.7), (1, 1, 1, 1), det)
    det = N.vmath('MINIMUM', det, (2.2, 2.2, 2.2))
    a2 = N.vmath('MULTIPLY', alb, det)
    if t.get('cor'):
        a2 = N.mix(t['cor'], a2, N.vmath('SCALE', it.outputs['Color'], t.get('ganho', 1.6)))
    if t.get('bump', 0.3) and info.get('disp'):
        dt = N('ShaderNodeTexImage'); dt.image = _img(os.path.join(d, info['disp']), cor=False); dt.projection = 'BOX'; dt.projection_blend = 0.3
        N.l.new(mp.outputs[0], dt.inputs['Vector'])
        b = N('ShaderNodeBump'); N.set(b, 'Strength', t.get('bump', 0.3)); N.set(b, 'Distance', 0.04 * t.get('escala', 2.0))
        N.l.new(dt.outputs['Color'], b.inputs['Height'])
        if normal is not None: N.l.new(normal, b.inputs['Normal'])
        normal = b.outputs['Normal']
    return a2, normal


def toon(name, base, pos=(0.42, 0.78), pattern=None, pat=None, vary=None, brush=0.08, brush_scale=0.8,
         haze=(25, 320, 0.78), rim=None, emit=None, alpha=None, tex=None, img=None):
    """base: hex do albedo. vary: lista de hex sorteada por objeto/instancia. pattern: ver _albedo_pattern.
    pos: limiares (sombra|meio, meio|luz) sobre brilho*exposicao. emit: (hex, forca, 'noite'|'sempre')."""
    m, n, l = new_mat(name); n.clear(); N = _N(m); pat = pat or {}
    out = N('ShaderNodeOutputMaterial'); G = N('ShaderNodeGroup'); G.node_tree = toon_global()
    # ---- albedo
    if vary:
        oi = N('ShaderNodeObjectInfo'); k = len(vary)
        alb = N.ramp(oi.outputs['Random'], [(i / k, h) for i, h in enumerate(vary)])
    else:
        rgb = N('ShaderNodeRGB'); rgb.outputs[0].default_value = hexcol(base); alb = rgb.outputs[0]
    normal = None
    img_alpha = None
    if img:   # imagem do proprio modelo (UV): albedo = foto realcada (saturacao/valor) x base
        it = N('ShaderNodeTexImage'); it.image = img['image']
        uv = N('ShaderNodeTexCoord'); N.l.new(uv.outputs['UV'], it.inputs['Vector'])
        hs = N('ShaderNodeHueSaturation'); N.set(hs, 'Saturation', img.get('sat', 1.35)); N.set(hs, 'Value', img.get('val', 1.25))
        if img.get('hue') is not None: N.set(hs, 'Hue', img['hue'])
        N.l.new(it.outputs['Color'], hs.inputs['Color'])
        alb = N.vmath('MULTIPLY', hs.outputs[0], alb)
        if img.get('alpha'): img_alpha = it.outputs['Alpha']
    if pattern:
        alb, normal = _albedo_pattern(N, pattern, alb, pat)
    if tex:
        alb, normal = _tex_albedo(N, alb, normal, tex)
    if brush:
        nz = N('ShaderNodeTexNoise', Scale=brush_scale, Detail=3.0, Roughness=0.7); N.set(nz, 'Vector', _coord(N))
        try: nz.inputs['Distortion'].default_value = 1.2
        except Exception: pass
        alb = N.vmath('SCALE', alb, N.maprange(nz.outputs['Fac'], 0.3, 0.7, 1 - brush, 1 + brush))
    # ---- luz em degraus
    dif = N('ShaderNodeBsdfDiffuse')
    if normal is not None: N.set(dif, 'Normal', normal)
    s2r = N('ShaderNodeShaderToRGB'); N.l.new(dif.outputs[0], s2r.inputs[0])
    bw = N('ShaderNodeRGBToBW'); N.l.new(s2r.outputs[0], bw.inputs[0])
    br = N.math('MULTIPLY', bw.outputs[0], G.outputs['Exposure'])
    step = N.ramp(br, [(0.0, (0, 0, 0, 1)), (pos[0], (0.55, 0.55, 0.55, 1)), (pos[1], (1, 1, 1, 1))])
    tint = N.mix(step, G.outputs['SombraTint'], G.outputs['LuzTint'])
    # cor da luz (lua azul, lanterna laranja): rgb/(bw) normalizado
    num = N.vmath('ADD', s2r.outputs[0], (0.02, 0.02, 0.02)); den = N.math('ADD', bw.outputs[0], 0.02)
    hue = N.vmath('DIVIDE', num, N('ShaderNodeCombineXYZ', X=den, Y=den, Z=den).outputs[0])
    hue = N.vmath('MINIMUM', hue, (1.8, 1.8, 1.8))
    hue = N.mix(G.outputs['TintAmt'], (1, 1, 1, 1), hue)
    col = N.vmath('MULTIPLY', N.vmath('MULTIPLY', alb, tint), hue)
    col = N.vmath('SCALE', col, G.outputs['Mult'])
    if rim:
        lw = N('ShaderNodeLayerWeight', Blend=0.3)
        col = N.mix(N.math('GREATER_THAN', lw.outputs['Facing'], 0.78), col, hexcol(rim))
    if emit:
        hexe, strength, quando = emit
        ef = strength if quando == 'sempre' else N.math('MULTIPLY', G.outputs['Noite'], strength)
        ef = N.math('MULTIPLY', ef, _tremor(N))
        col = N.vmath('ADD', col, N.vmath('SCALE', hexcol(hexe), ef))
    if haze:
        cd = N('ShaderNodeCameraData'); hm = N.maprange(cd.outputs['View Distance'], haze[0], haze[1], 0.0, haze[2])
        col = N.mix(N.math('MULTIPLY', hm, G.outputs['HazeMul'], clamp=True), col, G.outputs['Haze'])
    em = N('ShaderNodeEmission'); N.l.new(col if not hasattr(col, 'outputs') else col.outputs[0], em.inputs[0])
    shader = em.outputs[0]
    if img_alpha is not None:   # folhas: recorte pelo alfa (dithered = sem problema de ordenacao)
        tr = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader')
        N.l.new(N.math('GREATER_THAN', img_alpha, 0.5), mx.inputs[0])
        N.l.new(tr.outputs[0], mx.inputs[1]); N.l.new(shader, mx.inputs[2]); shader = mx.outputs[0]
        try: m.surface_render_method = 'DITHERED'
        except Exception: pass
    if alpha is not None:
        tr = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); N.set(mx, 0, alpha)
        N.l.new(tr.outputs[0], mx.inputs[1]); N.l.new(em.outputs[0], mx.inputs[2]); shader = mx.outputs[0]
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    N.l.new(shader, out.inputs[0])
    m.diffuse_color = hexcol(base)
    return m


def _bump(N, height, strength=0.4, dist=0.05):
    b = N('ShaderNodeBump'); N.set(b, 'Strength', strength); N.set(b, 'Distance', dist); N.set(b, 'Height', height)
    return b.outputs['Normal']


def _albedo_pattern(N, kind, alb, p):
    """devolve (albedo, normal). Todos em coordenada de objeto (metros)."""
    dark = hexcol(p.get('junta', '#5E5348'))
    if kind in ('pedra', 'tijolo'):
        # blocos de pedra/tijolo com junta funda (parede)
        sc = p.get('escala', 1.0)
        vec = _wallvec(N, 1.0 / sc, 1.0 / sc)
        bk = N('ShaderNodeTexBrick'); N.set(bk, 'Vector', vec)
        bw_, rh = (0.62, 0.30) if kind == 'pedra' else (0.28, 0.09)
        for k_, v_ in (('Scale', 1.0), ('Mortar Size', p.get('junta_l', 0.035)), ('Brick Width', p.get('bw', bw_)),
                       ('Row Height', p.get('rh', rh)), ('Mortar Smooth', 0.2), ('Bias', 0.0)):
            N.set(bk, k_, v_)
        bk.offset = 0.5; bk.squash = 1.0
        N.set(bk, 'Color1', (1, 1, 1, 1)); N.set(bk, 'Color2', (0.76, 0.74, 0.72, 1)); N.set(bk, 'Mortar', (0, 0, 0, 1))
        val = bk.outputs['Color']
        a2 = N.vmath('MULTIPLY', alb, val)
        a2 = N.mix(bk.outputs['Fac'], a2, dark)
        nrm = _bump(N, N.math('SUBTRACT', 1.0, bk.outputs['Fac']), p.get('bump', 0.6), 0.04)
        return a2, nrm
    if kind in ('lamina', 'cima'):
        # grama/flores 3D: normal sempre para cima (sombreia igual ao chao); lamina = gradiente base->ponta pelo UV.y
        if kind == 'lamina':
            uv = N('ShaderNodeUVMap'); sp = N('ShaderNodeSeparateXYZ'); N.l.new(uv.outputs[0], sp.inputs[0])
            alb = N.mix(sp.outputs[1], alb, hexcol(p.get('ponta', '#9AD64A')))
        v = p.get('var', 0.12); oi = N('ShaderNodeObjectInfo')
        alb = N.vmath('SCALE', alb, N.maprange(oi.outputs['Random'], 0, 1, 1 - v, 1 + v))
        return alb, N('ShaderNodeCombineXYZ', X=0.0, Y=0.0, Z=1.0).outputs[0]  # Normal de BSDF ignora default_value: precisa de no ligado
    if kind == 'paralelepipedo':
        sc = p.get('escala', 3.4)
        co = _coord(N)
        vo = N('ShaderNodeTexVoronoi'); vo.voronoi_dimensions = '2D'; vo.feature = 'F1'; N.set(vo, 'Vector', co); N.set(vo, 'Scale', sc)
        try: N.set(vo, 'Randomness', 0.85)
        except Exception: pass
        ve = N('ShaderNodeTexVoronoi'); ve.voronoi_dimensions = '2D'; ve.feature = 'DISTANCE_TO_EDGE'; N.set(ve, 'Vector', co); N.set(ve, 'Scale', sc)
        try: N.set(ve, 'Randomness', 0.85)
        except Exception: pass
        gap = N.math('LESS_THAN', ve.outputs['Distance'], p.get('junta_l', 0.07))
        sep = N('ShaderNodeSeparateColor'); N.l.new(vo.outputs['Color'], sep.inputs[0])
        var = N.maprange(sep.outputs[0], 0, 1, 0.78, 1.12)
        a2 = N.vmath('SCALE', alb, var)
        # pedra levemente puxada para tons alternativos (terra/cinza azulado)
        alt = hexcol(p.get('alt', '#9C8F80'))
        a2 = N.mix(N.math('GREATER_THAN', sep.outputs[1], 0.7), a2, alt)
        a2 = N.mix(gap, a2, dark)
        h = N.maprange(ve.outputs['Distance'], 0.0, 0.25, 0.0, 1.0)
        return a2, _bump(N, h, p.get('bump', 0.35), 0.05)
    if kind == 'telha':
        # fileiras de telha: colunas (juntas verticais) alternadas por fileira; fileira = geometria
        sc = p.get('escala', 1.0)
        co = _coord(N); sep = N('ShaderNodeSeparateXYZ'); N.l.new(co, sep.inputs[0])
        cmb = N('ShaderNodeCombineXYZ'); N.set(cmb, 0, N.math('MULTIPLY', sep.outputs[0], 1 / sc)); N.set(cmb, 1, N.math('MULTIPLY', N.math('ADD', sep.outputs[1], sep.outputs[2]), 1 / sc))
        bk = N('ShaderNodeTexBrick'); N.set(bk, 'Vector', cmb.outputs[0])
        for k_, v_ in (('Scale', 1.0), ('Mortar Size', 0.03), ('Brick Width', p.get('bw', 0.32)), ('Row Height', p.get('rh', 0.30)), ('Mortar Smooth', 0.3)):
            N.set(bk, k_, v_)
        bk.offset = 0.5
        N.set(bk, 'Color1', (1, 1, 1, 1)); N.set(bk, 'Color2', (0.84, 0.84, 0.84, 1))
        a2 = N.vmath('MULTIPLY', alb, bk.outputs['Color'])
        a2 = N.mix(N.math('MULTIPLY', bk.outputs['Fac'], 0.75), a2, dark)
        return a2, _bump(N, N.math('SUBTRACT', 1.0, bk.outputs['Fac']), 0.35, 0.03)
    if kind == 'madeira':
        co = _coord(N)
        wv = N('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; N.set(wv, 'Vector', co); N.set(wv, 'Scale', p.get('escala', 3.0))
        N.set(wv, 'Distortion', 6.0); N.set(wv, 'Detail', 2.0)
        try: wv.bands_direction = p.get('dir', 'Z')
        except Exception: pass
        a2 = N.vmath('SCALE', alb, N.maprange(wv.outputs['Fac'], 0, 1, 0.82, 1.08))
        return a2, None
    if kind == 'tabuas':
        # tabuas verticais (portas, barracas): juntas escuras
        co = _wallvec(N, 1.0, 0.02)
        bk = N('ShaderNodeTexBrick'); N.set(bk, 'Vector', co)
        for k_, v_ in (('Scale', 1.0), ('Mortar Size', 0.012), ('Brick Width', p.get('larg', 0.16)), ('Row Height', 4.0), ('Mortar Smooth', 0.0)):
            N.set(bk, k_, v_)
        N.set(bk, 'Color1', (1, 1, 1, 1)); N.set(bk, 'Color2', (0.85, 0.85, 0.85, 1))
        a2 = N.mix(bk.outputs['Fac'], N.vmath('MULTIPLY', alb, bk.outputs['Color']), dark)
        return a2, None
    if kind == 'palha':
        co = _coord(N); sep = N('ShaderNodeSeparateXYZ'); N.l.new(co, sep.inputs[0])
        cmb = N('ShaderNodeCombineXYZ'); N.set(cmb, 0, N.math('MULTIPLY', sep.outputs[0], 14.0)); N.set(cmb, 1, N.math('MULTIPLY', sep.outputs[1], 14.0)); N.set(cmb, 2, N.math('MULTIPLY', sep.outputs[2], 1.5))
        nz = N('ShaderNodeTexNoise', Scale=1.0, Detail=4.0, Roughness=0.6); N.set(nz, 'Vector', cmb.outputs[0])
        a2 = N.vmath('SCALE', alb, N.maprange(nz.outputs['Fac'], 0.3, 0.7, 0.75, 1.15))
        return a2, _bump(N, nz.outputs['Fac'], 0.5, 0.05)
    if kind == 'reboco':
        nz = N('ShaderNodeTexNoise', Scale=p.get('escala', 1.4), Detail=5.0, Roughness=0.65); N.set(nz, 'Vector', _coord(N))
        a2 = N.vmath('SCALE', alb, N.maprange(nz.outputs['Fac'], 0.35, 0.65, 0.9, 1.05))
        return a2, None
    if kind == 'listras':
        # toldo listrado: listras ao longo de X do objeto
        co = _coord(N); sep = N('ShaderNodeSeparateXYZ'); N.l.new(co, sep.inputs[0])
        f = N.math('FRACT', N.math('MULTIPLY', sep.outputs[p.get('eixo', 0)], 1.0 / p.get('larg', 0.35)))
        sel = N.math('GREATER_THAN', f, 0.5)
        return N.mix(sel, alb, hexcol(p.get('cor2', '#F4EEE2'))), None
    if kind == 'grama':
        # gramado do chao com flores pontilhadas (como no frame C)
        tc = _coord(N)
        vo = N('ShaderNodeTexVoronoi'); N.set(vo, 'Vector', tc); N.set(vo, 'Scale', p.get('flores', 1.2))
        dsel = N.math('LESS_THAN', vo.outputs['Distance'], 0.10)
        sep = N('ShaderNodeSeparateColor'); N.l.new(vo.outputs['Color'], sep.inputs[0])
        both = N.math('MULTIPLY', dsel, N.math('GREATER_THAN', sep.outputs[0], 0.75))
        pr = N.ramp(sep.outputs[1], [(0, '#FFFFFF'), (0.35, '#FFE04A'), (0.55, '#B58CF0'), (0.75, '#FF9CC4')])
        nz = N('ShaderNodeTexNoise', Scale=0.08, Detail=2.0); N.set(nz, 'Vector', tc)
        a2 = N.mix(N.maprange(nz.outputs['Fac'], 0.4, 0.62, 0, 1), alb, hexcol(p.get('alt', '#7DBF3A')))
        return N.mix(both, a2, pr), None
    raise ValueError(kind)


def vidro_janela(name='vidro_janela', dia='#2F4A66', noite='#FFB347', aceso=0.82):
    """vidro: de dia azul escuro com reflexo do ceu em degrau; de noite parte das janelas acende (laranja quente)."""
    m, n, l = new_mat(name); n.clear(); N = _N(m)
    out = N('ShaderNodeOutputMaterial'); G = N('ShaderNodeGroup'); G.node_tree = toon_global()
    co = _coord(N)
    # sorteio por janela: celula de 1,2 m no objeto + sorteio da instancia
    cell = N.vmath('FLOOR', N.vmath('SCALE', co, 0.8))
    wn = N('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; N.set(wn, 'Vector', cell)
    oi = N('ShaderNodeObjectInfo')
    r = N.math('FRACT', N.math('ADD', wn.outputs['Value'], oi.outputs['Random']))
    lit = N.math('LESS_THAN', r, aceso)
    lw = N('ShaderNodeLayerWeight', Blend=0.4)
    refl = N.math('GREATER_THAN', lw.outputs['Facing'], 0.55)
    dia_c = N.mix(refl, hexcol(dia), hexcol('#8FC3EE'))
    dia_c = N.mix(G.outputs['Noite'], dia_c, hexcol('#1B2440'))
    var = N.maprange(N.math('FRACT', N.math('MULTIPLY', r, 7.0)), 0, 1, 0.75, 1.25)
    glow = N.vmath('SCALE', hexcol(noite), N.math('MULTIPLY', N.math('MULTIPLY', lit, G.outputs['Noite']), N.math('MULTIPLY', var, 3.0)))
    col = N.vmath('ADD', dia_c, glow)
    cd = N('ShaderNodeCameraData'); hm = N.maprange(cd.outputs['View Distance'], 25, 320, 0, 0.7)
    col = N.mix(N.math('MULTIPLY', N.math('MULTIPLY', hm, G.outputs['HazeMul']), N.math('SUBTRACT', 1.0, N.math('MULTIPLY', lit, G.outputs['Noite']))), col, G.outputs['Haze'])
    em = N('ShaderNodeEmission'); N.set(em, 0, col); N.l.new(em.outputs[0], out.inputs[0])
    m.diffuse_color = hexcol(dia); return m


def tempo_node(N, nome='tempo_s', fps=24.0):
    """no Value com driver = segundos da cena (frame/fps): anima shaders sem keyframes."""
    v = N('ShaderNodeValue'); v.name = v.label = nome
    fc = v.outputs[0].driver_add('default_value'); fc.driver.type = 'SCRIPTED'; fc.driver.expression = f'frame/{fps}'
    return v.outputs[0]


def agua_toon(name='agua', base='#3FA7E0', haze=(25, 320, 0.7), faixa=1.05, escala=0.35, fluxo=(0.0, 0.0), alfa=0.62):
    """agua animada: faixas de brilho em degraus que andam (fluxo m/s em X,Y) e ondulam (ruido 4D no tempo),
    transparente (deixa ver leito/bacia), reflexo do ceu por Fresnel (Glossy real) e brilhos de sol que cintilam."""
    m, n, l = new_mat(name); n.clear(); N = _N(m)
    out = N('ShaderNodeOutputMaterial'); G = N('ShaderNodeGroup'); G.node_tree = toon_global()
    t = tempo_node(N)
    co = N.vmath('SUBTRACT', _coord(N), N.vmath('SCALE', (fluxo[0], fluxo[1], 0.0), t))
    nz = N('ShaderNodeTexNoise', Scale=0.6, Detail=2.0); nz.noise_dimensions = '4D'
    N.set(nz, 'Vector', N.vmath('MULTIPLY', co, (1.0, 2.5, 1.0))); N.set(nz, 'W', N.math('MULTIPLY', t, 0.35))
    wv = N('ShaderNodeTexWave'); N.set(wv, 'Vector', co); N.set(wv, 'Scale', escala); N.set(wv, 'Distortion', 8.0)
    N.set(wv, 'Phase Offset', N.math('MULTIPLY', t, 1.6))
    sh = N.math('GREATER_THAN', N.math('ADD', wv.outputs['Fac'], N.math('MULTIPLY', nz.outputs['Fac'], 0.5)), faixa)
    lw = N('ShaderNodeLayerWeight', Blend=0.5)
    c = N.mix(N.math('GREATER_THAN', lw.outputs['Fresnel'], 0.45), hexcol(base), hexcol('#8FD3FF'))
    c = N.mix(sh, c, hexcol('#E8FBFF'))
    # cintilar do sol: ruido fino 4D no tempo, so os picos
    gl = N('ShaderNodeTexNoise', Scale=7.0, Detail=1.0); gl.noise_dimensions = '4D'; N.set(gl, 'Vector', co); N.set(gl, 'W', N.math('MULTIPLY', t, 1.8))
    brilho = N.math('MULTIPLY', N.math('GREATER_THAN', gl.outputs['Fac'], 0.73), N.math('SUBTRACT', 1.0, G.outputs['Noite']))
    c = N.mix(brilho, c, (1.0, 1.0, 1.0, 1.0))
    c = N.vmath('SCALE', N.vmath('MULTIPLY', c, G.outputs['LuzTint']), G.outputs['Mult'])
    c = N.mix(N.math('MULTIPLY', G.outputs['Noite'], 0.6), c, N.vmath('MULTIPLY', c, (0.25, 0.35, 0.8)))
    cd = N('ShaderNodeCameraData'); hm = N.maprange(cd.outputs['View Distance'], haze[0], haze[1], 0, haze[2])
    c = N.mix(N.math('MULTIPLY', hm, G.outputs['HazeMul']), c, G.outputs['Haze'])
    em = N('ShaderNodeEmission'); N.set(em, 0, c)
    # reflexo real (ceu/luzes) somado pela borda (Fresnel), com a normal ondulando
    bp = N('ShaderNodeBump'); N.set(bp, 'Strength', 0.25); N.set(bp, 'Distance', 0.3); N.set(bp, 'Height', nz.outputs['Fac'])
    gs = N('ShaderNodeBsdfGlossy'); N.set(gs, 'Roughness', 0.06); N.set(gs, 'Normal', bp.outputs['Normal'])
    fr = N('ShaderNodeLayerWeight', Blend=0.25); N.set(fr, 'Normal', bp.outputs['Normal'])
    ad = N('ShaderNodeMixShader'); N.l.new(N.math('MULTIPLY', fr.outputs['Fresnel'], 0.7), ad.inputs[0])
    N.l.new(em.outputs[0], ad.inputs[1]); N.l.new(gs.outputs[0], ad.inputs[2])
    # transparencia: mais opaca na borda (Fresnel) e nas faixas de espuma
    tr = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader')
    a_ = N.math('MAXIMUM', N.math('ADD', alfa, N.math('MULTIPLY', lw.outputs['Fresnel'], 0.35), clamp=True), sh)
    N.l.new(a_, mx.inputs[0]); N.l.new(tr.outputs[0], mx.inputs[1]); N.l.new(ad.outputs[0], mx.inputs[2])
    N.l.new(mx.outputs[0], out.inputs[0])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    m.use_backface_culling = False
    m.diffuse_color = hexcol(base); return m


def agua_queda(name='agua_queda', base='#9ED8F5', vel=2.2):
    """agua caindo (cortina, jato, bicas): filetes esticados na vertical que descem com o tempo; entre eles, transparente."""
    m, n, l = new_mat(name); n.clear(); N = _N(m)
    out = N('ShaderNodeOutputMaterial'); G = N('ShaderNodeGroup'); G.node_tree = toon_global()
    t = tempo_node(N)
    co = N.vmath('ADD', _coord(N), N('ShaderNodeCombineXYZ', Z=N.math('MULTIPLY', t, vel)).outputs[0])   # padrao desce
    nz = N('ShaderNodeTexNoise', Scale=1.0, Detail=2.0); N.set(nz, 'Vector', N.vmath('MULTIPLY', co, (9.0, 9.0, 0.8)))
    fil = N.maprange(nz.outputs['Fac'], 0.42, 0.62, 0.0, 1.0)
    c = N.mix(N.math('GREATER_THAN', fil, 0.75), hexcol(base), (1.0, 1.0, 1.0, 1.0))
    c = N.vmath('SCALE', N.vmath('MULTIPLY', c, G.outputs['LuzTint']), G.outputs['Mult'])
    c = N.mix(N.math('MULTIPLY', G.outputs['Noite'], 0.6), c, N.vmath('MULTIPLY', c, (0.25, 0.35, 0.8)))
    em = N('ShaderNodeEmission'); N.set(em, 0, c)
    gs = N('ShaderNodeBsdfGlossy'); N.set(gs, 'Roughness', 0.08)
    lw = N('ShaderNodeLayerWeight', Blend=0.3)
    ad = N('ShaderNodeMixShader'); N.l.new(N.math('MULTIPLY', lw.outputs['Fresnel'], 0.6), ad.inputs[0]); N.l.new(em.outputs[0], ad.inputs[1]); N.l.new(gs.outputs[0], ad.inputs[2])
    tr = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader')
    N.l.new(N.math('ADD', N.math('MULTIPLY', fil, 0.75), 0.12, clamp=True), mx.inputs[0]); N.l.new(tr.outputs[0], mx.inputs[1]); N.l.new(ad.outputs[0], mx.inputs[2])
    N.l.new(mx.outputs[0], out.inputs[0])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    m.use_backface_culling = False; m.diffuse_color = hexcol(base); return m


def _tremor(N, prof=0.22):
    """fator ~[1-prof, 1] que oscila no tempo, diferente por objeto/instancia (chama, lanterna)."""
    t = tempo_node(N); oi = N('ShaderNodeObjectInfo'); fase = N.math('MULTIPLY', oi.outputs['Random'], 40.0)
    nz = N('ShaderNodeTexNoise', Scale=1.0, Detail=1.0); nz.noise_dimensions = '1D'
    N.set(nz, 'W', N.math('ADD', N.math('MULTIPLY', t, 5.5), fase))
    return N.maprange(nz.outputs['Fac'], 0.3, 0.7, 1.0 - prof, 1.0)


def fogo_mat(name='fogo', hexc='#FFB347', forca=6.0):
    m, n, l = new_mat(name); n.clear(); N = _N(m)
    out = N('ShaderNodeOutputMaterial'); em = N('ShaderNodeEmission'); N.set(em, 0, hexcol(hexc)); N.set(em, 1, N.math('MULTIPLY', _tremor(N, 0.35), forca))
    N.l.new(em.outputs[0], out.inputs[0]); m.diffuse_color = hexcol(hexc); return m


# ------------------------------------------------------------------ BUILDER (varias primitivas -> 1 objeto)
class Builder:
    def __init__(s):
        s.bm = bmesh.new(); s.mats = []

    def _mi(s, mat):
        if mat not in s.mats: s.mats.append(mat)
        return s.mats.index(mat)

    def _tag(s, verts, mat, smooth=False):
        mi = s._mi(mat); fs = set()
        for v in verts:
            fs.update(v.link_faces)
        for f in fs:
            f.material_index = mi; f.smooth = smooth
        return fs

    def _tagf(s, faces, mat, smooth=False):
        mi = s._mi(mat)
        for f in faces:
            if f.is_valid: f.material_index = mi; f.smooth = smooth

    def box(s, mat, c, size, rot=(0, 0, 0), bevel=0.0, taper=None):
        """caixa centrada em c, tamanho size, rotacao euler (rad). bevel em metros. taper: escala do topo (x,y)."""
        g = bmesh.ops.create_cube(s.bm, size=1.0); vs = g['verts']
        M = Matrix.Translation(Vector(c)) @ Euler(rot).to_matrix().to_4x4()
        for v in vs:
            x, y, z = v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]
            if taper and v.co.z > 0: x *= taper[0]; y *= taper[1]
            v.co = M @ Vector((x, y, z))
        fs = {f for v in vs for f in v.link_faces}
        if bevel > 0:
            es = list({e for v in vs for e in v.link_edges})
            r = bmesh.ops.bevel(s.bm, geom=vs + es, offset=bevel, segments=1, affect='EDGES', profile=0.5)
            fs = {f for nf in r['faces'] for v in nf.verts for f in v.link_faces} | {f for f in fs if f.is_valid}
        s._tagf(fs, mat); return fs

    def cyl(s, mat, c, r, h, seg=16, r2=None, rot=(0, 0, 0), smooth=True, cap=True):
        g = bmesh.ops.create_cone(s.bm, cap_ends=cap, cap_tris=False, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
        vs = g['verts']
        M = Matrix.Translation(Vector(c)) @ Euler(rot).to_matrix().to_4x4()
        bmesh.ops.transform(s.bm, matrix=M, verts=vs); s._tag(vs, mat, smooth); return vs

    def sphere(s, mat, c, r, sub=2, scale=(1, 1, 1), wob=0.0, seed=0):
        g = bmesh.ops.create_icosphere(s.bm, subdivisions=sub, radius=r); vs = g['verts']
        for v in vs:
            d = v.co.normalized()
            k = 1 + wob * noise.noise(d * 2.2 + Vector((seed, seed * 0.37, 0))) if wob else 1
            v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2])) * k + Vector(c)
        s._tag(vs, mat, True); return vs

    def ring(s, mat, c, r_out, r_in, h, seg=32, smooth=True):
        """anel/tubo (borda de bacia): raio externo e interno, altura h, base em c[2]."""
        x, y, z = c; V = []
        for k in range(seg):
            a = 2 * math.pi * k / seg; ca, sa = math.cos(a), math.sin(a)
            V.append([s.bm.verts.new((x + r * ca, y + r * sa, zz)) for (r, zz) in ((r_out, z), (r_out, z + h), (r_in, z + h), (r_in, z))])
        fs = []
        for k in range(seg):
            A, Bv = V[k], V[(k + 1) % seg]
            for i in range(4):
                j = (i + 1) % 4
                fs.append(s.bm.faces.new((A[i], Bv[i], Bv[j], A[j])))
        s._tagf(fs, mat, smooth); return fs

    def poly(s, mat, pts, h=0.0, smooth=False):
        """poligono (lista de (x,y,z)); se h>0 extruda para cima."""
        vs = [s.bm.verts.new(p) for p in pts]; f = s.bm.faces.new(vs)
        if h:
            r = bmesh.ops.extrude_face_region(s.bm, geom=[f]); nv = [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]
            for v in nv: v.co.z += h
            vs = vs + nv
        s._tag(vs, mat, smooth); return vs

    def prism(s, mat, c, w, d, h, rot=0.0):
        """prisma triangular (oitao): base w (x) por d (y), cumeeira ao longo de y, altura h."""
        P = [(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (0, -d / 2, h), (-w / 2, d / 2, 0), (w / 2, d / 2, 0), (0, d / 2, h)]
        M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(rot, 4, 'Z')
        vs = [s.bm.verts.new(M @ Vector(p)) for p in P]
        for idx in ((0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)):
            s.bm.faces.new([vs[i] for i in idx])
        s._tag(vs, mat); return vs

    def obj(s, name, c, matmap):
        bmesh.ops.recalc_face_normals(s.bm, faces=s.bm.faces[:])
        me = bpy.data.meshes.new(name); s.bm.to_mesh(me); s.bm.free()
        for k in s.mats: me.materials.append(matmap[k])
        ob = bpy.data.objects.new(name, me); c.objects.link(ob); return ob


def blob(b, mat, c, radii, n=5, seed=0, sub=2, wob=0.18, flat=1.0):
    """aglomerado de esferas com ruido (copa, arbusto, nuvem) num Builder."""
    rnd = random.Random(seed)
    for i in range(n):
        r = radii * rnd.uniform(0.6, 1.0)
        off = Vector((rnd.uniform(-1, 1) * radii * 0.9, rnd.uniform(-1, 1) * radii * 0.6, rnd.uniform(-0.3, 0.6) * radii * 0.7)) if i else Vector()
        b.sphere(mat, Vector(c) + off, r, sub=sub, scale=(1, 1, flat), wob=wob, seed=seed * 7 + i)


# ------------------------------------------------------------------ CEU, SOL E MODOS (dia / tarde / noite)
MODOS = {
    'dia': dict(glob=dict(Haze='#CFE4F6', HazeMul=0.75, Exposure=1.0, Mult=1.0, TintAmt=0.35, SombraTint='#AEB0CC', LuzTint='#FFF8EC', Noite=0.0),
                sol=('#FFF1DC', 3.0, 42, -35), ceu=[(0.0, '#CFE9FF'), (0.025, '#9ACDF9'), (0.12, '#5FAAF2'), (0.3, '#3B90EA'), (0.5, '#2B7FE2')],
                amb=('#BFD8FF', 0.7)),
    'tarde': dict(glob=dict(Haze='#F6D2AE', HazeMul=1.1, Exposure=1.15, Mult=1.0, TintAmt=0.6, SombraTint='#8C84C6', LuzTint='#FFE0B4', Noite=0.25),
                  sol=('#FFB877', 2.6, 14, -60), ceu=[(0.0, '#FFD3A0'), (0.04, '#FFB08A'), (0.12, '#E99AA8'), (0.28, '#8E9AD8'), (0.5, '#4C6FD0')],
                  amb=('#FFD9C0', 0.55)),
    'noite': dict(glob=dict(Haze='#22386B', HazeMul=0.85, Exposure=3.2, Mult=0.72, TintAmt=1.0, SombraTint='#5868B4', LuzTint='#D8E4FF', Noite=1.0),
                  sol=('#9DB8FF', 0.7, 38, 30), ceu=[(0.0, '#3A5A9E'), (0.04, '#2A4682'), (0.15, '#1A2F63'), (0.35, '#101F4A'), (0.5, '#0B1638')],
                  amb=('#4D68B0', 0.35)),
}


def ceu_mundo(modo='dia'):
    sc = bpy.context.scene; cfg = MODOS[modo]
    w = bpy.data.worlds.get('CEU_TOON') or bpy.data.worlds.new('CEU_TOON'); sc.world = w
    w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); n, l = nt.nodes, nt.links
    out = n.new('ShaderNodeOutputWorld'); bg = n.new('ShaderNodeBackground'); l.new(bg.outputs[0], out.inputs[0])
    tc = n.new('ShaderNodeTexCoord'); sp = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Generated'], sp.inputs[0])
    ramp = n.new('ShaderNodeValToRGB'); l.new(sp.outputs['Z'], ramp.inputs[0]); els = ramp.color_ramp.elements
    stops = cfg['ceu']
    while len(els) < len(stops): els.new(0.5)
    for e, (p, h) in zip(els, stops): e.position = p; e.color = hexcol(h)
    col = ramp.outputs[0]
    if modo == 'noite':
        # estrelas so para a camera
        vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 220; l.new(tc.outputs['Generated'], vo.inputs['Vector'])
        st = n.new('ShaderNodeMath'); st.operation = 'LESS_THAN'; st.inputs[1].default_value = 0.055; l.new(vo.outputs['Distance'], st.inputs[0])
        sel = n.new('ShaderNodeMath'); sel.operation = 'GREATER_THAN'; sel.inputs[1].default_value = 0.8
        sepc = n.new('ShaderNodeSeparateColor'); l.new(vo.outputs['Color'], sepc.inputs[0]); l.new(sepc.outputs[0], sel.inputs[0])
        hz = n.new('ShaderNodeMath'); hz.operation = 'GREATER_THAN'; hz.inputs[1].default_value = 0.03; l.new(sp.outputs['Z'], hz.inputs[0])
        m1 = n.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; l.new(st.outputs[0], m1.inputs[0]); l.new(sel.outputs[0], m1.inputs[1])
        m2 = n.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; l.new(m1.outputs[0], m2.inputs[0]); l.new(hz.outputs[0], m2.inputs[1])
        mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; l.new(m2.outputs[0], mx.inputs[0]); l.new(col, mx.inputs[6]); mx.inputs[7].default_value = (1.0, 0.97, 0.85, 1)
        col = mx.outputs[2]
    lp = n.new('ShaderNodeLightPath')
    mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; l.new(lp.outputs['Is Camera Ray'], mx.inputs[0])
    mx.inputs[6].default_value = hexcol(cfg['amb'][0]); l.new(col, mx.inputs[7])
    st = n.new('ShaderNodeMix'); st.data_type = 'FLOAT'; l.new(lp.outputs['Is Camera Ray'], st.inputs[0])
    st.inputs[2].default_value = cfg['amb'][1]; st.inputs[3].default_value = 1.0
    l.new(mx.outputs[2], bg.inputs[0]); l.new(st.outputs[0], bg.inputs[1])
    return w


def sol(modo='dia'):
    sc = bpy.context.scene; cor, forca, elev, azim = MODOS[modo]['sol']
    o = bpy.data.objects.get('SOL')
    if not o:
        d = bpy.data.lights.new('SOL', 'SUN'); o = bpy.data.objects.new('SOL', d); sc.collection.objects.link(o)
    d = o.data; d.energy = forca; d.color = hexcol(cor)[:3]; d.angle = math.radians(2.0)
    try: d.use_shadow = True
    except Exception: pass
    # elevacao/azimute em graus; azimute 0 = luz vindo do sul (-Y, atras da camera), negativo = da esquerda (oeste)
    e, a = math.radians(elev), math.radians(azim)
    dirv = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))   # direcao PARA o sol
    o.rotation_euler = (-dirv).to_track_quat('-Z', 'Y').to_euler()
    return o


def eevee(samples=32):
    sc = bpy.context.scene; r = sc.render; r.engine = 'BLENDER_EEVEE'; ee = sc.eevee
    for a, v in (('taa_render_samples', samples), ('taa_samples', 8), ('use_raytracing', True), ('use_shadows', True), ('use_gtao', False)):
        try: setattr(ee, a, v)
        except Exception: pass
    try: ee.ray_tracing_options.resolution_scale = '2'
    except Exception: pass
    for a, v in (('shadow_resolution_scale', 1.0), ('shadow_ray_count', 1), ('shadow_step_count', 6)):
        try: setattr(ee, a, v)
        except Exception: pass
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'


def luz_modo(modo='dia'):
    set_global(**MODOS[modo]['glob']); ceu_mundo(modo); sol(modo)
    for o in bpy.data.objects:
        if o.get('luz_noite'):
            o.hide_render = o.hide_viewport = (modo == 'dia')
            if o.type == 'LIGHT':
                o['energia'] = o['luz_noite'] * (1.0 if modo == 'noite' else 0.35)   # o driver de tremor le esta propriedade
                o.data.energy = o['energia']
                o.data.update_tag()
        if o.get('so_noite'): o.hide_render = o.hide_viewport = (modo != 'noite')
    return modo
