# kit_cidade.py — kit modular da cidade medieval (estilo frame C, refs em cenarios\cidade_medieval\refs\flow_v1)
#  mats()            paleta de materiais toon v2 (toon_lib)
#  casa(...)         gerador parametrico de casa (enxaimel / pedra / palha / loja / escada externa)
#  VARIANTES         as casas do kit (folha casas_2); gerar_casas() cria uma colecao KIT_<nome> por variante
#  Cada peca: 1 objeto (varios materiais), origem no chao no centro da pegada, frente para -Y.
import bpy, bmesh, math, random, importlib, sys
from mathutils import Vector, Matrix, Euler
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import toon_lib as T
importlib.reload(T)
B = T.Builder
MATS = {}

# textura Poly Haven (CC0, biblioteca\texturas) por material: escala = metros por repeticao; forca = contraste do detalhe
_L = lambda **k: {**dict(id='rough_linen', escala=0.5, forca=0.6, croma=0.0, bump=0.1), **k}
_C = lambda **k: {**dict(id='clay_plaster', escala=0.35, forca=0.35, croma=0.0, bump=0.0), **k}
TEXMAP = {
    'k_reboco': dict(id='plastered_wall_04', escala=2.5, forca=0.9, croma=0.0, bump=0.25),
    'k_viga': dict(id='weathered_planks', escala=1.2, forca=0.75, croma=0.1, bump=0.3),
    'k_madeira': dict(id='wood_plank_wall', escala=2.0, forca=0.75, croma=0.1, bump=0.35),
    'k_madeira_cl': dict(id='weathered_planks', escala=2.0, forca=0.75, croma=0.1, bump=0.35),
    'k_porta': dict(id='medieval_wood', escala=1.6, forca=0.9, croma=0.1, bump=0.4),
    'k_veneziana': dict(id='weathered_planks', escala=1.0, forca=0.8, croma=0.0, bump=0.3),
    'k_placa': dict(id='weathered_planks', escala=1.0, forca=0.7, croma=0.0, bump=0.2),
    'k_pedra': dict(id='stone_wall', escala=2.0, forca=0.9, croma=0.2, bump=0.5),
    'k_pedra_base': dict(id='old_stone_wall', escala=2.2, forca=0.9, croma=0.2, bump=0.5),
    'k_pedra_cinza': dict(id='castle_brick_01', escala=3.0, forca=0.85, croma=0.15, bump=0.5),
    'k_pedra_lisa': dict(id='stone_pathway', escala=2.5, forca=0.8, croma=0.15, bump=0.35),
    'k_telha_verm': dict(id='clay_roof_tiles_02', escala=1.6, forca=0.9, croma=0.1, bump=0.5),
    'k_telha_lar': dict(id='roof_tiles', escala=2.0, forca=0.9, croma=0.1, bump=0.5),
    'k_ardosia': dict(id='roof_slates_02', escala=2.0, forca=0.85, croma=0.0, bump=0.45),
    'k_azul_torre': dict(id='roof_slates_02', escala=1.5, forca=0.8, croma=0.0, bump=0.4),
    'k_palha': dict(id='thatch_roof_angled', escala=2.0, forca=0.85, croma=0.1, bump=0.5),
    'k_feno': dict(id='reed_roof_04', escala=1.5, forca=0.8, croma=0.1, bump=0.4),
    'k_ferro': dict(id='rusty_metal_02', escala=1.0, forca=0.45, croma=0.4, bump=0.15),
    'k_paralelepipedo': dict(id='cobblestone_floor_08', escala=2.2, forca=0.95, croma=0.2, bump=0.6),
    'k_terra': dict(id='stony_dirt_path', escala=3.0, forca=0.8, croma=0.2, bump=0.3),
    'k_grama': dict(id='leafy_grass', escala=3.0, forca=0.55, croma=0.2, bump=0.1),
    'k_campo_trigo': dict(id='reed_roof_04', escala=4.0, forca=0.6, croma=0.0, bump=0.1),
    'k_campo_verde': dict(id='leafy_grass', escala=5.0, forca=0.55, croma=0.1, bump=0.0),
    'k_copa': dict(id='leafy_grass', escala=1.0, forca=0.5, croma=0.1, bump=0.2),
    'k_arbusto': dict(id='leafy_grass', escala=1.0, forca=0.5, croma=0.1, bump=0.2),
    'k_pinho': dict(id='leafy_grass', escala=0.8, forca=0.5, croma=0.0, bump=0.2),
    'k_folha': dict(id='leafy_grass', escala=0.6, forca=0.5, croma=0.1, bump=0.1),
    'k_tronco': dict(id='bark_brown_02', escala=1.5, forca=0.8, croma=0.1, bump=0.5),
    'k_rocha': dict(id='mossy_rock', escala=2.0, forca=0.8, croma=0.25, bump=0.5),
    'k_musgo': dict(id='mossy_rock', escala=1.5, forca=0.7, croma=0.2, bump=0.3),
    'k_ceramica': dict(id='clay_plaster', escala=1.0, forca=0.6, croma=0.0, bump=0.2),
    'k_toldo_verm': _L(), 'k_toldo_azul': _L(), 'k_pano': _L(), 'k_bandeira': _L(), 'k_saco': _L(escala=0.4, forca=0.8),
    'k_flor_verm': _C(), 'k_flor_rosa': _C(), 'k_flor_amar': _C(), 'k_lanterna': _C(forca=0.2),
    'k_maca': _C(), 'k_abobora': _C(), 'k_pao': _C(forca=0.5), 'k_repolho': _C(),
}
MANTEM_PADRAO = ('listras',)   # padroes que continuam por baixo da textura (listras do toldo)


def toon_tex(name, base, **kw):
    """T.toon com a textura do TEXMAP; o padrao procedural sai (a foto substitui), exceto listras."""
    if name in TEXMAP:
        kw['tex'] = TEXMAP[name]
        if kw.get('pattern') not in MANTEM_PADRAO: kw.pop('pattern', None); kw.pop('pat', None)
        kw['brush'] = min(kw.get('brush', 0.08), 0.04)
    return T.toon(name, base, **kw)


def mats(force=False):
    """paleta do kit. Sem force, reaproveita o que ja existe no arquivo (pelo mapa salvo na cena) em vez de recriar:
    recriar apaga os materiais antigos e deixa as pecas do kit sem material."""
    global MATS
    if not force:
        try:
            if MATS and all(m.name in bpy.data.materials for m in MATS.values()): return MATS
        except ReferenceError:   # arquivo reaberto: referencias velhas
            pass
        nomes = bpy.context.scene.get('kit_mats')
        if nomes:
            import json; nomes = json.loads(nomes)
            if all(n in bpy.data.materials for n in nomes.values()):
                MATS = {k: bpy.data.materials[n] for k, n in nomes.items()}; return MATS
    t = toon_tex; M = {}
    M['reboco'] = t('k_reboco', '#F3E6C8', vary=['#F6EAD0', '#FFF7EA', '#EFCB8C', '#F4CFC4', '#EADBB4', '#F7E3B8'], pattern='reboco')
    M['viga'] = t('k_viga', '#5A3A22', pattern='madeira', pat={'escala': 2.0}, brush=0.05)
    M['madeira'] = t('k_madeira', '#8A5A34', pattern='madeira', pat={'escala': 2.5})
    M['madeira_cl'] = t('k_madeira_cl', '#B98048', pattern='madeira', pat={'escala': 2.5})
    M['porta'] = t('k_porta', '#7A4A2A', vary=['#7A4A2A', '#6B3F24', '#3F6E8C', '#8C3A2C', '#4C7A44'], pattern='tabuas', pat={'junta': '#2E1E14'})
    M['veneziana'] = t('k_veneziana', '#3E7A4A', vary=['#3E7A4A', '#3C5E9A', '#A33A2E', '#6B4428', '#2F7F7A'], pattern='tabuas', pat={'larg': 0.11, 'junta': '#22201C'})
    M['pedra'] = t('k_pedra', '#D2C1A2', pattern='pedra', pat={'junta': '#7D6E5D', 'escala': 1.0})
    M['pedra_base'] = t('k_pedra_base', '#A99B87', pattern='pedra', pat={'junta': '#5E5348', 'escala': 0.8})
    M['pedra_cinza'] = t('k_pedra_cinza', '#D9CBAE', pattern='pedra', pat={'junta': '#8A7C68', 'escala': 1.0, 'bw': 0.7, 'rh': 0.36})
    M['pedra_lisa'] = t('k_pedra_lisa', '#C8BBA4')
    M['telha_verm'] = t('k_telha_verm', '#C94A2E', vary=['#C94A2E', '#D65833', '#BC4129', '#CF5230'], pattern='telha', pat={'junta': '#7A2A1A'})
    M['telha_lar'] = t('k_telha_lar', '#E07A35', vary=['#E07A35', '#D96B2F', '#E8893F'], pattern='telha', pat={'junta': '#8A3E18'})
    M['ardosia'] = t('k_ardosia', '#55678C', vary=['#55678C', '#4E5F82', '#61739A'], pattern='telha', pat={'junta': '#2A3248', 'bw': 0.26, 'rh': 0.24})
    M['azul_torre'] = t('k_azul_torre', '#3F63B8', pattern='telha', pat={'junta': '#22356A', 'bw': 0.24, 'rh': 0.22})
    M['palha'] = t('k_palha', '#E2BF60', pattern='palha')
    M['feno'] = t('k_feno', '#EBC85C', pattern='palha')
    M['ferro'] = t('k_ferro', '#3A3A42', brush=0.0)
    M['vidro'] = T.vidro_janela('k_vidro')
    M['flor_verm'] = t('k_flor_verm', '#E8333A', brush=0.0); M['flor_rosa'] = t('k_flor_rosa', '#FF7FB0', brush=0.0)
    M['flor_amar'] = t('k_flor_amar', '#FFD23F', brush=0.0)
    M['folha'] = t('k_folha', '#3E9A35', brush=0.1, brush_scale=4)
    M['toldo_verm'] = t('k_toldo_verm', '#D8342C', pattern='listras', pat={'cor2': '#F6F0E4', 'larg': 0.32})
    M['toldo_azul'] = t('k_toldo_azul', '#3C6FD0', pattern='listras', pat={'cor2': '#F2C94C', 'larg': 0.32})
    M['pano'] = t('k_pano', '#E8443A', vary=['#E8443A', '#3C7FD8', '#F2C230', '#4FB04A', '#B05CD6', '#FFFFFF'], brush=0.03)
    M['placa'] = t('k_placa', '#C8955A', vary=['#C8955A', '#2F5FC4', '#C23A30', '#3E8A4A'], pattern='madeira')
    M['lanterna'] = t('k_lanterna', '#FFE7A8', brush=0.0, emit=('#FFB24A', 5.0, 'noite'))
    M['fogo'] = T.fogo_mat('k_fogo', '#FF9A2E', 8.0)
    M['brasa'] = T.fogo_mat('k_brasa', '#FF5A1A', 4.0)
    M['ceramica'] = t('k_ceramica', '#C8683E', vary=['#C8683E', '#B9573A', '#D9884E'])
    M['maca'] = t('k_maca', '#D93A2E', brush=0.0); M['abobora'] = t('k_abobora', '#E8822A', brush=0.0)
    M['pao'] = t('k_pao', '#C98A4A', brush=0.0); M['repolho'] = t('k_repolho', '#7CC048', brush=0.0)
    M['saco'] = t('k_saco', '#C9AE7E', pattern='reboco', pat={'escala': 6})
    M['bandeira'] = t('k_bandeira', '#D23A30', vary=['#D23A30', '#2F5FC4', '#F2C230'], brush=0.03)
    M['agua'] = T.agua_toon('k_agua', fluxo=(0.9, 0.0), alfa=0.55)   # rio corre em +X
    M['agua_queda'] = T.agua_queda('k_agua_queda')   # cortina/jato/bicas da fonte: filetes descendo
    M['agua_fonte'] = T.agua_toon('k_agua_fonte', '#4FB2E6', faixa=1.3, escala=1.6)   # fonte/poco: menos faixas (nao vira listra)
    M['paralelepipedo'] = t('k_paralelepipedo', '#B8AC98', pattern='paralelepipedo', pat={'alt': '#CDBFA6', 'junta': '#7A6D5E'}, brush=0.06, brush_scale=0.2)
    M['terra'] = t('k_terra', '#C9A26B', pattern='reboco', pat={'escala': 0.6}, brush=0.12, brush_scale=0.3)
    M['grama'] = t('k_grama', '#5FAE34', pattern='grama', pat={'alt': '#78BE3C'}, brush=0.12, brush_scale=0.35, haze=(18, 300, 0.72))
    M['campo_trigo'] = t('k_campo_trigo', '#E2C452', pattern='palha', haze=(18, 300, 0.72))
    M['campo_verde'] = t('k_campo_verde', '#86C24A', vary=['#86C24A', '#A8CF4E', '#6FAE3C'], pattern='reboco', pat={'escala': 0.5}, haze=(18, 300, 0.72))
    M['copa'] = t('k_copa', '#4A9A38', vary=['#4A9A38', '#56A63C', '#3F8F34', '#62AE40'], brush=0.1, brush_scale=1.5, rim='#B8F07A')
    M['pinho'] = t('k_pinho', '#2F7A41', vary=['#2F7A41', '#28703B', '#378448'], brush=0.06)
    M['tronco'] = t('k_tronco', '#6B4428', pattern='madeira', pat={'escala': 1.5})
    M['arbusto'] = t('k_arbusto', '#4FA236', vary=['#4FA236', '#5AAE3A', '#46962F'], brush=0.1, brush_scale=2, rim='#C2F584')
    M['rocha'] = t('k_rocha', '#A7A39A', vary=['#A7A39A', '#9C978C', '#B3AEA2'], brush=0.12, brush_scale=1.2)
    M['musgo'] = t('k_musgo', '#6E9E3A', brush=0.1, brush_scale=3)
    M['nuvem'] = t('k_nuvem', '#FFFFFF', pos=(0.3, 0.62), brush=0.03, haze=None)
    MATS = M
    for m_ in M.values(): m_.use_fake_user = True   # sem isso, material sem uso nao e salvo e o religamento falha ao reabrir
    import json; bpy.context.scene['kit_mats'] = json.dumps({k: m.name for k, m in M.items()})
    return M


# ------------------------------------------------------------------ helpers de fachada
def _face_box(b, mat, o, u, nrm, t, z, size, off=0.0, rot_extra=0.0, bevel=0.0):
    """caixa numa fachada: o = origem da fachada (canto esquerdo, chao), u = direcao ao longo, nrm = para fora.
    t = posicao ao longo, z = altura (centro), size = (largura ao longo, espessura para fora, altura)."""
    yaw = math.atan2(u.y, u.x)
    c = o + u * t + nrm * (off + size[1] / 2) + Vector((0, 0, z))
    b.box(mat, c, size, rot=(0, rot_extra, yaw), bevel=bevel)


FLOREIRAS = []   # pontos das plantas das floreiras da casa em construcao (x, y, z, ...)


def janela(b, o, u, nrm, t, z, ww=0.8, wh=1.05, moldura='viga', venez=True, floreira=False, rnd=None, arco=False):
    """janela completa numa fachada: moldura, vidro recuado, cruzeta, peitoril, venezianas abertas, floreira."""
    rnd = rnd or random
    f = 0.09
    _face_box(b, 'vidro', o, u, nrm, t, z, (ww, 0.04, wh), off=-0.02)
    for dz in (-(wh + f) / 2, (wh + f) / 2):
        _face_box(b, moldura, o, u, nrm, t, z + dz, (ww + 2 * f, 0.09, f), bevel=0.012)
    for dt in (-(ww + f) / 2, (ww + f) / 2):
        _face_box(b, moldura, o, u, nrm, t + dt, z, (f, 0.09, wh), bevel=0.012)
    _face_box(b, moldura, o, u, nrm, t, z, (0.045, 0.05, wh))
    _face_box(b, moldura, o, u, nrm, t, z + wh * 0.12, (ww, 0.05, 0.045))
    _face_box(b, 'pedra_lisa' if moldura != 'viga' else 'madeira', o, u, nrm, t, z - wh / 2 - f - 0.03, (ww + 0.34, 0.18, 0.07), bevel=0.015)
    if venez:
        for sgn in (-1, 1):
            tt = t + sgn * (ww / 2 + f + ww * 0.27)
            _face_box(b, 'veneziana', o, u, nrm, tt, z, (ww * 0.5, 0.045, wh + 0.04), off=0.02, bevel=0.01)
            for dz in (-wh * 0.3, wh * 0.3):
                _face_box(b, 'ferro', o, u, nrm, tt - sgn * ww * 0.12, z + dz, (ww * 0.28, 0.02, 0.035), off=0.065)
    if floreira:
        zb = z - wh / 2 - f - 0.2
        _face_box(b, 'madeira', o, u, nrm, t, zb, (ww + 0.2, 0.26, 0.22), off=0.0, bevel=0.02)
        # terra dentro da caixa + pontos das plantas (Poly Haven, instanciadas por ph_plantas.floreiras)
        _face_box(b, 'terra', o, u, nrm, t, zb + 0.1, (ww + 0.1, 0.18, 0.02), off=0.04)
        npl = max(4, int((ww + 0.05) / 0.14))
        for fila, prof in ((0, 0.08), (1, 0.19)):   # duas fileiras: a de tras mais alta, a da frente cai pela borda
            for i in range(npl - fila):
                tt = t + ((i + 0.5 * fila) / (npl - 1) - 0.5) * (ww - 0.04)
                c = o + u * tt + nrm * (prof + rnd.uniform(-0.02, 0.02)) + Vector((0, 0, zb + 0.08))
                FLOREIRAS.extend((round(c.x, 4), round(c.y, 4), round(c.z, 4)))


def porta(b, o, u, nrm, t, dw=1.15, dh=2.35, moldura='viga', degrau=True):
    _face_box(b, 'porta', o, u, nrm, t, dh / 2, (dw, 0.06, dh), off=-0.04)
    f = 0.12
    _face_box(b, moldura, o, u, nrm, t, dh + f / 2, (dw + 2 * f, 0.12, f), bevel=0.015)
    for dt in (-(dw + f) / 2, (dw + f) / 2):
        _face_box(b, moldura, o, u, nrm, t + dt, dh / 2, (f, 0.12, dh), bevel=0.015)
    for dz in (0.5, dh - 0.5):
        _face_box(b, 'ferro', o, u, nrm, t - dw * 0.15, dz, (dw * 0.6, 0.03, 0.06), off=0.01)
    _face_box(b, 'ferro', o, u, nrm, t + dw * 0.32, dh * 0.45, (0.05, 0.05, 0.05), off=0.03)
    if degrau:
        _face_box(b, 'pedra_lisa', o, u, nrm, t, 0.08, (dw + 0.5, 0.45, 0.16), off=0.0, bevel=0.03)


def enxaimel(b, o, u, nrm, L, z0, z1, janelas, rnd, braces=True):
    """vigas da fachada (soleira, frechal, montantes, mao-francesa) entre z0 e z1; janelas = lista de t (centros)."""
    bt, bo = 0.17, 0.05
    _face_box(b, 'viga', o, u, nrm, L / 2, z0 + bt / 2, (L + 0.04, bo + 0.02, bt), bevel=0.015)
    _face_box(b, 'viga', o, u, nrm, L / 2, z1 - bt / 2, (L + 0.04, bo + 0.02, bt), bevel=0.015)
    # montantes: cantos + divisoes de ~1,25 m
    n = max(1, round(L / 1.25)); xs = [L * i / n for i in range(n + 1)]
    for x in xs:
        x = min(max(x, bt / 2), L - bt / 2)
        _face_box(b, 'viga', o, u, nrm, x, (z0 + z1) / 2, (bt, bo, z1 - z0), bevel=0.012)
    h = z1 - z0
    for i in range(n):
        a, c = xs[i], xs[i + 1]; mid = (a + c) / 2
        tem_jan = any(a < t < c for t in janelas)
        if tem_jan:
            # travessas acima/abaixo da janela
            _face_box(b, 'viga', o, u, nrm, mid, z0 + h * 0.3, (c - a, bo * 0.8, bt * 0.8))
        elif braces:
            ang = math.atan2(h - bt * 2, c - a - bt)
            ln = math.hypot(h - 2 * bt, c - a - bt)
            sgn = 1 if (i % 2 == 0) else -1
            _face_box(b, 'viga', o, u, nrm, mid, (z0 + z1) / 2, (ln, bo * 0.8, bt * 0.85), rot_extra=-sgn * ang)
            if rnd.random() < 0.35:
                _face_box(b, 'viga', o, u, nrm, mid, (z0 + z1) / 2, (ln, bo * 0.7, bt * 0.85), rot_extra=sgn * ang)


def telhado(b, mat, cx, y0, y1, xl, xr, zb, ang, ov=0.45, ridge_y=True, rows=True, espessura=0.07, telha_w=0.34):
    """telhado de duas aguas. ridge_y: cumeeira ao longo de Y (oitao para a frente -Y); senao ao longo de X.
    zb = altura do beiral (topo da parede). Retorna altura da cumeeira."""
    if ridge_y:
        half = (xr - xl) / 2; L = (y1 - y0) + 2 * ov; cy = (y0 + y1) / 2; cxr = (xl + xr) / 2
    else:
        half = (y1 - y0) / 2; L = (xr - xl) + 2 * ov; cy = (y0 + y1) / 2; cxr = (xl + xr) / 2
    hr = half * math.tan(ang); zr = zb + hr
    slope = (half + ov) / math.cos(ang)
    for sgn in (-1, 1):
        dirx, dirz = sgn * math.cos(ang), -math.sin(ang)        # descendo a agua a partir da cumeeira
        nx, nz = sgn * math.sin(ang), math.cos(ang)             # normal para fora
        def at(s, lift):
            return (dirx * s + nx * lift, dirz * s + nz * lift)
        # laje de base (fecha o telhado, aparece por baixo do beiral)
        ox, oz = at(slope / 2, 0.06)
        if ridge_y: c = Vector((cxr + ox, cy, zr + oz)); rot = (0, sgn * ang, 0); size = (slope, L, 0.12)
        else: c = Vector((cxr, cy + ox, zr + oz)); rot = (-sgn * ang, 0, 0); size = (L, slope, 0.12)
        b.box('madeira', c, size, rot=rot)
        if rows:
            n = max(3, int(slope / telha_w))
            for i in range(n):
                s_ = (i + 0.55) / n * slope
                ox, oz = at(s_, 0.12 + espessura / 2 + 0.02 * (i / n))
                rw = slope / n * 1.3
                if ridge_y: c = Vector((cxr + ox, cy, zr + oz)); rot = (0, sgn * (ang + 0.07), 0); size = (rw, L, espessura)
                else: c = Vector((cxr, cy + ox, zr + oz)); rot = (-sgn * (ang + 0.07), 0, 0); size = (L, rw, espessura)
                b.box(mat, c, size, rot=rot, bevel=0.012)
        else:
            ox, oz = at(slope / 2 + 0.05, 0.3)
            if ridge_y: c = Vector((cxr + ox, cy, zr + oz)); rot = (0, sgn * ang, 0); size = (slope + 0.25, L + 0.2, 0.45)
            else: c = Vector((cxr, cy + ox, zr + oz)); rot = (-sgn * ang, 0, 0); size = (L + 0.2, slope + 0.25, 0.45)
            b.box(mat, c, size, rot=rot, bevel=0.16)
    # cumeeira
    if ridge_y:
        b.box(mat if rows else 'palha', Vector((cxr, cy, zr + 0.12)), (0.26 if rows else 0.5, L + 0.04, 0.2 if rows else 0.4), bevel=0.05)
    else:
        b.box(mat if rows else 'palha', Vector((cxr, cy, zr + 0.12)), (L + 0.04, 0.26 if rows else 0.5, 0.2 if rows else 0.4), bevel=0.05)
    return zr


def oitao(b, cx, cy, w, zb, hr, nrm_y, mat='reboco', vigas=True, ridge_y=True):
    """triangulo do oitao (parede da empena) com vigas: em y = cy (ridge_y) olhando para nrm_y."""
    if ridge_y:
        P = [Vector((cx - w / 2, cy, zb)), Vector((cx + w / 2, cy, zb)), Vector((cx, cy, zb + hr))]
    else:
        P = [Vector((cx, cy - w / 2, zb)), Vector((cx, cy + w / 2, zb)), Vector((cx, cy, zb + hr))]
    vs = [b.bm.verts.new(p) for p in P]; f = b.bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b.bm, geom=[f]); nv = [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]
    for v in nv:
        if ridge_y: v.co.y -= 0.2 * nrm_y
        else: v.co.x -= 0.2 * nrm_y
    b._tag(vs + nv, mat)
    if vigas:
        # montante central + 2 escoras + linha
        if ridge_y:
            o = Vector((cx - w / 2, cy, 0)); u = Vector((1, 0, 0)); nrm = Vector((0, nrm_y, 0))
        else:
            o = Vector((cx, cy - w / 2, 0)); u = Vector((0, 1, 0)); nrm = Vector((nrm_y, 0, 0))
        _face_box(b, 'viga', o, u, nrm, w / 2, zb + hr * 0.45, (0.16, 0.05, hr * 0.9))
        _face_box(b, 'viga', o, u, nrm, w / 2, zb + hr * 0.42, (w * 0.5, 0.05, 0.15))
        a = math.atan2(hr, w / 2)
        for sgn in (-1, 1):
            # escora paralela ao beiral, um pouco para dentro do triangulo
            _face_box(b, 'viga', o, u, nrm, w / 2 + sgn * w * 0.2, zb + hr * 0.35, (math.hypot(w / 2, hr) * 0.6, 0.04, 0.14), rot_extra=sgn * a)


# ------------------------------------------------------------------ CASA
def casa(nome, w=5.5, d=7.0, andares=2, terreo='pedra', telha='telha_verm', oitao_frente=True, balanco=0.35,
         chamine=True, mansardas=0, loja=False, escada=False, floreira=0.6, ang=52, seed=1, telhado_tipo='telha', jan_lado=True, extra=None):
    rnd = random.Random(seed); b = B()
    h0, hu = 3.0, 2.7
    yf0 = -d / 2  # frente do terreo
    # alicerce
    b.box('pedra_base', (0, 0, 0.18), (w + 0.16, d + 0.16, 0.36), bevel=0.04)
    # terreo
    tmat = 'pedra' if terreo == 'pedra' else 'reboco'
    b.box(tmat, (0, 0, h0 / 2 + 0.01), (w, d, h0 - 0.02))
    frente = lambda yy: (Vector((-w / 2, yy, 0)), Vector((1, 0, 0)), Vector((0, -1, 0)))
    tras = lambda yy: (Vector((w / 2, yy, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)))
    esq = lambda y0, y1: (Vector((-w / 2, y1, 0)), Vector((0, -1, 0)), Vector((-1, 0, 0)))
    dir_ = lambda y0, y1: (Vector((w / 2, y0, 0)), Vector((0, 1, 0)), Vector((1, 0, 0)))
    mold = 'pedra_lisa' if terreo == 'pedra' else 'viga'
    # porta e janelas do terreo
    o, u, nrm = frente(yf0)
    if loja:
        pt = w * 0.78; porta(b, o, u, nrm, pt, moldura=mold)
        sw = min(2.4, w * 0.5); st = w * 0.36
        janela(b, o, u, nrm, st, 1.55, ww=sw, wh=1.35, moldura=mold, venez=False)
        # toldo listrado inclinado + suportes
        tz = 2.55
        c = o + u * st + nrm * 0.55 + Vector((0, 0, tz)); b.box(rnd.choice(('toldo_verm', 'toldo_azul')), c, (sw + 0.6, 1.1, 0.04), rot=(-0.38, 0, 0))
        for k in range(9):
            cc = o + u * (st - (sw + 0.6) / 2 + (k + 0.5) * (sw + 0.6) / 9) + nrm * 1.08 + Vector((0, 0, tz - 0.27))
            b.box('toldo_verm' if False else 'pano', cc, ((sw + 0.6) / 9 * 0.9, 0.03, 0.16))
        # placa pendurada
        bc = o + u * (w * 0.62) + Vector((0, 0, 2.75))
        b.box('ferro', bc + nrm * 0.45, (0.04, 0.9, 0.04)); b.box('ferro', bc + nrm * 0.25 + Vector((0, 0, -0.2)), (0.03, 0.03, 0.45), rot=(0.8, 0, 0))
        b.box('placa', bc + nrm * 0.62 + Vector((0, 0, -0.38)), (0.06, 0.62, 0.48), bevel=0.02)
    else:
        pt = w * (0.3 if rnd.random() < 0.5 else 0.7); porta(b, o, u, nrm, pt, moldura=mold)
        jt = w - pt if abs(w - pt - pt) > 1.2 else (w * 0.85 if pt < w / 2 else w * 0.15)
        janela(b, o, u, nrm, jt, 1.6, ww=0.75, wh=0.95, moldura=mold, venez=terreo != 'pedra', floreira=rnd.random() < floreira * 0.5, rnd=rnd)
    if jan_lado:
        for side in (esq, dir_):
            o, u, nrm = side(yf0, d / 2)
            for t in [d * 0.35, d * 0.72][: 1 if d < 6 else 2]:
                janela(b, o, u, nrm, t, 1.6, ww=0.7, wh=0.9, moldura=mold, venez=False, rnd=rnd)
    o, u, nrm = tras(d / 2); janela(b, o, u, nrm, w / 2, 1.6, ww=0.7, wh=0.9, moldura=mold, venez=False, rnd=rnd)
    # andares superiores em balanco (frente)
    ztop = h0; yf = yf0; floors = []
    for k in range(1, andares):
        yf = yf0 - balanco * k
        z0, z1 = h0 + (k - 1) * hu, h0 + k * hu
        b.box('reboco', (0, (yf + d / 2) / 2, (z0 + z1) / 2), (w + 0.1 * k, d / 2 - yf, hu))
        # pontas dos barrotes sob o balanco
        for i in range(int(w / 0.55) + 1):
            x = -w / 2 + 0.2 + i * (w - 0.4) / max(1, int(w / 0.55))
            b.box('viga', (x, yf + balanco * 0.5, z0 - 0.08), (0.16, balanco + 0.25, 0.16), bevel=0.02)
        floors.append((z0, z1, yf)); ztop = z1
    wk = w + 0.1 * (andares - 1)
    for (z0, z1, yfk) in floors:
        nj = max(1, int(wk / 1.7)); jts = [wk * (i + 0.5) / nj for i in range(nj)]
        for (o, u, nrm, L, js) in ((Vector((-wk / 2, yfk, 0)), Vector((1, 0, 0)), Vector((0, -1, 0)), wk, jts),
                                   (Vector((wk / 2, d / 2, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), wk, [wk / 2])):
            enxaimel(b, o, u, nrm, L, z0, z1, js, rnd)
            for t in js:
                janela(b, o, u, nrm, t, z0 + hu * 0.55, ww=0.8, wh=1.0, venez=True, floreira=(nrm.y < 0 and rnd.random() < floreira), rnd=rnd)
        dl = d / 2 - yfk
        for (o, u, nrm) in ((Vector((-wk / 2, d / 2, 0)), Vector((0, -1, 0)), Vector((-1, 0, 0))), (Vector((wk / 2, yfk, 0)), Vector((0, 1, 0)), Vector((1, 0, 0)))):
            js = [dl * 0.5] if dl < 6 else [dl * 0.3, dl * 0.7]
            enxaimel(b, o, u, nrm, dl, z0, z1, js if jan_lado else [], rnd)
            if jan_lado:
                for t in js:
                    janela(b, o, u, nrm, t, z0 + hu * 0.55, ww=0.75, wh=0.95, venez=rnd.random() < 0.5, rnd=rnd)
    # telhado
    yb0 = yf if andares > 1 else yf0
    a = math.radians(ang)
    rows = telhado_tipo != 'palha'
    if oitao_frente:
        zr = telhado(b, telha, 0, yb0, d / 2, -wk / 2, wk / 2, ztop, a, ov=0.45, ridge_y=True, rows=rows)
        hr = zr - ztop
        oitao(b, 0, yb0, wk, ztop, hr, -1, vigas=rows); oitao(b, 0, d / 2, wk, ztop, hr, 1, vigas=rows)
        o, u, nrm = Vector((-wk / 2, yb0, 0)), Vector((1, 0, 0)), Vector((0, -1, 0))
        janela(b, o, u, nrm, wk / 2, ztop + hr * 0.3, ww=0.6, wh=0.75, venez=False, rnd=rnd)
    else:
        a2 = math.radians(ang - 6)
        zr = telhado(b, telha, 0, yb0, d / 2, -wk / 2, wk / 2, ztop, a2, ov=0.45, ridge_y=False, rows=rows)
        hr = zr - ztop
        oitao(b, -wk / 2, (yb0 + d / 2) / 2, d / 2 - yb0, ztop, hr, -1, vigas=rows, ridge_y=False)
        oitao(b, wk / 2, (yb0 + d / 2) / 2, d / 2 - yb0, ztop, hr, 1, vigas=rows, ridge_y=False)
        # mansardas (agua-furtada) na agua da frente
        dep = (d / 2 - yb0) / 2
        for i in range(mansardas):
            x = -wk / 2 + wk * (i + 0.5) / mansardas
            s = dep * 0.5; yy = (yb0 + d / 2) / 2 - s * math.cos(a2) - 0.15; zz = ztop + hr - s * math.sin(a2)
            b.box('reboco', (x, yy, zz + 0.25), (1.3, 1.4, 1.5))
            o, u, nrm = Vector((x - 0.65, yy - 0.7, 0)), Vector((1, 0, 0)), Vector((0, -1, 0))
            janela(b, o, u, nrm, 0.65, zz + 0.3, ww=0.6, wh=0.7, venez=False, rnd=rnd)
            b.prism(telha, (x, yy - 0.1, zz + 1.0), 1.7, 1.8, 0.8)
    # chamine
    if chamine:
        cxp = rnd.choice((-1, 1)) * wk * 0.22 if oitao_frente else rnd.choice((-1, 1)) * wk * 0.3
        cyp = d * 0.15 if oitao_frente else (yb0 + d / 2) / 2 + 0.5
        hh = zr + 1.0
        b.box('pedra', (cxp, cyp, (ztop + hh) / 2), (0.75, 0.75, hh - ztop), bevel=0.03)
        b.box('pedra_lisa', (cxp, cyp, hh + 0.06), (0.95, 0.95, 0.14), bevel=0.03)
        b.box('ferro', (cxp, cyp, hh + 0.1), (0.4, 0.4, 0.06))
    # escada externa de madeira (lado direito) ate uma porta no 1o andar
    if escada and andares > 1:
        n = 12; o = Vector((w / 2, -d / 2 + 0.8, 0))
        for i in range(n):
            b.box('madeira', (w / 2 + 0.55, -d / 2 + 0.9 + i * 0.36, 0.25 * (i + 1)), (0.95, 0.36, 0.08), bevel=0.01)
        for i in range(0, n + 1, 3):
            b.box('viga', (w / 2 + 1.0, -d / 2 + 0.9 + i * 0.36, 0.25 * i + 0.5), (0.08, 0.08, 1.0 + 0.0))
        b.box('viga', (w / 2 + 1.0, -d / 2 + 0.9 + n * 0.18, 0.25 * n / 2 + 1.0), (0.07, n * 0.36 * 1.25, 0.07), rot=(math.atan2(0.25, 0.36), 0, 0))
        b.box('madeira', (w / 2 + 0.55, -d / 2 + 0.9 + n * 0.36 + 0.45, h0 - 0.05), (1.0, 1.1, 0.12))
        o, u, nrm = Vector((w / 2, d / 2, 0)), Vector((0, -1, 0)), Vector((1, 0, 0))
    if extra:
        extra(b, dict(w=w, d=d, h0=h0, ztop=ztop, zr=zr, wk=wk, yf=yb0, rnd=rnd))
    ob = b.obj(nome, bpy.context.scene.collection, mats())
    ob['pegada'] = (w, d, balanco * max(0, andares - 1))
    if FLOREIRAS: ob['floreiras'] = list(FLOREIRAS)
    FLOREIRAS.clear()
    return ob


VARIANTES = {
    # nome: parametros (folha casas_2: enxaimel 2a, enxaimel 3a c/ mansardas, palha, loja, estreita alta, pedra c/ escada...)
    'casa_enx_2a': dict(w=5.4, d=7.0, andares=2, terreo='pedra', telha='telha_lar', oitao_frente=True, seed=1),
    'casa_enx_3a': dict(w=7.2, d=8.0, andares=3, terreo='pedra', telha='telha_verm', oitao_frente=False, mansardas=2, seed=2),
    'casa_palha': dict(w=6.2, d=6.0, andares=1, terreo='pedra', telha='palha', telhado_tipo='palha', oitao_frente=False, ang=48, seed=3),
    'casa_loja': dict(w=6.0, d=7.0, andares=2, terreo='pedra', telha='ardosia', oitao_frente=True, loja=True, seed=4),
    'casa_estreita': dict(w=4.3, d=7.0, andares=3, terreo='reboco', telha='telha_verm', oitao_frente=True, ang=58, seed=5),
    'casa_pedra': dict(w=5.6, d=6.2, andares=2, terreo='pedra', telha='ardosia', oitao_frente=False, escada=True, balanco=0.0, seed=6),
    'casa_enx_2b': dict(w=6.6, d=7.2, andares=2, terreo='reboco', telha='telha_lar', oitao_frente=False, mansardas=1, seed=7),
    'casa_loja_2': dict(w=5.2, d=7.5, andares=3, terreo='pedra', telha='telha_lar', oitao_frente=True, loja=True, seed=8),
    'casa_enx_1a': dict(w=5.0, d=6.0, andares=2, terreo='reboco', telha='telha_verm', oitao_frente=True, balanco=0.25, seed=9, ang=48),
    'casa_canto': dict(w=8.0, d=8.0, andares=2, terreo='pedra', telha='telha_verm', oitao_frente=False, mansardas=3, seed=10),
    'casinha_a': dict(w=4.0, d=4.8, andares=1, terreo='reboco', telha='telha_verm', oitao_frente=True, ang=50, seed=11, jan_lado=False),
    'casinha_b': dict(w=4.4, d=5.2, andares=2, terreo='reboco', telha='telha_lar', oitao_frente=False, balanco=0.2, seed=12, jan_lado=False),
    'casinha_c': dict(w=3.8, d=5.0, andares=2, terreo='pedra', telha='ardosia', oitao_frente=True, balanco=0.25, ang=56, seed=13, jan_lado=False),
}


def kit_root():
    k = T.coll('KIT')
    return k


def para_colecao(ob, nome):
    """move o objeto para sua colecao KIT_<nome> (filha de KIT) com origem no chao."""
    c = bpy.data.collections.get('KIT_' + nome)
    if c:
        for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
    else:
        c = bpy.data.collections.new('KIT_' + nome); kit_root().children.link(c)
    for uc in list(ob.users_collection): uc.objects.unlink(ob)
    c.objects.link(ob); c.instance_offset = (0, 0, 0)
    ob.name = 'KIT_' + nome; ob.data.name = ob.name
    for me in [m for m in bpy.data.meshes if m.users == 0]: bpy.data.meshes.remove(me)
    if ob.get('floreiras'):   # plantas de verdade (Poly Haven) nas floreiras
        import ph_plantas; ph_plantas.floreiras(c, ob)
    return c


def gerar_casas(nomes=None):
    feitos = []
    for nome, p in VARIANTES.items():
        if nomes and nome not in nomes: continue
        ob = casa('KIT_' + nome, **p); para_colecao(ob, nome); feitos.append((nome, len(ob.data.polygons)))
    return feitos


def preview_lineup(nomes, path, cols=5, gap=3.0, res=(1600, 900), modo='dia', yaw=-0.45):
    """fileira de instancias do kit (como a folha de refs) com chao cinza claro, camera 3/4, render EEVEE."""
    sc = bpy.context.scene
    pc = T.coll('PREVIEW_KIT')
    for o in list(pc.objects): bpy.data.objects.remove(o, do_unlink=True)
    sizes = []
    for nm in nomes:
        c = bpy.data.collections['KIT_' + nm]; ob = c.objects[0]
        xs = [v.co.x for v in ob.data.vertices]; ys = [v.co.y for v in ob.data.vertices]; zs = [v.co.z for v in ob.data.vertices]
        sizes.append((max(xs) - min(xs), max(ys) - min(ys), max(zs)))
    rows = [nomes[i:i + cols] for i in range(0, len(nomes), cols)]
    y = 0; allx = []
    for ri, row in enumerate(rows):
        x = 0; depth = 0
        for nm in row:
            w, d, h = sizes[nomes.index(nm)]
            e = bpy.data.objects.new('PV_' + nm, None); e.instance_type = 'COLLECTION'; e.instance_collection = bpy.data.collections['KIT_' + nm]
            pc.objects.link(e); e.location = (x + w / 2, y, 0); e.rotation_euler.z = yaw
            allx.append(x + w / 2); x += w + gap; depth = max(depth, d)
        y += depth + gap * 2
    chao = bpy.data.meshes.new('PV_chao'); import bmesh as _bm
    bm = _bm.new(); _bm.ops.create_grid(bm, x_segments=1, y_segments=1, size=200); bm.to_mesh(chao); bm.free()
    g = bpy.data.objects.new('PV_chao', chao); pc.objects.link(g)
    g.data.materials.append(T.toon('pv_chao', '#D9DADC', brush=0.0, haze=None))
    cx = (min(allx) + max(allx)) / 2; cy = y / 2 - gap
    cam = bpy.data.objects.get('PV_cam')
    if not cam:
        cd = bpy.data.cameras.new('PV_cam'); cam = bpy.data.objects.new('PV_cam', cd); sc.collection.objects.link(cam)
    span = max(allx) - min(allx) + 10
    cam.data.lens = 50; cam.data.clip_end = 2000
    D = span * 1.1; ty = y * 0.3
    cam.location = (cx + D * 0.08, ty - D * 0.95, D * 0.5)
    cam.rotation_euler = (Vector((cx, ty, 2)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = res[0], res[1], 100
    sc.render.image_settings.file_format = 'PNG'
    T.eevee(32); T.luz_modo(modo)
    sc.render.filepath = path
    return {'cam': list(cam.location)}
