# build_slime_C.py — modo C: visual do estilo 2.5D (9B), mas cenario 100% 3D toon, sem nenhuma imagem PNG.
#  - toon_env(): material de cenario em degraus + variacao "pincelada" + perspectiva atmosferica por distancia da camera
#  - ceu em gradiente procedural, nuvens 3D toon, morros, vila, arvores e grama 3D; a grama some aos poucos com a distancia
#  - slime: transparente, reflete o ambiente (glossy com fresnel), brilho interno, aro limao e highlights em degrau
#  - heroi: duas luzes de recorte atras para acender as bordas das roupas
import bpy, bmesh, math, random, importlib, sys
from mathutils import Vector, noise
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import build_slime_frame as SF
importlib.reload(SF)
hexcol, new_mat, obj_from_bm, coll = SF.hexcol, SF.new_mat, SF.obj_from_bm, SF.coll
CAM = Vector((0, -3.6, 0.84))
HAZE = '#CFE4F6'


def toon_env(name, cores, pos=(0.12, 0.45), brush=0.10, brush_scale=0.6, haze=(25, 320, 0.78), rim=None, dots=0):
    """cores: (sombra, medio, luz). brush: variacao de valor tipo pincelada. haze: (d0, d1, max) perspectiva atmosferica."""
    m, n, l = new_mat(name); n.clear()
    out = n.new('ShaderNodeOutputMaterial'); dif = n.new('ShaderNodeBsdfDiffuse'); s2r = n.new('ShaderNodeShaderToRGB')
    l.new(dif.outputs[0], s2r.inputs[0]); bw = n.new('ShaderNodeRGBToBW'); l.new(s2r.outputs[0], bw.inputs[0])
    ramp = n.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'; l.new(bw.outputs[0], ramp.inputs[0])
    els = ramp.color_ramp.elements; els[0].color = hexcol(cores[0]); els[1].position = pos[1]; els[1].color = hexcol(cores[2])
    e = els.new(pos[0]); e.color = hexcol(cores[1])
    col = ramp.outputs[0]
    if brush:
        tc = n.new('ShaderNodeTexCoord'); nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = brush_scale
        nz.inputs['Detail'].default_value = 3; nz.inputs['Roughness'].default_value = 0.7
        try: nz.inputs['Distortion'].default_value = 1.5
        except Exception: pass
        l.new(tc.outputs['Object'], nz.inputs['Vector'])
        mr = n.new('ShaderNodeMapRange'); mr.inputs[3].default_value = 1 - brush; mr.inputs[4].default_value = 1 + brush
        l.new(nz.outputs['Fac'], mr.inputs[0])
        sc = n.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; l.new(col, sc.inputs[0]); l.new(mr.outputs[0], sc.inputs['Scale'])
        col = sc.outputs[0]
    if dots:
        tc2 = n.new('ShaderNodeTexCoord'); vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = dots
        l.new(tc2.outputs['Object'], vo.inputs['Vector'])
        dsel = n.new('ShaderNodeMath'); dsel.operation = 'LESS_THAN'; dsel.inputs[1].default_value = 0.12; l.new(vo.outputs['Distance'], dsel.inputs[0])
        sep = n.new('ShaderNodeSeparateColor'); l.new(vo.outputs['Color'], sep.inputs[0])
        rsel = n.new('ShaderNodeMath'); rsel.operation = 'GREATER_THAN'; rsel.inputs[1].default_value = 0.72; l.new(sep.outputs[0], rsel.inputs[0])
        both = n.new('ShaderNodeMath'); both.operation = 'MULTIPLY'; l.new(dsel.outputs[0], both.inputs[0]); l.new(rsel.outputs[0], both.inputs[1])
        pr = n.new('ShaderNodeValToRGB'); pr.color_ramp.interpolation = 'CONSTANT'; l.new(sep.outputs[1], pr.inputs[0])
        pe = pr.color_ramp.elements; pe[0].color = hexcol('#FFFFFF'); pe[1].position = 0.75; pe[1].color = hexcol('#FF9CC4')
        for p_, h_ in ((0.35, '#FFE04A'), (0.55, '#B58CF0')): e2 = pe.new(p_); e2.color = hexcol(h_)
        mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; l.new(both.outputs[0], mx.inputs[0]); l.new(col, mx.inputs[6]); l.new(pr.outputs[0], mx.inputs[7])
        col = mx.outputs[2]
    if rim:
        lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.3
        st = n.new('ShaderNodeMath'); st.operation = 'GREATER_THAN'; st.inputs[1].default_value = 0.75; l.new(lw.outputs['Facing'], st.inputs[0])
        mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[7].default_value = hexcol(rim)
        l.new(st.outputs[0], mx.inputs[0]); l.new(col, mx.inputs[6]); col = mx.outputs[2]
    if haze:
        cd = n.new('ShaderNodeCameraData'); hm = n.new('ShaderNodeMapRange')
        hm.inputs[1].default_value = haze[0]; hm.inputs[2].default_value = haze[1]; hm.inputs[4].default_value = haze[2]
        l.new(cd.outputs['View Distance'], hm.inputs[0])
        mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[7].default_value = hexcol(HAZE)
        l.new(hm.outputs[0], mx.inputs[0]); l.new(col, mx.inputs[6]); col = mx.outputs[2]
    em = n.new('ShaderNodeEmission'); l.new(col, em.inputs[0]); l.new(em.outputs[0], out.inputs[0])
    m.diffuse_color = hexcol(cores[1]); return m


def blob(name, c, m, center, radii, n=5, seed=0, sub=2, wob=0.18):
    """Aglomerado de esferas deformadas por ruido (copas de arvore, nuvens, arbustos)."""
    rnd = random.Random(seed); bm = bmesh.new()
    for i in range(n):
        r = radii * rnd.uniform(0.6, 1.0)
        off = Vector((rnd.uniform(-1, 1) * radii * 0.9, rnd.uniform(-0.5, 0.5) * radii * 0.6, rnd.uniform(-0.3, 0.6) * radii * 0.7)) if i else Vector()
        g = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
        for v in g['verts']:
            d = v.co.normalized(); v.co = v.co * (1 + wob * noise.noise(d * 2.2 + Vector((seed, i, 0)))) + off
    return obj_from_bm(name, bm, c, m)


def scatter_fade(name, patch, inst, density, d0, d1, smin, smax, seed=0):
    """Como SF.scatter, mas a densidade e o tamanho caem entre d0 e d1 metros da camera (sem borda visivel)."""
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n, l = ng.nodes, ng.links
    gi = n.new('NodeGroupInput'); go = n.new('NodeGroupOutput')
    pos = n.new('GeometryNodeInputPosition'); dist = n.new('ShaderNodeVectorMath'); dist.operation = 'DISTANCE'
    dist.inputs[1].default_value = (CAM.x, CAM.y, 0); l.new(pos.outputs[0], dist.inputs[0])
    mr = n.new('ShaderNodeMapRange'); mr.inputs[1].default_value = d0; mr.inputs[2].default_value = d1
    mr.inputs[3].default_value = 1.0; mr.inputs[4].default_value = 0.0; l.new([o for o in dist.outputs if o.type == 'VALUE'][0], mr.inputs[0])
    sm = n.new('ShaderNodeMath'); sm.operation = 'POWER'; sm.inputs[1].default_value = 1.6; l.new(mr.outputs[0], sm.inputs[0])
    dm = n.new('ShaderNodeMath'); dm.operation = 'MULTIPLY'; dm.inputs[1].default_value = density; l.new(sm.outputs[0], dm.inputs[0])
    dp = n.new('GeometryNodeDistributePointsOnFaces'); dp.inputs['Seed'].default_value = seed
    l.new(gi.outputs[0], dp.inputs['Mesh']); l.new(dm.outputs[0], dp.inputs['Density'])
    oi = n.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = inst
    iop = n.new('GeometryNodeInstanceOnPoints')
    rr = n.new('FunctionNodeRandomValue'); rr.data_type = 'FLOAT_VECTOR'
    rr.inputs['Min'].default_value = (-0.25, -0.25, 0); rr.inputs['Max'].default_value = (0.25, 0.25, 6.283)
    rs = n.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'
    fl = [s for s in rs.inputs if s.type == 'VALUE' and s.name in ('Min', 'Max')]; fl[0].default_value = smin; fl[1].default_value = smax
    rs_out = [s for s in rs.outputs if s.type == 'VALUE'][0]
    # tamanho tambem diminui um pouco com a distancia
    mr2 = n.new('ShaderNodeMapRange'); mr2.inputs[1].default_value = d0; mr2.inputs[2].default_value = d1
    mr2.inputs[3].default_value = 1.0; mr2.inputs[4].default_value = 0.6; l.new([o for o in dist.outputs if o.type == 'VALUE'][0], mr2.inputs[0])
    ms = n.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; l.new(rs_out, ms.inputs[0]); l.new(mr2.outputs[0], ms.inputs[1])
    l.new(dp.outputs['Points'], iop.inputs['Points']); l.new(oi.outputs['Geometry'], iop.inputs['Instance'])
    l.new(rr.outputs[0], iop.inputs['Rotation']); l.new(ms.outputs[0], iop.inputs['Scale']); l.new(iop.outputs[0], go.inputs[0])
    md = patch.modifiers.new(name, 'NODES'); md.node_group = ng; return md


def grass_toon(name, base_hex, tip_hex):
    m, n, l = new_mat(name); n.clear()
    out = n.new('ShaderNodeOutputMaterial'); uv = n.new('ShaderNodeUVMap'); sp = n.new('ShaderNodeSeparateXYZ'); l.new(uv.outputs[0], sp.inputs[0])
    ramp = n.new('ShaderNodeValToRGB'); l.new(sp.outputs['Y'], ramp.inputs[0])
    ramp.color_ramp.elements[0].color = hexcol(base_hex); ramp.color_ramp.elements[1].color = hexcol(tip_hex)
    dif = n.new('ShaderNodeBsdfDiffuse'); s2r = n.new('ShaderNodeShaderToRGB'); l.new(dif.outputs[0], s2r.inputs[0])
    bw = n.new('ShaderNodeRGBToBW'); l.new(s2r.outputs[0], bw.inputs[0])
    lt = n.new('ShaderNodeMapRange'); lt.inputs[1].default_value = 0.05; lt.inputs[2].default_value = 0.2
    lt.inputs[3].default_value = 0.72; lt.inputs[4].default_value = 1.0; l.new(bw.outputs[0], lt.inputs[0])
    oi = n.new('ShaderNodeObjectInfo'); rv = n.new('ShaderNodeMapRange'); rv.inputs[3].default_value = 0.85; rv.inputs[4].default_value = 1.15
    l.new(oi.outputs['Random'], rv.inputs[0])
    m1 = n.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; l.new(lt.outputs[0], m1.inputs[0]); l.new(rv.outputs[0], m1.inputs[1])
    sc = n.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; l.new(ramp.outputs[0], sc.inputs[0]); l.new(m1.outputs[0], sc.inputs['Scale'])
    em = n.new('ShaderNodeEmission'); l.new(sc.outputs[0], em.inputs[0]); l.new(em.outputs[0], out.inputs[0])
    try: m.use_backface_culling = False
    except Exception: pass
    return m


def ceu():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('ceu_C'); sc.world = w; w.use_nodes = True; nt = w.node_tree; n, l = nt.nodes, nt.links
    bg = n['Background']; tc = n.new('ShaderNodeTexCoord'); sp = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Generated'], sp.inputs[0])
    lp = n.new('ShaderNodeLightPath')
    ramp = n.new('ShaderNodeValToRGB'); l.new(sp.outputs['Z'], ramp.inputs[0])
    # Generated do mundo vai de -1 a 1 (horizonte = 0)
    els = ramp.color_ramp.elements; els[0].position = 0.0; els[0].color = hexcol('#CFE9FF'); els[1].position = 0.5; els[1].color = hexcol('#2B7FE2')
    for p_, h_ in ((0.025, '#9ACDF9'), (0.12, '#5FAAF2'), (0.3, '#3B90EA')): e = els.new(p_); e.color = hexcol(h_)
    # camera ve o gradiente forte; para iluminar, um azul claro suave
    mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; l.new(lp.outputs['Is Camera Ray'], mx.inputs[0])
    mx.inputs[6].default_value = hexcol('#BFD8FF'); l.new(ramp.outputs[0], mx.inputs[7])
    l.new(mx.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = 1.0


def modo_C():
    sc = bpy.context.scene; c = coll('CENA_C'); random.seed(7)
    ceu()
    # --- chao e morros (camadas: gramado perto, colinas medias, montanhas ao fundo)
    m_chao = toon_env('chao_C', ('#3E8A2A', '#5FAE34', '#86C93F'), brush=0.12, brush_scale=0.35, haze=(18, 260, 0.7), dots=1.2)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=240, y_segments=240, size=300)
    for v in bm.verts:
        x, y = v.co.x, v.co.y + 270
        # relevo planejado: plano ate ~50 m, depois colinas que crescem com a distancia (elevacao ~3 graus vista da camera)
        d = math.hypot(x, y + 3.6); n01 = noise.noise(Vector((x / 60, y / 40, 0))) * 0.5 + 0.5
        h = max(0.0, d - 50) * 0.055 * (0.45 + 0.9 * n01) + max(0.0, d - 50) * 0.01 * noise.noise(Vector((x / 15, y / 15, 3)))
        h += 9 * math.exp(-(((x + 24) / 22) ** 2 + ((y - 100) / 16) ** 2))   # colina da vila (esquerda)
        v.co = (x, y, h + noise.noise(Vector((x / 4, y / 4, 7))) * 0.05)
    chao = obj_from_bm('chao_C', bm, c, m_chao)
    m_mont = toon_env('montanha_C', ('#4E7F9E', '#6E9FBC', '#9CC6DC'), pos=(0.2, 0.55), brush=0.06, brush_scale=0.05, haze=(150, 800, 0.35))
    for i, (cx, cy, s) in enumerate(((-260, 520, 110), (-60, 600, 140), (160, 560, 120), (330, 500, 90))):
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=160, y_segments=80, size=1)
        for v in bm.verts:
            x, y = v.co.x * s * 3, v.co.y * s
            r = math.hypot(v.co.x * 2.2, v.co.y * 2)
            v.co = (cx + x, cy + y, max(0, 1 - r) ** 1.3 * s * (0.8 + 0.3 * noise.noise(Vector((x / 60, y / 60, i)))) + max(0, 1 - r) * s * 0.25 * abs(noise.noise(Vector((x / 22, y / 22, i + 9)))))
        obj_from_bm(f'montanha_{i}', bm, c, m_mont)
    def chao_z(x, y):
        ok, loc, *_ = chao.ray_cast(Vector((x, y, 300)), Vector((0, 0, -1)))
        return loc.z if ok else 0
    # --- arvores redondas e pinheiros nas colinas (como na ref)
    m_copa = toon_env('copa_C', ('#2D6E2C', '#4A9A38', '#78C44A'), brush=0.1, brush_scale=1.5, haze=(25, 260, 0.75), rim='#B8F07A')
    m_pinho = toon_env('pinho_C', ('#1F5A33', '#2F7A41', '#4C9A52'), brush=0.06, haze=(25, 260, 0.75))
    m_tronco = toon_env('tronco_C', ('#4A2F1C', '#6B4428', '#8A5A36'), brush=0.05, haze=(25, 260, 0.75))
    for i in range(220):
        x, y = random.uniform(-110, 110), random.uniform(40, 220)
        if abs(x + 24) < 13 and 85 < y < 118: continue
        if abs(x) < 0.32 * y and (y < 110 or abs(x) < 0.12 * y): continue   # centro aberto atras do heroi
        z = chao_z(x, y); s = random.uniform(2.2, 4.2) * (1 + y / 160)
        if x > 15 and random.random() < 0.7:
            for j in range(3):
                bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=s * (0.75 - 0.18 * j), radius2=0, depth=s * 1.3)
                o = obj_from_bm(f'pinho_{i}_{j}', bm, c, m_pinho); o.location = (x, y, z + s * (0.9 + 0.55 * j))
        else:
            o = blob(f'arvore_{i}', c, m_copa, (0, 0, 0), s, n=4, seed=i, sub=2); o.location = (x, y, z + s * 1.5)
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.14 * s, radius2=0.1 * s, depth=s * 1.2)
        t = obj_from_bm(f'tronco_{i}', bm, c, m_tronco); t.location = (x, y, z + s * 0.6)
    # arbustos perto, dando volume ao gramado medio
    m_arb = toon_env('arbusto_C', ('#2F7A2A', '#4FA236', '#7CC548'), brush=0.1, brush_scale=2, haze=(15, 200, 0.7), rim='#C2F584')
    for i in range(8):
        y = random.uniform(22, 50); x = random.choice((-1, 1)) * random.uniform(0.32 * y, 0.5 * y)
        o = blob(f'arbusto_{i}', c, m_arb, (0, 0, 0), random.uniform(0.5, 1.1), n=3, seed=100 + i, sub=2); o.location = (x, y, chao_z(x, y) + 0.3)
    # --- vila na colina da esquerda: casas com beiral, chamine, torre com ameias
    m_par = toon_env('parede_C', ('#C9B79A', '#E6D7BC', '#FFF4DE'), brush=0.04, haze=(25, 260, 0.72))
    m_tel = toon_env('telha_C', ('#9A3324', '#C64A31', '#E86A45'), brush=0.06, haze=(25, 260, 0.72))
    m_ped = toon_env('pedra_C', ('#8E8577', '#B3A894', '#D6CCB6'), brush=0.08, haze=(25, 260, 0.72))
    m_azul = toon_env('teto_torre_C', ('#3B4E85', '#54689E', '#7A8FC0'), brush=0.04, haze=(25, 260, 0.72))
    vx, vy = -24, 100
    for i in range(30):
        x, y = vx + random.uniform(-16, 16), vy + random.uniform(-10, 10)
        if math.hypot(x - vx, y - vy - 4) < 4: continue
        z = chao_z(x, y); wdt, dep, hh = random.uniform(2.6, 4.2), random.uniform(2.6, 4), random.uniform(2.2, 3.6)
        rot = random.uniform(-0.4, 0.4)
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(wdt, dep, hh), verts=bm.verts)
        o = obj_from_bm(f'casa_{i}', bm, c, m_par, smooth=False); o.location = (x, y, z + hh / 2 - 0.3); o.rotation_euler.z = rot
        ov = 0.35; rh = hh * random.uniform(0.6, 0.9)
        bm = bmesh.new(); P = [(-wdt / 2 - ov, -dep / 2 - ov, 0), (wdt / 2 + ov, -dep / 2 - ov, 0), (wdt / 2 + ov, dep / 2 + ov, 0), (-wdt / 2 - ov, dep / 2 + ov, 0), (-wdt / 2 - ov, 0, rh), (wdt / 2 + ov, 0, rh)]
        vs = [bm.verts.new(p) for p in P]
        bm.faces.new((vs[0], vs[1], vs[5], vs[4])); bm.faces.new((vs[2], vs[3], vs[4], vs[5])); bm.faces.new((vs[1], vs[2], vs[5])); bm.faces.new((vs[3], vs[0], vs[4]))
        r = obj_from_bm(f'telhado_{i}', bm, c, m_tel, smooth=False); r.location = (x, y, z + hh - 0.3); r.rotation_euler.z = rot
        if random.random() < 0.5:
            bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(0.5, 0.5, 1.4), verts=bm.verts)
            ch = obj_from_bm(f'chamine_{i}', bm, c, m_ped, smooth=False); ch.location = (x + wdt * 0.25, y, z + hh + rh * 0.6); ch.rotation_euler.z = rot
    z = chao_z(vx, vy + 4)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=2.4, radius2=2.2, depth=16)
    o = obj_from_bm('torre_C', bm, c, m_ped); o.location = (vx, vy + 4, z + 7.5)
    for k in range(10):
        a = 2 * math.pi * k / 10; bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(0.7, 0.5, 0.8), verts=bm.verts)
        o = obj_from_bm(f'ameia_{k}', bm, c, m_ped, smooth=False); o.location = (vx + 2.5 * math.cos(a), vy + 4 + 2.5 * math.sin(a), z + 15.9); o.rotation_euler.z = a
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=2.0, radius2=0, depth=6)
    o = obj_from_bm('torre_teto_C', bm, c, m_azul); o.location = (vx, vy + 4, z + 19)
    # --- nuvens 3D toon (branco com sombra azulada), longe e desfocadas pelo DOF
    m_nuv = toon_env('nuvem_C', ('#9DBDE6', '#D2E5F8', '#FFFFFF'), pos=(0.28, 0.62), brush=0.03, haze=None)
    for k, (cx, cy, cz, s) in enumerate(((-150, 520, 150, 34), (130, 560, 210, 44), (-40, 600, 95, 22), (230, 480, 100, 26), (-260, 470, 230, 30), (40, 640, 280, 40))):
        for j in range(3):
            o = blob(f'nuvem_{k}_{j}', c, m_nuv, (0, 0, 0), s * random.uniform(0.7, 1.0), n=6, seed=300 + k * 10 + j, sub=3, wob=0.12)
            o.location = (cx + (j - 1) * s * 1.3, cy, cz + random.uniform(-0.2, 0.3) * s); o.scale.z = 0.62
            o.visible_shadow = False
    # --- grama e flores 3D com densidade sumindo aos poucos (sem emenda)
    m_g = grass_toon('grama_C', '#2E6E22', '#9AD64A')
    lam = SF.blade_obj('lamina_C', 0.17, 0.016, c, m_g)
    flor = SF.flower_obj('flor_C', c, SF.flower_mat('flor_C'))
    p1 = SF.patch_obj('grama_C', SF.frustum_patch(c, 0.9, 16.0, margin=1.5), c); scatter_fade('gn_grama_C', p1, lam, 2200, 4.5, 15.0, 0.7, 1.5, 7)
    p2 = SF.patch_obj('flores_C', SF.frustum_patch(c, 0.9, 14.0, margin=1.5), c); scatter_fade('gn_flores_C', p2, flor, 45, 4.0, 13.0, 1.0, 1.6, 8)
    anel = [(math.cos(a) * 1.05, math.sin(a) * 0.86) for a in [2 * math.pi * i / 24 for i in range(24)]]
    p3 = SF.patch_obj('grama_pe_slime_C', anel, c); SF.scatter('gn_pe_slime_C', p3, lam, 500, 0.6, 1.2, 9)
    for p in (p1, p2, p3): p.data.materials.append(m_g)
    slime_C(); luzes_C(); rim_heroi()
    r = sc.render; r.engine = 'BLENDER_EEVEE'; ee = sc.eevee
    for a, v in (('taa_render_samples', 32), ('use_raytracing', True), ('use_shadows', True), ('use_gtao', False), ('use_bloom', True)):
        try: setattr(ee, a, v)
        except Exception: pass
    try: ee.ray_tracing_options.resolution_scale = '1'
    except Exception: pass
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.camera.data.dof.aperture_fstop = 4.0


def slime_C():
    """Gelatina translucida: deixa ver o heroi, reflete ceu e grama, brilha por dentro, aro limao, highlights em degrau."""
    m, n, l = new_mat('slime_C'); n.clear()
    out = n.new('ShaderNodeOutputMaterial')
    lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    tr = n.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = hexcol('#E4FFA6')
    # aro: degraus de limao so na borda
    dif = n.new('ShaderNodeBsdfDiffuse'); s2r = n.new('ShaderNodeShaderToRGB'); l.new(dif.outputs[0], s2r.inputs[0])
    bw = n.new('ShaderNodeRGBToBW'); l.new(s2r.outputs[0], bw.inputs[0])
    ramp = n.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'; l.new(bw.outputs[0], ramp.inputs[0])
    els = ramp.color_ramp.elements; els[0].color = hexcol('#54B81F'); els[1].position = 0.5; els[1].color = hexcol('#C4F75A')
    e = els.new(0.15); e.color = hexcol('#8EDB30')
    emr = n.new('ShaderNodeEmission'); l.new(ramp.outputs[0], emr.inputs[0])
    edge = n.new('ShaderNodeMapRange'); edge.inputs[1].default_value = 0.35; edge.inputs[2].default_value = 0.9
    edge.inputs[3].default_value = 0.05; edge.inputs[4].default_value = 0.85; l.new(lw.outputs['Facing'], edge.inputs[0])
    mix = n.new('ShaderNodeMixShader'); l.new(edge.outputs[0], mix.inputs[0]); l.new(tr.outputs[0], mix.inputs[1]); l.new(emr.outputs[0], mix.inputs[2])
    # reflexo do ambiente (ceu em cima, grama embaixo)
    gl = n.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.04
    fr = n.new('ShaderNodeMapRange'); fr.inputs[3].default_value = 0.10; fr.inputs[4].default_value = 0.75; l.new(lw.outputs['Fresnel'], fr.inputs[0])
    gmul = n.new('ShaderNodeMixShader'); l.new(fr.outputs[0], gmul.inputs[0]); n_tr0 = n.new('ShaderNodeBsdfTransparent'); n_tr0.inputs[0].default_value = (0, 0, 0, 1)
    # mix(preto-transparente, glossy) com fator fresnel = glossy * fresnel, somado depois
    l.new(n_tr0.outputs[0], gmul.inputs[1]); l.new(gl.outputs[0], gmul.inputs[2])
    # brilho interno
    glow = n.new('ShaderNodeEmission'); glow.inputs[0].default_value = hexcol('#A6F23E'); glow.inputs[1].default_value = 0.22
    # highlights em degrau (sol e preenchimento)
    gh = n.new('ShaderNodeBsdfGlossy'); gh.inputs['Roughness'].default_value = 0.12
    g2r = n.new('ShaderNodeShaderToRGB'); l.new(gh.outputs[0], g2r.inputs[0]); gbw = n.new('ShaderNodeRGBToBW'); l.new(g2r.outputs[0], gbw.inputs[0])
    gst = n.new('ShaderNodeMath'); gst.operation = 'GREATER_THAN'; gst.inputs[1].default_value = 6.0; l.new(gbw.outputs[0], gst.inputs[0])
    gsm = n.new('ShaderNodeMath'); gsm.operation = 'MULTIPLY'; gsm.inputs[1].default_value = 3.0; l.new(gst.outputs[0], gsm.inputs[0])
    hl = n.new('ShaderNodeEmission'); hl.inputs[0].default_value = (1, 1, 0.94, 1); l.new(gsm.outputs[0], hl.inputs[1])
    a1 = n.new('ShaderNodeAddShader'); l.new(mix.outputs[0], a1.inputs[0]); l.new(gmul.outputs[0], a1.inputs[1])
    a2 = n.new('ShaderNodeAddShader'); l.new(a1.outputs[0], a2.inputs[0]); l.new(glow.outputs[0], a2.inputs[1])
    a3 = n.new('ShaderNodeAddShader'); l.new(a2.outputs[0], a3.inputs[0]); l.new(hl.outputs[0], a3.inputs[1])
    l.new(a3.outputs[0], out.inputs[0])
    for a, v in (('surface_render_method', 'BLENDED'), ('use_backface_culling', True), ('show_transparent_back', False)):
        try: setattr(m, a, v)
        except Exception: pass
    contorno = SF.hull_mat('contorno_slime_C', '#3C7E1C')
    for nm in ('slime', 'slime_gota'):
        o = bpy.data.objects[nm]; o.data.materials.append(m); o.visible_shadow = False
        SF.add_hull(o, contorno, 0.012 if nm == 'slime' else 0.005)
    # sombra de contato no gramado (so projeta sombra, nao aparece)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=16, radius=1)
    for v in bm.verts: v.co = (v.co.x * SF.SLIME_W * 0.97, v.co.y * SF.SLIME_D * 0.97, max(v.co.z, 0) * 0.5 + 0.01)
    sb = obj_from_bm('slime_sombra_C', bm, coll('SLIME'), SF.principled('sombra_C', '#6FBF2A', 0.5)); sb.visible_camera = False
    bol = SF.toon_mat('bolha_C', ('#C8F57E', '#EFFFC8', '#FFFFFF'))
    for o in bpy.data.collections['SLIME'].objects:
        if o.name.startswith('bolha'): o.data.materials.append(bol)


def luzes_C():
    sc = bpy.context.scene
    SF.sol(3.6, angle=2.0)
    # recorte: acende as bordas das roupas e do chapeu (quente pela esquerda, frio pela direita), atras do heroi
    for nome, loc, cor, e in (('RECORTE_quente', (-1.6, 1.6, 2.6), '#FFE2B0', 700), ('RECORTE_frio', (1.7, 1.4, 2.2), '#CFE6FF', 550)):
        d = bpy.data.lights.new(nome, 'AREA'); d.energy = e; d.size = 0.8; d.color = hexcol(cor)[:3]
        o = bpy.data.objects.new(nome, d); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0.03, -0.05, 1.3)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def rim_heroi(force=1.4, limiar=0.62):
    """Highlights nas bordas do figurino/chapeu (so nesta cena): emissao quente onde a superficie vira de lado para a camera."""
    obs = list(bpy.data.collections['FIG_aventureiro'].all_objects) + list(bpy.data.collections['ACC_chapeu'].all_objects) \
        + list(bpy.data.collections['ACC_espada'].all_objects)
    feitos = set()
    for o in obs:
        if o.type != 'MESH': continue
        for sl in o.material_slots:
            m = sl.material
            if not m or m.name in feitos or 'tinta' in m.name or not m.use_nodes: continue
            nt = m.node_tree; out = next((x for x in nt.nodes if x.bl_idname == 'ShaderNodeOutputMaterial'), None)
            if not out or not out.inputs['Surface'].links: continue
            src = out.inputs['Surface'].links[0].from_socket
            lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
            st = nt.nodes.new('ShaderNodeMapRange'); st.inputs[1].default_value = limiar; st.inputs[2].default_value = limiar + 0.08
            st.inputs[4].default_value = force; nt.links.new(lw.outputs['Facing'], st.inputs[0])
            em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = hexcol('#FFF0D6'); nt.links.new(st.outputs[0], em.inputs[1])
            ad = nt.nodes.new('ShaderNodeAddShader'); nt.links.new(src, ad.inputs[0]); nt.links.new(em.outputs[0], ad.inputs[1])
            nt.links.new(ad.outputs[0], out.inputs['Surface']); feitos.add(m.name)
    return sorted(feitos)
