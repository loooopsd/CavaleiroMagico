# slime_real.py — slime do canal na LUZ REAL (luz_real.py, EEVEE). Ref: biblioteca\refs\video02_flow\slime_folha.png
#  - corpo: gota (gumdrop) com base achatada; shape keys: inflar (fonte), murcho (sal), boca_aberta (engolir);
#    amassar/esticar pela escala do objeto (deformar()), assim o rosto acompanha
#  - material: gelatina limao translucida (transmissao + refracao por raytracing + absorcao verde no volume + brilho interno),
#    verniz espelhado (reflete o ceu HDRI), especular forte -> pega os brilhos/estrelas do pos da luz real
#  - bolhas dentro (vidro claro), presas ao corpo
#  - rosto = mesmo sistema do elenco (olhos/sobrancelhas/boca com shape keys, heroi_anim.set_expressao(pref='<nome>_')),
#    cada peca encostada na superficie por raycast; olhos pretos com ponto de brilho (ref)
#  - criar(nome, altura, loc): mini (pote ~0,25 m), normal (1,9 m: engole o heroi), gigante (~9 m), dividido (2 x 0,6)
import bpy, bmesh, math, random, sys, importlib
from mathutils import Vector, noise
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import build_heroi as BH

ALT_BASE = 1.9          # altura do slime "normal" (o heroi tem 1,62 m)
COR = '#8BE03A'

def hexcol(h): return BH.hexcol(h)

def _set(node, nome, v):
    try: node.inputs[nome].default_value = v
    except Exception: pass

def material():
    m = bpy.data.materials.get('slime_gelatina')
    if m: return m
    m = bpy.data.materials.new('slime_gelatina'); m.use_nodes = True
    nt = m.node_tree; n, l = nt.nodes, nt.links; b = n.get('Principled BSDF')
    _set(b, 'Base Color', hexcol('#A8F05A')); _set(b, 'Roughness', 0.06); _set(b, 'IOR', 1.36)
    _set(b, 'Transmission Weight', 0.82); _set(b, 'Subsurface Weight', 0.25); _set(b, 'Subsurface Radius', (0.4, 0.9, 0.2))
    _set(b, 'Coat Weight', 1.0); _set(b, 'Coat Roughness', 0.02); _set(b, 'Specular IOR Level', 0.8)
    _set(b, 'Emission Color', hexcol('#7FE02C')); _set(b, 'Emission Strength', 0.12)
    # cor mais densa no miolo (visto de frente) e mais clara/limao na borda
    lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.4
    rp = n.new('ShaderNodeValToRGB'); l.new(lw.outputs['Facing'], rp.inputs[0])
    e = rp.color_ramp.elements; e[0].color = hexcol('#6CCB22'); e[1].color = hexcol('#D8FF8A'); e[1].position = 0.95
    l.new(rp.outputs[0], b.inputs['Base Color'])
    # leve ondulacao na superficie (gelatina nao e lisa como vidro)
    tc = n.new('ShaderNodeTexCoord'); nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 3
    l.new(tc.outputs['Object'], nz.inputs['Vector'])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.08; l.new(nz.outputs['Fac'], bp.inputs['Height'])
    l.new(bp.outputs['Normal'], b.inputs['Normal'])
    # volume: absorcao verde (profundidade) + leve brilho interno
    out = n.get('Material Output')
    va = n.new('ShaderNodeVolumeAbsorption'); va.inputs['Color'].default_value = hexcol('#9BE85A'); va.inputs['Density'].default_value = 0.9
    ve = n.new('ShaderNodeEmission'); ve.inputs['Color'].default_value = hexcol('#8BEA3A'); ve.inputs['Strength'].default_value = 0.0
    l.new(va.outputs[0], out.inputs['Volume'])
    for a, v in (('surface_render_method', 'DITHERED'), ('use_raytrace_refraction', True), ('use_backface_culling', False),
                 ('thickness_mode', 'SPHERE'), ('volume_intersection_method', 'FAST')):
        try: setattr(m, a, v)
        except Exception: pass
    m.diffuse_color = hexcol(COR)
    return m

def mat_bolha():
    m = bpy.data.materials.get('slime_bolha')
    if m: return m
    m = bpy.data.materials.new('slime_bolha'); m.use_nodes = True; b = m.node_tree.nodes.get('Principled BSDF')
    _set(b, 'Base Color', hexcol('#F2FFE0')); _set(b, 'Roughness', 0.0); _set(b, 'Transmission Weight', 1.0); _set(b, 'IOR', 0.8)
    _set(b, 'Coat Weight', 1.0); _set(b, 'Specular IOR Level', 1.0)
    try: m.use_raytrace_refraction = True; m.surface_render_method = 'DITHERED'
    except Exception: pass
    return m

W = 0.62   # meia largura (altura = 1): largura/altura ~1,25 como na ref

def perfil(t):
    """t: 0 (polo de baixo) .. 1 (topo). Retorna (raio, z). Base chata com borda arredondada, bojo baixo, cupula."""
    if t < 0.14:   # disco da base
        return W * 0.86 * (t / 0.14), 0.0
    s = (t - 0.14) / 0.86
    if s < 0.18: r = W * (0.86 + 0.14 * math.sin(s / 0.18 * math.pi / 2)); z = 0.20 * (1 - math.cos(s / 0.18 * math.pi / 2))
    else:
        u = (s - 0.18) / 0.82; r = W * max(0.0, math.cos(u * math.pi / 2)) ** 0.85; z = 0.20 + 0.80 * math.sin(u * math.pi / 2)
    return r, z

def corpo(nome, coll):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co; t = (math.asin(max(-1, min(1, z))) + math.pi / 2) / math.pi
        rho = math.hypot(x, y); d = (x / rho, y / rho) if rho > 1e-6 else (0.0, 0.0)
        r, zz = perfil(t)
        v.co = Vector((d[0] * r, d[1] * r * 0.92, zz))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(material())
    ob = bpy.data.objects.new(nome, me); coll.objects.link(ob)
    ob.shape_key_add(name='Basis', from_mix=False)
    vs = [Vector(v.co) for v in me.vertices]
    def key(n, fn, smin=0.0):
        kb = ob.shape_key_add(name=n, from_mix=False); kb.slider_min = smin
        for i, co in enumerate(vs): kb.data[i].co = fn(co)
        kb.value = 0.0
    key('inflar', lambda c: Vector((c.x * 1.08, c.y * 1.08, c.z * 1.04)))
    def murcho(c):
        r = math.hypot(c.x, c.y); a = math.atan2(c.y, c.x)
        ond = 1 + 0.18 * math.sin(a * 7) + 0.10 * noise.noise(Vector((c.x * 3, c.y * 3, 0.5)))
        rr = r * 1.55 * ond
        zz = c.z * 0.16 + 0.05 * max(0, noise.noise(Vector((c.x * 6, c.y * 6, c.z * 6)))) * c.z
        return Vector((rr * math.cos(a), rr * math.sin(a) * 0.95, zz))
    key('murcho', murcho)
    def boca(c):   # abre a frente (engolir): puxa a parte da frente-baixo para fora e para cima
        f = max(0.0, -c.y / (W * 0.92)) ** 2 * max(0.0, 1 - abs(c.z - 0.45) / 0.45)
        return c + Vector((0, -0.25 * f, 0.10 * f))
    key('boca_aberta', boca)
    md = ob.modifiers.new('Subdiv', 'SUBSURF'); md.levels = 1; md.render_levels = 2
    ob.visible_shadow = True
    return ob

def bolhas(ob, coll, n=26, seed=4):
    rnd = random.Random(seed); out = []
    m = mat_bolha()
    for i in range(n):
        h = rnd.uniform(0.12, 0.8); larg = W * 0.75 * (1 - h * 0.6)
        a = rnd.uniform(0, 2 * math.pi); r = larg * math.sqrt(rnd.random())
        rad = rnd.choice((0.012, 0.018, 0.025, 0.035, 0.05))
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=rad)
        me = bpy.data.meshes.new(f'{ob.name}_bolha{i}'); bm.to_mesh(me); bm.free()
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(m)
        b = bpy.data.objects.new(me.name, me); coll.objects.link(b)
        b.location = (r * math.cos(a), r * math.sin(a) * 0.8, h); b.parent = ob; b.visible_shadow = False
        b['bolha_fase'] = rnd.random(); out.append(b)
    return out

NE = BH.NE
def _oval(c, rx, ry, dx=0, dy=0, flat_top=None):
    pts = BH.ellipse((c[0] + dx, c[1] + dy), rx, ry, NE, a0=math.pi)
    if flat_top is not None: pts = [(x, max(y, c[1] + dy - flat_top)) for x, y in pts]
    return pts

def olho_slime(c):
    """olho preto oval com ponto de brilho branco (ref do slime). Chaves com os mesmos nomes do heroi."""
    def E(rx, ry, dx=0, dy=0, flat=None, brilho=True):
        hl = _oval((c[0] - rx * 0.35 + dx, c[1] - ry * 0.4 + dy), rx * 0.28, ry * 0.22) if brilho else _oval((c[0] + dx, c[1] + dy), 0.3, 0.3)
        return [_oval(c, rx, ry, dx, dy, flat), hl]
    return {'Basis': E(8, 11), 'panico': E(5, 5, dy=1), 'semicerrado': E(8.5, 10, dy=2, flat=3, brilho=False),
            'piscar': E(9, 1.2, dy=3, brilho=False), 'olhar_x': E(8, 11, dx=4), 'olhar_y': E(8, 11, dy=-4)}

def rosto(ob, coll, pre, escala=2.2, z_centro=0.60):
    """Rosto do elenco (px do heroi) escalado na frente do slime; cada peca encostada na superficie (raycast)."""
    tinta = BH.mat('slime_tinta', '#183010', 0.95)
    branco = BH.mat('slime_brilho_olho', '#FFFFFF', 0.2)
    E = bpy.data.objects.new(f'{pre}_rosto', None); coll.objects.link(E)
    cx, cz = BH.P(345, 192)
    E.parent = ob; E.scale = (escala, escala, escala); E.location = (0, 0, z_centro)   # E fica no centro do rosto (gira em volta dele)
    E.rotation_mode = 'XYZ'
    partes = []
    for s, c in (('R', (320, 194)), ('L', (370, 194))):
        partes.append(BH.face_part(f'{pre}_olho.{s}', olho_slime(c), 0.0, [tinta, branco], [0, 1], [0.0, -0.002], coll))
        partes.append(BH.face_part(f'{pre}_sobrancelha.{s}', BH.brow_shapes(s), 0.0, [tinta], [0], [0.0], coll))
    partes.append(BH.face_part(f'{pre}_boca', BH.mouth_shapes(), 0.0, [tinta], [0], [0.0], coll))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    def sup(lx, lz):
        ok, loc, nrm, idx = ob.ray_cast(Vector((lx, -5.0, lz)), Vector((0, 1, 0)), depsgraph=dg)
        return loc.y if ok else -W * 0.6
    for p in partes:
        p.parent = E; p.location = (-cx, 0.0, -cz)
        # cada vertice (e cada shape key) encostado na curva do corpo: a peca acompanha a superficie e nao afunda
        me = p.data
        # triangula enquanto ainda e plano (arco concavo de sobrancelha vira caixa se o ngon entortar)
        import bmesh as _bm
        bm = _bm.new(); bm.from_mesh(me); _bm.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='EAR_CLIP'); bm.to_mesh(me); bm.free()
        blocos = list(me.shape_keys.key_blocks) if me.shape_keys else [None]
        for kb in blocos:
            pts = kb.data if kb else me.vertices
            for v in pts:
                lx, lz = (v.co.x - cx) * escala, z_centro + (v.co.z - cz) * escala
                v.co.y = (sup(lx, lz) - 0.012) / escala + v.co.y
        me.update()
        p.visible_shadow = False
    return E, partes

def criar(nome='slime', altura=ALT_BASE, loc=(0, 0, 0), coll=None, com_rosto=True, n_bolhas=26):
    sc = bpy.context.scene
    C = coll or bpy.data.collections.get('SLIMES') or bpy.data.collections.new('SLIMES')
    if C.name not in [c.name for c in sc.collection.children_recursive] and C is not sc.collection: sc.collection.children.link(C)
    CC = bpy.data.collections.new(nome.upper()); C.children.link(CC)
    ob = corpo(nome, CC); ob['slime'] = 1
    bolhas(ob, CC, n_bolhas)
    if com_rosto: rosto(ob, CC, nome)
    ob.scale = (altura, altura, altura); ob.location = loc; ob['alt'] = altura
    return ob

def set_forma(ob, frame, **vals):
    """keyframe das shape keys: set_forma(ob, f, murcho=1.0). murcho tambem desce o rosto para a poca."""
    for k, v in vals.items():
        kb = ob.data.shape_keys.key_blocks[k]; kb.value = v; kb.keyframe_insert('value', frame=frame)
        if k == 'murcho':
            # rosto deita sobre a poca (olha para cima), bolhas descem e espalham
            E = bpy.data.objects.get(ob.name + '_rosto')
            if E:
                if 'z0' not in E: E['z0'] = E.location.z; E['y0'] = E.location.y
                E.location.z = E['z0'] + (-0.80) * v; E.location.y = E['y0'] + 0.014 * v
                E.rotation_euler.x = -1.1 * v
                E.keyframe_insert('location', frame=frame); E.keyframe_insert('rotation_euler', frame=frame)
            for b in [c for c in ob.children if c.name.startswith(ob.name + '_bolha')]:
                if 'p0' not in b: b['p0'] = list(b.location)
                p0 = Vector(b['p0']); b.location = (p0.x * (1 + 0.5 * v), p0.y * (1 + 0.5 * v), p0.z * (1 - 0.82 * v))
                b.keyframe_insert('location', frame=frame)

def deformar(ob, frame, amassar=0.0, esticar=0.0):
    """amassar 0..1 (achata e alarga), esticar 0..1 (afina e sobe). Volume ~constante."""
    a = ob.get('alt', ob.scale[2]); ob['alt'] = a
    sz = (1 - 0.32 * amassar) * (1 + 0.32 * esticar); sxy = 1 / math.sqrt(sz)
    ob.scale = (a * sxy, a * sxy, a * sz); ob.keyframe_insert('scale', frame=frame)

def tremer_bolhas(ob, f0, f1, amp=0.02):
    """bolhas sobem devagar e balancam (keyframes a cada 6 quadros)"""
    for b in [c for c in ob.children if c.name.startswith(ob.name + '_bolha')]:
        p0 = Vector(b.location); ph = b['bolha_fase'] * 6.28
        for f in range(f0, f1 + 1, 6):
            t = (f - f0) / 30.0
            b.location = p0 + Vector((amp * math.sin(t * 2 + ph), amp * math.cos(t * 1.7 + ph), (0.03 * t) % 0.25))
            b.keyframe_insert('location', frame=f)

def chao_grama(tam=60):
    """chao de prévia: grama PBR (Poly Haven leafy_grass)"""
    D = r'D:\medieval\biblioteca\texturas\leafy_grass\leafy_grass_'
    m = bpy.data.materials.new('prev_grama'); m.use_nodes = True; nt = m.node_tree; n, l = nt.nodes, nt.links; b = n.get('Principled BSDF')
    tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (tam / 3,) * 3
    l.new(tc.outputs['UV'], mp.inputs['Vector'])
    for suf, sock, cs in (('diff', 'Base Color', 'sRGB'), ('rough', 'Roughness', 'Non-Color')):
        t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(D + suf + '_1k.jpg', check_existing=True); t.image.colorspace_settings.name = cs
        l.new(mp.outputs[0], t.inputs['Vector']); l.new(t.outputs[0], b.inputs[sock])
    t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(D + 'disp_1k.jpg', check_existing=True); t.image.colorspace_settings.name = 'Non-Color'
    l.new(mp.outputs[0], t.inputs['Vector']); bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6
    l.new(t.outputs[0], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    bpy.ops.mesh.primitive_plane_add(size=tam); o = bpy.context.active_object; o.name = 'prev_chao'; o.data.materials.append(m)
    return o

def folha(out_png):
    """folha de prévia na luz real: 5 expressões + tamanhos/estados (como a ref)."""
    import luz_real as LR, heroi_anim as HA
    importlib.reload(LR)
    sc = bpy.context.scene; sc.frame_set(1)
    chao_grama()
    exprs = [('feliz', 'sorriso'), ('ofendido', None), ('bravo', None), ('cansado', None), ('panico', None)]
    for i, (ex, _) in enumerate(exprs):
        ob = criar(f'slime_e{i}', 1.0, ((i - 2) * 1.75, 2.2, 0))
        HA.set_expressao(ex, 1, dur=1, antecipa=False, pref=f'slime_e{i}_')
        if ex == 'panico': deformar(ob, 1, esticar=0.4)
        if ex == 'cansado': deformar(ob, 1, amassar=0.35)
    criar('slime_mini', 0.28, (-4.2, -0.6, 0))
    criar('slime_normal', ALT_BASE, (-1.9, 0.4, 0))
    a = criar('slime_div_a', 1.05, (0.5, -0.2, 0)); b = criar('slime_div_b', 0.95, (1.55, -0.1, 0))
    HA.set_expressao('bravo', 1, dur=1, antecipa=False, pref='slime_div_a_'); HA.set_expressao('maroto', 1, dur=1, antecipa=False, pref='slime_div_b_')
    m = criar('slime_murcho', 1.0, (3.6, -0.4, 0)); set_forma(m, 1, murcho=1.0); HA.set_expressao('cansado', 1, dur=1, antecipa=False, pref='slime_murcho_')
    g = criar('slime_gigante', 9.0, (2.0, 26.0, 0))
    sc.frame_set(2)
    cd = bpy.data.cameras.new('CAM_slime'); cd.lens = 32
    cam = bpy.data.objects.new('CAM_slime', cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (0, -9.5, 2.6); cam.rotation_euler = (math.radians(82), 0, 0)
    LR.ceu('dia'); LR.render('dia', 64); LR.apontar_sol(cam, 55); LR.comp('dia', None, LR.tela(cam.matrix_world.translation + LR.sol_atual() * 5000, cam))
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
    r.image_settings.file_format = 'PNG'; r.filepath = out_png
    return cam
