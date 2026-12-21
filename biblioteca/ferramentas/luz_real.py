# luz_real.py — luz "Ricks Clips" para os cenarios da biblioteca (EEVEE, Blender 5.2).
# Por que existe: o toon_lib desenha tudo como EMISSAO em 3 degraus -> sem reflexo, sem especular, sem sombra de
# contato, sem rebatimento, ceu chapado. Medido contra o Ricks Clips (medir_luz.py): contraste L* 11-16 (ref 19-31),
# preto mais escuro p5 30-50 (ref ~15). Aqui a mesma cena passa a ser iluminada de verdade:
#  - converter_materiais(): cada material toon (k_*) ganha um Principled BSDF com o MESMO albedo/textura/bump, mais
#    rugosidade/metal/verniz por tipo (pedra fosca, telha, ferro metalico, vidro e agua espelhados, folha translucida).
#    voltar_toon() desfaz (religa a saida antiga).
#  - ceu(): ceu de verdade = HDRI do Poly Haven (8k, so ceu). O EEVEE extrai o sol do HDRI (sombra suave, direcao
#    certa). apontar_sol(cam, rel) gira o HDRI para o sol ficar onde a cena pede (contraluz, lateral...).
#  - nevoa atmosferica no shader (cor do horizonte do proprio HDRI) + volume leve no mundo (feixes de luz).
#  - render(): AgX, GI rapido (horizon scan), reflexos por raytracing, sombras suaves, filtro 1.0 (nitido).
#  - comp(): pos-processo = brilho (bloom) quente, sombras frias / luzes quentes (color balance), vinheta, nitidez.
import bpy, math, os
from mathutils import Vector, Matrix

HDRI_DIR = r'D:\medieval\biblioteca\hdri'
PRESETS = {
    # v2 (2026-12-13, PADRAO DO CANAL): mais brilho/exposicao e brilhos que invadem a camera (bloom largo, halo,
    # estrelas nos especulares, ghosts de lente e vazamento de luz do lado do sol). v1 = luz_real_v1_backup.py.
    # hdri, forca do ceu, exposicao, quente (ganho), frio (lift), bloom, flare
    'dia':   dict(hdri='kloofendal_48d_partly_cloudy_puresky_8k.hdr', forca=0.95, ceu_cam=1.0, sol=7.5, sol_cor='#FFEBCF',
                  sol_ang=1.4, expo=0.82, vt='Khronos PBR Neutral', look='None', sat=1.12,
                  ganho=(1.08, 1.0, 0.90), lift=(0.975, 0.99, 1.04), bloom=0.6, bloom_lim=1.0, bloom_tam=0.7, vol=0.003, vinheta=0.84,
                  curva=((0, 0), (0.2, 0.165), (0.55, 0.62), (0.85, 0.92), (1, 1)),
                  flare=dict(halo=0.35, halo_lim=2.2, estrela=0.22, estrela_lim=3.2, n_estrelas=6, ang_estrelas=18,
                             ghost=0.22, ghost_lim=4.5, feixes=0.5, leak=0.2, leak_tam=0.85, leak_cor='#FFC98A')),
    'tarde': dict(hdri='kloppenheim_06_puresky_8k.hdr', forca=0.65, ceu_cam=1.0, sol=8.5, sol_cor='#FFC27A', haze=0.25,
                  sol_ang=1.6, expo=0.45, vt='Khronos PBR Neutral', look='None', sat=1.12,
                  ganho=(1.11, 1.0, 0.87), lift=(0.94, 0.98, 1.08), bloom=0.75, bloom_lim=1.0, bloom_tam=0.75, vol=0.005, vinheta=0.82,
                  curva=((0, 0), (0.2, 0.165), (0.55, 0.62), (0.85, 0.92), (1, 1)),
                  flare=dict(halo=0.45, halo_lim=2.0, estrela=0.25, estrela_lim=3.0, n_estrelas=6, ang_estrelas=18,
                             ghost=0.3, ghost_lim=4.0, feixes=0.6, leak=0.38, leak_tam=1.3, leak_cor='#FFB066')),
}

# rugosidade/metal/verniz/sheen/translucencia por material (prefixo do nome sem 'k_')
TIPOS = [
    (('ferro', 'lanterna'), dict(rough=0.38, metal=1.0)),
    (('ceramica',), dict(rough=0.32, coat=0.4)),
    (('maca', 'abobora', 'repolho'), dict(rough=0.35, coat=0.25)),
    (('telha',), dict(rough=0.55)),
    (('ardosia', 'azul_torre'), dict(rough=0.42, coat=0.15)),
    (('paralelepipedo',), dict(rough=0.55)),
    (('pedra', 'rocha', 'montanha', 'ph_boulder', 'ph_rock'), dict(rough=0.78)),
    (('madeira', 'viga', 'porta', 'veneziana', 'placa', 'tronco', 'bark', 'trunk', 'branches'), dict(rough=0.62)),
    (('reboco',), dict(rough=0.85)),
    (('pano', 'bandeira', 'toldo', 'saco'), dict(rough=0.8, sheen=0.5, transl=0.25)),
    (('lamina', 'grama', 'campo', 'folha', 'copa', 'arbusto', 'pinho', 'musgo', 'flor', 'leaves', 'twig', 'shrub', 'dead_branches'),
     dict(rough=0.88, spec=0.25, transl=0.35)),
    (('feno', 'palha', 'pao'), dict(rough=0.8, transl=0.1)),
    (('terra',), dict(rough=0.9)),
]
PULAR = ('k_fogo', 'k_brasa', 'k_lua', 'k_nuvem', 'k_agua_fluido', 'k_espuma')   # os dois ultimos ja nascem PBR (fonte_rochosa)


def _tipo(nome):
    n = nome[2:] if nome.startswith('k_') else nome
    for chaves, d in TIPOS:
        if any(n.startswith(c) or c in n for c in chaves): return d
    return dict(rough=0.7)


def lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def hexcol(h): h = h.lstrip('#'); return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


# ------------------------------------------------------------------ grupo de ajuste global (um lugar so)
AJ_DEF = {'AlbSat': 1.0, 'AlbVal': 1.0, 'HazeCor': (0.62, 0.72, 0.85, 1.0), 'HazeForca': 1.0, 'HazeQtd': 0.55,
          'HazeIni': 35.0, 'HazeFim': 700.0, 'Transl': 1.0}


def ajuste():
    g = bpy.data.node_groups.get('PBR_AJUSTE')
    if g: return g
    g = bpy.data.node_groups.new('PBR_AJUSTE', 'ShaderNodeTree'); go = g.nodes.new('NodeGroupOutput')
    for k, v in AJ_DEF.items():
        cor = isinstance(v, tuple)
        g.interface.new_socket(k, in_out='OUTPUT', socket_type='NodeSocketColor' if cor else 'NodeSocketFloat')
        nd = g.nodes.new('ShaderNodeRGB' if cor else 'ShaderNodeValue'); nd.name = nd.label = k
        nd.outputs[0].default_value = v; g.links.new(nd.outputs[0], go.inputs[k])
    return g


def set_ajuste(**kw):
    g = ajuste()
    for k, v in kw.items(): g.nodes[k].outputs[0].default_value = v


# ------------------------------------------------------------------ conversao toon -> PBR
def _sid(col, ident): return next(x for x in col if x.identifier == ident)


def _lk(sock): return sock.links[0].from_socket if sock.is_linked else None


def _achar(nt):
    """acha no grafo toon: albedo, normal, emissao (noite/sempre), alfa das folhas, alfa constante"""
    ns = nt.nodes; d = {}
    G = next((n for n in ns if n.bl_idname == 'ShaderNodeGroup' and n.node_tree and n.node_tree.name == 'TOON_GLOBAL'), None)
    tint = None
    for n in ns:   # Mix(degrau, SombraTint, LuzTint)
        if n.bl_idname != 'ShaderNodeMix': continue
        a = _sid(n.inputs, 'A_Color')
        if a.is_linked and a.links[0].from_node == G and a.links[0].from_socket.name == 'SombraTint':
            tint = n; break
    if tint:
        for lk in _sid(tint.outputs, 'Result_Color').links:
            t = lk.to_node
            if t.bl_idname == 'ShaderNodeVectorMath' and t.operation == 'MULTIPLY':
                d['albedo'] = _lk(t.inputs[0]); break
    dif = next((n for n in ns if n.bl_idname == 'ShaderNodeBsdfDiffuse'), None)
    if dif: d['normal'] = _lk(dif.inputs['Normal'])
    for n in ns:   # emissao: ADD(col, SCALE(hex, forca))
        if n.bl_idname == 'ShaderNodeVectorMath' and n.operation == 'ADD' and n.inputs[1].is_linked:
            f = n.inputs[1].links[0].from_node
            if f.bl_idname == 'ShaderNodeVectorMath' and f.operation == 'SCALE' and not f.inputs[0].is_linked:
                d['emissao'] = f.outputs[0]
    for n in ns:
        if n.bl_idname == 'ShaderNodeMixShader' and n.inputs[1].is_linked and n.inputs[1].links[0].from_node.bl_idname == 'ShaderNodeBsdfTransparent':
            if n.inputs[0].is_linked: d['alfa_sock'] = _lk(n.inputs[0])
            else: d['alfa_val'] = n.inputs[0].default_value
    return d


def _saida_atual(m):
    out = next((n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeOutputMaterial' and n.is_active_output), None) \
        or next((n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'), None)
    return out, (out.inputs[0].links[0].from_socket if out.inputs[0].is_linked else None)


def _haze(nt, shader, A):
    """mistura o shader com a cor do horizonte pela distancia (perspectiva aerea)"""
    n, l = nt.nodes, nt.links
    cd = n.new('ShaderNodeCameraData'); mr = n.new('ShaderNodeMapRange'); mr.clamp = True
    l.new(cd.outputs['View Distance'], mr.inputs['Value']); l.new(A.outputs['HazeIni'], mr.inputs['From Min'])
    l.new(A.outputs['HazeFim'], mr.inputs['From Max']); l.new(A.outputs['HazeQtd'], mr.inputs['To Max'])
    mr.inputs['To Min'].default_value = 0.0
    sq = n.new('ShaderNodeMath'); sq.operation = 'SQRT'; l.new(mr.outputs[0], sq.inputs[0])   # sobe rapido, satura longe
    em = n.new('ShaderNodeEmission'); l.new(A.outputs['HazeCor'], em.inputs['Color']); l.new(A.outputs['HazeForca'], em.inputs['Strength'])
    mx = n.new('ShaderNodeMixShader'); l.new(sq.outputs[0], mx.inputs[0]); l.new(shader, mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2])
    return mx.outputs[0]


def _pbr(m, d, tp, especial=None):
    nt = m.node_tree; n, l = nt.nodes, nt.links; A_ = n.new('ShaderNodeGroup'); A_.node_tree = ajuste(); A_.name = 'PBR_AJ'
    P = n.new('ShaderNodeBsdfPrincipled'); P.name = 'PBR'
    P.location = (1400, -600)
    if especial == 'agua':
        P.inputs['Base Color'].default_value = hexcol('#0E3A48'); P.inputs['Roughness'].default_value = 0.035
        P.inputs['IOR'].default_value = 1.33
        bump = n.get('Bump')
        if bump: bump.inputs['Strength'].default_value = 0.18; l.new(bump.outputs['Normal'], P.inputs['Normal'])
        if m.name == 'k_agua_fonte':
            P.inputs['Base Color'].default_value = hexcol('#2C7A88'); P.inputs['Transmission Weight'].default_value = 0.85
            m.use_raytrace_refraction = True
    elif especial == 'queda':   # cortina/bicas da fonte: filetes claros, brilhantes e meio transparentes
        mxn = n.get('Mix'); nz = n.get('Noise Texture')
        if mxn: l.new(_sid(mxn.outputs, 'Result_Color'), P.inputs['Base Color']); l.new(_sid(mxn.outputs, 'Result_Color'), P.inputs['Emission Color'])
        P.inputs['Emission Strength'].default_value = 0.25
        P.inputs['Roughness'].default_value = 0.05; P.inputs['Coat Weight'].default_value = 0.6; P.inputs['IOR'].default_value = 1.33
        if nz:
            b = n.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.35; l.new(nz.outputs['Fac'], b.inputs['Height'])
            l.new(b.outputs['Normal'], P.inputs['Normal'])
    elif especial == 'vidro':
        P.inputs['Base Color'].default_value = hexcol('#0B141B'); P.inputs['Roughness'].default_value = 0.06
        P.inputs['IOR'].default_value = 1.52; P.inputs['Specular IOR Level'].default_value = 0.8
    else:
        alb = d.get('albedo')
        if alb is not None:
            hs = n.new('ShaderNodeHueSaturation'); l.new(alb, hs.inputs['Color'])
            l.new(A_.outputs['AlbSat'], hs.inputs['Saturation']); l.new(A_.outputs['AlbVal'], hs.inputs['Value'])
            l.new(hs.outputs[0], P.inputs['Base Color']); alb = hs.outputs[0]
        else:
            P.inputs['Base Color'].default_value = m.diffuse_color
        if d.get('normal') is not None: l.new(d['normal'], P.inputs['Normal'])
        P.inputs['Roughness'].default_value = tp.get('rough', 0.7)
        P.inputs['Metallic'].default_value = tp.get('metal', 0.0)
        if tp.get('coat'): P.inputs['Coat Weight'].default_value = tp['coat']; P.inputs['Coat Roughness'].default_value = 0.12
        if tp.get('sheen'): P.inputs['Sheen Weight'].default_value = tp['sheen']
        if tp.get('spec') is not None: P.inputs['Specular IOR Level'].default_value = tp['spec']
    if d.get('emissao') is not None:
        l.new(d['emissao'], P.inputs['Emission Color']); P.inputs['Emission Strength'].default_value = 1.0
    sh = P.outputs[0]
    if tp.get('transl') and especial is None:   # folha/grama/pano contra o sol: brilha atravessando
        tr = n.new('ShaderNodeBsdfTranslucent')
        if alb is not None:
            tc = n.new('ShaderNodeHueSaturation'); tc.inputs['Saturation'].default_value = 1.35; tc.inputs['Value'].default_value = 1.1
            l.new(alb, tc.inputs['Color']); l.new(tc.outputs[0], tr.inputs['Color'])
        if d.get('normal') is not None: l.new(d['normal'], tr.inputs['Normal'])
        f = n.new('ShaderNodeMath'); f.operation = 'MULTIPLY'; f.inputs[0].default_value = tp['transl']; l.new(A_.outputs['Transl'], f.inputs[1])
        mx = n.new('ShaderNodeMixShader'); l.new(f.outputs[0], mx.inputs[0]); l.new(sh, mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2])
        sh = mx.outputs[0]
    sh = _haze(nt, sh, A_)
    if d.get('alfa_sock') is not None or d.get('alfa_val') is not None:
        tr = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader')
        if d.get('alfa_sock') is not None: l.new(d['alfa_sock'], mx.inputs[0])
        else: mx.inputs[0].default_value = d['alfa_val']
        l.new(tr.outputs[0], mx.inputs[1]); l.new(sh, mx.inputs[2]); sh = mx.outputs[0]
    return sh


def converter_materiais(forcar=False):
    feitos = []
    for m in bpy.data.materials:
        if not m.name.startswith('k_') or not m.node_tree or m.name in PULAR: continue
        if m.get('pbr') and not forcar:
            _religar(m, 'PBR_OUT'); feitos.append(m.name); continue
        out, src = _saida_atual(m)
        if out is None or src is None: continue
        if m.get('pbr'):   # refazer do zero: apaga os nos PBR antigos
            for nd in [x for x in m.node_tree.nodes if x.get('pbr_no')]: m.node_tree.nodes.remove(nd)
            out, src = _saida_atual(m); src = m.node_tree.nodes[m['toon_out']].outputs[m['toon_sock']]
        else:
            m['toon_out'] = src.node.name; m['toon_sock'] = list(src.node.outputs).index(src)
        antes = set(m.node_tree.nodes.keys())
        esp = {'k_agua': 'agua', 'k_agua_fonte': 'agua', 'k_vidro': 'vidro', 'k_agua_queda': 'queda'}.get(m.name)
        d = _achar(m.node_tree)
        sh = _pbr(m, d, _tipo(m.name), esp)
        for k in set(m.node_tree.nodes.keys()) - antes: m.node_tree.nodes[k]['pbr_no'] = 1
        rr = m.node_tree.nodes.new('NodeReroute'); rr.name = 'PBR_OUT'; rr['pbr_no'] = 1
        m.node_tree.links.new(sh, rr.inputs[0]); m.node_tree.links.new(rr.outputs[0], out.inputs[0])
        m['pbr'] = 1; feitos.append(m.name)
    return feitos


def _religar(m, qual):
    out, _ = _saida_atual(m); nt = m.node_tree
    if qual == 'PBR_OUT' and nt.nodes.get('PBR_OUT'): nt.links.new(nt.nodes['PBR_OUT'].outputs[0], out.inputs[0])
    elif qual == 'TOON' and m.get('toon_out') and nt.nodes.get(m['toon_out']):
        nt.links.new(nt.nodes[m['toon_out']].outputs[m['toon_sock']], out.inputs[0])


def voltar_toon():
    for m in bpy.data.materials:
        if m.get('pbr'): _religar(m, 'TOON')
    for o in bpy.data.objects:
        if o.get('nuvem_toon') is not None: o.hide_render = o.hide_viewport = False
    s = bpy.data.objects.get('SOL')
    if s: s.hide_render = s.hide_viewport = False
    for nm in ('SOL_REAL', 'VOL_REAL'):
        o = bpy.data.objects.get(nm)
        if o: o.hide_render = o.hide_viewport = True
    w = bpy.data.worlds.get('CEU_TOON')
    if w: bpy.context.scene.world = w


# ------------------------------------------------------------------ ceu HDRI + sol
def _analisar_hdri(img):
    """direcao do sol (pixel mais forte) e cor media do horizonte, numa copia reduzida"""
    import numpy as np
    key = 'analise_' + img.name
    if img.get(key + '_sol'): return Vector(img[key + '_sol']), tuple(img[key + '_hz'])
    cp = img.copy(); cp.scale(512, 256)
    px = np.array(cp.pixels[:], dtype=np.float32).reshape(256, 512, 4)[..., :3]; bpy.data.images.remove(cp)
    lum = px @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    y, x = np.unravel_index(np.argmax(lum), lum.shape)
    u, v = (x + 0.5) / 512, (y + 0.5) / 256
    phi, el = (0.5 - u) * 2 * math.pi, (v - 0.5) * math.pi   # convencao do Blender: u = 0.5 - atan2(y,x)/2pi
    sol = Vector((math.cos(phi) * math.cos(el), math.sin(phi) * math.cos(el), math.sin(el)))
    faixa = px[int(256 * 0.52):int(256 * 0.56)]; fl = lum[int(256 * 0.52):int(256 * 0.56)]
    hz = faixa[fl < np.percentile(fl, 90)].mean(axis=0)
    img[key + '_sol'] = list(sol); img[key + '_hz'] = [float(c) for c in hz]
    return sol, tuple(float(c) for c in hz)


def ceu(modo='dia', rot_z=0.0):
    """ceu HDRI: a camera ve o HDRI inteiro (8k); a luz do ambiente usa o HDRI SEM o sol (cortado em CLAMP),
    e o sol vira uma lampada SOL_REAL alinhada com o sol do HDRI (sombra suave controlada, forca controlada)."""
    sc = bpy.context.scene; cfg = PRESETS[modo]
    path = os.path.join(HDRI_DIR, cfg['hdri'])
    img = bpy.data.images.get(cfg['hdri']) or bpy.data.images.load(path, check_existing=True)
    w = bpy.data.worlds.get('CEU_REAL') or bpy.data.worlds.new('CEU_REAL'); sc.world = w
    w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); n, l = nt.nodes, nt.links
    out = n.new('ShaderNodeOutputWorld'); bg = n.new('ShaderNodeBackground'); bg.name = 'BG'
    tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.name = 'ROT'
    env = n.new('ShaderNodeTexEnvironment'); env.image = img; env.interpolation = 'Cubic'
    l.new(tc.outputs['Generated'], mp.inputs['Vector']); l.new(mp.outputs[0], env.inputs['Vector'])
    cl = n.new('ShaderNodeVectorMath'); cl.operation = 'MINIMUM'; cl.inputs[1].default_value = (8.0, 8.0, 8.0)
    l.new(env.outputs[0], cl.inputs[0])
    lp = n.new('ShaderNodeLightPath'); mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    l.new(lp.outputs['Is Camera Ray'], _sid(mx.inputs, 'Factor_Float'))
    l.new(cl.outputs[0], _sid(mx.inputs, 'A_Color')); l.new(env.outputs[0], _sid(mx.inputs, 'B_Color'))
    # ceu visto pela camera pode ser mais forte/fraco que a luz que ele joga (CeuCam)
    st = n.new('ShaderNodeMix'); st.data_type = 'FLOAT'; st.name = 'FORCA'
    l.new(lp.outputs['Is Camera Ray'], _sid(st.inputs, 'Factor_Float'))
    _sid(st.inputs, 'A_Float').default_value = cfg['forca']; _sid(st.inputs, 'B_Float').default_value = cfg.get('ceu_cam', 1.0)
    l.new(_sid(mx.outputs, 'Result_Color'), bg.inputs['Color']); l.new(_sid(st.outputs, 'Result_Float'), bg.inputs['Strength'])
    l.new(bg.outputs[0], out.inputs['Surface'])
    mp.inputs['Rotation'].default_value[2] = math.radians(rot_z)
    w.sun_threshold = 1e6; w.probe_resolution = '2048'   # sem extracao automatica: o sol e a lampada
    sol, hz = _analisar_hdri(img)
    w['sol_hdri'] = list(sol)
    set_ajuste(HazeCor=(hz[0] / max(hz), hz[1] / max(hz), hz[2] / max(hz), 1.0), HazeForca=max(hz) * cfg['forca'])
    o = bpy.data.objects.get('SOL_REAL')
    if not o:
        d = bpy.data.lights.new('SOL_REAL', 'SUN'); o = bpy.data.objects.new('SOL_REAL', d); sc.collection.objects.link(o)
    o.hide_render = o.hide_viewport = False
    d = o.data; d.energy = cfg['sol']; d.color = hexcol(cfg['sol_cor'])[:3]; d.angle = math.radians(cfg.get('sol_ang', 1.4))
    d.use_shadow = True
    for k, v in (('shadow_maximum_resolution', 0.001), ('use_shadow_jitter', True), ('shadow_jitter_overblur', 10.0),
                 ('shadow_filter_radius', 1.0), ('volume_factor', 1.0)):
        try: setattr(d, k, v)
        except Exception: pass
    _orientar_sol()
    for ob in bpy.data.objects:   # nuvens 3D de desenho saem: o ceu agora e de verdade
        if ob.data and hasattr(ob.data, 'materials') and any(mm and mm.name == 'k_nuvem' for mm in ob.data.materials):
            ob['nuvem_toon'] = 1; ob.hide_render = ob.hide_viewport = True
    s_ = bpy.data.objects.get('SOL')
    if s_: s_.hide_render = s_.hide_viewport = True
    for ob in bpy.data.objects:
        if ob.get('so_noite') or ob.get('luz_noite'): ob.hide_render = ob.hide_viewport = True
    return w


def sol_atual():
    w = bpy.context.scene.world; sol = Vector(w['sol_hdri'])
    rz = w.node_tree.nodes['ROT'].inputs['Rotation'].default_value[2]
    return Matrix.Rotation(-rz, 3, 'Z') @ sol


def _orientar_sol():
    o = bpy.data.objects.get('SOL_REAL')
    if o: o.rotation_euler = (-sol_atual()).to_track_quat('-Z', 'Y').to_euler()


def apontar_sol(cam=None, rel=60.0, az_mundo=None):
    """gira o ceu (e o SOL_REAL junto) para o sol ficar a `rel` graus da direcao da camera, no plano:
    0 = sol na frente da camera (contraluz total: sombras vindo para a camera, bordas brilhando, folhas acesas),
    +-90 = lateral (metade luz / metade sombra), 180 = atras da camera (luz chapada, evitar).
    Positivo = sol a esquerda do quadro. Ricks Clips: quase sempre 30-110 (lateral-contraluz)."""
    w = bpy.context.scene.world; sol = Vector(w['sol_hdri'])
    phi_hdri = math.atan2(sol.y, sol.x)
    if az_mundo is None:
        cam = cam or bpy.context.scene.camera
        f = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        alvo = math.atan2(f.y, f.x) + math.radians(rel)
    else:
        alvo = math.radians(az_mundo)
    rz = phi_hdri - alvo   # d_mundo = Rz(-rz) d_hdri  ->  phi_mundo = phi_hdri - rz
    w.node_tree.nodes['ROT'].inputs['Rotation'].default_value[2] = rz
    _orientar_sol()
    return math.degrees(rz)


def volume(densidade=0.004, cam=None, raio=70.0, altura=40.0):
    """neblina leve LOCAL (cubo em volta da camera) — da os feixes de luz (god rays) quando o sol passa entre
    casas/arvores. (Volume no MUNDO nao serve: no EEVEE 5 ele bloqueia toda a luz do ceu.)"""
    cam = cam or bpy.context.scene.camera
    o = bpy.data.objects.get('VOL_REAL')
    if densidade <= 0:
        if o: o.hide_render = o.hide_viewport = True
        return None
    if not o:
        me = bpy.data.meshes.new('VOL_REAL'); import bmesh; bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2.0); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new('VOL_REAL', me); bpy.context.scene.collection.objects.link(o)
        m = bpy.data.materials.get('VOL_REAL') or bpy.data.materials.new('VOL_REAL'); m.use_nodes = True
        nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputMaterial'); pv = nt.nodes.new('ShaderNodeVolumePrincipled')
        pv.name = 'PV'; pv.inputs['Anisotropy'].default_value = 0.6; pv.inputs['Color'].default_value = (0.95, 0.97, 1.0, 1)
        nt.links.new(pv.outputs[0], out.inputs['Volume']); me.materials.append(m)
        o.display_type = 'BOUNDS'
    o.hide_render = o.hide_viewport = False
    p = cam.matrix_world.translation
    o.location = (p.x, p.y, altura / 2 - 2); o.scale = (raio, raio, altura / 2)
    o.data.materials[0].node_tree.nodes['PV'].inputs['Density'].default_value = densidade
    return o


# ------------------------------------------------------------------ render
def render(modo='dia', amostras=48):
    sc = bpy.context.scene; cfg = PRESETS[modo]; r = sc.render; ee = sc.eevee
    r.engine = 'BLENDER_EEVEE'; r.filter_size = 1.0
    sets = dict(taa_render_samples=amostras, use_raytracing=True, ray_tracing_method='SCREEN', use_shadows=True,
                shadow_ray_count=2, shadow_step_count=10, shadow_resolution_scale=1.0,
                use_fast_gi=True, fast_gi_method='GLOBAL_ILLUMINATION', fast_gi_resolution='2', fast_gi_ray_count=4,
                fast_gi_step_count=8, fast_gi_distance=6.0, fast_gi_quality=0.5,
                use_volumetric_shadows=True, volumetric_tile_size='8', volumetric_samples=64, volumetric_shadow_samples=16,
                volumetric_start=0.5, volumetric_end=160.0, volumetric_light_clamp=0.0,
                clamp_surface_indirect=10.0, gi_diffuse_bounces=2)
    for k, v in sets.items():
        try: setattr(ee, k, v)
        except Exception as e: print('eevee', k, e)
    rto = ee.ray_tracing_options
    for k, v in dict(resolution_scale='1', trace_max_roughness=0.6, use_denoise=True, screen_trace_quality=0.5).items():
        try: setattr(rto, k, v)
        except Exception as e: print('rto', k, e)
    vs = sc.view_settings; vs.view_transform = cfg.get('vt', 'AgX'); vs.look = cfg['look']; set_ajuste(AlbSat=cfg.get('sat', 1.0)); vs.exposure = cfg['expo']; vs.gamma = 1.0
    sc.display_settings.display_device = 'sRGB'


# ------------------------------------------------------------------ pos-processo (compositor 5.x: node group)
def comp(modo='dia', sol_tela=None, sol_leak=None):
    """pos-processo. sol_tela: sol no quadro (Sun Beams + ghosts fortes). sol_leak: posicao 0-1 do sol (pode estar fora
    do quadro) -> vazamento de luz quente entrando pelo lado do sol (o 'brilho que invade a camera' do Ricks Clips)."""
    sc = bpy.context.scene; cfg = PRESETS[modo]; fl = cfg.get('flare', {})
    g = bpy.data.node_groups.get('COMP_REAL')
    if g: bpy.data.node_groups.remove(g)
    g = bpy.data.node_groups.new('COMP_REAL', 'CompositorNodeTree'); n, l = g.nodes, g.links
    g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = n.new('CompositorNodeRLayers'); rl.scene = sc

    def glare(cur, tipo, **kw):
        gl = n.new('CompositorNodeGlare'); gl.inputs['Type'].default_value = tipo; gl.inputs['Quality'].default_value = 'High'
        for k, v in kw.items(): gl.inputs[k].default_value = v
        l.new(cur, gl.inputs['Image']); return gl.outputs[0]
    cur = rl.outputs['Image']
    # 1) bloom largo e quente: tudo que e claro (agua, metal, ceu perto do sol, paredes ao sol) vaza luz
    cur = glare(cur, 'Bloom', Threshold=cfg.get('bloom_lim', 1.2), Smoothness=0.35, Strength=cfg['bloom'], Size=cfg.get('bloom_tam', 0.6),
                Saturation=1.0, Tint=(1.0, 0.86, 0.66, 1))
    # 2) halo (fog glow) so nos pontos muito fortes: reflexo do sol em metal/agua/vidro
    if fl.get('halo'):
        cur = glare(cur, 'Fog Glow', Threshold=fl.get('halo_lim', 2.0), Smoothness=0.3, Strength=fl['halo'], Size=0.75, Tint=(1.0, 0.9, 0.75, 1))
    # 3) estrelas (streaks) nos brilhos especulares: o 'pisca' do metal contra o sol
    if fl.get('estrela'):
        cur = glare(cur, 'Streaks', Threshold=fl.get('estrela_lim', 3.0), Smoothness=0.2, Strength=fl['estrela'], Streaks=fl.get('n_estrelas', 6),
                    **{'Streaks Angle': math.radians(fl.get('ang_estrelas', 18)), 'Fade': 0.88, 'Color Modulation': 0.3}, Tint=(1.0, 0.92, 0.8, 1))
    # 4) lens flare (ghosts) dos pontos fortissimos; bem mais forte quando o sol esta no quadro
    if fl.get('ghost'):
        cur = glare(cur, 'Ghosts', Threshold=fl.get('ghost_lim', 4.0) * (0.6 if sol_tela else 1.0), Smoothness=0.3,
                    Strength=fl['ghost'] * (2.0 if sol_tela else 1.0), Iterations=4, **{'Color Modulation': 0.45})
    # 5) feixes do sol na tela (quando o sol esta no quadro ou perto da borda)
    if sol_tela is not None:
        cur = glare(cur, 'Sun Beams', Threshold=1.6, Strength=fl.get('feixes', 0.45), Size=0.6, **{'Sun Position': (sol_tela[0], sol_tela[1])})
    # 6) vazamento de luz do lado do sol (mesmo com o sol fora do quadro): mancha quente e suave somada em 'screen'
    if sol_leak is not None and fl.get('leak'):
        x = min(max(sol_leak[0], -0.15), 1.15); y = min(max(sol_leak[1], -0.1), 1.1)
        em = n.new('CompositorNodeEllipseMask'); em.inputs['Position'].default_value = (x, y)
        em.inputs['Size'].default_value = (fl.get('leak_tam', 1.1), fl.get('leak_tam', 1.1) * 0.6)
        bl = n.new('CompositorNodeBlur'); bl.inputs['Size'].default_value = (420, 420); bl.inputs['Type'].default_value = 'Gaussian'
        l.new(em.outputs[0], bl.inputs['Image'])
        sp = n.new('CompositorNodeSeparateColor'); l.new(bl.outputs[0], sp.inputs[0])
        fm = n.new('ShaderNodeMath'); fm.operation = 'MULTIPLY'; fm.inputs[1].default_value = fl['leak']; l.new(sp.outputs[0], fm.inputs[0])
        lk = n.new('ShaderNodeMix'); lk.data_type = 'RGBA'; lk.blend_type = 'SCREEN'
        l.new(fm.outputs[0], _sid(lk.inputs, 'Factor_Float')); l.new(cur, _sid(lk.inputs, 'A_Color'))
        _sid(lk.inputs, 'B_Color').default_value = hexcol(fl.get('leak_cor', '#FFC98A')); cur = _sid(lk.outputs, 'Result_Color')
    # 7) sombras frias / luzes quentes
    cb = n.new('CompositorNodeColorBalance'); cb.inputs['Type'].default_value = 'Lift/Gamma/Gain'
    cb.inputs['Color Lift'].default_value = cfg['lift'] + (1,); cb.inputs['Color Gain'].default_value = cfg['ganho'] + (1,)
    l.new(cur, cb.inputs['Image']); cur = cb.outputs[0]
    # 7b) curva em S: brilho alto sem lavar o preto (sombras continuam fundas e frias)
    if cfg.get('curva'):
        cv = n.new('CompositorNodeCurveRGB'); c3 = cv.mapping.curves[3]
        for i, (x, y) in enumerate(cfg['curva']):
            if i < len(c3.points): c3.points[i].location = (x, y)
            else: c3.points.new(x, y)
        cv.mapping.update(); l.new(cur, cv.inputs['Image']); cur = cv.outputs[0]
    # 8) vinheta suave
    em = n.new('CompositorNodeEllipseMask'); em.inputs['Size'].default_value = (0.95, 0.95)
    bl = n.new('CompositorNodeBlur'); bl.inputs['Size'].default_value = (300, 300); bl.inputs['Type'].default_value = 'Gaussian'
    l.new(em.outputs[0], bl.inputs['Image'])
    vm = n.new('ShaderNodeMapRange'); vm.inputs['To Min'].default_value = cfg.get('vinheta', 0.78); vm.inputs['To Max'].default_value = 1.0
    sep = n.new('CompositorNodeSeparateColor'); l.new(bl.outputs[0], sep.inputs[0]); l.new(sep.outputs[0], vm.inputs['Value'])
    mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; _sid(mx.inputs, 'Factor_Float').default_value = 1.0
    l.new(cur, _sid(mx.inputs, 'A_Color')); l.new(vm.outputs[0], _sid(mx.inputs, 'B_Color')); cur = mx.outputs[2]
    # 9) nitidez leve
    sh = n.new('CompositorNodeFilter'); sh.inputs['Type'].default_value = 'Diamond Sharpen'; sh.inputs['Fac'].default_value = 0.08
    l.new(cur, sh.inputs['Image']); cur = sh.outputs[0]
    go = n.new('NodeGroupOutput'); l.new(cur, go.inputs['Image'])
    sc.compositing_node_group = g
    try: sc.render.use_compositing = True
    except Exception: pass
    return g


def tela(ponto, cam=None):
    """posicao 0-1 de um ponto 3D no quadro (para o Sun Beams)"""
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene; cam = cam or sc.camera
    v = world_to_camera_view(sc, cam, Vector(ponto)); return (v.x, v.y)


def preparar(modo='dia', amostras=48):
    """liga tudo (uma vez por arquivo/modo): materiais PBR, ceu HDRI + sol, render, pos."""
    converter_materiais(); ceu(modo); render(modo, amostras); comp(modo)


DIR_PREV = r'D:\medieval\biblioteca\cenarios\cidade_medieval\previews\luz'


def vista(nome, rel=60.0, vol=0.0, pct=100, amostras=64, sufixo='', modo='dia', raio_vol=35.0, feixes=None, otimizar=True):
    """render de uma CAM_<nome> com a luz real. rel: ver apontar_sol. vol: neblina local (0 = sem).
    feixes: None = automatico (Sun Beams se o sol estiver no quadro ou ate 25 % fora da borda)."""
    import time
    sc = bpy.context.scene; cam = bpy.data.objects['CAM_' + nome]; sc.camera = cam
    for ob in bpy.data.objects:
        if ob.name.startswith('GRAMA_') and 'camera' in ob: ob.hide_render = ob['camera'] != cam.name
    if otimizar:   # arvores LOD longe da camera + agua da fonte so se aparece (sem perda visivel; ver otimizar_render.py)
        import otimizar_render; otimizar_render.preparar_camera(cam)
    set_ajuste(HazeQtd=PRESETS[modo].get('haze', AJ_DEF['HazeQtd']) * cam.get('nevoa', 1.0))
    apontar_sol(cam, rel); volume(vol, cam, raio=raio_vol)
    st = None
    sd = sol_atual(); ptela = tela(cam.matrix_world.translation + sd * 5000, cam)
    na_frente = (cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))).dot(sd) > 0
    if feixes or (feixes is None and na_frente and -0.25 < ptela[0] < 1.25 and -0.25 < ptela[1] < 1.25): st = ptela
    comp(modo, st, ptela if na_frente else None)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, pct
    sc.eevee.taa_render_samples = amostras; sc.render.image_settings.file_format = 'PNG'
    os.makedirs(DIR_PREV, exist_ok=True)
    sc.render.filepath = os.path.join(DIR_PREV, f'{nome}_{modo}{sufixo}.png')
    t = time.time(); bpy.ops.render.render(write_still=True)
    return dict(s=round(time.time() - t, 1), feixes=st)
