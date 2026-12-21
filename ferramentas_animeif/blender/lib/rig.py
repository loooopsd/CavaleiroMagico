"""Rig de verdade para os personagens do canal (desde o teste de luta do vídeo 03, 18/11/2026).

- armar(ch): troca os pivôs (ombro/quadril/cabeça) por uma ARMATURE com IK. Os membros-palito viram malha única com
  pesos suaves (cotovelo e joelho dobram de verdade), o corpo dobra em 3 ossos (pelve, coluna, peito), mãos, pés e
  cabeça vão presos aos ossos. Controles de animação: root, pelvis, spine, chest, head, ik_hand.L/R (filhos do peito),
  ik_foot.L/R (filhos do root) e os polos.
- rosto_morph(ch, ...): troca o rosto de variantes (liga/desliga seco) por peças com SHAPE KEYS que se transformam
  (piscar, meio fechado, bravo, arregalado; boca e sobrancelhas que mudam de forma).
- assar(arm, f0, f1): converte IK/constraints em keyframes nos ossos (para exportar GLB).

Lado: L = +X do personagem, R = -X. Frente do personagem = -Y (local do ROOT).
"""
import math
import bpy
import bmesh
from mathutils import Vector
from . import core, characters as C

INK = C.INK


# ------------------------------------------------------------------ utilidades
def _desc(o):
    return [o] + list(o.children_recursive)


def _smooth(e0, e1, x):
    if e0 == e1:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def _keep_world(o, fn):
    mw = o.matrix_world.copy()
    fn()
    bpy.context.view_layer.update()
    o.matrix_world = mw


def _to_bone(o, arm, bone):
    def f():
        o.parent = arm
        o.parent_type = 'BONE'
        o.parent_bone = bone
    _keep_world(o, f)


def _realize(o):
    """Aplica os modificadores (contorno vira geometria) e converte curva em malha. Mantém nome e materiais."""
    if o.type not in ('MESH', 'CURVE') or (o.type == 'MESH' and o.data.shape_keys):
        return o
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    no = bpy.data.objects.new(o.name + '_r', me)
    for col in o.users_collection:
        col.objects.link(no)
    no.parent = o.parent
    no.parent_type = o.parent_type
    no.parent_bone = o.parent_bone
    no.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    no.matrix_basis = o.matrix_basis.copy()
    no.visible_shadow = o.visible_shadow
    for c in list(o.children):
        _keep_world(c, lambda c=c: setattr(c, 'parent', no))
    name = o.name
    bpy.data.objects.remove(o, do_unlink=True)
    no.name = name
    return no


def _join(objs, name):
    objs = [o for o in objs if o is not None]
    if not objs:
        return None
    if len(objs) == 1:
        objs[0].name = name
        return objs[0]
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    return o


def limpar_ocultos(ch):
    """Apaga tudo o que está escondido (variantes de braço/rosto que o rig novo não usa)."""
    for o in list(ch.root.children_recursive):
        if o.name in bpy.data.objects and o.hide_render and o.type in ('MESH', 'CURVE'):
            for c in list(o.children_recursive):
                if c.name in bpy.data.objects:
                    bpy.data.objects.remove(c, do_unlink=True)
            bpy.data.objects.remove(o, do_unlink=True)


# ------------------------------------------------------------------ rosto com shape keys
def _band_mesh(ch, name, up, lo, out, rows=3):
    """Faixa colada na cabeça entre a curva de cima (up) e a de baixo (lo), com o mesmo nº de pontos.
    Serve para olho (meia elipse em cima/embaixo), boca e sobrancelha. Topologia fixa = dá para fazer morph."""
    bm = bmesh.new()
    grid = []
    for r in range(rows + 1):
        f = r / rows
        grid.append([bm.verts.new(ch.hf.surface(u[0] + (l[0] - u[0]) * f, u[1] + (l[1] - u[1]) * f, out)[0])
                     for u, l in zip(up, lo)])
    n = len(up)
    for r in range(rows):
        for i in range(n - 1):
            bm.faces.new((grid[r][i], grid[r][i + 1], grid[r + 1][i + 1], grid[r + 1][i]))
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        c = p.center
        if p.normal.dot(ch.hf.normal(Vector(c))) < 0:
            p.flip()
    me.update()
    return me


def _band_coords(ch, up, lo, out, rows=3):
    co = []
    for r in range(rows + 1):
        f = r / rows
        for u, l in zip(up, lo):
            co.append(ch.hf.surface(u[0] + (l[0] - u[0]) * f, u[1] + (l[1] - u[1]) * f, out)[0])
    return co


def peca_morph(ch, name, mat, out, shapes, base, parent=None):
    """shapes = {nome: (up, lo)}; base = nome da forma de repouso. Cria objeto com uma shape key por forma."""
    up, lo = shapes[base]
    me = _band_mesh(ch, name, up, lo, out)
    o = core.obj_from_mesh(name, me, mat, parent=parent or ch.head_pivot, shadow=False)
    o.shape_key_add(name='Basis', from_mix=False)
    for k, (u, l) in shapes.items():
        if k == base:
            continue
        sk = o.shape_key_add(name=k, from_mix=False)
        sk.value = 0.0                      # no Blender 5.x a shape key nova nasce com valor 1
        for i, c in enumerate(_band_coords(ch, u, l, out)):
            sk.data[i].co = c
    return o


def _ellipse_band(cx, cz, rx, rz, n=17, clamp=None, squash=None):
    up, lo = [], []
    for i in range(n):
        t = math.pi * i / (n - 1)
        x = cx - rx * math.cos(t)
        zu, zl = cz + rz * math.sin(t), cz - rz * math.sin(t)
        if clamp:
            zu = min(zu, clamp(x))
            zl = min(zl, clamp(x) - 0.0015)
        if squash is not None:
            zu = squash + (zu - squash) * 0.07
            zl = squash + (zl - squash) * 0.07
        up.append((x, zu))
        lo.append((x, zl))
    return up, lo


def _eye_shapes(cx, cz, rx, rz, side):
    """Formas do olho (para cada camada: borda, íris, pupila use o mesmo contorno de pálpebra)."""
    def half(x, top=cz + 0.18 * 0.043):
        return top

    def angry(x, s=side, x0=cx):
        return cz + 0.25 * 0.043 + 0.9 * s * (x - x0) * (0.043 / 0.043) - 0.004

    lid_low = cz - 0.12 * 0.043
    return {
        'open': _ellipse_band(cx, cz, rx, rz),
        'blink': _ellipse_band(cx, cz, rx * 1.08, rz, squash=lid_low),
        'half': _ellipse_band(cx, cz, rx, rz, clamp=half),
        'angry': _ellipse_band(cx, cz, rx, rz, clamp=angry),
        'wide': _ellipse_band(cx, cz + 0.004, rx * 1.3, rz * 1.28),
    }


def _layer_shapes(eye_shapes, cx, cz, k, eye_cz=None):
    """Mesma pálpebra para uma camada interna menor (íris/pupila): escala as formas pelo centro e corta pelo topo
    da camada de fora."""
    out = {}
    for nm, (oup, olo) in eye_shapes.items():
        src_u, src_l = eye_shapes['wide' if nm == 'wide' else 'open']
        u2, l2 = [], []
        for (xu, zu), (xl, zl) in zip(src_u, src_l):
            x = cx + (xu - cx) * k
            zu2, zl2 = cz + (zu - cz) * k, cz + (zl - cz) * k
            top, bot = _interp_x(oup, x) - 0.0012, _interp_x(olo, x) + 0.0012
            if top < bot:
                top = bot = (top + bot) / 2
            u2.append((x, max(bot, min(top, zu2))))
            l2.append((x, max(bot, min(top, zl2))))
        out[nm] = (u2, l2)
    return out


def _interp_x(curve, x):
    if x <= curve[0][0]:
        return curve[0][1]
    for (x0, z0), (x1, z1) in zip(curve, curve[1:]):
        if x <= x1:
            return z0 + (z1 - z0) * ((x - x0) / (x1 - x0) if x1 > x0 else 0)
    return curve[-1][1]


def rosto_morph(ch, eyes='dot', brows=True, mouth='line', iris_color='#6fd2ff', brow_color=INK, base=None,
                eye_size=(0.030, 0.043), mouth_z=-0.105, mouth_w=0.07):
    """Apaga o rosto de variantes e cria olhos/sobrancelhas/boca com shape keys.
    eyes: 'dot' (ponto preto), 'six' (íris azul + pupila, Gojo sem venda), None.
    Devolve dict nome -> objeto. Shape keys: olhos blink/half/angry/wide; sobrancelha raised/angry/sad/flat;
    boca (ver _mouth_shapes)."""
    for grp in ('eyes', 'brows', 'mouth', 'fx'):
        for objs in ch.face.get(grp, {}).values():
            for o in objs:
                if o.name in bpy.data.objects:
                    bpy.data.objects.remove(o, do_unlink=True)
    for o in list(ch.head_pivot.children_recursive):
        n = o.name
        if any(k in n for k in ('_eye_', '_lid_', '_iris', '_pup_', '_brow_', '_m_', '_fx_')):
            bpy.data.objects.remove(o, do_unlink=True)
    ch.face = {}
    ink = C._tm('face_ink', INK)
    P = {}
    sx, sz = eye_size
    if eyes:
        for side in (-1, 1):
            x = side * 0.105
            if eyes == 'six':
                S = 1.25
                base_sh = _eye_shapes(x, 0.0, sx * S * 1.13, sz * S * 1.1, side)
                P[f'eye_{side}'] = peca_morph(ch, f'{ch.name}_eyeM_{side}', ink, C.L_BASE, base_sh, 'open')
                iris = _layer_shapes(base_sh, x, 0.0, 0.86)
                P[f'iris_{side}'] = peca_morph(ch, f'{ch.name}_irisM_{side}',
                                               C._tm(f'{ch.name}_irisM', iris_color, mid_level=0.97), C.L_FILL, iris,
                                               'open')
                pup = _layer_shapes(base_sh, x, 0.0, 0.3)
                P[f'pup_{side}'] = peca_morph(ch, f'{ch.name}_pupM_{side}', ink, C.L_LINE, pup, 'open')
                hi = _layer_shapes(base_sh, x - 0.3 * sx, 0.35 * sz, 0.22)
                P[f'hi_{side}'] = peca_morph(ch, f'{ch.name}_hiM_{side}', C._em('eye_hi', '#ffffff', 1.0),
                                             C.L_LINE + 0.0008, hi, 'open')
            else:
                P[f'eye_{side}'] = peca_morph(ch, f'{ch.name}_eyeM_{side}', ink, C.L_BASE,
                                              _eye_shapes(x, 0.0, sx, sz, side), 'open')
    if brows:
        bm = C._tm('face_brow', brow_color)
        bz, bx = 0.078, (0.06, 0.15)
        for side in (-1, 1):
            def line(inner, outer, lift, s=side):
                pts = []
                for i in range(9):
                    t = i / 8
                    xx = s * bx[0] + (s * bx[1] - s * bx[0]) * t
                    pts.append((xx, bz + inner * (1 - t) + outer * t + lift * math.sin(math.pi * t)))
                if s < 0:
                    pts.reverse()
                w = 0.0115
                return [(x, z + w) for x, z in pts], [(x, z - w) for x, z in pts]
            sh = {'neutral': line(0.0, 0.0, 0.012), 'raised': line(0.032, 0.03, 0.02), 'angry': line(-0.032, 0.014, 0.0),
                  'sad': line(0.026, -0.014, 0.004), 'flat': line(-0.004, -0.004, 0.0)}
            P[f'brow_{side}'] = peca_morph(ch, f'{ch.name}_browM_{side}', bm, 0.008, sh, 'neutral')
    if mouth:
        P['mouth'] = peca_morph(ch, f'{ch.name}_mouthM', C._tm('mouth_dark', '#2a0d12'), C.L_BASE,
                                _mouth_shapes(mouth_w, mouth_z), 'smirk' if mouth == 'smirk' else 'line')
        if mouth == 'teeth':
            P['teeth'] = peca_morph(ch, f'{ch.name}_teethM', C._tm('face_white', '#ffffff'), C.L_FILL,
                                    _teeth_shapes(mouth_w, mouth_z), 'gritted')
    ch.morph = P
    return P


def _curve(xs, f):
    return [(x, f(x)) for x in xs]


def _mouth_shapes(w, mz, n=15):
    """Boca como faixa: 'line' (fechada reta), 'smirk' (sorriso torto), 'grin' (aberta larga), 'o' (susto),
    'shout' (grito, D grande), 'gritted' (larga e baixa, para os dentes)."""
    def xs(x0, x1):
        return [x0 + (x1 - x0) * i / (n - 1) for i in range(n)]
    th = 0.0085

    def thin(points):
        return [(x, z + th) for x, z in points], [(x, z - th) for x, z in points]
    smirk_pts = [(-0.55 * w, mz - 0.014), (-0.1 * w, mz - 0.02), (0.35 * w, mz - 0.012), (0.65 * w, mz + 0.006)]

    def smirk_f(x):
        # interpola a polilinha do sorriso torto
        for (x0, z0), (x1, z1) in zip(smirk_pts, smirk_pts[1:]):
            if x <= x1:
                t = (x - x0) / (x1 - x0)
                return z0 + (z1 - z0) * max(0.0, min(1.0, t))
        return smirk_pts[-1][1]
    sh = {}
    sh['line'] = thin(_curve(xs(-0.5 * w, 0.5 * w), lambda x: mz - 0.012))
    sh['smirk'] = thin(_curve(xs(-0.55 * w, 0.65 * w), smirk_f))
    X = xs(-0.78 * w, 0.78 * w)
    sh['grin'] = (_curve(X, lambda x: mz + 0.012 - 0.004 * (x / w) ** 2),
                  _curve(X, lambda x: mz + 0.012 - 0.062 * math.sqrt(max(0.0, 1 - (x / (0.78 * w)) ** 2)) - 0.004))
    Xo = xs(-0.026, 0.026)
    sh['o'] = (_curve(Xo, lambda x: mz - 0.018 + 0.034 * math.sqrt(max(0.0, 1 - (x / 0.026) ** 2))),
               _curve(Xo, lambda x: mz - 0.018 - 0.034 * math.sqrt(max(0.0, 1 - (x / 0.026) ** 2))))
    Xs = xs(-0.58 * w, 0.58 * w)
    sh['shout'] = (_curve(Xs, lambda x: mz + 0.018),
                   _curve(Xs, lambda x: mz + 0.018 - 0.105 * math.sqrt(max(0.0, 1 - (x / (0.58 * w)) ** 2)) - 0.002))
    Xg = xs(-0.62 * w, 0.62 * w)
    sh['gritted'] = (_curve(Xg, lambda x: mz + 0.008 - 0.004 * (x / w) ** 2),
                     _curve(Xg, lambda x: mz - 0.040 + 0.006 * (x / w) ** 2))
    return sh


def _teeth_shapes(w, mz, n=15):
    X = [-0.6 * w + 1.2 * w * i / (n - 1) for i in range(n)]
    gr = (_curve(X, lambda x: mz + 0.004 - 0.004 * (x / w) ** 2), _curve(X, lambda x: mz - 0.036 + 0.006 * (x / w) ** 2))
    # escondido: fileira de dentes encolhe para dentro do topo da boca
    Xh = [x * 0.2 for x in X]
    hid = (_curve(Xh, lambda x: mz + 0.003), _curve(Xh, lambda x: mz + 0.002))
    Xo = [-0.022 + 0.044 * i / (n - 1) for i in range(n)]
    o = (_curve(Xo, lambda x: mz + 0.012), _curve(Xo, lambda x: mz + 0.004))
    return {'gritted': gr, 'hidden': hid, 'o': o}


def shape(o, key, t, v, fps=30, interp='BEZIER'):
    """Keyframe do valor de uma shape key no tempo t (s)."""
    kb = o.data.shape_keys.key_blocks[key]
    kb.value = v
    kb.keyframe_insert('value', frame=round(t * fps) + 1)


# ------------------------------------------------------------------ armature
def armar(ch, cls='adult', venda_ossos=()):
    """Cria a armature no lugar dos pivôs e prende/pesa todas as peças. Chamar DEPOIS do rosto_morph.
    venda_ossos: nomes de ossos extras filhos da cabeça (variantes trocadas por escala)."""
    P = C.PROPS[cls]
    limpar_ocultos(ch)
    # converte tudo para malha real (contorno vira geometria)
    for o in list(ch.root.children_recursive):
        if o.name in bpy.data.objects:
            _realize(o)
    bpy.context.view_layer.update()
    ap = {s: ch.arm_pivot[s].location.copy() for s in (-1, 1)}
    lp = {s: ch.leg_pivot[s].location.copy() for s in (-1, 1)}
    hc = ch.head_pivot.location.copy()
    s_arm = P['arm']
    el_o, ha_o = C.ARM_POSES['down']
    torso_top = hc.z - P['head'][2] * 0.93
    hip_z = lp[1].z
    mid_z = (hip_z + ap[1].z) / 2

    arm_data = bpy.data.armatures.new(f'{ch.name}_RIGDATA')
    arm = bpy.data.objects.new(f'{ch.name}_RIG', arm_data)
    core.link(arm)
    arm.parent = ch.root
    arm.show_in_front = True
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.selected_objects:
        o.select_set(False)
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones

    def bone(name, h, t, parent=None, connect=False, deform=True, roll=0.0):
        b = eb.new(name)
        b.head, b.tail = Vector(h), Vector(t)
        b.roll = roll
        if parent:
            b.parent = eb[parent]
            b.use_connect = connect
        b.use_deform = deform
        return b
    bone('root', (0, 0, 0), (0, 0.25, 0), deform=False)
    bone('pelvis', (0, 0, hip_z), (0, 0, hip_z + 0.08), 'root')
    bone('spine', (0, 0, hip_z + 0.08), (0, 0, mid_z), 'pelvis', True)
    bone('chest', (0, 0, mid_z), (0, 0, torso_top), 'spine', True)
    bone('head', (0, 0, torso_top), (0, 0, hc.z + 0.32), 'chest')
    for nm in venda_ossos:
        bone(nm, (0, 0, hc.z), (0, 0, hc.z + 0.1), 'head', deform=False)
    knee = {}
    for s, L in ((1, 'L'), (-1, 'R')):
        sh = ap[s]
        el = sh + Vector((s * el_o[0], el_o[1] + 0.012, el_o[2])) * s_arm
        ha = sh + Vector((s * ha_o[0], ha_o[1], ha_o[2])) * s_arm
        hand_c = ha + (ha - el).normalized() * 0.03
        bone(f'upperarm.{L}', sh, el, 'chest')
        bone(f'forearm.{L}', el, ha, f'upperarm.{L}', True)
        bone(f'hand.{L}', ha, hand_c + (hand_c - ha) * 0.6, f'forearm.{L}', True)
        bone(f'ik_hand.{L}', ha, ha + Vector((0, 0, -0.06)), 'chest', deform=False)
        bone(f'pole_arm.{L}', el + Vector((s * 0.05, 0.45, 0)), el + Vector((s * 0.05, 0.5, 0)), 'chest', deform=False)
        hip = lp[s]
        ankle = Vector((s * (P['hip'] + 0.005), -0.005, 0.07))
        kn = (hip + ankle) / 2 + Vector((0, -0.018, 0))
        knee[s] = kn
        bone(f'thigh.{L}', hip, kn, 'pelvis')
        bone(f'shin.{L}', kn, ankle, f'thigh.{L}', True)
        bone(f'foot.{L}', ankle, ankle + Vector((0, -0.09, -0.05)), f'shin.{L}', True)
        bone(f'ik_foot.{L}', ankle, ankle + Vector((0, -0.09, -0.05)), 'root', deform=False)   # mesma direção do pé
        bone(f'pole_leg.{L}', kn + Vector((0, -0.6, 0)), kn + Vector((0, -0.65, 0)), 'root', deform=False)
    # roll: eixo X local de todos os ossos alinhado com +X do personagem (girar em X = dobrar para frente/trás)
    for b in eb:
        b.align_roll(Vector((0, -1, 0)) if abs(b.vector.normalized().z) > 0.7 else Vector((0, 0, 1)))
    bpy.ops.object.mode_set(mode='POSE')
    pb = arm.pose.bones
    for s, L in ((1, 'L'), (-1, 'R')):
        c = pb[f'forearm.{L}'].constraints.new('IK')
        c.target, c.subtarget = arm, f'ik_hand.{L}'
        c.pole_target, c.pole_subtarget = arm, f'pole_arm.{L}'
        c.pole_angle = math.radians(-90)
        c.chain_count = 2
        c = pb[f'shin.{L}'].constraints.new('IK')
        c.target, c.subtarget = arm, f'ik_foot.{L}'
        c.pole_target, c.pole_subtarget = arm, f'pole_leg.{L}'
        c.pole_angle = math.radians(90)          # -90 dobrava o joelho PARA TRÁS (feedback 18/11, Yuji agachado)
        c.chain_count = 2
        c = pb[f'foot.{L}'].constraints.new('COPY_ROTATION')     # pé fica paralelo ao chão (agachar não enfia a
        c.target, c.subtarget = arm, f'ik_foot.{L}'              # ponta no chão); para girar o pé (bater o pé,
        c.mix_mode = 'REPLACE'                                   # ponta do pé), gire o osso ik_foot
    for p in pb:
        p.rotation_mode = 'XYZ'
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    calibrar_polos(arm)

    # ---- peças
    def skin(o, groups):
        """groups: {osso: função(co_local_do_root) -> peso}"""
        if o is None:
            return
        _keep_world(o, lambda: setattr(o, 'parent', arm))
        mw = o.matrix_world
        rinv = ch.root.matrix_world.inverted()
        vgs = {b: o.vertex_groups.new(name=b) for b in groups}
        for v in o.data.vertices:
            p = rinv @ (mw @ v.co)
            ws = {b: max(0.0, f(p)) for b, f in groups.items()}
            tot = sum(ws.values()) or 1.0
            for b, w in ws.items():
                if w > 1e-4:
                    vgs[b].add([v.index], w / tot, 'REPLACE')
        m = o.modifiers.new('Armature', 'ARMATURE')
        m.object = arm

    # cabeça: tudo que é filho direto do pivô da cabeça vai preso ao osso da cabeça
    for o in list(ch.head_pivot.children):
        _to_bone(o, arm, 'head')
    for s, L in ((1, 'L'), (-1, 'R')):
        sh = ap[s]
        el = sh + Vector((s * el_o[0], el_o[1], el_o[2])) * s_arm
        ha = sh + Vector((s * ha_o[0], ha_o[1], ha_o[2])) * s_arm
        d = (ha - sh).normalized()
        sticks, rigid = [], []
        for o in list(ch.arm_pivot[s].children):
            if '_hand_' in o.name:
                rigid.append(o)
            else:
                sticks.append(o)
        for o in rigid:
            _to_bone(o, arm, f'hand.{L}')
        a = _join(sticks, f'{ch.name}_arm_{L}')
        skin(a, {f'upperarm.{L}': lambda p, el=el, d=d: 1 - _smooth(-0.022, 0.022, (p - el).dot(d)),
                 f'forearm.{L}': lambda p, el=el, d=d: _smooth(-0.022, 0.022, (p - el).dot(d))})
        sticks, rigid = [], []
        for o in list(ch.leg_pivot[s].children):
            (rigid if '_shoe_' in o.name else sticks).append(o)
        for o in rigid:
            _to_bone(o, arm, f'foot.{L}')
        g = _join(sticks, f'{ch.name}_leg_{L}')
        kz = knee[s].z
        skin(g, {f'thigh.{L}': lambda p, kz=kz: _smooth(kz - 0.03, kz + 0.03, p.z),
                 f'shin.{L}': lambda p, kz=kz: 1 - _smooth(kz - 0.03, kz + 0.03, p.z)})
    body = [o for o in ch.root.children if o.type == 'MESH']
    b = _join(body, f'{ch.name}_body')
    skin(b, {'pelvis': lambda p: 1 - _smooth(hip_z - 0.02, hip_z + 0.1, p.z),
             'spine': lambda p: min(_smooth(hip_z - 0.02, hip_z + 0.1, p.z), 1 - _smooth(mid_z - 0.06, mid_z + 0.06, p.z)),
             'chest': lambda p: _smooth(mid_z - 0.06, mid_z + 0.06, p.z)})
    for e in [ch.head_pivot] + list(ch.arm_pivot.values()) + list(ch.leg_pivot.values()):
        bpy.data.objects.remove(e, do_unlink=True)
    ch.rig = arm
    ch.ik_rest = {n: arm.data.bones[n].head_local.copy() for n in arm.data.bones.keys()}
    return arm


# ------------------------------------------------------------------ animação
class Anim:
    """Keyframes de pose em segundos. Rotações em graus no eixo local do osso (X = dobrar p/ frente/trás,
    Y = torcer no próprio eixo, Z = inclinar de lado). Posições dos IK em metros relativas ao repouso."""
    def __init__(self, arm, fps=30):
        self.arm, self.fps = arm, fps

    def F(self, t):
        return round(t * self.fps) + 1

    def rot(self, bone, t, deg, interp=None):
        p = self.arm.pose.bones[bone]
        p.rotation_euler = tuple(math.radians(a) for a in deg)
        p.keyframe_insert('rotation_euler', frame=self.F(t))
        self._interp(p, 'rotation_euler', t, interp)

    def loc(self, bone, t, off, interp=None):
        """off em metros no espaço do personagem (X lado, Y trás, Z cima), convertido para o local do osso."""
        p = self.arm.pose.bones[bone]
        bm = p.bone.matrix_local.to_3x3()
        p.location = bm.inverted() @ Vector(off)
        p.keyframe_insert('location', frame=self.F(t))
        self._interp(p, 'location', t, interp)

    def scl(self, bone, t, s, interp=None):
        p = self.arm.pose.bones[bone]
        p.scale = (s, s, s) if isinstance(s, (int, float)) else s
        p.keyframe_insert('scale', frame=self.F(t))
        self._interp(p, 'scale', t, interp)

    def _interp(self, p, prop, t, interp):
        if not interp:
            return
        act = self.arm.animation_data.action
        path = p.path_from_id(prop)
        for fc in _fcurves(act):
            if fc.data_path == path:
                for k in fc.keyframe_points:
                    if k.co.x == self.F(t):
                        k.interpolation = interp


def _fcurves(act):
    """F-curves de uma action (Blender 5.x: layers/strips/channelbags; antigo: action.fcurves)."""
    if hasattr(act, 'fcurves') and not hasattr(act, 'layers'):
        return list(act.fcurves)
    out = []
    for ly in act.layers:
        for st in ly.strips:
            for cb in st.channelbags:
                out.extend(cb.fcurves)
    return out


def suavizar(arm, ease='EASE_IN_OUT'):
    """Todas as chaves com Bezier automático 'clamped' (movimento fluido, sem passar do ponto)."""
    if not arm.animation_data or not arm.animation_data.action:
        return
    for fc in _fcurves(arm.animation_data.action):
        for k in fc.keyframe_points:
            if k.interpolation == 'BEZIER':
                k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
        fc.update()


def assar(arm, f0, f1):
    """Converte IK em rotação de osso, quadro a quadro (o GLB não leva constraints)."""
    for o in bpy.context.selected_objects:
        o.select_set(False)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.nla.bake(frame_start=f0, frame_end=f1, only_selected=False, visual_keying=True, clear_constraints=True,
                     use_current_action=True, bake_types={'POSE'})
    bpy.ops.object.mode_set(mode='OBJECT')


# ------------------------------------------------------------------ poses calculadas pela geometria do rig
def _tronco_frente(ch, z):
    """Meia-largura e frente (y negativo) do tronco na altura z, medidas na malha do corpo (espaço da armature)."""
    from . import olho_rig as O
    T = O._tronco(ch.rig)
    if T is None:
        return 0.2, 0.18
    zmin, zmax, a, b = T
    u = max(0.0, min(1.0, (z - zmin) / max(1e-6, zmax - zmin)))
    return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u


def bracos_cruzados(ch, cima='L'):
    """Braços cruzados possíveis para o CHIBI (feedback 18/11): o antebraço (~0,17 m) não alcança o outro lado do tronco
    (~0,40 m), então: braços descem pelos lados (visíveis), cotovelos rentes ao tronco e um pouco à frente, antebraços
    na HORIZONTAL empilhados na frente do peito (um em cima, outro embaixo), palma da mão de cima apoiada no antebraço
    de baixo. Tudo medido no rig (ombro, comprimentos, frente do tronco). Devolve {osso: deslocamento} para Anim.loc."""
    B = ch.rig.data.bones
    sgn = {'L': 1, 'R': -1}
    baixo = 'R' if cima == 'L' else 'L'
    out = {}
    for s in ('L', 'R'):
        sh = B[f'upperarm.{s}'].head_local
        lu, lf = B[f'upperarm.{s}'].length, B[f'forearm.{s}'].length
        z_cot = sh.z - lu * 0.72
        rx, ry = _tronco_frente(ch, z_cot)
        # cotovelo: no alcance do braço, rente à lateral do tronco e à frente
        cot = Vector((sgn[s] * rx * 0.72, -(ry + 0.05), z_cot))      # à frente do peito: antebraços cruzam de verdade
        d = cot - sh
        cot = sh + d.normalized() * lu * 0.98
        dz = 0.03 if s == cima else -0.03                 # um antebraço em cima do outro
        dy = -0.03 if s == cima else 0.0                  # o de cima um pouco mais à frente (apoia no outro)
        frente = -(ry + 0.06) + dy
        mao = Vector((cot.x - sgn[s] * lf * 0.97, frente - 0.02, cot.z + dz + 0.02))
        v = mao - cot                                     # mantém o antebraço no comprimento dele
        mao = cot + v.normalized() * lf * 0.97
        out[f'ik_hand.{s}'] = tuple(mao - B[f'ik_hand.{s}'].head_local)
        polo = cot + Vector((sgn[s] * 0.5, -0.15, -0.05))
        out[f'pole_arm.{s}'] = tuple(polo - B[f'pole_arm.{s}'].head_local)
    return out


def calibrar_polos(arm):
    """Acha, por membro, o pole_angle que faz o cotovelo/joelho apontar PARA o polo (feedback 18/11: cotovelo e joelho
    iam ~60-90° para o lado errado). Dobra o membro com um alvo de teste, procura o ângulo e grava; vale para qualquer
    personagem/proporção (a orientação dos ossos muda de um lado para o outro)."""
    pb = arm.pose.bones
    lados = []
    for s in ('L', 'R'):
        lados.append((f'forearm.{s}', f'upperarm.{s}', f'hand.{s}', f'ik_hand.{s}', f'pole_arm.{s}',
                      Vector((0, -0.12, 0.2)), Vector((0.5 if s == 'L' else -0.5, -0.2, 0))))
        lados.append((f'shin.{s}', f'thigh.{s}', f'shin.{s}', f'ik_foot.{s}', f'pole_leg.{s}',
                      Vector((0, 0.0, 0.14)), Vector((0, -0.5, 0))))
    for osso_ik, raiz, fim, alvo, polo, dobra, empurra in lados:
        c = next(c for c in pb[osso_ik].constraints if c.type == 'IK')
        loc_a, loc_p = pb[alvo].location.copy(), pb[polo].location.copy()
        pb[alvo].matrix = pb[alvo].matrix @ __import__('mathutils').Matrix.Translation(Vector())   # garante matrix válida
        ma = pb[alvo].matrix.copy()
        ma.translation = ma.translation + dobra
        pb[alvo].matrix = ma
        mp = pb[polo].matrix.copy()
        base = (pb[raiz].head + ma.translation) / 2
        mp.translation = base + empurra
        pb[polo].matrix = mp
        melhor = (-9, 0)
        for ang in range(-180, 180, 5):
            c.pole_angle = math.radians(ang)
            bpy.context.view_layer.update()
            sh, el = pb[raiz].head, pb[osso_ik].head
            fimp = pb[osso_ik].tail
            ax = (fimp - sh).normalized()
            v1, v2 = el - sh, pb[polo].head - sh
            v1 -= ax * v1.dot(ax)
            v2 -= ax * v2.dot(ax)
            if v1.length > 1e-5 and v2.length > 1e-5:
                melhor = max(melhor, (v1.normalized().dot(v2.normalized()), ang))
        c.pole_angle = math.radians(melhor[1])
        pb[alvo].location, pb[polo].location = loc_a, loc_p
        bpy.context.view_layer.update()
        print(f'[rig] polo {osso_ik}: {melhor[1]}° (alinhamento {melhor[0]:.3f})')
