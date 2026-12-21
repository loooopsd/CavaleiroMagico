# build_slime_frame.py — teste de frame "o slime te engole" (ref: refs\slime\slime_ref_op3_2k.jpg)
# base(): heroi + chapeu + pose de panico dentro do slime, camera 9:16 (igual nos dois modos)
# modo_A(): jeito antigo (9A) — Cycles, ceu fisico, grama/flores 3D por GN, morros/vila em geometria, nevoa volumetrica
# modo_B(): fluxo novo (9B) — EEVEE, fundo pintado (refs\slime\fundo_limpo_2k.jpg) projetado da camera,
#           slime toon com contorno, tufos de grama 3D so no primeiro plano
import bpy, bmesh, math, random, importlib, sys
from mathutils import Vector, Matrix, noise
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import build_heroi as BH
importlib.reload(BH)
hexcol = BH.hexcol
REFS = r'D:\medieval\biblioteca\refs\slime'
HERO_X, HERO_Z = 0.03, 0.18
SLIME_W, SLIME_D, SLIME_H = 0.95, 0.78, 1.31


def coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    p = parent or bpy.context.scene.collection
    if c.name not in [x.name for x in p.children]: p.children.link(c)
    return c


def obj_from_bm(name, bm, c, m=None, smooth=True, up=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])   # normais para fora (contorno por casco depende disso)
    if up and sum(f.normal.z for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    if m: me.materials.append(m)
    ob = bpy.data.objects.new(name, me); c.objects.link(ob); return ob


def new_mat(name):
    m = bpy.data.materials.get(name)
    if m: bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    return m, m.node_tree.nodes, m.node_tree.links


def principled(name, hexc, rough=0.5, **kw):
    m, n, l = new_mat(name); b = n.get('Principled BSDF')
    b.inputs['Base Color'].default_value = hexcol(hexc); b.inputs['Roughness'].default_value = rough
    for k, v in kw.items(): b.inputs[k].default_value = v
    m.diffuse_color = hexcol(hexc); return m


def hull_mat(name, hexc):
    """Contorno por casco invertido que funciona em Cycles e EEVEE (backfacing -> transparente)."""
    m, n, l = new_mat(name); n.clear()
    out = n.new('ShaderNodeOutputMaterial'); mix = n.new('ShaderNodeMixShader')
    geo = n.new('ShaderNodeNewGeometry'); tr = n.new('ShaderNodeBsdfTransparent')
    em = n.new('ShaderNodeEmission'); em.inputs[0].default_value = hexcol(hexc); em.inputs[1].default_value = 1.0
    lp = n.new('ShaderNodeLightPath'); inv = n.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    l.new(lp.outputs['Is Camera Ray'], inv.inputs[1])
    mx = n.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; l.new(geo.outputs['Backfacing'], mx.inputs[0]); l.new(inv.outputs[0], mx.inputs[1])
    # so a camera ve o contorno: nao faz sombra nem bloqueia luz do objeto que ele envolve
    l.new(mx.outputs[0], mix.inputs[0]); l.new(em.outputs[0], mix.inputs[1]); l.new(tr.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs[0])
    m.diffuse_color = hexcol(hexc); return m


def add_hull(ob, m, t):
    sm = ob.modifiers.new('contorno', 'SOLIDIFY'); sm.thickness = t; sm.offset = 1.0
    sm.use_flip_normals = True; sm.use_rim = False; sm.material_offset = len(ob.data.materials)
    ob.data.materials.append(m); return sm


# ------------------------------------------------------------------ BASE
def base():
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
    sc.render.fps = 30; sc.frame_set(1)
    # --- heroi: figurino da ref (sem elmo, sem capa, sem escudo)
    for o in bpy.data.collections['FIG_aventureiro'].objects:
        if o.name.startswith(('elmo_', 'capa')): o.hide_render = o.hide_viewport = True
    bpy.data.collections['ACC_escudo'].hide_render = bpy.data.collections['ACC_escudo'].hide_viewport = True
    rig = bpy.data.objects['HEROI_rig']; rig.location = (HERO_X, 0, HERO_Z)
    pb = rig.pose.bones
    def put(b, px, py):
        m = pb[b].matrix.copy(); x, z = BH.P(px, py); m.translation = Vector((x, 0, z)); pb[b].matrix = m
        bpy.context.view_layer.update()
    put('IK_hand.R', 205, 215); put('pole_arm.R', 230, 300)     # braco que acena (esquerda da tela)
    put('IK_hand.L', 468, 330); put('pole_arm.L', 430, 360)     # braco aberto, batendo na gelatina
    put('IK_foot.R', 300, 500); put('IK_foot.L', 392, 494)      # pernas soltas, boiando
    pb['head'].rotation_mode = 'XYZ'; pb['head'].rotation_euler = (0, math.radians(-6), 0)
    # --- rosto: panico
    import heroi_anim as HA; importlib.reload(HA)
    for pn in HA.PARTES:
        ob = bpy.data.objects.get(pn)
        if not ob or not ob.data.shape_keys: continue
        for kb in ob.data.shape_keys.key_blocks[1:]:
            kb.value = HA._alvo('panico', pn, kb.name)
    # --- espada e bolsa soltas boiando dentro do slime
    def soltar(names, piv, rot, nome):
        e = bpy.data.objects.new(nome, None); bpy.data.collections['HEROI'].objects.link(e)
        obs = [bpy.data.objects[n] for n in names]
        pts = [o.matrix_world @ Vector(v) for o in obs for v in o.bound_box]   # centro da geometria (origens ficam no 0)
        cen = sum(pts, Vector()) / len(pts); e.location = cen
        bpy.context.view_layer.update()
        for o in obs:
            mw = o.matrix_world.copy(); o.parent = e; o.parent_type = 'OBJECT'; o.matrix_world = mw
        e.location = piv; e.rotation_euler = rot
    soltar([o.name for o in bpy.data.collections['ACC_espada'].objects], (0.5, -0.12, 0.42), (0, math.radians(-38), 0), 'espada_boiando')
    soltar(['bolsa', 'bolsa_tinta'], (0.72, -0.2, 0.2), (0, math.radians(15), 0), 'bolsa_boiando')
    chapeu(rig)
    slime()
    camera()


def chapeu(rig):
    c = coll('ACC_chapeu', bpy.data.collections['HEROI'])
    felt = BH.fabric_mat('feltro_chapeu', '#7B4A27', rough=0.8, sheen=0.4, weave=180)
    ink = hull_mat('tinta_casco', '#2A1B16')
    # aba larga e mole, caindo nas pontas
    bm = bmesh.new(); N, R0, R1 = 64, 0.19, 0.44
    rings = []
    for j, r in enumerate((R0, 0.26, 0.36, R1)):
        ring = []
        for i in range(N):
            a = 2 * math.pi * i / N
            droop = -0.11 * ((r - R0) / (R1 - R0)) ** 2 * (1 + 0.35 * math.cos(a - 0.6))
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a) * 0.92, droop)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(N): bm.faces.new((a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]))
    aba = obj_from_bm('chapeu_aba', bm, c, felt, up=True)
    s = aba.modifiers.new('esp', 'SOLIDIFY'); s.thickness = 0.022; s.offset = 0
    aba.modifiers.new('sub', 'SUBSURF').levels = 2
    # copa: cone com ponta dobrada para tras/direita
    bm = bmesh.new(); prof = [(0.20, 0.0), (0.19, 0.07), (0.15, 0.14), (0.12, 0.21), (0.085, 0.27), (0.05, 0.31), (0.02, 0.34), (0.004, 0.35)]
    rings = []
    for (r, z) in prof:
        bend = (z / 0.35) ** 2.2   # ponta mole, caida para a direita da tela
        cx, cz = 0.16 * bend, z - 0.10 * bend
        rings.append([bm.verts.new((cx + r * math.cos(2 * math.pi * i / 40), r * math.sin(2 * math.pi * i / 40), cz)) for i in range(40)])
    for a, b in zip(rings, rings[1:]):
        for i in range(40): bm.faces.new((a[i], a[(i + 1) % 40], b[(i + 1) % 40], b[i]))
    copa = obj_from_bm('chapeu_copa', bm, c, felt)
    copa.modifiers.new('sub', 'SUBSURF').levels = 2
    for o in (aba, copa): add_hull(o, ink, 0.012)
    # faixa de couro
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=40, radius1=0.202, radius2=0.192, depth=0.05)
    faixa = obj_from_bm('chapeu_faixa', bm, c, BH.leather_mat('couro_faixa', '#3B2416')); faixa.location.z = 0.035
    # monta no topo da cabeca, inclinado como na ref, preso ao osso da cabeca
    piv = bpy.data.objects.new('chapeu', None); c.objects.link(piv)
    for o in (aba, copa, faixa): o.parent = piv
    piv.location = (HERO_X + 0.03, -0.24, 1.53 + HERO_Z); piv.rotation_euler = (math.radians(-10), math.radians(-14), 0); piv.scale = (1.12, 1.12, 1.12)
    bpy.context.view_layer.update()
    mw = piv.matrix_world.copy(); piv.parent = rig; piv.parent_type = 'BONE'; piv.parent_bone = 'head'
    bpy.context.view_layer.update(); piv.matrix_world = mw


def slime():
    c = coll('SLIME')
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        z = z * (SLIME_H - 0.14) if z > 0 else z * 0.14
        sag = 1 + 0.05 * math.sin(3 * math.atan2(y, x)) * max(0, 1 - abs(z))   # contorno nao perfeito
        v.co = (x * SLIME_W * sag, y * SLIME_D * sag, z + 0.14)
    sl = obj_from_bm('slime', bm, c)
    sl.modifiers.new('sub', 'SUBSURF').levels = 2
    # gota solta ao lado
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1)
    for v in bm.verts: v.co = (v.co.x * 0.10, v.co.y * 0.08, max(v.co.z, -0.2) * 0.045 + 0.01)
    gota = obj_from_bm('slime_gota', bm, c); gota.location = (1.02, -0.55, 0)
    # bolhas dentro
    random.seed(3)
    for i in range(14):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=random.uniform(0.012, 0.035))
        b = obj_from_bm(f'bolha_{i}', bm, c)
        b.location = (random.uniform(0.1, 0.8), random.uniform(-0.45, -0.1), random.uniform(0.25, 1.0))
    # rosto do slime na superficie da frente (lado esquerdo da tela)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); sle = sl.evaluated_get(dg)
    def hit(x, z):
        ok, loc, nor, _ = sle.ray_cast(Vector((x, -5, z)), Vector((0, 1, 0)))
        return loc, nor
    preto = principled('olho_slime', '#14140F', 0.15, **{'Coat Weight': 1.0})
    for nome, x in (('slime_olho.L', -0.60), ('slime_olho.R', -0.20)):
        loc, nor = hit(x, 0.60)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=1)
        for v in bm.verts: v.co = (v.co.x * 0.048, v.co.y * 0.018, v.co.z * 0.056)
        o = obj_from_bm(nome, bm, c, preto); o.location = loc + nor * 0.006
        o.rotation_euler = nor.to_track_quat('-Y', 'Z').to_euler()
    pts = []
    for i in range(13):
        t = i / 12; x = -0.53 + 0.25 * t; z = 0.50 - 0.05 * math.sin(math.pi * t)
        loc, nor = hit(x, z); pts.append(loc + nor * 0.005)
    cu = bpy.data.curves.new('slime_boca', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.009; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, v in zip(sp.points, pts): p.co = (*v, 1)
    boca = bpy.data.objects.new('slime_boca', cu); c.objects.link(boca); cu.materials.append(preto)


def camera():
    sc = bpy.context.scene
    cd = bpy.data.cameras.new('CAM_slime'); cd.lens = 35; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36
    cd.shift_y = 0.10; cd.clip_end = 2000
    cam = bpy.data.objects.new('CAM_slime', cd); sc.collection.objects.link(cam)
    cam.location = (0.0, -3.6, 0.84); cam.rotation_euler = (math.radians(90), 0, 0); sc.camera = cam
    cd.dof.use_dof = True; cd.dof.focus_distance = 3.55; cd.dof.aperture_fstop = 5.6


def sol(strength, angle=3.0):
    sc = bpy.context.scene
    d = bpy.data.lights.new('SOL', 'SUN'); d.energy = strength; d.angle = math.radians(angle); d.color = hexcol('#FFF1DC')[:3]
    o = bpy.data.objects.new('SOL', d); sc.collection.objects.link(o)
    o.rotation_euler = Vector((0.55, 0.42, -0.64)).normalized().to_track_quat('-Z', 'Y').to_euler()   # ~40 graus, vindo da esquerda/frente
    # preenchimento frio do lado da camera: rosto branco e legivel
    fd = bpy.data.lights.new('PREENCHIMENTO', 'AREA'); fd.energy = 60 * strength / 4.0; fd.size = 2.5; fd.color = hexcol('#DCE8FF')[:3]
    f = bpy.data.objects.new('PREENCHIMENTO', fd); f.visible_glossy = False; f.visible_transmission = False; sc.collection.objects.link(f); f.location = (1.2, -3.0, 2.2)
    f.rotation_euler = (Vector((0.03, 0, 1.4)) - f.location).to_track_quat('-Z', 'Y').to_euler()
    return o


# ------------------------------------------------------------------ GRAMA (GN)
def blade_obj(name, h, w, c, m):
    bm = bmesh.new(); seg = 4; vs = []
    for i in range(seg + 1):
        t = i / seg; ww = w * (1 - t) ** 0.8; bend = 0.25 * h * t * t
        vs.append((bm.verts.new((-ww / 2, bend, h * t)), bm.verts.new((ww / 2, bend, h * t))))
    for a, b in zip(vs, vs[1:]): bm.faces.new((a[0], a[1], b[1], b[0]))
    uv = bm.loops.layers.uv.new()
    for f in bm.faces:
        for lp in f.loops: lp[uv].uv = (0.5, lp.vert.co.z / h)
    ob = obj_from_bm(name, bm, c, m); ob.hide_render = ob.hide_viewport = True; return ob


def flower_obj(name, c, m):
    bm = bmesh.new()
    cen = bm.verts.new((0, 0, 0.11)); ring = []
    for i in range(10):
        a = 2 * math.pi * i / 10; r = 0.022 if i % 2 == 0 else 0.010
        ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a) * 0.6, 0.11 + r * math.sin(a) * 0.5)))
    for i in range(10): bm.faces.new((cen, ring[i], ring[(i + 1) % 10]))
    s0 = bm.verts.new((-0.002, 0, 0)); s1 = bm.verts.new((0.002, 0, 0)); s2 = bm.verts.new((0.002, 0, 0.105)); s3 = bm.verts.new((-0.002, 0, 0.105))
    bm.faces.new((s0, s1, s2, s3))
    ob = obj_from_bm(name, bm, c, m, smooth=False); ob.hide_render = ob.hide_viewport = True; return ob


def scatter(name, patch, inst, density, smin, smax, seed=0):
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n, l = ng.nodes, ng.links
    gi = n.new('NodeGroupInput'); go = n.new('NodeGroupOutput')
    dist = n.new('GeometryNodeDistributePointsOnFaces'); dist.inputs['Density'].default_value = density; dist.inputs['Seed'].default_value = seed
    oi = n.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = inst
    iop = n.new('GeometryNodeInstanceOnPoints')
    rr = n.new('FunctionNodeRandomValue'); rr.data_type = 'FLOAT_VECTOR'
    rr.inputs['Min'].default_value = (-0.25, -0.25, 0); rr.inputs['Max'].default_value = (0.25, 0.25, 6.283)
    rs = n.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'
    fl = [s for s in rs.inputs if s.type == 'VALUE' and s.name in ('Min', 'Max')]
    fl[0].default_value = smin; fl[1].default_value = smax
    rs_out = [s for s in rs.outputs if s.type == 'VALUE'][0]
    l.new(gi.outputs[0], dist.inputs['Mesh']); l.new(dist.outputs['Points'], iop.inputs['Points'])
    l.new(oi.outputs['Geometry'], iop.inputs['Instance']); l.new(rr.outputs[0], iop.inputs['Rotation']); l.new(rs_out, iop.inputs['Scale'])
    l.new(iop.outputs[0], go.inputs[0])
    md = patch.modifiers.new(name, 'NODES'); md.node_group = ng; return md


def patch_obj(name, pts, c, m=None):
    bm = bmesh.new(); vs = [bm.verts.new((x, y, 0)) for x, y in pts]; bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    ob = obj_from_bm(name, bm, c, m, smooth=False); return ob


def grass_mat(name, base_hex, tip_hex, var=0.25):
    m, n, l = new_mat(name); b = n.get('Principled BSDF')
    uv = n.new('ShaderNodeUVMap'); sep = n.new('ShaderNodeSeparateXYZ'); l.new(uv.outputs[0], sep.inputs[0])
    ramp = n.new('ShaderNodeValToRGB'); l.new(sep.outputs['Y'], ramp.inputs[0])
    ramp.color_ramp.elements[0].color = hexcol(base_hex); ramp.color_ramp.elements[1].color = hexcol(tip_hex)
    oi = n.new('ShaderNodeObjectInfo'); hsv = n.new('ShaderNodeHueSaturation')
    mr = n.new('ShaderNodeMapRange'); mr.inputs[3].default_value = 1 - var; mr.inputs[4].default_value = 1 + var
    l.new(oi.outputs['Random'], mr.inputs[0]); l.new(mr.outputs[0], hsv.inputs['Value']); l.new(ramp.outputs[0], hsv.inputs['Color'])
    l.new(hsv.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.55
    for k, v in (('Subsurface Weight', 0.0), ('Specular IOR Level', 0.35)): b.inputs[k].default_value = v
    try: b.inputs['Transmission Weight'].default_value = 0.0
    except Exception: pass
    m.diffuse_color = hexcol(tip_hex); return m


def flower_mat(name):
    m, n, l = new_mat(name); b = n.get('Principled BSDF')
    oi = n.new('ShaderNodeObjectInfo'); ramp = n.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    els = ramp.color_ramp.elements; els[0].color = hexcol('#FFFFFF'); els[1].position = 0.8; els[1].color = hexcol('#E2433B')
    for p, h in ((0.3, '#FFD43A'), (0.55, '#9B6BE8'), (0.7, '#FF8FB8')): e = els.new(p); e.color = hexcol(h)
    l.new(oi.outputs['Random'], ramp.inputs[0]); l.new(ramp.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.5
    return m


def frustum_patch(c, d0, d1, margin=1.3):
    """Trapezio no chao cobrindo o que a camera ve entre as distancias d0 e d1."""
    half = math.tan(math.atan(0.5 * 36 * 9 / 16 / 35)) * margin
    return [(-half * d0, d0 - 3.6), (half * d0, d0 - 3.6), (half * d1, d1 - 3.6), (-half * d1, d1 - 3.6)]


# ------------------------------------------------------------------ MODO A (jeito antigo)
def modo_A():
    sc = bpy.context.scene; c = coll('CENA_A')
    # slime: gelatina com refracao + absorcao volumetrica
    m, n, l = new_mat('slime_A'); b = n.get('Principled BSDF')
    for k, v in (('Base Color', hexcol('#B8F25A')), ('Roughness', 0.04), ('IOR', 1.33), ('Transmission Weight', 1.0),
                 ('Coat Weight', 0.6), ('Coat Roughness', 0.02)): b.inputs[k].default_value = v
    va = n.new('ShaderNodeVolumeAbsorption'); va.inputs['Color'].default_value = hexcol('#D4FF6E'); va.inputs['Density'].default_value = 0.9
    vs = n.new('ShaderNodeVolumeScatter'); vs.inputs['Color'].default_value = hexcol('#B8F048'); vs.inputs['Density'].default_value = 2.2
    vs.inputs['Anisotropy'].default_value = 0.3
    ad = n.new('ShaderNodeAddShader'); l.new(va.outputs[0], ad.inputs[0]); l.new(vs.outputs[0], ad.inputs[1])
    out = n.get('Material Output'); l.new(ad.outputs[0], out.inputs['Volume'])
    for nm in ['slime', 'slime_gota']:
        o = bpy.data.objects[nm]; o.data.materials.append(m); o.visible_shadow = False   # deixa a luz entrar no heroi
    # sombra de contato: base achatada do slime, so projeta sombra
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=16, radius=1)
    for v in bm.verts: v.co = (v.co.x * SLIME_W * 0.97, v.co.y * SLIME_D * 0.97, max(v.co.z, 0) * 0.35 + 0.01)
    sb = obj_from_bm('slime_sombra', bm, c, principled('sombra_slime', '#6FBF2A', 0.5)); sb.visible_camera = False
    sb.visible_glossy = sb.visible_transmission = sb.visible_diffuse = False
    bol = principled('bolha_A', '#FFFFFF', 0.0, **{'Transmission Weight': 1.0, 'IOR': 0.76})
    for o in bpy.data.collections['SLIME'].objects:
        if o.name.startswith('bolha'): o.data.materials.append(bol)
    # mundo: ceu fisico
    w = bpy.data.worlds.new('ceu_A'); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']; sky = nt.nodes.new('ShaderNodeTexSky')
    for t in ('MULTIPLE_SCATTERING', 'NISHITA', 'SINGLE_SCATTERING'):
        try: sky.sky_type = t; break
        except Exception: pass
    for a, v in (('sun_elevation', math.radians(40)), ('sun_rotation', math.radians(215)), ('sun_disc', False), ('altitude', 300), ('air_density', 1.3), ('aerosol_density', 0.2), ('ozone_density', 3.0)):
        try: setattr(sky, a, v)
        except Exception: pass
    nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.18
    sol(4.0)
    # chao e morros: grade grande deslocada por ruido, plana perto da camera
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=220, y_segments=220, size=260)
    for v in bm.verts:
        x, y = v.co.x, v.co.y + 230
        d = math.hypot(x, y + 3.6); k = min(1, max(0, (d - 14) / 60)) ** 1.5
        h = (noise.noise(Vector((x / 70, y / 70, 0))) * 0.5 + 0.5) * 22 + noise.noise(Vector((x / 18, y / 18, 3))) * 3
        v.co = (x, y, h * k + noise.noise(Vector((x / 3, y / 3, 7))) * 0.04)
    gm, gn, gl = new_mat('chao_grama_A'); gb = gn.get('Principled BSDF')
    tc = gn.new('ShaderNodeTexCoord'); nz = gn.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.08; nz.inputs['Detail'].default_value = 6
    gl.new(tc.outputs['Object'], nz.inputs['Vector']); rp = gn.new('ShaderNodeValToRGB'); gl.new(nz.outputs['Fac'], rp.inputs[0])
    rp.color_ramp.elements[0].color = hexcol('#3E8A2A'); rp.color_ramp.elements[1].color = hexcol('#8CC63F')
    gl.new(rp.outputs[0], gb.inputs['Base Color']); gb.inputs['Roughness'].default_value = 0.85
    chao = obj_from_bm('chao_morros', bm, c, gm)
    # grama e flores 3D (perto denso, meio mais esparso)
    m_g = grass_mat('grama_A', '#2F6E1E', '#9BD94A')
    lam = blade_obj('lamina', 0.16, 0.012, c, m_g); lam2 = blade_obj('lamina_meio', 0.22, 0.02, c, m_g)
    flor = flower_obj('flor', c, flower_mat('flor_A'))
    p1 = patch_obj('grama_perto', frustum_patch(c, 1.2, 7.0), c); scatter('gn_grama_perto', p1, lam, 2600, 0.7, 1.4, 1)
    p2 = patch_obj('grama_meio', frustum_patch(c, 7.0, 22.0), c); scatter('gn_grama_meio', p2, lam2, 420, 0.8, 1.6, 2)
    p3 = patch_obj('flores', frustum_patch(c, 1.2, 16.0), c); scatter('gn_flores', p3, flor, 70, 1.0, 1.7, 3)
    for p in (p1, p2, p3): p.data.materials.append(m_g); p.location.z = 0.0
    # arvores e vila nos morros
    random.seed(11)
    folha = principled('copa_arvore', '#2F7A2A', 0.8); tronco = principled('tronco', '#5A3B22', 0.9)
    parede = principled('parede_vila', '#EDE3CF', 0.8); telha = principled('telha_vila', '#C0432E', 0.7)
    dg = None
    def chao_z(x, y):
        ok, loc, *_ = chao.ray_cast(Vector((x, y, 200)), Vector((0, 0, -1)))
        return loc.z if ok else 0
    for i in range(70):
        x, y = random.uniform(-90, 90), random.uniform(35, 160); z = chao_z(x, y); s = random.uniform(2.5, 5)
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=s)
        o = obj_from_bm(f'arvore_{i}', bm, c, folha); o.location = (x, y, z + s * 1.4)
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.35 * s / 3, radius2=0.25 * s / 3, depth=s * 1.2)
        t = obj_from_bm(f'tronco_{i}', bm, c, tronco); t.location = (x, y, z + s * 0.6)
    vx, vy = -16, 105
    for i in range(22):
        x, y = vx + random.uniform(-14, 14), vy + random.uniform(-8, 8); z = chao_z(x, y)
        wdt, dep, hh = random.uniform(3, 5), random.uniform(3, 5), random.uniform(2.5, 4)
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(wdt, dep, hh), verts=bm.verts)
        o = obj_from_bm(f'casa_{i}', bm, c, parede, smooth=False); o.location = (x, y, z + hh / 2)
        bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((-wdt / 2 - .3, -dep / 2 - .3, 0), (wdt / 2 + .3, -dep / 2 - .3, 0), (wdt / 2 + .3, dep / 2 + .3, 0), (-wdt / 2 - .3, dep / 2 + .3, 0), (0, -dep / 2 - .3, hh * 0.7), (0, dep / 2 + .3, hh * 0.7))]
        bm.faces.new((vs[0], vs[1], vs[4])); bm.faces.new((vs[3], vs[5], vs[2])); bm.faces.new((vs[0], vs[4], vs[5], vs[3])); bm.faces.new((vs[1], vs[2], vs[5], vs[4]))
        r = obj_from_bm(f'telhado_{i}', bm, c, telha, smooth=False); r.location = (x, y, z + hh)
    z = chao_z(vx, vy + 4)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=2.2, radius2=2.2, depth=14)
    o = obj_from_bm('torre', bm, c, principled('pedra_torre', '#C9BCA6', 0.8)); o.location = (vx, vy + 4, z + 7)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=2.8, radius2=0, depth=5)
    o = obj_from_bm('torre_teto', bm, c, principled('telha_torre', '#4A5E8C', 0.6)); o.location = (vx, vy + 4, z + 16.5)
    # nuvens: aglomerados de esferas brancas translucidas
    nuv = principled('nuvem', '#FFFFFF', 0.9, **{'Subsurface Weight': 0.6})
    for k, (cx, cy, cz, s) in enumerate(((-120, 420, 120, 30), (90, 460, 150, 38), (-20, 500, 90, 26), (180, 380, 70, 22), (-200, 380, 60, 24))):
        for j in range(7):
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=s * random.uniform(0.5, 1.0))
            o = obj_from_bm(f'nuvem_{k}_{j}', bm, c, nuv); o.location = (cx + random.uniform(-1.6, 1.6) * s, cy, cz + random.uniform(-0.3, 0.5) * s)
    # nevoa de distancia volumetrica
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(500, 500, 120), verts=bm.verts)
    hz, hn, hl = new_mat('nevoa_A'); hn.remove(hn.get('Principled BSDF'))
    pv = hn.new('ShaderNodeVolumeScatter'); pv.inputs['Color'].default_value = hexcol('#CFE3F5'); pv.inputs['Density'].default_value = 0.0035
    hl.new(pv.outputs[0], hn.get('Material Output').inputs['Volume'])
    nev = obj_from_bm('nevoa', bm, c, hz, smooth=False); nev.location = (0, 245, 55)
    # render
    r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles
    cy.device = 'GPU'; cy.samples = 96; cy.use_adaptive_sampling = True; cy.use_denoising = True
    try: cy.denoiser = 'OPTIX'
    except Exception: pass
    cy.max_bounces = 12; cy.transmission_bounces = 12; cy.volume_bounces = 1
    r.use_persistent_data = True
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'


# ------------------------------------------------------------------ MODO B (fluxo novo)
def plate_mat(name, img, shade=False):
    """Imagem pintada projetada da camera (coordenada Window). shade=True: recebe sombra (toon 2 degraus)."""
    m, n, l = new_mat(name); n.clear()
    out = n.new('ShaderNodeOutputMaterial'); tc = n.new('ShaderNodeTexCoord'); tex = n.new('ShaderNodeTexImage')
    tex.image = img; tex.extension = 'EXTEND'; l.new(tc.outputs['Window'], tex.inputs[0])
    em = n.new('ShaderNodeEmission')
    if shade:
        dif = n.new('ShaderNodeBsdfDiffuse'); s2r = n.new('ShaderNodeShaderToRGB'); l.new(dif.outputs[0], s2r.inputs[0])
        bw = n.new('ShaderNodeRGBToBW'); l.new(s2r.outputs[0], bw.inputs[0])
        mr = n.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 0.03; mr.inputs[2].default_value = 0.10
        mr.inputs[3].default_value = 0.62; mr.inputs[4].default_value = 1.0; l.new(bw.outputs[0], mr.inputs[0])
        mul = n.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
        l.new(tex.outputs[0], mul.inputs[6]); cr = n.new('ShaderNodeCombineColor')
        for i in range(3): l.new(mr.outputs[0], cr.inputs[i])
        l.new(cr.outputs[0], mul.inputs[7])
        tint = n.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'   # sombra puxada pro azul-esverdeado
        l.new(mr.outputs[0], tint.inputs[0]); tint.inputs[6].default_value = hexcol('#9FB6D8'); tint.inputs[7].default_value = (1, 1, 1, 1)
        fin = n.new('ShaderNodeMix'); fin.data_type = 'RGBA'; fin.blend_type = 'MULTIPLY'; fin.inputs[0].default_value = 1.0
        l.new(mul.outputs[2], fin.inputs[6]); l.new(tint.outputs[2], fin.inputs[7]); l.new(fin.outputs[2], em.inputs[0])
    else:
        l.new(tex.outputs[0], em.inputs[0])
    l.new(em.outputs[0], out.inputs[0]); return m


def toon_mat(name, cores, rim_hex=None, alpha=None):
    """Toon em degraus (cores: escuro, medio, claro) + aro de luz opcional."""
    m, n, l = new_mat(name); n.clear()
    out = n.new('ShaderNodeOutputMaterial'); dif = n.new('ShaderNodeBsdfDiffuse'); s2r = n.new('ShaderNodeShaderToRGB')
    l.new(dif.outputs[0], s2r.inputs[0]); bw = n.new('ShaderNodeRGBToBW'); l.new(s2r.outputs[0], bw.inputs[0])
    ramp = n.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'; l.new(bw.outputs[0], ramp.inputs[0])
    els = ramp.color_ramp.elements; els[0].color = hexcol(cores[0]); els[1].position = 0.45; els[1].color = hexcol(cores[2])
    e = els.new(0.12); e.color = hexcol(cores[1])
    em = n.new('ShaderNodeEmission'); l.new(ramp.outputs[0], em.inputs[0]); last = em.outputs[0]
    if rim_hex:
        lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.25
        st = n.new('ShaderNodeMath'); st.operation = 'GREATER_THAN'; st.inputs[1].default_value = 0.72; l.new(lw.outputs['Facing'], st.inputs[0])
        mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; l.new(st.outputs[0], mx.inputs[0]); l.new(ramp.outputs[0], mx.inputs[6])
        mx.inputs[7].default_value = hexcol(rim_hex); l.new(mx.outputs[2], em.inputs[0])
    l.new(last, out.inputs[0]); m.diffuse_color = hexcol(cores[1]); return m


def modo_B():
    sc = bpy.context.scene; c = coll('CENA_B')
    img = bpy.data.images.load(REFS + r'\fundo_limpo_2k.jpg', check_existing=True)
    # fundo pintado: plano distante + chao que recebe sombra, ambos projetados da camera (casam pixel a pixel)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1)
    fundo = obj_from_bm('fundo_pintado', bm, c, plate_mat('fundo_B', img), smooth=False)
    fundo.rotation_euler = (math.radians(90), 0, 0); fundo.location = (0, 300, 0); fundo.scale = (900, 900, 1)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1)
    chao = obj_from_bm('chao_pintado', bm, c, plate_mat('chao_B', img, shade=True), smooth=False)
    chao.scale = (300, 300, 1); chao.location = (0, 140, 0)
    # slime toon translucido: refracao (gelatina) + degraus de cor + brilho especular + contorno
    m, n, l = new_mat('slime_B'); n.clear()
    out = n.new('ShaderNodeOutputMaterial')
    # transparencia tingida (heroi aparece com as cores dele) + degraus toon nas bordas + brilho especular em degrau
    tr = n.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = hexcol('#D6FF8C')
    dif = n.new('ShaderNodeBsdfDiffuse'); s2r = n.new('ShaderNodeShaderToRGB'); l.new(dif.outputs[0], s2r.inputs[0])
    bw = n.new('ShaderNodeRGBToBW'); l.new(s2r.outputs[0], bw.inputs[0])
    ramp = n.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'; l.new(bw.outputs[0], ramp.inputs[0])
    els = ramp.color_ramp.elements; els[0].color = hexcol('#4CAE1E'); els[1].position = 0.5; els[1].color = hexcol('#B9F24A')
    e = els.new(0.15); e.color = hexcol('#82D32C')
    em = n.new('ShaderNodeEmission'); l.new(ramp.outputs[0], em.inputs[0])
    lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.45
    mr = n.new('ShaderNodeMapRange'); mr.inputs[3].default_value = 0.26; mr.inputs[4].default_value = 0.95; l.new(lw.outputs['Fresnel'], mr.inputs[0])
    mix = n.new('ShaderNodeMixShader'); l.new(mr.outputs[0], mix.inputs[0]); l.new(tr.outputs[0], mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2])
    gl = n.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.15
    g2r = n.new('ShaderNodeShaderToRGB'); l.new(gl.outputs[0], g2r.inputs[0]); gbw = n.new('ShaderNodeRGBToBW'); l.new(g2r.outputs[0], gbw.inputs[0])
    gst = n.new('ShaderNodeMath'); gst.operation = 'GREATER_THAN'; gst.inputs[1].default_value = 4.5; l.new(gbw.outputs[0], gst.inputs[0])
    hl = n.new('ShaderNodeEmission'); hl.inputs[0].default_value = (1, 1, 0.92, 1); l.new(gst.outputs[0], hl.inputs[1])
    add = n.new('ShaderNodeAddShader'); l.new(mix.outputs[0], add.inputs[0]); l.new(hl.outputs[0], add.inputs[1])
    l.new(add.outputs[0], out.inputs[0])
    for a, v in (('surface_render_method', 'BLENDED'), ('use_backface_culling', True), ('show_transparent_back', False)):
        try: setattr(m, a, v)
        except Exception: pass
    contorno = hull_mat('contorno_slime', '#2E6A16')
    for nm in ('slime', 'slime_gota'):
        o = bpy.data.objects[nm]; o.data.materials.append(m); add_hull(o, contorno, 0.014 if nm == 'slime' else 0.006)
    bol = toon_mat('bolha_B', ('#B6F06A', '#DFFFA8', '#FFFFFF'))
    for o in bpy.data.collections['SLIME'].objects:
        if o.name.startswith('bolha'): o.data.materials.append(bol)
    # tufos de grama 3D e flores so no primeiro plano e no pe do slime (cores tiradas do fundo)
    m_g, gn_, gl_ = new_mat('grama_B'); gn_.clear()
    o_ = gn_.new('ShaderNodeOutputMaterial'); tc_ = gn_.new('ShaderNodeTexCoord'); tx_ = gn_.new('ShaderNodeTexImage'); tx_.image = img
    gl_.new(tc_.outputs['Window'], tx_.inputs[0])
    uv_ = gn_.new('ShaderNodeUVMap'); sp_ = gn_.new('ShaderNodeSeparateXYZ'); gl_.new(uv_.outputs[0], sp_.inputs[0])
    mr_ = gn_.new('ShaderNodeMapRange'); mr_.inputs[3].default_value = 0.55; mr_.inputs[4].default_value = 1.18; gl_.new(sp_.outputs['Y'], mr_.inputs[0])
    oi_ = gn_.new('ShaderNodeObjectInfo'); mr2 = gn_.new('ShaderNodeMapRange'); mr2.inputs[3].default_value = 0.85; mr2.inputs[4].default_value = 1.12
    gl_.new(oi_.outputs['Random'], mr2.inputs[0])
    m1 = gn_.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; gl_.new(mr_.outputs[0], m1.inputs[0]); gl_.new(mr2.outputs[0], m1.inputs[1])
    mu_ = gn_.new('ShaderNodeVectorMath'); mu_.operation = 'SCALE'; gl_.new(tx_.outputs[0], mu_.inputs[0]); gl_.new(m1.outputs[0], mu_.inputs['Scale'])
    em_ = gn_.new('ShaderNodeEmission'); gl_.new(mu_.outputs[0], em_.inputs[0]); gl_.new(em_.outputs[0], o_.inputs[0])
    lam = blade_obj('lamina_B', 0.17, 0.02, c, m_g)
    flor = flower_obj('flor_B', c, flower_mat('flor_B'))
    p1 = patch_obj('grama_perto_B', frustum_patch(c, 1.2, 3.2), c); scatter('gn_grama_B', p1, lam, 450, 0.6, 1.3, 4)
    anel = [(math.cos(a) * 1.05, math.sin(a) * 0.86) for a in [2 * math.pi * i / 24 for i in range(24)]]
    p2 = patch_obj('grama_pe_slime_B', anel, c); scatter('gn_pe_slime_B', p2, lam, 260, 0.6, 1.2, 5)
    p3 = patch_obj('flores_B', frustum_patch(c, 1.2, 4.5), c); scatter('gn_flores_B', p3, flor, 14, 0.9, 1.4, 6)
    for p in (p1, p2, p3): p.hide_render = False; p.data.materials.append(m_g)
    # luz
    w = bpy.data.worlds.new('ceu_B'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = hexcol('#BFD8FF'); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    sol(3.6, angle=2.0)
    r = sc.render; r.engine = 'BLENDER_EEVEE'
    ee = sc.eevee
    for a, v in (('taa_render_samples', 32), ('use_raytracing', True), ('use_shadows', True), ('use_gtao', False)):
        try: setattr(ee, a, v)
        except Exception: pass
    try: ee.ray_tracing_options.resolution_scale = '1'
    except Exception: pass
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'


def medir_png(p):
    import cv2, numpy as np
    f = cv2.imread(p); s = cv2.resize(f, (180, 320))
    lab = cv2.cvtColor(s, cv2.COLOR_BGR2LAB); hsv = cv2.cvtColor(s, cv2.COLOR_BGR2HSV)
    l = lab[..., 0].astype(float) * 100 / 255
    return {'L': round(l.mean(), 1), 'escuro_%': round((l < 25).mean() * 100, 1), 'sat_%': round(hsv[..., 1].mean() / 2.55, 1)}
