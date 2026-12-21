# heroi_anim.py — atuacao do heroi (valido para todo video)
#  - Expressoes: NUNCA troca de sprite. Olhos, sobrancelhas e boca tem shape keys; set_expressao anima os valores
#    do estado atual ate o alvo (ease), com leve antecipacao. Sempre existe o 'neutro'.
#  - piscar(), olhar(): micro-movimentos que mantem o rosto vivo.
#  - bake_molas(): capa (ossos capa_1..3) e liquidos das pocoes (objetos com prop 'mola') reagem a aceleracao,
#    simulacao mola-amortecedor assada em keyframes (deterministica, funciona em EEVEE e Cycles).
import bpy, math
from mathutils import Vector, Matrix

PARTES = ('olho.R', 'olho.L', 'sobrancelha.R', 'sobrancelha.L', 'boca')

# valores de shape key por expressao: {parte_sem_lado: {key: valor}}; 'sobrancelha.R'/'.L' podem diferir
EXPRESSOES = {
    'neutro':      {},
    'determinado': {'sobrancelha': {'bravo': 0.8}, 'boca': {'triste': 0.4}},
    'bravo':       {'sobrancelha': {'bravo': 1.0}, 'boca': {'triste': 0.9}, 'olho': {'semicerrado': 0.2}},
    'panico':      {'olho': {'panico': 1.0}, 'sobrancelha': {'preocupado': 1.0}, 'boca': {'aberto': 1.0}},
    'surpreso':    {'olho': {'panico': 0.6}, 'sobrancelha': {'erguido': 1.0}, 'boca': {'aberto': 0.55}},
    'maroto':      {'olho': {'semicerrado': 0.5}, 'sobrancelha.R': {'erguido': 1.0}, 'sobrancelha.L': {'bravo': 0.35}, 'boca': {'maroto': 1.0}},
    'ofendido':    {'olho': {'semicerrado': 0.15}, 'sobrancelha.R': {'bravo': 0.9}, 'sobrancelha.L': {'erguido': 0.9}, 'boca': {'triste': 0.7}},
    'feliz':       {'sobrancelha': {'erguido': 0.3}, 'boca': {'sorriso': 1.0}},
    'triste':      {'sobrancelha': {'preocupado': 0.8}, 'boca': {'triste': 1.0}},
    'cansado':     {'olho': {'semicerrado': 0.7}, 'sobrancelha': {'preocupado': 0.4}, 'boca': {'aberto': 0.25}},
}

def _alvo(expr, parte, key):
    d = EXPRESSOES[expr]
    if parte in d and key in d[parte]: return d[parte][key]
    base = parte.split('.')[0]
    if base in d and key in d[base]: return d[base][key]
    return 0.0

def _kb_value_at(kb, ob, frame):
    ad = ob.data.shape_keys.animation_data
    if ad and ad.action:
        path = f'key_blocks["{kb.name}"].value'
        for fc in _fcurves(ad.action):
            if fc.data_path == path: return fc.evaluate(frame)
    return kb.value

def _fcurves(action):
    """Blender 5.x: fcurves ficam em action.layers/strips/channelbags."""
    out = []
    try:
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags: out += list(cb.fcurves)
    except Exception:
        out = list(getattr(action, 'fcurves', []))
    return out

def _key(kb, frame, value):
    kb.value = value; kb.keyframe_insert('value', frame=frame)

def set_expressao(nome, frame, dur=5, antecipa=True, partes=PARTES, skip=('olhar_x', 'olhar_y', 'piscar'), pref=''):
    """Anima o rosto do estado em `frame` ate `nome` em `dur` frames (rapido no inicio, assenta suave)."""
    for pn in partes:
        ob = bpy.data.objects.get(pref + pn)   # pref: elenco usa '<nome>_' (ex. 'sabio_olho.R')
        if not ob or not ob.data.shape_keys: continue
        for kb in ob.data.shape_keys.key_blocks[1:]:
            if kb.name in skip: continue
            v0 = _kb_value_at(kb, ob, frame); v1 = _alvo(nome, pn, kb.name)
            _key(kb, frame, v0)
            if antecipa and abs(v1 - v0) > 0.3 and dur >= 4:
                _key(kb, frame + int(dur * 0.6), v0 + (v1 - v0) * 1.08)   # leve overshoot
            _key(kb, frame + dur, v1)

def piscar(frame, dur=4, pref=''):
    for pn in ('olho.R', 'olho.L'):
        ob = bpy.data.objects.get(pref + pn)
        if not ob: continue
        kb = ob.data.shape_keys.key_blocks['piscar']
        _key(kb, frame, 0.0); _key(kb, frame + dur // 2, 1.0); _key(kb, frame + dur, 0.0)

def olhar(frame, x=0.0, y=0.0, dur=3, pref=''):
    """Pupilas: x,y em -1..1 (x>0 = para a direita da tela, y>0 = para cima)."""
    for pn in ('olho.R', 'olho.L'):
        ob = bpy.data.objects.get(pref + pn)
        if not ob: continue
        for k, v in (('olhar_x', x), ('olhar_y', y)):
            kb = ob.data.shape_keys.key_blocks[k]
            _key(kb, frame, _kb_value_at(kb, ob, frame)); _key(kb, frame + dur, v)

def piscadas_auto(f0, f1, cada=(70, 110), seed=3, pref=''):
    import random
    rnd = random.Random(seed); f = f0 + rnd.randint(*cada) // 2
    while f < f1 - 4: piscar(f, pref=pref); f += rnd.randint(*cada)

# ---------------- MOLAS ----------------
def _ang_y(m3):
    """Angulo de rotacao em torno do eixo Y do mundo (positivo = horario visto da camera em -Y)."""
    return math.atan2(m3[0][2], m3[0][0])

def bake_molas(rig, f0, f1, k=90.0, c=9.0, ganho_capa=0.012, ganho_liq=0.008, sub=4):
    """Simula e assa: ossos capa_1..3 e liquidos (prop 'mola'=='liquido'). Chamar DEPOIS de animar o corpo."""
    sc = bpy.context.scene; fps = sc.render.fps / sc.render.fps_base; dt = 1.0 / fps
    itens = []
    for bn in ('capa_1', 'capa_2', 'capa_3'):
        if bn in rig.pose.bones: itens.append(('bone', bn, 0.75, ganho_capa))
    for ob in bpy.data.objects:
        if ob.get('mola') == 'liquido': itens.append(('obj', ob, 1.0, ganho_liq))
    # limpa keys antigas
    for kind, it, _, _ in itens:
        if kind == 'bone':
            pb = rig.pose.bones[it]; pb.rotation_euler = (0, 0, 0)
            ad = rig.animation_data
            if ad and ad.action:
                for fc in _fcurves(ad.action):
                    if fc.data_path == f'pose.bones["{it}"].rotation_euler':
                        while len(fc.keyframe_points): fc.keyframe_points.remove(fc.keyframe_points[0], fast=True)
        else:
            it.rotation_euler = (0, 0, 0)
            if it.animation_data: it.animation_data_clear()
            if '_rest' in it: del it['_rest']
    st = {id(x[1]) if x[0] == 'obj' else x[1]: [0.0, 0.0, None, None] for x in itens}   # theta, omega, p_prev, p_prev2
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        for kind, it, follow, gain in itens:
            key = id(it) if kind == 'obj' else it
            if kind == 'bone':
                pb = rig.pose.bones[it]
                pw = rig.matrix_world @ pb.head
                # giro do pai em relacao ao DESCANSO dele (nao a orientacao absoluta do osso)
                parent_m = (pb.parent.matrix @ pb.parent.bone.matrix_local.inverted()).to_3x3() if pb.parent else Matrix.Identity(3)
            else:
                pw = it.matrix_world.translation.copy()
                pr = it.parent if it.parent else rig
                parent_m = (rig.matrix_world.inverted() @ pr.matrix_world).to_3x3()
                if '_rest' not in it: it['_rest'] = _ang_y(parent_m)
                parent_m = Matrix.Rotation(_ang_y(parent_m) - it['_rest'], 3, 'Y')
            ax = (rig.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()   # eixo lateral do boneco no mundo
            lat = pw.dot(ax)
            s = st[key]
            # aceleracao lateral (no plano do boneco)
            if s[2] is not None and s[3] is not None: a = (lat - 2 * s[2] + s[3]) / (dt * dt)
            elif s[2] is not None: a = 0.0
            else: a = 0.0
            s[3], s[2] = s[2], lat
            a = max(-30.0, min(30.0, a))
            target = -_ang_y(parent_m) * follow
            th, om = s[0], s[1]
            h = dt / sub
            for _ in range(sub):
                acc = k * (target - th) - c * om + gain * a * 60.0
                om += acc * h; th += om * h
            th = max(-1.2, min(1.2, th)); s[0], s[1] = th, om
            if kind == 'bone':
                pb.rotation_euler = (0, 0, -th); pb.keyframe_insert('rotation_euler', index=2, frame=f)
            else:
                it.rotation_euler = (0, th, 0); it.keyframe_insert('rotation_euler', index=1, frame=f)
        bpy.context.view_layer.update()
    return len(itens)
