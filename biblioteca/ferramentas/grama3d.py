# grama3d.py — grama e flores 3D (estilo frame C) so na frente de uma camera, acompanhando o relevo.
#   grama_camera(cam, H, d0, d1, excluir, c)  -> objeto GRAMA_<cam> com 2 modificadores GN (laminas + flores)
#   H(x, y): altura do terreno; excluir(x, y) -> True onde nao pode ter grama (estrada, rio, pedra)
#   A densidade e o tamanho caem com a distancia da camera (sem borda visivel); depois disso vale a textura do chao.
#   so_da_camera(nome_cam): mostra so a grama da camera ativa (as outras somem do render).
import bpy, bmesh, math
from mathutils import Vector
import toon_lib as T

HAZE = (18, 300, 0.72)   # igual ao k_grama, para emendar com o chao


def _obj(nome, bm, c, mat=None, oculto=False):
    me = bpy.data.meshes.get(nome)
    if me: bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    if mat: me.materials.append(mat)
    ob = bpy.data.objects.get(nome)
    if ob: bpy.data.objects.remove(ob, do_unlink=True)
    ob = bpy.data.objects.new(nome, me); c.objects.link(ob)
    if oculto: ob.hide_render = ob.hide_viewport = True
    return ob


def mats():
    mg = bpy.data.materials.get('k_lamina') or T.toon('k_lamina', '#3E8A2C', pattern='lamina', pat={'ponta': '#8FD04A', 'var': 0.14}, brush=0, haze=HAZE,
                                                       tex=dict(id='leafy_grass', escala=0.5, forca=0.3, croma=0.1, bump=0.0))
    mf = bpy.data.materials.get('k_flor3d') or T.toon('k_flor3d', '#FFFFFF', vary=['#FFFFFF', '#FFD43A', '#B58AF0', '#FF9CC2', '#FFFFFF', '#F25A4A'],
                                                       pattern='cima', pat={'var': 0.05}, brush=0, haze=HAZE,
                                                       tex=dict(id='clay_plaster', escala=0.3, forca=0.3, croma=0.0, bump=0.0))
    return mg, mf


def lamina(c, h=0.24, w=0.022):
    bm = bmesh.new(); seg = 4; vs = []
    for i in range(seg + 1):
        t = i / seg; ww = w * (1 - t) ** 0.8; bend = 0.25 * h * t * t
        vs.append((bm.verts.new((-ww / 2, bend, h * t)), bm.verts.new((ww / 2, bend, h * t))))
    for a, b in zip(vs, vs[1:]): bm.faces.new((a[0], a[1], b[1], b[0]))
    uv = bm.loops.layers.uv.new()
    for f in bm.faces:
        for lp in f.loops: lp[uv].uv = (0.5, lp.vert.co.z / h)
    return _obj('G3D_lamina', bm, c, mats()[0], oculto=True)


def flor(c):
    bm = bmesh.new(); cen = bm.verts.new((0, 0, 0.13)); ring = []
    for i in range(10):
        a = 2 * math.pi * i / 10; r = 0.026 if i % 2 == 0 else 0.012
        ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a) * 0.6, 0.13 + r * math.sin(a) * 0.5)))
    for i in range(10): bm.faces.new((cen, ring[i], ring[(i + 1) % 10]))
    s0 = bm.verts.new((-0.003, 0, 0)); s1 = bm.verts.new((0.003, 0, 0)); s2 = bm.verts.new((0.003, 0, 0.125)); s3 = bm.verts.new((-0.003, 0, 0.125))
    bm.faces.new((s0, s1, s2, s3))
    return _obj('G3D_flor', bm, c, mats()[1], oculto=True)


def _gn(nome, ob, cam_xy, ramos):
    """um so node group: cada ramo (inst, dens, d0, d1, smin, smax, seed) espalha sobre a malha-base; saida = juncao dos ramos."""
    ng = bpy.data.node_groups.get(nome)
    if ng: bpy.data.node_groups.remove(ng)
    ng = bpy.data.node_groups.new(nome, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n, l = ng.nodes, ng.links
    gi = n.new('NodeGroupInput'); go = n.new('NodeGroupOutput'); jn = n.new('GeometryNodeJoinGeometry')
    pos = n.new('GeometryNodeInputPosition'); sep = n.new('ShaderNodeSeparateXYZ'); l.new(pos.outputs[0], sep.inputs[0])
    cmb = n.new('ShaderNodeCombineXYZ'); l.new(sep.outputs[0], cmb.inputs[0]); l.new(sep.outputs[1], cmb.inputs[1])
    dist = n.new('ShaderNodeVectorMath'); dist.operation = 'DISTANCE'; dist.inputs[1].default_value = (cam_xy[0], cam_xy[1], 0)
    l.new(cmb.outputs[0], dist.inputs[0]); dval = [o for o in dist.outputs if o.type == 'VALUE'][0]
    for (inst, dens, d0, d1, smin, smax, seed) in ramos:
        mr = n.new('ShaderNodeMapRange'); mr.inputs[1].default_value = d0; mr.inputs[2].default_value = d1
        mr.inputs[3].default_value = 1.0; mr.inputs[4].default_value = 0.0; l.new(dval, mr.inputs[0])
        pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6; l.new(mr.outputs[0], pw.inputs[0])
        dm = n.new('ShaderNodeMath'); dm.operation = 'MULTIPLY'; dm.inputs[1].default_value = dens; l.new(pw.outputs[0], dm.inputs[0])
        dp = n.new('GeometryNodeDistributePointsOnFaces'); dp.inputs['Seed'].default_value = seed
        l.new(gi.outputs[0], dp.inputs['Mesh']); l.new(dm.outputs[0], dp.inputs['Density'])
        oi = n.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = inst
        iop = n.new('GeometryNodeInstanceOnPoints')
        rr = n.new('FunctionNodeRandomValue'); rr.data_type = 'FLOAT_VECTOR'
        rr.inputs['Min'].default_value = (-0.25, -0.25, 0); rr.inputs['Max'].default_value = (0.25, 0.25, 6.283)
        rs = n.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'
        fl = [x for x in rs.inputs if x.type == 'VALUE' and x.name in ('Min', 'Max')]; fl[0].default_value = smin; fl[1].default_value = smax
        rs_out = [x for x in rs.outputs if x.type == 'VALUE'][0]
        mr2 = n.new('ShaderNodeMapRange'); mr2.inputs[1].default_value = d0; mr2.inputs[2].default_value = d1
        mr2.inputs[3].default_value = 1.0; mr2.inputs[4].default_value = 0.6; l.new(dval, mr2.inputs[0])
        ms = n.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; l.new(rs_out, ms.inputs[0]); l.new(mr2.outputs[0], ms.inputs[1])
        l.new(dp.outputs['Points'], iop.inputs['Points']); l.new(oi.outputs['Geometry'], iop.inputs['Instance'])
        l.new(rr.outputs[0], iop.inputs['Rotation']); l.new(ms.outputs[0], iop.inputs['Scale']); l.new(iop.outputs[0], jn.inputs[0])
    # vento: cada lamina inclina (gira em torno do proprio pe) por um ruido 4D que anda no tempo -> ondas passando no gramado
    tm = n.new('GeometryNodeInputSceneTime'); ip = n.new('GeometryNodeInputPosition')
    nz = n.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 0.18; nz.inputs['Detail'].default_value = 1.0
    off = n.new('ShaderNodeVectorMath'); off.operation = 'ADD'; l.new(ip.outputs[0], off.inputs[0])
    tv = n.new('ShaderNodeCombineXYZ'); mt = n.new('ShaderNodeMath'); mt.operation = 'MULTIPLY'; mt.inputs[1].default_value = -1.4
    l.new(tm.outputs['Seconds'], mt.inputs[0]); l.new(mt.outputs[0], tv.inputs[0]); l.new(tv.outputs[0], off.inputs[1])
    l.new(off.outputs[0], nz.inputs['Vector'])
    mw = n.new('ShaderNodeMath'); mw.operation = 'MULTIPLY'; mw.inputs[1].default_value = 0.6; l.new(tm.outputs['Seconds'], mw.inputs[0]); l.new(mw.outputs[0], nz.inputs['W'])
    vi = n.new('ShaderNodeValue'); vi.name = vi.label = 'Vento'; vi.outputs[0].default_value = 1.0
    sub = n.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = 0.35; l.new(nz.outputs['Fac'], sub.inputs[0])
    amp = n.new('ShaderNodeMath'); amp.operation = 'MULTIPLY'; l.new(sub.outputs[0], amp.inputs[0]); l.new(vi.outputs[0], amp.inputs[1])
    amp2 = n.new('ShaderNodeMath'); amp2.operation = 'MULTIPLY'; amp2.inputs[1].default_value = 0.55; l.new(amp.outputs[0], amp2.inputs[0])
    rot = n.new('ShaderNodeCombineXYZ'); l.new(amp2.outputs[0], rot.inputs[1])
    ri = n.new('GeometryNodeRotateInstances'); ri.inputs['Local Space'].default_value = False
    l.new(jn.outputs[0], ri.inputs['Instances']); l.new(rot.outputs[0], ri.inputs['Rotation']); l.new(ip.outputs[0], ri.inputs['Pivot Point'])   # gira no pe de cada lamina
    l.new(ri.outputs[0], go.inputs[0])
    try:   # forca do vento da cena tambem move a grama
        fc = vi.outputs[0].driver_add('default_value'); d = fc.driver; d.type = 'SCRIPTED'
        v = d.variables.new(); v.name = 'v'; v.targets[0].id_type = 'SCENE'; v.targets[0].id = bpy.context.scene; v.targets[0].data_path = '["vento"]'
        d.expression = 'v'
    except Exception: pass
    md = ob.modifiers.new(nome, 'NODES'); md.node_group = ng; return md


def grama_camera(cam, H, d0=0.6, d1=20.0, excluir=None, c=None, dens=2000, fade=(4.5, 16.0), flores=40, passo=0.8, margem=1.3):
    """malha-base no relevo cobrindo o que a camera ve entre d0 e d1 m; laminas e flores por GN com fade."""
    c = c or bpy.context.scene.collection
    lam = bpy.data.objects.get('G3D_lamina') or lamina(c); fl = bpy.data.objects.get('G3D_flor') or flor(c)
    M = cam.matrix_world; o = M.translation; f = M.to_3x3() @ Vector((0, 0, -1)); f.z = 0; f.normalize(); r = Vector((f.y, -f.x, 0))
    half = (10.125 / cam.data.lens) * margem   # meia largura do sensor 9:16 (36*9/16/2) / lente
    nv = max(2, int((d1 - d0) / passo) + 1); nu = min(140, max(3, int(2 * half * d1 / passo) + 1))
    bm = bmesh.new(); grid = []
    for i in range(nv):
        v = d0 + (d1 - d0) * i / (nv - 1); hw = half * v + 0.6; row = []
        for j in range(nu):
            u = -hw + 2 * hw * j / (nu - 1); p = o + f * v + r * u
            row.append(bm.verts.new((p.x, p.y, H(p.x, p.y) - 0.02)))
        grid.append(row)
    for i in range(nv - 1):
        for j in range(nu - 1):
            q = (grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j])
            cx = sum(v.co.x for v in q) / 4; cy = sum(v.co.y for v in q) / 4
            if excluir and excluir(cx, cy): continue
            bm.faces.new(q)
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    nome = 'GRAMA_' + cam.name.replace('CAM_', '')
    ob = _obj(nome, bm, c); ob['camera'] = cam.name
    # a base em si nao aparece: so as instancias
    _gn('gn_' + nome, ob, (o.x, o.y), [(lam, dens, fade[0], fade[1], 0.75, 1.7, 7), (fl, flores, fade[0] - 0.5, fade[1] - 2.0, 1.0, 1.7, 8)])
    return ob


def so_da_camera(nome_cam):
    for ob in bpy.data.objects:
        if ob.name.startswith('GRAMA_') and 'camera' in ob:
            vis = ob['camera'] == nome_cam
            ob.hide_render = not vis
