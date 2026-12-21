"""Mocap da Mixamo no nosso rig (desde 18/11/2026). Para cenas com rig: hook e lutas.

Fluxo: carregar(fbx) lê um clipe da Mixamo (FBX "Without Skin", 30 fps, esqueleto mixamorig) e guarda, quadro a quadro,
no espaço do personagem (frente -Y, esquerda +X):
  - a rotação de cada osso do tronco/cabeça em relação à pose de repouso (delta no mundo);
  - as posições do quadril, ombros, cotovelos, mãos, coxas, joelhos e pés.
aplicar(ch, faixas) escreve keyframes no rig de blender/lib/rig.py:
  - pelve/coluna/peito/cabeça: o mesmo delta de rotação (com 'exagero' para o chibi ler de longe);
  - quadril: o deslocamento, escalado pela altura do quadril;
  - mãos e pés: pelos alvos de IK, com o vetor ombro->mão / quadril->pé escalado pelo comprimento do membro.
faixas = [(t0, t1, clipe, inicio_no_clipe_s, velocidade[, espelhar])], com transição suave entre faixas vizinhas.
espelhar=True troca esquerda/direita (o personagem olha/vira para o lado da câmera).
partes: quais grupos o mocap controla ('tronco', 'cabeca', 'quadril', 'bracos', 'pernas'); o resto fica com as
chaves feitas à mão (ex.: braços cruzados por cima de um idle).
"""
import math
import bpy
from mathutils import Matrix, Quaternion, Vector

MAPA_ROT = {'pelvis': 'Hips', 'spine': 'Spine1', 'chest': 'Spine2', 'head': 'Head'}
PONTOS = ['Hips', 'LeftArm', 'LeftForeArm', 'LeftHand', 'RightArm', 'RightForeArm', 'RightHand',
          'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'RightUpLeg', 'RightLeg', 'RightFoot', 'Neck', 'Head']
_CACHE = {}


def _exagera(q, k, limite=None):
    """Multiplica o ângulo da rotação por k (slerp não aceita fator > 1) e limita o ângulo final (graus)."""
    eixo, ang = q.to_axis_angle()
    ang *= k
    if limite is not None:
        ang = max(-math.radians(limite), min(math.radians(limite), ang))
    return Quaternion(eixo, ang)


EXAGERO = {'Hips': 1.5, 'Spine1': 1.25, 'Spine2': 1.15, 'Head': 1.0}     # cabeça sem exagero: giro grande vira nuca
LIMITE = {'Hips': 30, 'Spine1': 25, 'Spine2': 30, 'Head': 45}     # cabeça-bola: acima de ~45° só aparece cabelo


# Esqueleto da Quaternius (Universal Animation Library 1/2, CC0; padrão Unreal) -> nomes da Mixamo usados aqui
QUATERNIUS = {'Hips': 'pelvis', 'Spine1': 'spine_02', 'Spine2': 'spine_03', 'Neck': 'neck_01', 'Head': 'Head',
              'LeftArm': 'upperarm_l', 'LeftForeArm': 'lowerarm_l', 'LeftHand': 'hand_l',
              'RightArm': 'upperarm_r', 'RightForeArm': 'lowerarm_r', 'RightHand': 'hand_r',
              'LeftUpLeg': 'thigh_l', 'LeftLeg': 'calf_l', 'LeftFoot': 'foot_l',
              'RightUpLeg': 'thigh_r', 'RightLeg': 'calf_r', 'RightFoot': 'foot_r'}
_IMPORTADOS = {}


def _importa(arquivo):
    """Importa uma vez por arquivo (o GLB da Quaternius tem dezenas de ações no mesmo esqueleto) e esconde."""
    if arquivo in _IMPORTADOS:
        return _IMPORTADOS[arquivo]
    antes = set(bpy.data.objects)
    if arquivo.lower().endswith(('.glb', '.gltf')):
        bpy.ops.import_scene.gltf(filepath=arquivo)
    else:
        bpy.ops.import_scene.fbx(filepath=arquivo, automatic_bone_orientation=False)
    novos = [o for o in bpy.data.objects if o not in antes]
    arm = next(o for o in novos if o.type == 'ARMATURE')
    for o in novos:                                               # o boneco da biblioteca nunca aparece no render
        o.hide_render = True
        if o.type == 'MESH':
            o.hide_viewport = True
    _IMPORTADOS[arquivo] = (arm, novos)
    return arm, novos


def limpar_importados():
    """Apaga os esqueletos importados (chamar depois de carregar todos os clipes)."""
    for arm, novos in _IMPORTADOS.values():
        for o in novos:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
    _IMPORTADOS.clear()


def carregar(fbx, nome=None, acao=None):
    """Importa o FBX/GLB, amostra todos os quadros da ação e devolve o clipe (dict).
    Mixamo: um FBX por clipe (acao=None). Quaternius: um GLB com várias ações (acao='Sword_Dash', ...)."""
    chave = (fbx, acao)
    if chave in _CACHE:
        return _CACHE[chave]
    arm, novos = _importa(fbx)
    ossos = arm.data.bones
    if 'mixamorig:Hips' in ossos:
        nm = lambda n: 'mixamorig:' + n  # noqa: E731
    else:
        nm = lambda n: QUATERNIUS[n]  # noqa: E731
    if acao:
        act = bpy.data.actions[acao]
        arm.animation_data.action = act
        try:
            arm.animation_data.action_slot = act.slots[0]
        except (AttributeError, IndexError, TypeError):
            pass
    act = arm.animation_data.action
    f0, f1 = (int(round(x)) for x in act.frame_range)
    sc = bpy.context.scene
    mw = arm.matrix_world.copy()
    rest = {n: (mw @ arm.data.bones[nm(n)].matrix_local) for n in set(MAPA_ROT.values()) | set(PONTOS)}
    clipe = {'nome': nome or fbx, 'f0': f0, 'f1': f1, 'rot': [], 'pos': [],
             'rest_pos': {n: rest[n].translation.copy() for n in PONTOS}}
    salvo = sc.frame_current
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        rq, ps = {}, {}
        for n in MAPA_ROT.values():
            pw = mw @ arm.pose.bones[nm(n)].matrix
            rq[n] = (pw.to_quaternion() @ rest[n].to_quaternion().inverted()).normalized()
        for n in PONTOS:
            ps[n] = (mw @ arm.pose.bones[nm(n)].matrix).translation.copy()
        clipe['rot'].append(rq)
        clipe['pos'].append(ps)
    sc.frame_set(salvo)
    for o in novos:                                               # esqueleto importado não aparece no render
        o.hide_render = True
    _CACHE[chave] = clipe
    return clipe


def _espelha(rot, pos):
    """Espelha a pose (esquerda <-> direita): reflete no plano YZ e troca Left/Right."""
    rot2 = {k: Quaternion((q.w, q.x, -q.y, -q.z)) for k, q in rot.items()}
    pos2 = {}
    for k, p in pos.items():
        k2 = k.replace('Left', '#').replace('Right', 'Left').replace('#', 'Right')
        pos2[k2] = Vector((-p.x, p.y, p.z))
    return rot2, pos2


def _amostra(clipe, s, espelho=False):
    """Pose do clipe no segundo s (interpolada entre quadros; para no último)."""
    n = len(clipe['rot'])
    x = max(0.0, min(n - 1.0, s * 30.0))
    i = int(x)
    j = min(n - 1, i + 1)
    u = x - i
    rot = {k: clipe['rot'][i][k].slerp(clipe['rot'][j][k], u) for k in clipe['rot'][i]}
    pos = {k: clipe['pos'][i][k].lerp(clipe['pos'][j][k], u) for k in clipe['pos'][i]}
    return _espelha(rot, pos) if espelho else (rot, pos)


def _mistura(a, b, w):
    ra, pa = a
    rb, pb = b
    return ({k: ra[k].slerp(rb[k], w) for k in ra}, {k: pa[k].lerp(pb[k], w) for k in pa})


def _fora_do_tronco(ch, p, folga=0.06):
    """Se o alvo da mão cair dentro do tronco (elipse medida na malha), empurra para fora pela direção radial."""
    from . import rig as R
    rx, ry = R._tronco_frente(ch, p.z)
    rx, ry = rx + folga, ry + folga
    k = (p.x / rx) ** 2 + (p.y / ry) ** 2
    if k >= 1.0 or k < 1e-6:
        return p
    esc = 1.0 / math.sqrt(k)
    return Vector((p.x * esc, p.y * esc, p.z))


def pose_em(faixas, t, transicao=0.3):
    """Pose do mocap no tempo t da cena, misturando faixas vizinhas na transição."""
    ativas = []
    for fx in faixas:
        t0, t1, clipe, ini, vel = fx[:5]
        espelho = len(fx) > 5 and fx[5]
        if t0 - transicao <= t <= t1 + transicao:
            w = min(1.0, (t - (t0 - transicao)) / transicao, ((t1 + transicao) - t) / transicao)
            ativas.append((max(0.0, w), _amostra(clipe, ini + (t - t0) * vel, espelho), clipe))
    if not ativas:
        return None
    ativas.sort(key=lambda a: -a[0])
    w0, p, clipe = ativas[0]
    acc = 1.0 if w0 > 0 else 0.0
    for w, q, c in ativas[1:]:
        if w <= 0:
            continue
        p = _mistura(p, q, w / (acc + w))
        acc += w
    return p, clipe


def aplicar(ch, faixas, fps=30, partes=('tronco', 'cabeca', 'quadril', 'bracos', 'pernas'), exagero=1.0,
            passo=1, transicao=0.3):
    """Escreve no rig do personagem as chaves do mocap entre o começo da 1ª e o fim da última faixa."""
    arm = ch.rig
    pb = arm.pose.bones
    bones = arm.data.bones
    t_ini = min(f[0] for f in faixas) - transicao
    t_fim = max(f[1] for f in faixas) + transicao
    sc = bpy.context.scene
    # medidas do nosso rig (espaço da armature = espaço do personagem, frente -Y)
    L = {'L': 1, 'R': -1}
    rest_dst = {n: bones[n].matrix_local.copy() for n in ('pelvis', 'spine', 'chest', 'head')}
    hip_h = bones['pelvis'].head_local.z
    comp_braco = {s: (bones[f'upperarm.{s}'].length + bones[f'forearm.{s}'].length) for s in L}
    comp_perna = {s: (bones[f'thigh.{s}'].length + bones[f'shin.{s}'].length) for s in L}
    f_a, f_b = int(round(t_ini * fps)) + 1, int(round(t_fim * fps)) + 1
    for f in range(max(1, f_a), f_b + 1, passo):
        t = (f - 1) / fps
        r = pose_em(faixas, t, transicao)
        if r is None:
            continue
        (rot, pos), clipe = r
        rp = clipe['rest_pos']
        k_src_hip = rp['Hips'].z
        sc.frame_set(f)
        # --- quadril: deslocamento escalado + rotação
        if 'quadril' in partes:
            d = (pos['Hips'] - rp['Hips']) * (hip_h / k_src_hip)
            d.z *= 1.0
            q = _exagera(rot['Hips'], EXAGERO['Hips'] * exagero, LIMITE['Hips'])
            m = Matrix.Translation(rest_dst['pelvis'].translation + d) @ (q.to_matrix().to_4x4() @
                                                                         rest_dst['pelvis'].to_3x3().to_4x4())
            pb['pelvis'].matrix = m
            pb['pelvis'].keyframe_insert('location', frame=f)
            pb['pelvis'].keyframe_insert('rotation_euler', frame=f)
            bpy.context.view_layer.update()
        for nome, src in (('spine', 'Spine1'), ('chest', 'Spine2'), ('head', 'Head')):
            if (nome == 'head' and 'cabeca' not in partes) or (nome != 'head' and 'tronco' not in partes):
                continue
            q = _exagera(rot[src], EXAGERO[src] * exagero, LIMITE[src])
            cur = pb[nome].matrix.copy()
            m = Matrix.Translation(cur.translation) @ (q.to_matrix().to_4x4() @ rest_dst[nome].to_3x3().to_4x4())
            pb[nome].matrix = m
            pb[nome].keyframe_insert('rotation_euler', frame=f)
            bpy.context.view_layer.update()
        # --- mãos: vetor ombro->mão do mocap, escalado pelo braço do chibi, a partir do NOSSO ombro
        if 'bracos' in partes:
            for s, lado in (('L', 'Left'), ('R', 'Right')):
                ombro = pb[f'upperarm.{s}'].head
                src_len = (rp[f'{lado}Arm'] - rp[f'{lado}ForeArm']).length + (rp[f'{lado}ForeArm'] - rp[f'{lado}Hand']).length
                v = (pos[f'{lado}Hand'] - pos[f'{lado}Arm']) * (comp_braco[s] / src_len)
                alvo = ombro + v
                alvo = _fora_do_tronco(ch, alvo, getattr(ch, 'folga_tronco', 0.06))   # chibi tem tronco mais largo
                m = pb[f'ik_hand.{s}'].matrix.copy()
                m.translation = alvo
                pb[f'ik_hand.{s}'].matrix = m
                pb[f'ik_hand.{s}'].keyframe_insert('location', frame=f)
        # --- pés: vetor quadril->pé, escalado pela perna do chibi
        if 'pernas' in partes:
            for s, lado in (('L', 'Left'), ('R', 'Right')):
                quad = pb[f'thigh.{s}'].head
                src_len = (rp[f'{lado}UpLeg'] - rp[f'{lado}Leg']).length + (rp[f'{lado}Leg'] - rp[f'{lado}Foot']).length
                v = (pos[f'{lado}Foot'] - pos[f'{lado}UpLeg']) * (comp_perna[s] / src_len)
                alvo = quad + v
                alvo.z = max(alvo.z, bones[f'ik_foot.{s}'].head_local.z)      # pé nunca entra no chão
                m = pb[f'ik_foot.{s}'].matrix.copy()
                m.translation = alvo
                pb[f'ik_foot.{s}'].matrix = m
                pb[f'ik_foot.{s}'].keyframe_insert('location', frame=f)
        bpy.context.view_layer.update()
