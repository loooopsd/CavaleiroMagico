# fonte_rochosa.py — fonte rochosa da praca (ref: biblioteca\refs\fonte_rochosa\ref_flow_op1.png).
#   Rochas: escaneamentos Poly Haven (rock_moss_set_02, boulder_01), empilhadas em cone por "queda" (raycast).
#   Agua: simulacao real Mantaflow (FLIP) — 3 bicas no alto descem pelas pedras ate a bacia; espuma e respingos.
#   montar(centro)        cria a colecao FONTE_ROCHOSA (rochas, borda, plantas, fluido: dominio + fluxos + obstaculos)
#   salvar_para_bake()    grava so a fonte num .blend separado (bake em segundo plano: bake_fonte.py)
#   ligar_cache()         aponta o dominio da cidade para o cache ja assado
import bpy, bmesh, math, random, os, sys, importlib
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import ph_plantas as PP

DIR = r'D:\medieval\biblioteca\cenarios\cidade_medieval\fonte_rochosa'
CACHE = os.path.join(DIR, 'cache')
R_BACIA = 2.9          # raio interno da bacia (borda de pedras em ~3.1)
NIVEL = 0.30           # altura da agua da bacia acima do chao da praca
FRAMES = (1, 300)      # 10 s a 30 fps
RES = 220              # resolucao do dominio (lado maior) -> ~3 cm por voxel
ROCHAS = {   # objeto do rock_moss_set_02 -> malha normalizada (pe no z=0)
    'r07': 'rock_moss_set_02_rock07', 'r10': 'rock_moss_set_02_rock10', 'r11': 'rock_moss_set_02_rock11',
    'r13': 'rock_moss_set_02_rock13', 'r12': 'rock_moss_set_02_rock12', 'r09': 'rock_moss_set_02_rock09', 'r08': 'rock_moss_set_02_rock08'}


def _col(nome, pai=None):
    c = bpy.data.collections.get(nome)
    if not c:
        c = bpy.data.collections.new(nome); (pai or bpy.context.scene.collection).children.link(c)
    return c


def _limpar():
    for nm in ('FONTE_ROCHOSA', 'FONTE_FLUIDO'):
        c = bpy.data.collections.get(nm)
        if c:
            for o in list(c.all_objects): bpy.data.objects.remove(o, do_unlink=True)


def _rocha(k):
    import ph_veg
    me = bpy.data.meshes.get('PHP_' + ROCHAS[k])
    if me: return me
    orig = ph_veg._toon_de
    ph_veg._toon_de = lambda mt, realce: orig(mt, {'sat': 1.05, 'val': 1.45})   # mesmo realce das rochas do kit
    try: me = PP.malha('rock_moss_set_02', ROCHAS[k], alt=None)
    finally: ph_veg._toon_de = orig
    return me


def _bvh(objs):
    bm = bmesh.new()
    for o in objs:
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world)
        me = bpy.data.meshes.new('_tmp'); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    tree = BVHTree.FromBMesh(bm); bm.free(); return tree


def _soltar(o, colocados, z_chao, afunda=0.22):
    """apoia a rocha o: desce ate encostar nas ja colocadas (raycast de varios pontos do pe) e afunda um pouco."""
    bpy.context.view_layer.update()
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    zmin = min(v.z for v in vs); h = max(v.z for v in vs) - zmin
    pe = [v for v in vs if v.z < zmin + 0.25 * h]
    tree = _bvh(colocados) if colocados else None
    alvo = z_chao
    if tree:
        for v in pe[::max(1, len(pe) // 40)]:
            hit = tree.ray_cast(Vector((v.x, v.y, 50.0)), Vector((0, 0, -1)))
            if hit[0] is not None: alvo = max(alvo, hit[0].z + (v.z - zmin))
    o.location.z += alvo - zmin - afunda * h
    bpy.context.view_layer.update()


def montar(centro=(0.0, 4.0, 0.12), seed=7):
    """cria a fonte rochosa em `centro` (x, y, z do chao da praca)."""
    _limpar(); rnd = random.Random(seed)
    cx, cy, z0 = centro
    root = _col('FONTE_ROCHOSA', bpy.data.collections.get('CIDADE')); flu = _col('FONTE_FLUIDO', root)
    rochas = []
    def nova(k, x, y, s, rz, rx=0.0, ry=0.0, nome=None):
        o = bpy.data.objects.new(nome or f'FR_{k}', _rocha(k)); root.objects.link(o)
        o.location = (cx + x, cy + y, z0); o.scale = (s, s, s); o.rotation_euler = (rx, ry, rz); return o
    # --- monte central: nucleo solido em cone (pedra, sem frestas para a agua vazar) revestido de rochas escaneadas
    #     com a face larga para fora (como pedras empilhadas da ref); anel de baixo maior, topo com uma rocha em pe
    H_, RB, RT = 2.35, 1.5, 0.28
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=RB, radius2=RT, depth=H_)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    from mathutils import noise as NZ
    uv = bm.loops.layers.uv.new()
    for v in bm.verts:
        v.co.z += H_ / 2; r_ = math.hypot(v.co.x, v.co.y)
        if r_ > 0.05: v.co.x *= 1 + 0.12 * NZ.noise(v.co * 1.7); v.co.y *= 1 + 0.12 * NZ.noise(v.co * 1.7 + Vector((3, 0, 0)))
    for f in bm.faces:
        for lp in f.loops: lp[uv].uv = (math.atan2(lp.vert.co.y, lp.vert.co.x) * 0.5, lp.vert.co.z * 0.5)
    me = bpy.data.meshes.new('FR_nucleo'); bm.to_mesh(me); bm.free()
    me.materials.append(_rocha('r11').materials[0])
    for pg in me.polygons: pg.use_smooth = True
    nuc = bpy.data.objects.new('FR_nucleo', me); root.objects.link(nuc); nuc.location = (cx, cy, z0 - 0.12)
    rochas.append(nuc)
    aneis = [(0.18, 9, (0.62, 0.74)), (0.62, 8, (0.55, 0.66)), (1.05, 7, (0.48, 0.58)), (1.48, 5, (0.42, 0.5)), (1.88, 3, (0.36, 0.42))]
    tan = (RB - RT) / H_
    for li, (hh, n, (s0, s1)) in enumerate(aneis):
        a0 = rnd.uniform(0, 6.28); rr = RB - tan * hh
        for i in range(n):
            a = a0 + 2 * math.pi * i / n + rnd.uniform(-0.15, 0.15)
            nrm = Vector((math.cos(a), math.sin(a), tan)).normalized()
            k = rnd.choice(('r07', 'r10', 'r12', 'r13', 'r11', 'r09'))
            o = nova(k, 0, 0, rnd.uniform(s0, s1), 0, nome=f'FR_monte_{li}_{i}')
            q = Vector((0, 0, 1)).rotation_difference(nrm) @ __import__('mathutils').Quaternion(Vector((0, 0, 1)), rnd.uniform(0, 6.28))
            o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q
            bpy.context.view_layer.update(); esp = o.dimensions.z
            p = Vector((cx + rr * math.cos(a), cy + rr * math.sin(a), z0 - 0.12 + hh)) + nrm * (0.05 - 0.25 * esp)
            o.location = p; rochas.append(o)
    topo = nova('r11', 0, 0, 0.42, rnd.uniform(0, 6.28), math.radians(80), 0, 'FR_monte_topo')
    bpy.context.view_layer.update(); topo.location.z = z0 - 0.12 + H_ - 0.1; rochas.append(topo)
    # --- borda da bacia: pedras arredondadas encostadas umas nas outras (sem vao), um pouco enterradas
    n = 46
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-0.02, 0.02)
        o = nova(rnd.choice(('r08', 'r09', 'r12')), (R_BACIA + 0.28) * math.cos(a), (R_BACIA + 0.28) * math.sin(a), 1.0, a + math.pi / 2,
                 nome=f'FR_borda_{i}')
        bpy.context.view_layer.update()
        dims = o.dimensions; o.scale = (1.75 * (2 * math.pi * (R_BACIA + 0.28) / n) / max(dims.x, 1e-3), 0.6 / max(dims.y, 1e-3), 0.46 / max(dims.z, 1e-3))
        o.location.z = z0 - 0.12
    # --- fundo da bacia (seixos) e parede de colisao invisivel (a borda de rochas tem frestas)
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=64, radius=R_BACIA + 0.3)
    me = bpy.data.meshes.new('FR_fundo'); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.get('k_pedra') or bpy.data.materials.get('k_paralelepipedo')
    if m: me.materials.append(m)
    fundo = bpy.data.objects.new('FR_fundo', me); root.objects.link(fundo); fundo.location = (cx, cy, z0 + 0.01)
    # --- plantas entre as pedras (samambaia + flores), como a ref
    fern = PP.malha('fern_02', _fern_nome(), alt=0.42)
    bpy.context.view_layer.update(); tree = _bvh(rochas)
    plantas = 0
    for i in range(16):
        a = rnd.uniform(0, 6.28); rr = rnd.uniform(0.4, 1.5)
        if -2.2 < a % 6.283 - 4.712 < 0.5 and rr > 0.9 and rnd.random() < 0.6: continue   # deixa as quedas da frente livres
        hit = tree.ray_cast(Vector((cx + rr * math.cos(a), cy + rr * math.sin(a), z0 + 6)), Vector((0, 0, -1)))
        if hit[0] is None or hit[1].z < 0.3 or hit[0].z > z0 + 2.0: continue
        me_ = fern if i % 3 else PP.malha(*PP.VASO_PLANTAS[i % 3], alt=0.3)
        p = bpy.data.objects.new(f'FR_planta_{i}', me_); root.objects.link(p)
        p.location = hit[0] - Vector((0, 0, 0.04)); p.rotation_euler = (0, 0, rnd.uniform(0, 6.28)); s = rnd.uniform(0.55, 0.9); p.scale = (s, s, s)
        plantas += 1
    fluido(centro, rochas + [o for o in root.objects if o.name.startswith('FR_borda')], fundo, flu)
    return dict(rochas=len(rochas), plantas=plantas)


def _fern_nome():
    import glob
    f = glob.glob(os.path.join(PP.BASE, 'fern_02', '*.blend'))[0]
    with bpy.data.libraries.load(f, link=False) as (src, dst): nomes = list(src.objects)
    return sorted([n for n in nomes if 'LOD' in n] or nomes)[0]


# ------------------------------------------------------------------ fluido (Mantaflow)
def _caixa(nome, c, size, col):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(nome, me); col.objects.link(o); o.location = c; o.scale = size; return o


def _cil(nome, c, r, h, col, r_in=0.0, seg=48):
    bm = bmesh.new()
    if r_in <= 0:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)
    else:
        for rr, inv in ((r, False), (r_in, True)):
            pass
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)
        t = bmesh.new(); bmesh.ops.create_cone(t, cap_ends=True, segments=seg, radius1=r_in, radius2=r_in, depth=h * 1.2)
        me_t = bpy.data.meshes.new('_t'); t.to_mesh(me_t); t.free()
        me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(nome, me); col.objects.link(o); o.location = c
        ot = bpy.data.objects.new('_t', me_t); col.objects.link(ot); ot.location = c
        md = o.modifiers.new('furo', 'BOOLEAN'); md.object = ot; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        me2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me2
        bpy.data.objects.remove(ot); bpy.data.meshes.remove(me_t); bpy.data.meshes.remove(me)
        return o
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(nome, me); col.objects.link(o); o.location = c; return o


BICAS = ((-95, 1.95), (-62, 1.62), (-125, 1.32), (-38, 1.02), (-80, 0.86))   # (angulo, altura) dos filetes
R_BICA, AFASTA, VEL = 0.03, 0.07, 0.85   # filete fino, fora da pedra; cai e bate nas pedras de baixo (espuma), como na ref


def _bicas(centro, rochas):
    """pontos de saida da agua: raio horizontal de fora para dentro em angulos da frente (-Y) e alturas diferentes;
    a bica fica AFASTA m fora da pedra e joga a agua para fora (filete livre, nao lamina colada na pedra)."""
    cx, cy, z0 = centro; tree = _bvh(rochas); out = []
    for ang, alt in BICAS:
        a = math.radians(ang); d = Vector((math.cos(a), math.sin(a), 0))
        o = Vector((cx, cy, z0 + alt)) + d * 4.0
        hit = tree.ray_cast(o, -d)
        if hit[0] is None: continue
        nrm = Vector((hit[1].x, hit[1].y, 0)).normalized() if hit[1].length > 0 else d
        nrm = (nrm + d).normalized()       # media com a direcao radial: nao joga de lado
        out.append((hit[0] + nrm * AFASTA, nrm))
    return out


def criar_bicas(centro, rochas, col):
    for o in [o for o in col.objects if o.name.startswith('FR_bica_')]:
        bpy.data.objects.remove(o, do_unlink=True)
    for i, (p, nrm) in enumerate(_bicas(centro, rochas)):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=R_BICA)
        me = bpy.data.meshes.new(f'FR_bica_{i}'); bm.to_mesh(me); bm.free()
        b = bpy.data.objects.new(f'FR_bica_{i}', me); col.objects.link(b); b.location = p
        m = b.modifiers.new('Fluid', 'FLUID'); m.fluid_type = 'FLOW'; fs = m.flow_settings
        fs.flow_type = 'LIQUID'; fs.flow_behavior = 'INFLOW'; fs.flow_source = 'MESH'; fs.use_initial_velocity = True
        fs.velocity_coord = nrm * VEL + Vector((0, 0, -0.1)); fs.subframes = 2
        b.hide_render = True; b.display_type = 'WIRE'


def fluido(centro, rochas, fundo, col):
    cx, cy, z0 = centro
    sc = bpy.context.scene; sc.render.fps = 30
    # dominio: cobre a bacia e o monte
    lado = 2 * (R_BACIA + 0.55); alt = 3.2
    dom = _caixa('FR_dominio', (cx, cy, z0 - 0.05 + alt / 2), (lado, lado, alt), col)
    md = dom.modifiers.new('Fluid', 'FLUID'); md.fluid_type = 'DOMAIN'; ds = md.domain_settings
    ds.domain_type = 'LIQUID'; ds.resolution_max = RES; ds.use_adaptive_timesteps = True; ds.cfl_condition = 3.0
    ds.timesteps_max = 6; ds.timesteps_min = 2
    ds.use_mesh = True; ds.mesh_scale = 2; ds.mesh_particle_radius = 1.6; ds.mesh_smoothen_pos = 2; ds.mesh_smoothen_neg = 2
    ds.mesh_concave_upper = 3.5; ds.mesh_concave_lower = 0.4
    ds.use_spray_particles = True; ds.use_foam_particles = True; ds.use_bubble_particles = False
    ds.sndparticle_potential_max_wavecrest = 8.0; ds.sndparticle_potential_max_trappedair = 40.0
    ds.sndparticle_sampling_trappedair = 80; ds.sndparticle_sampling_wavecrest = 300   # mais espuma branca onde o filete bate
    ds.cache_directory = CACHE; ds.cache_type = 'ALL'; ds.cache_frame_start, ds.cache_frame_end = FRAMES
    ds.cache_mesh_format = 'BOBJECT'; ds.cache_data_format = 'OPENVDB'; ds.cache_particle_format = 'UNI'
    ds.use_collision_border_bottom = True
    try: ds.flip_ratio = 0.97
    except Exception: pass
    dom['fonte'] = 1
    # agua inicial da bacia (ja cheia no quadro 1)
    agua = _cil('FR_agua_inicial', (cx, cy, z0 + 0.02 + NIVEL / 2), R_BACIA - 0.05, NIVEL - 0.02, col)
    m = agua.modifiers.new('Fluid', 'FLUID'); m.fluid_type = 'FLOW'; fs = m.flow_settings
    fs.flow_type = 'LIQUID'; fs.flow_behavior = 'GEOMETRY'; fs.flow_source = 'MESH'
    # ladrao: anel junto da borda, logo acima do nivel -> o nivel fica estavel
    lad = _cil('FR_ladrao', (cx, cy, z0 + NIVEL + 0.17), R_BACIA, 0.22, col, r_in=R_BACIA - 0.45)
    m = lad.modifiers.new('Fluid', 'FLUID'); m.fluid_type = 'FLOW'; fs = m.flow_settings
    fs.flow_type = 'LIQUID'; fs.flow_behavior = 'OUTFLOW'; fs.flow_source = 'MESH'
    criar_bicas(centro, rochas, col)
    # obstaculos: rochas (malha real) + parede invisivel da bacia + fundo
    parede = _cil('FR_parede', (cx, cy, z0 + 0.25), R_BACIA + 0.45, 0.62, col, r_in=R_BACIA - 0.02)
    for o in list(rochas) + [parede, fundo]:
        if any(md_.type == 'FLUID' for md_ in o.modifiers): continue
        m = o.modifiers.new('Fluid', 'FLUID'); m.fluid_type = 'EFFECTOR'; es = m.effector_settings
        es.effector_type = 'COLLISION'; es.use_plane_init = (o is fundo); es.surface_distance = 0.0
        try: es.subframes = 0
        except Exception: pass
    for o in col.objects:
        if o is not dom: o.hide_render = True; o.display_type = 'WIRE'
    dom.display_type = 'WIRE'
    return dom


# ------------------------------------------------------------------ bake em segundo plano
ARQ_BAKE = os.path.join(DIR, 'fonte_rochosa_bake.blend')


def salvar_para_bake():
    """grava so a colecao FONTE_ROCHOSA (rochas, nucleo, borda, dominio e fluxos) num .blend separado."""
    os.makedirs(DIR, exist_ok=True); os.makedirs(CACHE, exist_ok=True)
    col = bpy.data.collections['FONTE_ROCHOSA']
    bpy.data.libraries.write(ARQ_BAKE, {col}, fake_user=True, path_remap='ABSOLUTE')
    return ARQ_BAKE


def ligar_cache():
    """troca o dominio da cidade pelo dominio ja assado (do arquivo de bake: guarda as flags de cache) e
    prepara agua, espuma e respingos para render."""
    # O modo ALL le os arquivos do cache direto (as flags "assado" nao sao necessarias): basta o mesmo dominio
    # (mesmas configuracoes) apontado para CACHE. Testado: quadro 150 = 278 mil vertices + espuma/respingos.
    ajustar_rochas()
    dom = bpy.data.objects['FR_dominio']; ds = dom.modifiers['Fluid'].domain_settings
    ds.cache_directory = CACHE
    dom.hide_render = False; dom.hide_viewport = False; dom.display_type = 'TEXTURED'
    dom.data.materials.clear(); dom.data.materials.append(mat_agua())
    for ps in dom.particle_systems:
        st = ps.settings; nm = st.name.lower() + ps.name.lower()
        st.display_percentage = 5
        if 'liquid' in nm:        # particulas FLIP internas: nao aparecem
            st.render_type = 'NONE'; continue
        st.render_type = 'OBJECT'; st.instance_object = gota(); st.size_random = 0.6
        st.particle_size = 0.008 if 'spray' in nm else (0.006 if 'bubble' in nm else 0.012)
    return dom


def ajustar_rochas(sat=0.6, val=1.8):
    """depois do luz_real.converter_materiais: rochas da fonte cinza com musgo (ref), nao marrom.
    Poe um HSV proprio (FR_AJ) entre a cor e a Base Color do Principled (o HSV do PBR e ligado ao PBR_AJ global)."""
    m = bpy.data.materials.get('k_ph_rock_moss_set_02')
    if not m: return
    nt = m.node_tree
    for p in [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']:
        aj = nt.nodes.get('FR_AJ')
        if not aj:
            lk = p.inputs['Base Color'].links
            if not lk: continue
            aj = nt.nodes.new('ShaderNodeHueSaturation'); aj.name = 'FR_AJ'; aj['pbr_no'] = 1
            nt.links.new(lk[0].from_socket, aj.inputs['Color']); nt.links.new(aj.outputs['Color'], p.inputs['Base Color'])
        aj.inputs['Saturation'].default_value = sat; aj.inputs['Value'].default_value = val


def mat_agua():
    """agua limpa na bacia; acima do nivel (filete caindo) fica branca e aerada como na ref."""
    m = bpy.data.materials.get('k_agua_fluido')
    if m: bpy.data.materials.remove(m)
    m = bpy.data.materials.new('k_agua_fluido'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    P = N['Principled BSDF']
    P.inputs['IOR'].default_value = 1.33; P.inputs['Specular IOR Level'].default_value = 0.6
    geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9.0; L.new(geo.outputs['Position'], nz.inputs['Vector'])
    soma = N.new('ShaderNodeMath'); soma.operation = 'MULTIPLY_ADD'; soma.inputs[1].default_value = 0.12
    L.new(nz.outputs['Fac'], soma.inputs[0]); L.new(sep.outputs['Z'], soma.inputs[2])
    lad = bpy.data.objects.get('FR_ladrao')   # o ladrao fica 17 cm acima do nivel da bacia
    z_niv = lad.matrix_world.translation.z - 0.17 if lad else 0.42
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = z_niv + 0.06; mr.inputs['From Max'].default_value = z_niv + 0.30
    L.new(soma.outputs[0], mr.inputs['Value'])
    ar = mr.outputs['Result']    # 0 = agua limpa da bacia, 1 = filete aerado
    cor = N.new('ShaderNodeMix'); cor.data_type = 'RGBA'
    cor.inputs['A'].default_value = (0.62, 0.86, 0.92, 1); cor.inputs['B'].default_value = (0.86, 0.94, 0.98, 1)
    L.new(ar, cor.inputs['Factor']); L.new(cor.outputs['Result'], P.inputs['Base Color'])
    def faixa(sock, a, b):
        mm = N.new('ShaderNodeMapRange'); mm.inputs['To Min'].default_value = a; mm.inputs['To Max'].default_value = b
        L.new(ar, mm.inputs['Value']); L.new(mm.outputs['Result'], P.inputs[sock])
    faixa('Transmission Weight', 1.0, 0.78); faixa('Roughness', 0.02, 0.09)   # filete: vidro leitoso, nao tinta
    m.use_raytrace_refraction = True; m.surface_render_method = 'DITHERED'
    return m


def gota():
    o = bpy.data.objects.get('FR_gota')
    if o: return o
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0); me = bpy.data.meshes.new('FR_gota'); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.get('k_espuma') or bpy.data.materials.new('k_espuma'); m.use_nodes = True
    P = m.node_tree.nodes['Principled BSDF']; P.inputs['Base Color'].default_value = (0.95, 0.97, 1.0, 1); P.inputs['Roughness'].default_value = 0.25
    P.inputs['Transmission Weight'].default_value = 0.35; P.inputs['Emission Color'].default_value = (1, 1, 1, 1); P.inputs['Emission Strength'].default_value = 0.08
    me.materials.append(m); o = bpy.data.objects.new('FR_gota', me)
    c = bpy.data.collections['FONTE_FLUIDO']; c.objects.link(o); o.hide_render = True; o.hide_viewport = True; o.location = (0, 0, -50)
    return o
