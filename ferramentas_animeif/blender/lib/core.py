"""Núcleo do pipeline Anime IF: cena, render, malhas, materiais toon, contorno, luzes e câmera.

Testado no Blender 5.2.3 LTS (engine BLENDER_EEVEE).
Convenção: personagens olham para -Y, Z para cima, 1 unidade = 1 metro.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix, Quaternion

FPS = 30
RES = (1920, 1080)

# Cor das sombras (multiplica a cor base): azul-arroxeado, padrão "toon noturno".
AMBIENT_NIGHT = (0.30, 0.30, 0.50)
AMBIENT_DAY = (0.44, 0.44, 0.68)   # mais escura e fria que antes (0.55, 0.52, 0.66): contraste do look Ichiraku


# ---------------------------------------------------------------- cores
def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgb(h):
    """'#f28c28' -> (r, g, b) linear."""
    h = h.lstrip('#')
    return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))


def hex_rgba(h, a=1.0):
    return hex_rgb(h) + (a,)


# ---------------------------------------------------------------- cena
def clear_scene():
    from . import olho
    olho.reset()                       # cena nova = registro do olho zerado
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras,
                 bpy.data.curves, bpy.data.worlds):
        for d in list(coll):
            coll.remove(d)


def setup_render(scene=None, res=RES, fps=FPS, samples=32, percent=100):
    sc = scene or bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    if os.environ.get('VERTICAL') == '1':             # shorts: 9:16 (a lente vale para o lado MAIOR = a altura)
        res = (res[1], res[0])
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = percent
    sc.render.fps = fps
    sc.render.fps_base = 1.0
    sc.eevee.taa_render_samples = samples
    for attr, val in (('use_shadows', True), ('shadow_resolution_scale', 1.0), ('use_raytracing', False)):
        if hasattr(sc.eevee, attr):
            setattr(sc.eevee, attr, val)
    sc.display_settings.display_device = 'sRGB'
    try:
        sc.view_settings.view_transform = 'Standard'  # cores toon sem a dessaturação do AgX
    except TypeError as e:
        print('[core] view_transform Standard indisponível:', e)
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    try:
        sc.render.image_settings.media_type = 'IMAGE'
    except (AttributeError, TypeError):
        pass
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.film_transparent = False
    return sc


def link(obj, collection=None):
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.1
    e.location = loc
    link(e)
    if parent:
        e.parent = parent
    return e


# ---------------------------------------------------------------- malhas (bmesh, sem bpy.ops)
def _finish(bm, name, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
    return me


def mesh_ellipsoid(name, radii, seg=48, rings=24, keep=None, smooth=True):
    """Elipsoide com raios (rx, ry, rz). keep(co)->bool mantém só os vértices desejados (para cascas)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    bmesh.ops.scale(bm, vec=Vector(radii), verts=bm.verts)
    if keep:
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co)], context='VERTS')
    return _finish(bm, name, smooth)


def mesh_box(name, dims):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
    return _finish(bm, name, smooth=False)


def mesh_cylinder(name, r1, r2, depth, seg=24, caps=True, smooth=True, scale_xy=(1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=seg,
                          radius1=r1, radius2=r2, depth=depth)
    bmesh.ops.scale(bm, vec=Vector((scale_xy[0], scale_xy[1], 1)), verts=bm.verts)
    me = _finish(bm, name, smooth)
    return me


def mesh_torus(name, R, r, M=40, N=12):
    bm = bmesh.new()
    rings = []
    for i in range(M):
        u = 2 * math.pi * i / M
        ring = []
        for j in range(N):
            v = 2 * math.pi * j / N
            ring.append(bm.verts.new(((R + r * math.cos(v)) * math.cos(u),
                                      (R + r * math.cos(v)) * math.sin(u),
                                      r * math.sin(v))))
        rings.append(ring)
    for i in range(M):
        for j in range(N):
            bm.faces.new((rings[i][j], rings[(i + 1) % M][j],
                          rings[(i + 1) % M][(j + 1) % N], rings[i][(j + 1) % N]))
    return _finish(bm, name)


def mesh_disc(name, radius, seg=48):
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=seg, radius=radius)
    return _finish(bm, name, smooth=False)


def obj_from_mesh(name, me, mat=None, loc=(0, 0, 0), rot=None, parent=None, outline=None, shadow=True):
    o = bpy.data.objects.new(name, me)
    link(o)
    if mat is not None:
        for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
            me.materials.append(m)
    o.location = loc
    if rot is not None:
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = rot
    if parent:
        o.parent = parent
    if outline:
        add_outline(o, outline)
    o.visible_shadow = shadow
    return o


def bevel(o, width, segments=3):
    m = o.modifiers.new('Bevel', 'BEVEL')
    m.width = width
    m.segments = segments
    m.limit_method = 'ANGLE'
    # o bevel tem que vir antes do contorno
    if 'Outline' in o.modifiers:
        o.modifiers.move(len(o.modifiers) - 1, 0)
    return m


def stick(name, p1, p2, radius, mat, parent=None, outline=None, seg=10):
    """Cilindro fino entre dois pontos (membros-palito)."""
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    me = mesh_cylinder(name, radius, radius, d.length, seg=seg)
    rot = d.normalized().to_track_quat('Z', 'Y')
    return obj_from_mesh(name, me, mat, loc=(p1 + p2) / 2, rot=rot, parent=parent, outline=outline)


def curve_line(name, pts, radius, mat, parent=None, nurbs=True):
    """Linha 3D com espessura (boca, bigodes, sobrancelhas, símbolos)."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    sp = cu.splines.new('NURBS' if nurbs and len(pts) > 2 else 'POLY')
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    if sp.type == 'NURBS':
        sp.order_u = min(4, len(pts))
        sp.use_endpoint_u = True
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu)
    link(o)
    if parent:
        o.parent = parent
    return o


def text_obj(name, body, font_path, size, mat, extrude=0.004, parent=None):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    try:
        cu.font = bpy.data.fonts.load(font_path, check_existing=True)
    except Exception as e:  # fonte ausente: usa a padrão
        print('[core] fonte não carregou:', font_path, e)
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu)
    link(o)
    o.rotation_mode = 'XYZ'
    o.rotation_euler = (math.radians(90), 0, 0)  # de pé, voltado para -Y
    if parent:
        o.parent = parent
    return o


# ---------------------------------------------------------------- materiais
def _new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    return m, nt.nodes, nt.links


def _mix_rgba(nodes, fac=0.5):
    n = nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    n.blend_type = 'MIX'
    n.inputs['Factor'].default_value = fac
    return n


def _mix_in(n, which):
    """Soquetes A/B coloridos do ShaderNodeMix (identificadores A_Color / B_Color)."""
    for s in n.inputs:
        if s.identifier == f'{which}_Color':
            return s
    raise KeyError(which)


def _mix_out(n):
    for s in n.outputs:
        if s.identifier == 'Result_Color':
            return s
    return n.outputs[2]


def toon_material(name, color, ambient=AMBIENT_NIGHT, texture=None, tex_scale=6.0, tex_color2=None,
                  mid_level=0.80, light_threshold=0.045, full_threshold=0.55, emission=0.0):
    """Toon de 2 faixas + sombra colorida, preservando a cor da luz (lanterna quente, lua fria).

    texture: None | 'noise' | 'planks' | 'brick'  (variação sutil da cor base)
    """
    m, nodes, links = _new_mat(name)
    out = nodes.new('ShaderNodeOutputMaterial')
    base_rgb = hex_rgb(color) if isinstance(color, str) else color

    # cor base (com textura opcional)
    rgb = nodes.new('ShaderNodeRGB')
    rgb.outputs[0].default_value = base_rgb + (1.0,)
    base_sock = rgb.outputs[0]
    if texture:
        c2 = hex_rgb(tex_color2) if isinstance(tex_color2, str) else (
            tex_color2 or tuple(x * 0.72 for x in base_rgb))
        rgb2 = nodes.new('ShaderNodeRGB')
        rgb2.outputs[0].default_value = c2 + (1.0,)
        coord = nodes.new('ShaderNodeTexCoord')
        mix = _mix_rgba(nodes)
        if texture == 'noise':
            t = nodes.new('ShaderNodeTexNoise')
            t.inputs['Scale'].default_value = tex_scale
            t.inputs['Detail'].default_value = 2.0
            links.new(coord.outputs['Object'], t.inputs['Vector'])
            ramp = nodes.new('ShaderNodeValToRGB')
            ramp.color_ramp.interpolation = 'CONSTANT'
            ramp.color_ramp.elements[0].position = 0.0
            ramp.color_ramp.elements[1].position = 0.55
            links.new(t.outputs['Factor'], ramp.inputs[0])
            links.new(ramp.outputs['Color'], mix.inputs['Factor'])
        elif texture == 'planks':
            t = nodes.new('ShaderNodeTexWave')
            t.wave_type = 'BANDS'
            t.bands_direction = 'Z'
            t.inputs['Scale'].default_value = tex_scale
            t.inputs['Distortion'].default_value = 0.0
            links.new(coord.outputs['Object'], t.inputs['Vector'])
            ramp = nodes.new('ShaderNodeValToRGB')
            ramp.color_ramp.interpolation = 'CONSTANT'
            ramp.color_ramp.elements[0].position = 0.0
            ramp.color_ramp.elements[1].position = 0.92
            links.new(t.outputs['Factor'], ramp.inputs[0])
            links.new(ramp.outputs['Color'], mix.inputs['Factor'])
        elif texture == 'brick':
            t = nodes.new('ShaderNodeTexBrick')
            t.inputs['Scale'].default_value = tex_scale
            t.inputs['Mortar Size'].default_value = 0.02
            t.inputs['Color1'].default_value = base_rgb + (1,)
            t.inputs['Color2'].default_value = tuple(x * 0.9 for x in base_rgb) + (1,)
            t.inputs['Mortar'].default_value = c2 + (1,)
            links.new(coord.outputs['Object'], t.inputs['Vector'])
            mix = None
            base_sock = t.outputs['Color']
        elif texture == 'grad':                     # degradê nas pontas (barra do kimono): c2 embaixo -> cor base
            sep = nodes.new('ShaderNodeSeparateXYZ')
            links.new(coord.outputs['Generated'], sep.inputs[0])
            ramp = nodes.new('ShaderNodeValToRGB')
            ramp.color_ramp.elements[0].position = 0.0
            ramp.color_ramp.elements[0].color = c2 + (1,)
            ramp.color_ramp.elements[1].position = tex_scale if tex_scale < 1 else 0.45
            ramp.color_ramp.elements[1].color = base_rgb + (1,)
            links.new(sep.outputs['Z'], ramp.inputs[0])
            mix = None
            base_sock = ramp.outputs['Color']
        elif texture in ('checker', 'diamond'):   # estampa de tecido (haori xadrez do Tanjiro; losango)
            t = nodes.new('ShaderNodeTexChecker')
            t.inputs['Scale'].default_value = tex_scale
            t.inputs['Color1'].default_value = base_rgb + (1,)
            t.inputs['Color2'].default_value = c2 + (1,)
            src = coord.outputs['Object']
            if texture == 'diamond':                # xadrez girado 45° em volta de Y (vira losango de frente)
                mp = nodes.new('ShaderNodeMapping')
                mp.inputs['Rotation'].default_value = (0.0, 0.7854, 0.0)
                links.new(src, mp.inputs['Vector'])
                src = mp.outputs['Vector']
            links.new(src, t.inputs['Vector'])
            mix = None
            base_sock = t.outputs['Color']
        if mix is not None:
            links.new(rgb.outputs[0], _mix_in(mix, 'A'))
            links.new(rgb2.outputs[0], _mix_in(mix, 'B'))
            base_sock = _mix_out(mix)

    # luz -> RGB
    diff = nodes.new('ShaderNodeBsdfDiffuse')
    diff.inputs['Color'].default_value = (1, 1, 1, 1)
    s2r = nodes.new('ShaderNodeShaderToRGB')
    links.new(diff.outputs[0], s2r.inputs[0])
    bw = nodes.new('ShaderNodeRGBToBW')
    links.new(s2r.outputs['Color'], bw.inputs[0])

    # matiz da luz (cor normalizada pela luminância), puxada um pouco para o branco
    add = nodes.new('ShaderNodeMath')
    add.operation = 'ADD'
    add.inputs[1].default_value = 0.001
    links.new(bw.outputs[0], add.inputs[0])
    div = nodes.new('ShaderNodeVectorMath')
    div.operation = 'DIVIDE'
    links.new(s2r.outputs['Color'], div.inputs[0])
    links.new(add.outputs[0], div.inputs[1])
    clampv = nodes.new('ShaderNodeVectorMath')
    clampv.operation = 'MINIMUM'
    clampv.inputs[1].default_value = (1.7, 1.7, 1.7)
    links.new(div.outputs[0], clampv.inputs[0])
    tint = _mix_rgba(nodes, fac=0.3)
    links.new(clampv.outputs[0], _mix_in(tint, 'A'))
    _mix_in(tint, 'B').default_value = (1, 1, 1, 1)

    # faixas
    lvl = nodes.new('ShaderNodeValToRGB')
    lvl.color_ramp.interpolation = 'CONSTANT'
    lvl.color_ramp.elements[0].position = 0.0
    lvl.color_ramp.elements[0].color = (mid_level, mid_level, mid_level, 1)
    lvl.color_ramp.elements[1].position = full_threshold
    lvl.color_ramp.elements[1].color = (1, 1, 1, 1)
    links.new(bw.outputs[0], lvl.inputs[0])
    step = nodes.new('ShaderNodeValToRGB')
    step.color_ramp.interpolation = 'CONSTANT'
    step.color_ramp.elements[0].position = 0.0
    step.color_ramp.elements[0].color = (0, 0, 0, 1)
    step.color_ramp.elements[1].position = light_threshold
    step.color_ramp.elements[1].color = (1, 1, 1, 1)
    links.new(bw.outputs[0], step.inputs[0])

    lit1 = nodes.new('ShaderNodeVectorMath')
    lit1.operation = 'MULTIPLY'
    links.new(base_sock, lit1.inputs[0])
    links.new(_mix_out(tint), lit1.inputs[1])
    lit2 = nodes.new('ShaderNodeVectorMath')
    lit2.operation = 'MULTIPLY'
    links.new(lit1.outputs[0], lit2.inputs[0])
    links.new(lvl.outputs['Color'], lit2.inputs[1])
    shd = nodes.new('ShaderNodeVectorMath')
    shd.operation = 'MULTIPLY'
    links.new(base_sock, shd.inputs[0])
    shd.inputs[1].default_value = ambient
    final = _mix_rgba(nodes)
    links.new(step.outputs['Color'], final.inputs['Factor'])
    links.new(shd.outputs[0], _mix_in(final, 'A'))
    links.new(lit2.outputs[0], _mix_in(final, 'B'))

    em = nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 1.0
    links.new(_mix_out(final), em.inputs['Color'])
    if emission > 0:  # objetos que brilham um pouco (lanternas): soma emissão da cor base
        em2 = nodes.new('ShaderNodeEmission')
        em2.inputs['Color'].default_value = base_rgb + (1,)
        em2.inputs['Strength'].default_value = emission
        addsh = nodes.new('ShaderNodeAddShader')
        links.new(em.outputs[0], addsh.inputs[0])
        links.new(em2.outputs[0], addsh.inputs[1])
        links.new(addsh.outputs[0], out.inputs['Surface'])
    else:
        links.new(em.outputs[0], out.inputs['Surface'])
    m.diffuse_color = base_rgb + (1,)
    return m


def emission_material(name, color, strength=1.0):
    m, nodes, links = _new_mat(name)
    out = nodes.new('ShaderNodeOutputMaterial')
    em = nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (hex_rgb(color) if isinstance(color, str) else color) + (1,)
    em.inputs['Strength'].default_value = strength
    links.new(em.outputs[0], out.inputs['Surface'])
    return m


def spirit_material(name, color, rim='#fff0a0', alpha=0.75, rim_power=2.2, strength=1.4):
    """Chakra/espírito: emissão semitransparente (DITHERED, sem problema de ordenação) com borda clara.
    O nó Value 'ALPHA' controla a opacidade (keyframe em nodes['ALPHA'].outputs[0].default_value)."""
    m, nodes, links = _new_mat(name)
    out = nodes.new('ShaderNodeOutputMaterial')
    a = nodes.new('ShaderNodeValue')
    a.name = a.label = 'ALPHA'
    a.outputs[0].default_value = alpha
    lw = nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.35
    pw = nodes.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.inputs[1].default_value = rim_power
    links.new(lw.outputs['Facing'], pw.inputs[0])
    col = _mix_rgba(nodes)
    _mix_in(col, 'A').default_value = hex_rgba(color)
    _mix_in(col, 'B').default_value = hex_rgba(rim)
    links.new(pw.outputs[0], col.inputs['Factor'])
    em = nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = strength
    links.new(_mix_out(col), em.inputs['Color'])
    tr = nodes.new('ShaderNodeBsdfTransparent')
    mix = nodes.new('ShaderNodeMixShader')
    links.new(a.outputs[0], mix.inputs[0])
    links.new(tr.outputs[0], mix.inputs[1])
    links.new(em.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs['Surface'])
    try:
        m.surface_render_method = 'DITHERED'
    except (AttributeError, TypeError):
        m.blend_method = 'HASHED'
    return m


def key_alpha(mat, frame, value):
    """Keyframe da opacidade de um spirit_material (ou de qualquer material com nó Value 'ALPHA')."""
    s = mat.node_tree.nodes['ALPHA'].outputs[0]
    s.default_value = value
    s.keyframe_insert('default_value', frame=frame)


_OUTLINE = {}


def outline_material(color='#120d10'):
    if color in _OUTLINE and _OUTLINE[color].name in bpy.data.materials:
        return _OUTLINE[color]
    m = emission_material(f'OUTLINE_{color}', color, 1.0)
    m.use_backface_culling = True
    if hasattr(m, 'use_backface_culling_shadow'):
        m.use_backface_culling_shadow = True
    _OUTLINE[color] = m
    return m


def add_outline(o, thickness=0.008, color='#120d10'):
    """Contorno 'inverted hull': casca com normais invertidas + backface culling."""
    mat = outline_material(color)
    o.data.materials.append(mat)
    idx = len(o.data.materials) - 1
    mod = o.modifiers.new('Outline', 'SOLIDIFY')
    mod.thickness = thickness
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_rim = False
    mod.use_even_offset = False
    mod.material_offset = idx
    return mod


# ---------------------------------------------------------------- mundo, luzes, câmera
def world_night_sky(top='#070b22', horizon='#2b2c5e', light_strength=0.0):
    """Céu em gradiente visto só pela câmera; não ilumina a cena (sombras toon controladas pelo material)."""
    w = bpy.data.worlds.new('World')
    bpy.context.scene.world = w
    try:
        w.use_nodes = True
    except AttributeError:
        pass
    nodes, links = w.node_tree.nodes, w.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputWorld')
    coord = nodes.new('ShaderNodeTexCoord')
    sep = nodes.new('ShaderNodeSeparateXYZ')
    links.new(coord.outputs['Generated'], sep.inputs[0])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = hex_rgba(horizon)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = hex_rgba(top)
    links.new(sep.outputs['Z'], ramp.inputs[0])
    bg_cam = nodes.new('ShaderNodeBackground')
    links.new(ramp.outputs['Color'], bg_cam.inputs['Color'])
    bg_light = nodes.new('ShaderNodeBackground')
    bg_light.inputs['Color'].default_value = hex_rgba(horizon)
    bg_light.inputs['Strength'].default_value = light_strength
    lp = nodes.new('ShaderNodeLightPath')
    mix = nodes.new('ShaderNodeMixShader')
    links.new(lp.outputs['Is Camera Ray'], mix.inputs['Factor'])
    links.new(bg_light.outputs[0], mix.inputs[1])
    links.new(bg_cam.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs['Surface'])
    return w


def world_gradient(stops, light_strength=0.0, name='WorldGrad'):
    """Céu em gradiente pela ELEVAÇÃO do olhar (0 = horizonte, 1 = zênite), funciona com câmera em movimento.
    stops = [(elevação 0..1, '#hex'), ...]."""
    w = bpy.data.worlds.new(name)
    bpy.context.scene.world = w
    try:
        w.use_nodes = True
    except AttributeError:
        pass
    nodes, links = w.node_tree.nodes, w.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputWorld')
    coord = nodes.new('ShaderNodeTexCoord')
    sep = nodes.new('ShaderNodeSeparateXYZ')
    links.new(coord.outputs['Generated'], sep.inputs[0])
    ramp = nodes.new('ShaderNodeValToRGB')
    els = ramp.color_ramp.elements
    while len(els) < len(stops):
        els.new(0.5)
    for el, (pos, col) in zip(els, stops):
        el.position = pos
        el.color = hex_rgba(col)
    links.new(sep.outputs['Z'], ramp.inputs[0])
    bg_cam = nodes.new('ShaderNodeBackground')
    links.new(ramp.outputs['Color'], bg_cam.inputs['Color'])
    bg_light = nodes.new('ShaderNodeBackground')
    bg_light.inputs['Strength'].default_value = light_strength
    lp = nodes.new('ShaderNodeLightPath')
    mix = nodes.new('ShaderNodeMixShader')
    links.new(lp.outputs['Is Camera Ray'], mix.inputs['Factor'])
    links.new(bg_light.outputs[0], mix.inputs[1])
    links.new(bg_cam.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs['Surface'])
    return w


def world_flat(color='#d9dde3'):
    w = bpy.data.worlds.new('WorldFlat')
    bpy.context.scene.world = w
    try:
        w.use_nodes = True
    except AttributeError:
        pass
    nodes, links = w.node_tree.nodes, w.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputWorld')
    bg_cam = nodes.new('ShaderNodeBackground')
    bg_cam.inputs['Color'].default_value = hex_rgba(color)
    bg_light = nodes.new('ShaderNodeBackground')
    bg_light.inputs['Strength'].default_value = 0.0
    lp = nodes.new('ShaderNodeLightPath')
    mix = nodes.new('ShaderNodeMixShader')
    links.new(lp.outputs['Is Camera Ray'], mix.inputs['Factor'])
    links.new(bg_light.outputs[0], mix.inputs[1])
    links.new(bg_cam.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs['Surface'])
    return w


def light(name, kind, loc=(0, 0, 0), color=(1, 1, 1), energy=10.0, radius=0.05, rot=None,
          size=(1.0, 1.0), angle_deg=0.5, parent=None):
    ld = bpy.data.lights.new(name, kind)
    ld.color = hex_rgb(color) if isinstance(color, str) else color
    ld.energy = energy
    ld.use_shadow = True
    if kind in ('POINT', 'SPOT'):
        ld.shadow_soft_size = radius
    if kind == 'SUN':
        ld.angle = math.radians(angle_deg)
    if kind == 'AREA':
        ld.shape = 'RECTANGLE'
        ld.size, ld.size_y = size
    o = bpy.data.objects.new(name, ld)
    link(o)
    o.location = loc
    if rot is not None:
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = rot
    if parent:
        o.parent = parent
    return o


def aim_quat(src, target):
    """Quaternion para um objeto (câmera/luz) em src olhar para target (-Z para frente, Y para cima)."""
    return (Vector(target) - Vector(src)).to_track_quat('-Z', 'Y')


def camera(name, loc, target, lens=35.0, make_active=True):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 300
    o = bpy.data.objects.new(name, cd)
    link(o)
    o.location = loc
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = aim_quat(loc, target)
    if make_active:
        bpy.context.scene.camera = o
    return o


def _vertical():
    return os.environ.get('VERTICAL') == '1'


def _pasta_vertical(path):
    """VERTICAL=1 (shorts 9:16): grava em renders/<pasta>_v/... sem tocar no render horizontal."""
    if not _vertical():
        return path
    d, b = os.path.split(path)
    if os.path.basename(d) == 'stills':
        d2 = os.path.join(os.path.dirname(d) + '_v', 'stills')
    else:
        d2 = d + '_v'
    os.makedirs(d2, exist_ok=True)
    return os.path.join(d2, b)


def render_still(path):
    sc = bpy.context.scene
    sc.render.filepath = _pasta_vertical(path)
    bpy.ops.render.render(write_still=True)


def render_animation(path_prefix, start, end):
    """RENDER_FRAMES="a-b,c-d" renderiza só esses quadros (ex.: só os trechos que um short usa)."""
    sc = bpy.context.scene
    sc.render.filepath = _pasta_vertical(path_prefix)
    faixas = os.environ.get('RENDER_FRAMES')
    rng = [(start, end)]
    if faixas:
        rng = []
        for fx in faixas.split(','):
            a, b = (int(v) for v in fx.split('-'))
            a, b = max(a, start), min(b, end)
            if a <= b:
                rng.append((a, b))
    for a, b in rng:
        sc.frame_start, sc.frame_end = a, b
        bpy.ops.render.render(animation=True)
