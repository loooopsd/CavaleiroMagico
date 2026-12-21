# vento.py — vento procedural (Geometry Nodes + tempo da cena) para tudo que balança no cenario.
#   Forca global: scene['vento'] (1 = brisa, 3 = ventania). Pode ser animada com keyframes (rajada no momento certo do video).
#   cordao(ob, A, B, sag)   bandeirolas: o cordao balanca como pendulo e as bandeirinhas tremulam abaixo dele
#   bandeira(ob, L)         bandeira presa no mastro em x=0, comprimento L em +X: onda que cresce para a ponta
#   arvore(ob, altura)      copa balanca (mais no alto) + folhas tremem
#   O tempo vem do no Scene Time; nada precisa ser assado (bake), funciona em qualquer quadro.
import bpy, math


def _driver_vento(md, sock_name):
    sc = bpy.context.scene
    if 'vento' not in sc: sc['vento'] = 1.0
    ident = md.node_group.interface.items_tree[sock_name].identifier
    try:   # Blender 5.x: entradas em .properties.inputs
        fc = md.id_data.driver_add(f'modifiers["{md.name}"].properties.inputs.{ident}.value')
    except TypeError:   # Blender 4.x: IDProperty no modificador
        fc = md.id_data.driver_add(f'modifiers["{md.name}"]["{ident}"]')
    d = fc.driver; d.type = 'SCRIPTED'
    v = d.variables.new(); v.name = 'v'; v.targets[0].id_type = 'SCENE'; v.targets[0].id = sc; v.targets[0].data_path = '["vento"]'
    d.expression = 'v'


def _grupo(nome, extra):
    ng = bpy.data.node_groups.get(nome)
    if ng: bpy.data.node_groups.remove(ng)
    ng = bpy.data.node_groups.new(nome, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    for nm, tp, dv in extra:
        s = ng.interface.new_socket(nm, in_out='INPUT', socket_type=tp)
        try: s.default_value = dv
        except Exception: pass
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    return ng


class _G:
    def __init__(s, ng): s.n, s.l = ng.nodes, ng.links; s.gi = s.n.new('NodeGroupInput'); s.go = s.n.new('NodeGroupOutput')
    def math(s, op, a, b=None):
        nd = s.n.new('ShaderNodeMath'); nd.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if hasattr(v, 'is_output'): s.l.new(v, nd.inputs[i])
            else: nd.inputs[i].default_value = v
        return nd.outputs[0]
    def vec(s, op, a, b=None):
        nd = s.n.new('ShaderNodeVectorMath'); nd.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            k = i if not (op == 'SCALE' and i == 1) else 'Scale'
            if hasattr(v, 'is_output'): s.l.new(v, nd.inputs[k])
            else: nd.inputs[k].default_value = v
        return [o for o in nd.outputs if o.type == ('VALUE' if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else 'VECTOR')][0]
    def sep(s, v):
        nd = s.n.new('ShaderNodeSeparateXYZ'); s.l.new(v, nd.inputs[0]); return nd.outputs
    def comb(s, x=0.0, y=0.0, z=0.0):
        nd = s.n.new('ShaderNodeCombineXYZ')
        for i, v in enumerate((x, y, z)):
            if hasattr(v, 'is_output'): s.l.new(v, nd.inputs[i])
            else: nd.inputs[i].default_value = v
        return nd.outputs[0]
    def tempo(s):
        return s.n.new('GeometryNodeInputSceneTime').outputs['Seconds']
    def pos(s): return s.n.new('GeometryNodeInputPosition').outputs[0]
    def fim(s, offset):
        sp = s.n.new('GeometryNodeSetPosition'); s.l.new(s.gi.outputs[0], sp.inputs['Geometry']); s.l.new(offset, sp.inputs['Offset'])
        s.l.new(sp.outputs[0], s.go.inputs[0])


def cordao(ob, A, B, sag, fase=0.0):
    """ob: malha das bandeirolas em coordenadas de mundo (objeto na origem). A, B: pontas (presas); sag: barriga (m)."""
    ng = _grupo('gn_vento_' + ob.name, [('Vento', 'NodeSocketFloat', 1.0)]); g = _G(ng)
    A = tuple(A); B = tuple(B); AB = (B[0] - A[0], B[1] - A[1], B[2] - A[2]); L2 = sum(c * c for c in AB) or 1.0
    hx, hy = -AB[1], AB[0]; hl = math.hypot(hx, hy) or 1.0; perp = (hx / hl, hy / hl, 0.0)
    p = g.pos(); rel = g.vec('SUBTRACT', p, A)
    t = g.math('MULTIPLY', g.vec('DOT_PRODUCT', rel, AB), 1.0 / L2)
    t = g.math('MINIMUM', g.math('MAXIMUM', t, 0.0), 1.0)
    bar = g.math('MULTIPLY', g.math('MULTIPLY', t, g.math('SUBTRACT', 1.0, t)), 4.0)       # 0 nas pontas, 1 no meio
    T = g.tempo(); v = g.gi.outputs['Vento']
    # pendulo: duas senoides + rajada lenta; amplitude proporcional a barriga e ao vento
    w1 = g.math('SINE', g.math('ADD', g.math('MULTIPLY', T, 1.3), fase))
    w2 = g.math('SINE', g.math('ADD', g.math('MULTIPLY', T, 3.1), fase * 1.7 + 1.0))
    raj = g.math('ADD', 0.6, g.math('MULTIPLY', g.math('SINE', g.math('MULTIPLY', T, 0.31)), 0.4))
    balanco = g.math('MULTIPLY', g.math('MULTIPLY', g.math('ADD', w1, g.math('MULTIPLY', w2, 0.35)), raj), bar)
    balanco = g.math('MULTIPLY', g.math('MULTIPLY', balanco, v), 0.22 * max(sag, 0.2) / 0.5)
    # bandeirinhas: abaixo do cordao, tremulam (proporcional a distancia abaixo do cordao)
    zc = g.math('SUBTRACT', g.math('ADD', A[2], g.math('MULTIPLY', t, AB[2])), g.math('MULTIPLY', bar, sag))
    prof = g.math('MAXIMUM', g.math('SUBTRACT', zc, g.sep(p)[2]), 0.0)
    trem = g.math('SINE', g.math('ADD', g.math('MULTIPLY', T, 9.0), g.math('MULTIPLY', t, 40.0)))
    trem = g.math('MULTIPLY', g.math('MULTIPLY', trem, prof), g.math('MULTIPLY', v, 0.55))
    lat = g.math('ADD', balanco, trem)
    off = g.vec('ADD', g.vec('SCALE', perp, lat), g.comb(z=g.math('MULTIPLY', g.math('MULTIPLY', g.math('ABSOLUTE', balanco), -0.25), 1.0)))
    g.fim(off)
    md = ob.modifiers.new('vento', 'NODES'); md.node_group = ng; _driver_vento(md, 'Vento'); return md


def bandeira(ob, L, fase=0.0, amp=0.18):
    """bandeira presa em x=0 (local), ponta em x=L; a malha precisa ter subdivisoes em X."""
    ng = _grupo('gn_vento_' + ob.name, [('Vento', 'NodeSocketFloat', 1.0)]); g = _G(ng)
    p = g.pos(); x, y, z = g.sep(p); T = g.tempo(); v = g.gi.outputs['Vento']
    k = g.math('POWER', g.math('MAXIMUM', g.math('MULTIPLY', x, 1.0 / L), 0.0), 1.3)
    onda = g.math('SINE', g.math('SUBTRACT', g.math('MULTIPLY', x, 6.0 / L * 3.14), g.math('ADD', g.math('MULTIPLY', T, 7.0), fase)))
    onda2 = g.math('SINE', g.math('SUBTRACT', g.math('MULTIPLY', z, 5.0), g.math('MULTIPLY', T, 4.0)))
    dy = g.math('MULTIPLY', g.math('MULTIPLY', g.math('ADD', onda, g.math('MULTIPLY', onda2, 0.3)), k), g.math('MULTIPLY', v, amp * L))
    dz = g.math('MULTIPLY', k, g.math('MULTIPLY', g.math('SUBTRACT', 1.6, v), 0.06 * L))      # sem vento a ponta cai um pouco
    g.fim(g.comb(y=dy, z=dz))
    md = ob.modifiers.new('vento', 'NODES'); md.node_group = ng; _driver_vento(md, 'Vento'); return md


def arvore(ob, altura, amp=0.035, fase=0.0):
    """balanco da copa: cresce com (z/altura)^2; tremor fino das folhas."""
    ng = _grupo('gn_vento_' + ob.name, [('Vento', 'NodeSocketFloat', 1.0)]); g = _G(ng)
    p = g.pos(); x, y, z = g.sep(p); T = g.tempo(); v = g.gi.outputs['Vento']
    h = g.math('POWER', g.math('MAXIMUM', g.math('MULTIPLY', z, 1.0 / altura), 0.0), 2.0)
    s1 = g.math('SINE', g.math('ADD', g.math('MULTIPLY', T, 1.1), fase))
    s2 = g.math('SINE', g.math('ADD', g.math('MULTIPLY', T, 0.7), fase + 2.0))
    a = g.math('MULTIPLY', g.math('MULTIPLY', h, v), amp * altura)
    nz = g.n.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 0.8
    g.l.new(p, nz.inputs['Vector']); g.l.new(g.math('MULTIPLY', T, 2.5), nz.inputs['W'])
    tr = g.math('MULTIPLY', g.math('SUBTRACT', nz.outputs['Fac'], 0.5), g.math('MULTIPLY', g.math('MULTIPLY', h, v), 0.06))
    g.fim(g.comb(x=g.math('ADD', g.math('MULTIPLY', s1, a), tr), y=g.math('ADD', g.math('MULTIPLY', s2, g.math('MULTIPLY', a, 0.6)), tr)))
    md = ob.modifiers.new('vento', 'NODES'); md.node_group = ng; _driver_vento(md, 'Vento'); return md
