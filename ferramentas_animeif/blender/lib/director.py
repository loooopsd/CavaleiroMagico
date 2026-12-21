"""Diretor: anima a cena a partir da linha do tempo (segundos / palavras) gerada pelo áudio.

Tudo aqui trabalha em SEGUNDOS; F(t) converte para frame (30 fps). Assim, quando o áudio final muda,
basta regerar a timeline e renderizar de novo: a animação se reencaixa sozinha.
"""
import json
import math
import random
import re
import bpy
from mathutils import Vector
from . import core, characters as C, olho

FPS = core.FPS


def F(t):
    return int(round(t * FPS)) + 1


# ------------------------------------------------------------------ timeline
class Timeline:
    def __init__(self, path):
        d = json.load(open(path, encoding='utf-8'))
        self.lines = {l['id']: l for l in d['linhas']}
        self.order = [l['id'] for l in d['linhas']]
        self.end = d['fim']

    def __getitem__(self, lid):
        return self.lines[lid]

    def start(self, lid):
        return self.lines[lid]['start']

    def stop(self, lid):
        return self.lines[lid]['end']

    def word(self, lid, needle, edge='t0', nth=0):
        """Tempo absoluto da palavra (sem pontuação, case-insensitive)."""
        key = re.sub(r'\W', '', needle.lower())
        hits = [w for w in self.lines[lid]['palavras'] if re.sub(r'\W', '', w['w'].lower()) == key]
        if not hits:
            raise KeyError(f'{needle!r} não está em {lid}')
        return hits[nth][edge]


# ------------------------------------------------------------------ keyframes
def _interp(obj, mode):
    ad = obj.animation_data
    if ad and ad.action:
        for fc in _fcurves(ad.action):
            for kp in fc.keyframe_points:
                kp.interpolation = mode


def _fcurves(action):
    """Blender 5.x: fcurves ficam em camadas/slots; versões antigas em action.fcurves."""
    if hasattr(action, 'fcurves') and action.fcurves is not None:
        try:
            return list(action.fcurves)
        except TypeError:
            pass
    out = []
    for layer in getattr(action, 'layers', []):
        for strip in layer.strips:
            for bag in getattr(strip, 'channelbags', []):
                out.extend(bag.fcurves)
    return out


def key(obj, path, t, value, interp=None):
    setattr(obj, path, value)
    obj.keyframe_insert(path, frame=F(t))
    if interp:
        ad = obj.animation_data
        for fc in _fcurves(ad.action):
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    if abs(kp.co[0] - F(t)) < 0.5:
                        kp.interpolation = interp


def loc(obj, t, v, interp=None):
    key(obj, 'location', t, Vector(v), interp)


def rot(obj, t, deg, interp=None):
    obj.rotation_mode = 'XYZ'
    key(obj, 'rotation_euler', t, tuple(math.radians(a) for a in deg), interp)


def scl(obj, t, s, interp=None):
    key(obj, 'scale', t, (s, s, s) if isinstance(s, (int, float)) else s, interp)


def hold(obj, path, t):
    """Repete o valor atual num frame (segura a pose até ali)."""
    obj.keyframe_insert(path, frame=F(t))


def vis(objs, t, on):
    """Liga/desliga por hide_render. Se o objeto ainda não tem chave de visibilidade, grava antes o estado ATUAL no
    quadro 1: sem isso, uma chave única 'esconde' vale para o tempo todo (corpo invisível desde o início: clientes do
    Baratie e Tenryuubito do v06, 30/11). Para personagem inteiro, prefira show() (escala do root)."""
    for o in objs if isinstance(objs, (list, tuple)) else [objs]:
        ad = o.animation_data
        tem = ad and ad.action and any(fc.data_path == 'hide_render' for fc in _fcurves(ad.action))
        if not tem and F(t) > 1:
            o.keyframe_insert('hide_render', frame=1)
            o.keyframe_insert('hide_viewport', frame=1)
        o.hide_render = not on
        o.hide_viewport = not on
        o.keyframe_insert('hide_render', frame=F(t))
        o.keyframe_insert('hide_viewport', frame=F(t))


def tree(obj):
    return [obj] + list(obj.children_recursive)


HIDDEN_SCALE = 1e-4


def show(ch, t, on):
    """Mostra/esconde o personagem INTEIRO pela escala do ROOT (troca seca).

    Nunca usar vis() em todos os objetos do personagem: isso religa de uma vez todas as variantes
    de rosto e de braço (expressões misturadas, vários braços). As variantes continuam sendo
    controladas só por set_expression / set_arm."""
    r = ch.root if hasattr(ch, 'root') else ch
    ad = r.animation_data
    has_scale = ad and ad.action and any(fc.data_path == 'scale' for fc in _fcurves(ad.action))
    if not has_scale and F(t) > 1:
        r.scale = (1, 1, 1)
        r.keyframe_insert('scale', frame=1)
    s = 1.0 if on else HIDDEN_SCALE
    r.scale = (s, s, s)
    r.keyframe_insert('scale', frame=F(t))
    for fc in _fcurves(r.animation_data.action):
        if fc.data_path == 'scale':
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'


# ------------------------------------------------------------------ personagens
def expr(ch, name, t):
    C.set_expression(ch, name, F(t))


def arm(ch, side, pose, t):
    C.set_arm(ch, side, pose, F(t))


def mouth_segments(line, t0=None, t1=None, on=0.26, off=0.16, min_open=2, min_closed=2):
    """Trechos [(ta, tb)] com a boca ABERTA, tirados do volume real do áudio ('env' da timeline):
    abre quando o som passa de 'on', fecha quando cai abaixo de 'off' (histerese = sem tremedeira).
    t0/t1 limitam a um pedaço da fala (segundos absolutos)."""
    env = line.get('env') or []
    st = line['start']
    segs, opened, a = [], False, 0
    for i, e in enumerate(env):
        if not opened and e > on:
            opened, a = True, i
        elif opened and e < off:
            opened = False
            segs.append([a, i])
    if opened:
        segs.append([a, len(env)])
    merged = []                       # junta fechadas curtas demais e descarta aberturas de 1 quadro
    for s in segs:
        if merged and s[0] - merged[-1][1] < min_closed:
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    out = []
    for a, b in merged:
        b = max(b, a + min_open)
        ta, tb = st + a / FPS, st + b / FPS
        if (t0 is None or tb > t0) and (t1 is None or ta < t1):
            out.append((ta if t0 is None else max(ta, t0), tb if t1 is None else min(tb, t1)))
    return out


def lipsync(ch, line, base_mouth, t0=None, t1=None):
    """Abre/fecha a boca SINCRONIZADA com o volume real do áudio (estilo 2D: troca seca entre a boca 'talk'
    e a boca da expressão). Sem 'env' na timeline, cai no modo antigo (palavra por palavra)."""
    if not ch.face.get('mouth'):
        return
    if line.get('env'):
        for ta, tb in mouth_segments(line, t0, t1):
            C.set_mouth(ch, 'talk', F(ta))
            C.set_mouth(ch, base_mouth, max(F(ta) + 1, F(tb)))
        C.set_mouth(ch, base_mouth, F((t1 if t1 is not None else line['end']) + 0.02))
        return
    for w in line['palavras']:
        dur = w['t1'] - w['t0']
        C.set_mouth(ch, 'talk', F(w['t0']))
        if dur > 0.16:
            C.set_mouth(ch, base_mouth, F(w['t0'] + dur * 0.55))
    C.set_mouth(ch, base_mouth, F(line['end'] + 0.02))


def jaw_env(jaw, line, open_deg=13.0, rest=0.0, t0=None, t1=None, axis=0, step=2):
    """Mandíbula (rotação em X) seguindo o VOLUME do áudio quadro a quadro: abre mais nas sílabas fortes,
    fecha nas pausas. Para bocas de bicho (Kurama), que não trocam de desenho."""
    env = line.get('env') or []
    st = line['start']
    a = 0 if t0 is None else max(0, int((t0 - st) * FPS))
    b = len(env) if t1 is None else min(len(env), int((t1 - st) * FPS) + 1)
    prev = 0.0
    for i in range(a, b, step):
        e = max(env[i:i + step])
        v = 0.0 if e < 0.12 else min(1.0, (e - 0.12) / 0.6)
        v = max(v, prev * 0.55)               # fecha um pouco mais devagar do que abre (não pisca)
        prev = v
        ang = [0.0, 0.0, 0.0]
        ang[axis] = rest + (open_deg - rest) * v
        rot(jaw, st + i / FPS, tuple(ang))
    end = [0.0, 0.0, 0.0]
    end[axis] = rest
    rot(jaw, st + b / FPS + 0.05, tuple(end))


def talk_head(ch, line, amp=5.0, t0=None, t1=None, base=(0.0, 0.0, 0.0), gap=0.45):
    """Acenos de cabeça nas sílabas mais fortes da fala (picos do volume), voltando para a pose 'base'
    (rx, ry, rz). Use num trecho sem outras chaves de cabeça."""
    env = line.get('env') or []
    st = line['start']
    last = -9.0
    a = 0 if t0 is None else max(0, int((t0 - st) * FPS))
    b = len(env) if t1 is None else min(len(env), int((t1 - st) * FPS))
    rx0, ry0, rz0 = base
    head(ch, st + a / FPS, rx=rx0, ry=ry0, rz=rz0)
    k = 0
    for i in range(max(a, 1), b - 1):
        t = st + i / FPS
        if env[i] > 0.7 and env[i] >= env[i - 1] and env[i] >= env[i + 1] and t - last > gap:
            sgn = 1 if k % 2 == 0 else -1
            head(ch, t - 0.06, rx=rx0, ry=ry0, rz=rz0)
            head(ch, t + 0.05, rx=rx0 + amp, ry=ry0, rz=rz0 + sgn * amp * 0.5)
            head(ch, t + 0.25, rx=rx0, ry=ry0, rz=rz0)
            last = t
            k += 1


def head(ch, t, rz=0.0, rx=0.0, ry=0.0, interp=None):
    rot(ch.head_pivot, t, (rx, ry, rz), interp)


def idle(ch, t0, t1, amp=0.018, period=1.8, phase=0.0):
    """Respiração do tronco + leve balanço da cabeça (movimento constante)."""
    hp = ch.head_pivot
    z0 = hp.location.z
    t = t0
    while t <= t1:
        s = math.sin(2 * math.pi * (t - t0) / period + phase)
        ch.torso.scale = (1, 1, 1 + amp * s)
        ch.torso.keyframe_insert('scale', index=2, frame=F(t))
        hp.location.z = z0 + 0.006 * s
        hp.keyframe_insert('location', index=2, frame=F(t))
        t += 0.2


def blinks(ch, t0, t1, every=3.1, seed=1):
    rnd = random.Random(seed)
    t = t0 + rnd.uniform(0.5, every)
    while t < t1 - 0.3:
        for e in ch.eyes:
            e.scale[2] = 1.0
            e.keyframe_insert('scale', index=2, frame=F(t))
            e.scale[2] = 0.1
            e.keyframe_insert('scale', index=2, frame=F(t) + 2)
            e.scale[2] = 1.0
            e.keyframe_insert('scale', index=2, frame=F(t) + 4)
        t += every * rnd.uniform(0.7, 1.3)


def facing_to(p_from, p_to):
    """Ângulo (graus, eixo Z) para o personagem (frente = -Y) olhar de p_from para p_to."""
    d = Vector(p_to) - Vector(p_from)
    return math.degrees(math.atan2(d.x, -d.y))


def walk(ch, t0, t1, p0, p1, steps_per_s=2.2, bob=0.03, sway_deg=2.0, swing=28.0, arm_swing=None, face=True,
         ripples=False, turn_time=0.15):
    """Anda de p0 a p1 com PASSADA DE VERDADE: pernas e braços balançam alternados (pivôs do quadril/ombro),
    o corpo quica e ginga, e o corpo fica VIRADO PARA ONDE VAI (face=True). Nunca andar de ré/de lado.
    ripples=True: devolve a lista [(t, posição do pé)] de cada passo, para D.ripples() (água no chão)."""
    r = ch.root
    r.rotation_mode = 'XYZ'
    p0, p1 = Vector(p0), Vector(p1)
    if face and (p1 - p0).length > 1e-3:
        yaw = math.radians(facing_to(p0, p1))
        cur = r.rotation_euler[2]
        yaw = cur + ((yaw - cur + math.pi) % (2 * math.pi) - math.pi)       # vira pelo lado mais curto
        r.keyframe_insert('rotation_euler', index=2, frame=F(t0 - turn_time))
        r.rotation_euler[2] = yaw
        r.keyframe_insert('rotation_euler', index=2, frame=F(t0))
        r.keyframe_insert('rotation_euler', index=2, frame=F(t1))
    arm_swing = swing * 0.8 if arm_swing is None else arm_swing
    n = max(2, int((t1 - t0) * steps_per_s * 2) * 2)
    legs = getattr(ch, 'leg_pivot', {})
    arms = getattr(ch, 'arm_pivot', {})
    steps = []
    for i in range(n + 1):
        u = i / n
        t = t0 + (t1 - t0) * u
        p = p0.lerp(p1, u)
        ph = (t - t0) * steps_per_s * math.pi          # meio ciclo por passo
        p.z += abs(math.sin(ph)) * bob
        r.location = p
        r.keyframe_insert('location', frame=F(t))
        edge = 0.0 if i in (0, n) else 1.0
        if sway_deg:
            r.rotation_euler[1] = math.radians(sway_deg) * math.cos(ph) * edge
            r.keyframe_insert('rotation_euler', index=1, frame=F(t))
        s = math.cos(ph) * edge
        for side, lp in legs.items():
            lp.rotation_euler[0] = math.radians(swing * s * side)
            lp.keyframe_insert('rotation_euler', index=0, frame=F(t))
        for side, ap in arms.items():
            ap.rotation_euler[0] = math.radians(-arm_swing * s * side)
            ap.keyframe_insert('rotation_euler', index=0, frame=F(t))
    if ripples:
        nst = max(1, int((t1 - t0) * steps_per_s))
        side_v = Vector((math.cos(r.rotation_euler[2]), math.sin(r.rotation_euler[2]), 0)) * 0.09
        for k in range(nst + 1):
            u = k / nst
            steps.append((t0 + (t1 - t0) * u, p0.lerp(p1, u) + side_v * (1 if k % 2 else -1)))
    return steps


def ripples(name, events, color='#7fd0c8', strength=0.9, r_max=0.75, life=1.3, z=0.006):
    """Ondas na água: cada evento (t, posição) solta um anel que cresce e some (sem piscar, sem ficar parado).
    Use com os passos de walk(..., ripples=True) ou com pausas periódicas (personagem parado na água)."""
    objs = []
    for i, (t, p) in enumerate(events):
        m = core.spirit_material(f'{name}_m{i}', color, '#e8fffb', 0.0, strength=strength)
        o = core.obj_from_mesh(f'{name}_{i}', core.mesh_torus('rip', 1.0, 0.012, 48, 6), m,
                               loc=(p[0], p[1], z), shadow=False)
        scl(o, 0, 0.0001, 'CONSTANT')
        scl(o, t - 1 / 30, 0.0001, 'CONSTANT')
        scl(o, t, 0.12)
        scl(o, t + life, r_max)
        scl(o, t + life + 1 / 30, 0.0001, 'CONSTANT')
        key(o, 'scale', t + life * 0.5, (r_max * 0.6,) * 3)
        core.key_alpha(m, F(t) - 1, 0.0)
        core.key_alpha(m, F(t), 0.85)
        core.key_alpha(m, F(t + life), 0.0)
        objs.append(o)
    return objs


def idle_ripples(pos, t0, t1, every=1.1, jitter=0.25, seed=3):
    """Eventos de onda para alguém PARADO na água (respiração/peso mexendo): use com ripples()."""
    rnd = random.Random(seed)
    ev, t = [], t0 + rnd.uniform(0, every)
    while t < t1:
        ev.append((t, Vector(pos) + Vector((rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), 0))))
        t += every * rnd.uniform(1 - jitter, 1 + jitter)
    return ev


# Olhar no tempo (29/11, v06): o D.look lia o giro do corpo e a posição do FIM do script; um olhar escrito antes de
# um B.virar/B.andar virava a cabeça duas vezes (nuca no quadro: sec02 Shanks, Luffy). Com OLHAR_NO_TEMPO = True o
# giro e a posição vêm das curvas no instante t. Desligado por padrão para não mudar seções já aprovadas.
OLHAR_NO_TEMPO = False


def _anim_val(obj, path, idx, t, default):
    ad = obj.animation_data
    if ad and ad.action:
        for fc in _fcurves(ad.action):
            if fc.data_path == path and fc.array_index == idx and len(fc.keyframe_points):
                return fc.evaluate(F(t))
    return default


def look(ch, t, target, rx=None, max_deg=75.0, interp=None, body_yaw=None):
    """Vira a CABEÇA para o alvo (ponto no mundo). Quem não fala olha para quem fala / para a ação.
    body_yaw: rotação Z do ROOT nesse instante (graus); se None, usa a atual (ou a do instante t, com OLHAR_NO_TEMPO)."""
    r = ch.root
    if body_yaw is None:
        bpy.context.view_layer.update()
    base = r.matrix_world.translation.copy() if body_yaw is None else r.location
    yaw_body = math.degrees(r.rotation_euler[2]) if body_yaw is None else body_yaw
    if body_yaw is None and OLHAR_NO_TEMPO:
        yaw_body = math.degrees(_anim_val(r, 'rotation_euler', 2, t, r.rotation_euler[2]))
        h = getattr(ch, 'holder', None)
        if h is not None:
            base = Vector((_anim_val(h, 'location', 0, t, h.location.x), _anim_val(h, 'location', 1, t, h.location.y),
                           base.z))
    want = facing_to(base, target)
    rz = (want - yaw_body + 180) % 360 - 180
    rz = max(-max_deg, min(max_deg, rz))
    if rx is None:
        hz = base.z + ch.head_pivot.location.z
        d = (Vector(target) - Vector((base.x, base.y, hz)))
        rx = max(-25, min(25, math.degrees(math.atan2(-d.z, max(0.3, d.xy.length)))))
    head(ch, t, rz=rz, rx=rx, interp=interp)


def turn_to(ch, t0, t1, target):
    """Gira o corpo inteiro para encarar o alvo entre t0 e t1."""
    r = ch.root
    r.rotation_mode = 'XYZ'
    r.keyframe_insert('rotation_euler', index=2, frame=F(t0))
    yaw = math.radians(facing_to(r.location, target))
    cur = r.rotation_euler[2]
    r.rotation_euler[2] = cur + ((yaw - cur + math.pi) % (2 * math.pi) - math.pi)
    r.keyframe_insert('rotation_euler', index=2, frame=F(t1))


def alive(ch, t0, t1, seed=1, amp=0.014, look_around=0.0):
    """Personagem nunca congelado: respiração + piscadas (+ olhar passeando, se look_around > 0 graus)."""
    idle(ch, t0, t1, amp=amp, period=1.6 + (seed % 5) * 0.15, phase=seed * 0.7)
    blinks(ch, t0, t1, seed=seed, every=2.8 + (seed % 3) * 0.4)
    if look_around:
        rnd = random.Random(seed)
        t = t0
        while t < t1:
            head(ch, t, rz=rnd.uniform(-look_around, look_around), rx=rnd.uniform(-4, 6))
            t += rnd.uniform(1.2, 2.2)


def write_on(name, text, t0, t1, font, size, mat, origin, rot=(0, 0, 0), parent=None, advance=0.6, tool=None,
             tool_offset=(0, 0, 0), jitter=0.0, seed=1):
    """Escrita que APARECE AOS POUCOS seguindo a ponta do giz/pincel: uma letra por vez, de t0 a t1.
    origin/rot: onde fica a linha (no espaço do parent); o avanço é ao longo do X LOCAL da linha.
    tool: objeto (giz/pincel) que vai até cada letra no momento em que ela aparece (precisa estar no mesmo
    espaço que a linha; se estiver preso na mão, deixe tool=None e anime a mão). Devolve (letras, x_final)."""
    rnd = random.Random(seed)
    line = core.empty(f'{name}_LINE', origin, parent=parent)
    line.rotation_euler = tuple(math.radians(a) for a in rot)
    chars = [c for c in text]
    vis_chars = [c for c in chars if c != ' ']
    n = max(1, len(vis_chars))
    x, k, objs = 0.0, 0, []
    for c in chars:
        if c == ' ':
            x += size * advance * 0.7
            continue
        o = core.text_obj(f'{name}_{k}', c, font, size * rnd.uniform(1 - jitter, 1 + jitter), mat, extrude=0.0, parent=line)
        o.data.align_x = 'LEFT'
        o.location = (x, rnd.uniform(-jitter, jitter) * size * 0.3, 0)
        o.rotation_euler = (0, 0, math.radians(rnd.uniform(-6, 6) * jitter * 4))
        o.visible_shadow = False
        tk = t0 + (t1 - t0) * k / n
        scl(o, min(0.0, tk - 0.2), 0.0001, 'CONSTANT')       # (texto 'já escrito': tk negativo = visível desde o 1º quadro)
        scl(o, tk, 0.0001, 'CONSTANT')
        scl(o, tk + 0.06, 1.0)
        if tool is not None:
            loc(tool, tk, Vector(origin) + Vector((x + size * 0.3, 0, 0)) + Vector(tool_offset))
        x += size * advance * (0.62 if c in 'il1.!:' else 1.0)
        objs.append(o)
        k += 1
    if objs and t1 > 0:
        olho.escrita(objs, max(0.0, t0), t1)          # o olho confere se a mão/ferramenta está onde a letra nasce
    return objs, x


def floaty(objs, t0, t1, bob=0.12, spin=40.0, rise=0.15, seed=9):
    """Pedras/destroços flutuando NUNCA ficam parados: sobem e descem devagar, giram, derivam."""
    rnd = random.Random(seed)
    for o in objs:
        olho.permitir(o, 'apoio')                    # flutua DE PROPÓSITO
        p0 = o.location.copy()
        r0 = Vector(o.rotation_euler) if o.rotation_mode == 'XYZ' else Vector((0, 0, 0))
        o.rotation_mode = 'XYZ'
        ph, per = rnd.uniform(0, 6.28), rnd.uniform(1.6, 2.8)
        w = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized()
        t = t0
        while t <= t1 + 0.4:
            u = (t - t0)
            loc(o, t, p0 + Vector((0, 0, bob * math.sin(ph + u * 6.28 / per) + rise * u / max(1.0, t1 - t0))))
            rot(o, t, tuple(math.degrees(r0[k]) + w[k] * spin * u / 3.0 for k in range(3)))
            t += 0.5


def motes(name, center, size=(3.0, 3.0, 1.6), t0=0.0, t1=10.0, n=40, color='#fff3c8', strength=2.5, radius=0.008,
          drift=0.12, seed=4):
    """Mini-partículas flutuando no ar (poeira na luz, vagalumes, brilhos): sobem e derivam devagar o plano todo.
    O usuário pediu partículas pequenas em TODAS as cenas onde couber."""
    rnd = random.Random(seed)
    m = core.emission_material(f'{name}_m', color, strength)
    cx, cy, cz = center
    objs = []
    for i in range(n):
        p = Vector((cx + rnd.uniform(-1, 1) * size[0] / 2, cy + rnd.uniform(-1, 1) * size[1] / 2,
                    cz + rnd.uniform(-1, 1) * size[2] / 2))
        o = core.obj_from_mesh(f'{name}_{i}', core.mesh_ellipsoid('mt', (radius,) * 3, 6, 4), m, loc=p, shadow=False)
        o['fx'] = 1
        v = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.2, 1))).normalized() * drift
        t = t0
        while t <= t1 + 0.5:
            w = Vector((math.sin((t + i) * 0.9) * 0.04, math.cos((t + i * 1.3) * 0.7) * 0.04, 0))
            loc(o, t, p + v * (t - t0) + w)
            t += 1.0
        s0 = rnd.uniform(0.6, 1.4)
        scl(o, t0, s0)
        scl(o, (t0 + t1) / 2, s0 * rnd.uniform(0.5, 1.5))
        scl(o, t1, s0)
        objs.append(o)
    return objs


def hop(obj, t0, t1, p0, p1, height=0.8):
    n = 12
    for i in range(n + 1):
        u = i / n
        p = Vector(p0).lerp(Vector(p1), u)
        p.z += 4 * height * u * (1 - u)
        obj.location = p
        obj.keyframe_insert('location', frame=F(t0 + (t1 - t0) * u))


def teleport(obj, t, p_new):
    """Troca de posição seca (frame a frame), para o 'shunshin' com fumaça."""
    obj.keyframe_insert('location', frame=F(t) - 1)
    loc(obj, t, p_new)
    _interp(obj, 'CONSTANT') if False else None
    ad = obj.animation_data
    for fc in _fcurves(ad.action):
        if fc.data_path == 'location':
            for kp in fc.keyframe_points:
                if abs(kp.co[0] - (F(t) - 1)) < 0.5:
                    kp.interpolation = 'CONSTANT'


# ------------------------------------------------------------------ efeitos
def puff(name, center, t, size=0.55, n=7, color='#f4f4f2'):
    """Nuvem de fumaça de ninja: bolas brancas que estouram e somem (~0.45 s)."""
    m = core.toon_material('puff_' + color, color, ambient=(0.75, 0.75, 0.85), mid_level=0.93)
    rnd = random.Random(hash(name) & 0xffff)
    objs = []
    for i in range(n):
        a = 2 * math.pi * i / n
        off = Vector((math.cos(a) * size * 0.35, rnd.uniform(-0.15, 0.15), math.sin(a) * size * 0.3 + size * 0.45))
        o = core.obj_from_mesh(f'{name}_{i}', core.mesh_ellipsoid('pf', (1, 1, 1), 16, 8), m,
                               loc=Vector(center) + off, outline=0.012, shadow=False)
        o['fx'] = 1
        r = size * rnd.uniform(0.32, 0.45)
        scl(o, t - 0.04, 0.001)
        scl(o, t + 0.08, r)
        scl(o, t + 0.3, r * 1.15)
        scl(o, t + 0.45, 0.001)
        o.location = Vector(center) + off
        o.keyframe_insert('location', frame=F(t))
        o.location = Vector(center) + off * 1.6 + Vector((0, 0, 0.12))
        o.keyframe_insert('location', frame=F(t + 0.45))
        objs.append(o)
    return objs


def dust(name, center, t, n=6):
    return puff(name, center, t, size=0.35, n=n, color='#d8c7a3')


def falling_leaves(t0, t1, area=((-4, 4), (-3, 4)), n=26, top=4.5, seed=7):
    """Folhas caindo em loop (movimento constante de fundo)."""
    rnd = random.Random(seed)
    cols = ['#5aa64a', '#79b84f', '#9cc65a']
    for i in range(n):
        m = core.toon_material('leaf_' + cols[i % 3], cols[i % 3], ambient=core.AMBIENT_DAY)
        o = core.obj_from_mesh(f'leaf_fx_{i}', core.mesh_ellipsoid('lf', (0.06, 0.035, 0.008), 10, 6), m,
                               outline=0.006, shadow=False)
        x, y = rnd.uniform(*area[0]), rnd.uniform(*area[1])
        fall = rnd.uniform(4.5, 7.5)
        start = t0 - rnd.uniform(0, fall)
        t = start
        while t < t1:
            k = 0
            steps = 10
            for s in range(steps + 1):
                u = s / steps
                tt = t + fall * u
                if tt < t0 - 0.2 or tt > t1 + 0.2:
                    continue
                o.location = (x + 0.4 * math.sin(u * 6 + i), y + 0.2 * math.cos(u * 5 + i), top * (1 - u))
                o.rotation_euler = (u * 7 + i, u * 4, u * 9)
                o.keyframe_insert('location', frame=F(tt))
                o.keyframe_insert('rotation_euler', frame=F(tt))
            t += fall


# ------------------------------------------------------------------ câmera
def camera_rig(name='CAM', lens=32.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 400
    cam = bpy.data.objects.new(name, cd)
    core.link(cam)
    tgt = core.empty(name + '_TARGET', (0, 0, 1))
    c = cam.constraints.new('TRACK_TO')
    c.target = tgt
    c.track_axis = 'TRACK_NEGATIVE_Z'
    c.up_axis = 'UP_Y'
    bpy.context.scene.camera = cam
    return cam, tgt


def cam(cam_obj, tgt, t, pos, look, lens=None, interp=None):
    loc(cam_obj, t, pos, interp)
    loc(tgt, t, look, interp)
    if lens:
        cam_obj.data.lens = lens
        cam_obj.data.keyframe_insert('lens', frame=F(t))


def handheld(cam_obj, strength=0.012, scale=35.0):
    """Tremidinha sutil e contínua de câmera na mão (sempre algo se mexendo)."""
    ad = cam_obj.animation_data
    for fc in _fcurves(ad.action):
        if fc.data_path == 'location':
            m = fc.modifiers.new('NOISE')
            m.strength = strength
            m.scale = scale
            m.phase = fc.array_index * 13.7


def shake(cam_obj, t, dur=0.45, amp=0.06, freq=24.0, seed=1):
    """Tremida de impacto que decai (slam do título, explosões). Usa um empty PAI da câmera,
    então não briga com os keyframes do trajeto nem com o handheld."""
    par = cam_obj.parent
    if par is None or not par.name.endswith('_SHAKE'):
        par = core.empty(cam_obj.name + '_SHAKE', (0, 0, 0))
        cam_obj.parent = par
        loc(par, 0, (0, 0, 0))
    rnd = random.Random(seed)
    loc(par, t - 1 / FPS, (0, 0, 0))
    n = max(2, int(dur * freq))
    for i in range(1, n + 1):
        u = i / n
        k = (1 - u) ** 2
        loc(par, t + dur * u, (rnd.uniform(-1, 1) * amp * k, rnd.uniform(-1, 1) * amp * k,
                               rnd.uniform(-1, 1) * amp * 0.6 * k))
    loc(par, t + dur + 1 / FPS, (0, 0, 0))
    return par


def title_card(cam_obj, text, t_in, t_out, lens, font=r'C:\Windows\Fonts\Montserrat-Black.ttf',
               fill='#ffd23a', ink='#141014', dist=0.6, width=0.86, y_off=0.12, seed=3, contorno=0.09):
    """Título 'slam' preso à câmera: entra gigante e bate na tela em 3 frames (com overshoot),
    respira devagar enquanto fica, e sai voando na direção da câmera. Texto chapado (emissão), sem sombra.
    lens: a lente da câmera durante o título (manter fixa nesse trecho)."""
    holder = core.empty('TITLE', (0, 0, -dist), parent=cam_obj)
    vis_w = dist * 36.0 / lens
    layers = []
    for nm, col, off, z in (('ink', ink, 0.0, -0.002), ('fill', fill, 0.0, 0.0)):
        m = core.emission_material(f'title_{nm}', col, 1.0)
        o = core.text_obj(f'TITLE_{nm}', text, font, 0.05, m, extrude=0.0, parent=holder)
        o.rotation_euler = (0, 0, 0)
        o.location = (0, 0, z)
        o.data.space_line = 0.92
        o.data.align_x = 'CENTER'                     # centralizado na tela (o vídeo 02 cortava o 'WHAT IF')
        o.visible_shadow = False
        layers.append(o)
    bpy.context.view_layer.update()
    k = (vis_w * width) / max(layers[1].dimensions.x, 1e-6)
    for o in layers:
        o.data.size *= k
    if contorno <= 0.1:
        layers[0].data.offset = 0.05 * k * contorno          # contorno preto grosso (texto de trás "engordado")
    else:                                                     # fonte serifada: offset/bevel grande faz lanças nas
        r = 0.05 * k * contorno                               # pontas; contorno clássico = cópias pretas em volta
        for i in range(32):
            ang = 2 * math.pi * i / 32
            c = layers[0].copy()
            c.data = layers[0].data
            bpy.context.collection.objects.link(c)
            c.location = (r * math.cos(ang), r * math.sin(ang), -0.002)
        layers[0].location = (0, -r * 0.6, -0.003)            # sombra dura para baixo (dá peso ao título)
    holder.location.y = vis_w * 9 / 16 * y_off * 2
    for o in layers:
        try:
            o.visible_camera = True
        except AttributeError:
            pass
    base = holder.location.copy()
    hs = HIDDEN_SCALE
    # escondido -> bate na tela -> overshoot -> assenta -> respira -> sai voando
    seq = [(t_in - 0.1 - 1 / FPS, hs), (t_in - 0.1, 3.2), (t_in, 0.9), (t_in + 0.07, 1.08), (t_in + 0.15, 1.0),
           (t_out - 0.18, 1.07), (t_out, 3.4), (t_out + 1 / FPS, hs)]
    for t, s in seq:
        scl(holder, t, s)
    loc(holder, t_in, base)
    rot(holder, t_in - 0.1, (0, 0, -7))
    rot(holder, t_in, (0, 0, 2.5))
    rot(holder, t_in + 0.15, (0, 0, 0))
    rot(holder, t_out - 0.18, (0, 0, -1.2))
    loc(holder, t_out - 0.18, base)
    loc(holder, t_out, base + Vector((0, 0.03, dist * 0.55)))
    for fc in _fcurves(holder.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            if fc.data_path == 'scale' and kp.co[1] <= hs * 1.01:
                kp.interpolation = 'CONSTANT'
        if fc.data_path == 'scale':
            for kp in fc.keyframe_points:
                if abs(kp.co[0] - F(t_in - 0.1)) < 0.5:
                    kp.interpolation = 'LINEAR'      # entra em linha reta: impacto seco
    # tremidinha do próprio texto no impacto (o quadro todo treme junto com a câmera)
    rnd = random.Random(seed)
    for i in range(1, 9):
        u = i / 8
        j = 0.012 * vis_w * (1 - u) ** 2
        loc(holder, t_in + 0.4 * u, base + Vector((rnd.uniform(-j, j), rnd.uniform(-j, j), 0)))
    loc(holder, t_in + 0.42, base)
    return holder


def contador(cam_obj, nome, n, total, t_in, t_out, rotulo='RULE', lens_ref=28.0,
             font=r'C:\Windows\Fonts\comicbd.ttf', papel='#f7eed6', tinta='#22150d', destaque='#f07a1c',
             dist=0.1, larg=0.15, seed=1):
    """Gráfico de PROGRESSÃO (SOP: 'linear progression' + contador no canto superior esquerdo), estilo nativo:
    um cartão de papel rabiscado a giz preso à câmera. Entra com um 'pop' na virada do roteiro ("Rule two..."),
    mostra ROTULO + número grande + '/total' e uma fileira de bolinhas (as anteriores já cheias; a atual enche com
    um pulinho 0,45 s depois), balança de leve enquanto fica e sai deslizando para a esquerda em t_out.
    Tamanho e posição constantes na tela mesmo com a lente mudando (driver x/y = lens_ref/lens).
    Mesma fonte/cores em todos os cartões do vídeo (consistência, regra D6). Devolve o holder."""
    hs = HIDDEN_SCALE
    # âncora na câmera: x/y escalados por lens_ref/lens (z não) = mesmo tamanho na tela com qualquer lente
    anc = core.empty(f'{nome}_ANC', (0, 0, 0), parent=cam_obj)
    for i in (0, 1):
        d = anc.driver_add('scale', i).driver
        d.type = 'SCRIPTED'
        v = d.variables.new()
        v.name = 'lens'
        v.type = 'SINGLE_PROP'
        v.targets[0].id_type = 'CAMERA'
        v.targets[0].id = cam_obj.data
        v.targets[0].data_path = 'lens'
        d.expression = f'{lens_ref}/lens'
    vis_w = dist * 36.0 / lens_ref
    vis_h = vis_w * 9 / 16
    w = larg * vis_w
    h = w * 0.95
    cx = -vis_w / 2 + 0.035 * vis_w + w / 2
    cy = vis_h / 2 - 0.045 * vis_w - h / 2
    holder = core.empty(f'{nome}_CARD', (cx, cy, -dist), parent=anc)
    m_pap = emission_mat = core.emission_material(f'{nome}_papel', papel, 1.0)
    m_ink = core.emission_material(f'{nome}_tinta', tinta, 1.0)
    m_hi = core.emission_material(f'{nome}_destaque', destaque, 1.0)

    def peca(nm, me, mat, x, y, z):
        o = core.obj_from_mesh(f'{nome}_{nm}', me, mat, loc=(x, y, z), parent=holder, shadow=False)
        return o
    b = 0.05 * w
    peca('borda', core.mesh_box('cb', (w + 2 * b, h + 2 * b, 0.00001)), m_ink, 0, 0, -0.0002)
    peca('papel', core.mesh_box('cp', (w, h, 0.00001)), m_pap, 0, 0, 0)

    def texto(nm, body, size, mat, x, y, z, contorno=0.0):
        o = core.text_obj(f'{nome}_{nm}', body, font, size, mat, extrude=0.0, parent=holder)
        o.rotation_euler = (0, 0, 0)            # de frente para a câmera (text_obj nasce de pé, para -Y)
        o.location = (x, y, z)
        o.visible_shadow = False
        if contorno:
            o.data.offset = contorno
        return o
    texto('rotulo', rotulo, 0.24 * h, m_ink, 0, 0.32 * h, 0.0001)
    num_ink = texto('num_ink', str(n), 0.72 * h, m_ink, -0.12 * w, -0.02 * h, 0.0001, contorno=0.04 * h)
    num = texto('num', str(n), 0.72 * h, m_hi, -0.12 * w, -0.02 * h, 0.0002)
    texto('total', f'/{total}', 0.32 * h, m_ink, 0.22 * w, -0.07 * h, 0.0001)
    # bolinhas de progresso
    r = 0.075 * w
    gap = (w * 0.78) / max(1, total - 1) if total > 1 else 0
    x0 = -(gap * (total - 1)) / 2
    fill_atual = None
    for i in range(total):
        x = x0 + i * gap
        anel = core.mesh_cylinder('ca', r, r, 0.00001, 24)
        peca(f'anel{i}', anel, m_ink, x, -0.34 * h, 0.0001)
        dentro = core.mesh_cylinder('cd', r * 0.72, r * 0.72, 0.00001, 24)
        if i < n - 1:
            peca(f'cheia{i}', dentro, m_hi, x, -0.34 * h, 0.0002)
        elif i == n - 1:
            peca(f'vazia{i}', core.mesh_cylinder('cv', r * 0.72, r * 0.72, 0.00001, 24), m_pap, x, -0.34 * h, 0.00015)
            fill_atual = peca(f'cheia{i}', dentro, m_hi, x, -0.34 * h, 0.0002)
        else:
            peca(f'vazia{i}', dentro, m_pap, x, -0.34 * h, 0.0002)
    # animação: escondido -> pop com overshoot -> respira -> sai deslizando
    rnd = random.Random(seed)
    tilt = rnd.uniform(-3.5, -1.5)
    seq = [(t_in - 1 / FPS, hs), (t_in, 0.25), (t_in + 0.08, 1.14), (t_in + 0.16, 0.95), (t_in + 0.24, 1.0)]
    for t, s in seq:
        scl(holder, t, s)
    rot(holder, t_in, (0, 0, -14))
    rot(holder, t_in + 0.12, (0, 0, tilt + 3))
    rot(holder, t_in + 0.24, (0, 0, tilt))
    t = t_in + 0.6
    k = 0
    while t < t_out - 0.3:                       # balanço lento e pequeno (vivo, sem roubar o assunto)
        rot(holder, t, (0, 0, tilt + (0.8 if k % 2 else -0.8)))
        t += 0.9
        k += 1
    rot(holder, t_out - 0.15, (0, 0, tilt))
    base = Vector((cx, cy, -dist))
    loc(holder, t_out - 0.15, base)
    loc(holder, t_out - 0.15 + 0.02, base + Vector((0.08 * w, 0, 0)))       # antecipação
    loc(holder, t_out + 0.2, base - Vector((w * 1.9, 0, 0)))
    scl(holder, t_out + 0.2, 1.0)
    scl(holder, t_out + 0.2 + 1 / FPS, hs)
    if fill_atual is not None:                  # a bolinha da regra atual enche com um pulinho
        tf = t_in + 0.45
        scl(fill_atual, t_in, hs, 'CONSTANT')
        scl(fill_atual, tf, hs)
        scl(fill_atual, tf + 0.08, 1.3)
        scl(fill_atual, tf + 0.16, 1.0)
        for o in (num, num_ink):                # o número dá um tranquinho junto
            scl(o, tf, 1.0)
            scl(o, tf + 0.07, 1.15)
            scl(o, tf + 0.16, 1.0)
    for fc in _fcurves(holder.animation_data.action):
        for kp in fc.keyframe_points:
            if fc.data_path == 'scale' and kp.co[1] <= hs * 1.01:
                kp.interpolation = 'CONSTANT'
    return holder


def world_center(o, t):
    """Centro do objeto no mundo num instante. Calcula pela cadeia de pais com matrix_basis: objeto escondido
    (hide_viewport) não é avaliado e a matrix_world dele fica velha."""
    bpy.context.scene.frame_set(F(t))

    def wm(x):
        return wm(x.parent) @ x.matrix_parent_inverse @ x.matrix_basis if x.parent else x.matrix_basis
    m = wm(o)
    if o.type == 'EMPTY' or not hasattr(o, 'bound_box'):
        return m.translation.copy()
    bb = [m @ Vector(c) for c in o.bound_box]
    return sum(bb, Vector()) / 8


def screen_card(cam_obj, name='FADE', color='#ffffff', dist=0.1):
    """Cartão chapado na frente da câmera para fade (branco/preto). Opacidade por core.key_alpha(mat, frame, a).
    Começa transparente."""
    m, nodes, links = core._new_mat(f'{name}_mat')
    out = nodes.new('ShaderNodeOutputMaterial')
    a = nodes.new('ShaderNodeValue')
    a.name = a.label = 'ALPHA'
    a.outputs[0].default_value = 0.0
    em = nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = core.hex_rgba(color)
    tr = nodes.new('ShaderNodeBsdfTransparent')
    mix = nodes.new('ShaderNodeMixShader')
    links.new(a.outputs[0], mix.inputs[0])
    links.new(tr.outputs[0], mix.inputs[1])
    links.new(em.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs['Surface'])
    try:
        m.surface_render_method = 'BLENDED'
    except (AttributeError, TypeError):
        m.blend_method = 'BLEND'
    o = core.obj_from_mesh(name, core.mesh_box('card', (2.0, 2.0, 0.001)), m, loc=(0, 0, -dist), parent=cam_obj,
                           shadow=False)
    return m


def fade(mat, t0, t1, a0, a1):
    """Opacidade do cartão/espírito indo de a0 (em t0) até a1 (em t1)."""
    core.key_alpha(mat, F(t0), a0)
    core.key_alpha(mat, F(t1), a1)


def flicker(obj, t0, t1, base=(1, 1, 1), amp=0.05, step=0.08, seed=1, axes=(0, 1, 2)):
    """Tremulação de escala (chamas, aura de chakra): valores aleatórios a cada 'step' segundos."""
    rnd = random.Random(seed)
    t = t0
    while t <= t1:
        k = 1 + rnd.uniform(-amp, amp)
        for i in axes:
            obj.scale[i] = base[i] * k
            obj.keyframe_insert('scale', index=i, frame=F(t))
        t += step


def embers(name, origin, t0, t1, n=30, spread=0.45, rise=(1.6, 3.2), life=(0.9, 1.6), color='#ffb040', seed=5,
           size=0.03, drift=(0.0, 0.0)):
    """Brasas/faíscas subindo e sumindo (chakra se desfazendo). origin pode ser uma função t -> Vector."""
    m = core.emission_material(f'{name}_mat', color, 3.0)
    rnd = random.Random(seed)
    objs = []
    for i in range(n):
        o = core.obj_from_mesh(f'{name}_{i}', core.mesh_ellipsoid('emb', (1, 1, 1), 8, 6), m, shadow=False)
        ts = t0 + (t1 - t0) * i / max(1, n - 1) + rnd.uniform(-0.05, 0.05)
        lf = rnd.uniform(*life)
        org = origin(ts) if callable(origin) else Vector(origin)
        p0 = org + Vector((rnd.uniform(-spread, spread), rnd.uniform(-spread, spread), rnd.uniform(0, 1.4)))
        p1 = p0 + Vector((rnd.uniform(-0.4, 0.4) + drift[0], rnd.uniform(-0.4, 0.4) + drift[1], rnd.uniform(*rise)))
        sz = size * rnd.uniform(0.6, 1.4)
        scl(o, ts - 1 / FPS, 0.0001, 'CONSTANT')
        scl(o, ts, sz)
        scl(o, ts + lf * 0.7, sz)
        scl(o, ts + lf, 0.0001)
        loc(o, ts, p0)
        loc(o, ts + lf, p1)
        objs.append(o)
    return objs


def ease_all(obj, mode='BEZIER', easing='EASE_IN_OUT'):
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    for fc in _fcurves(ad.action):
        for kp in fc.keyframe_points:
            if kp.interpolation not in ('CONSTANT',):
                kp.interpolation = mode
                kp.easing = easing
