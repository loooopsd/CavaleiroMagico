"""destroco_v09.py: a formação de pedra atrás do Saitama que o Kamehameha destrói (pedido 08/12, 1:10 da prévia).
Continuidade: blocos a–d têm a rocha inteira; o bloco e explode; f–h mostram o entulho que sobrou (mesmos sorteios,
mesmas posições de pouso). Nenhum pedaço passa por dentro do Saitama (trajetória sorteada de novo se chegar perto).
"""
import math
import random

import bpy
from mathutils import Vector, Quaternion

from . import core, director as D

ROCHA = Vector((6.9, 0.9, 0.0))
SAI = Vector((1.7, 0.2, 0.0))
CAMADAS = ((0.0, 0.95, 1.45, 1.3), (0.95, 1.7, 1.08, 1.0), (1.7, 2.65, 1.22, 1.05), (2.65, 3.45, 0.8, 0.62))
CORES = ('#b87848', '#c8885a', '#a8683e', '#c2825a')
SEG = 7


def _mat(k):
    return core.toon_material(f'alvo_rocha{k % 4}', CORES[k % 4])


def _malha(nome, verts, faces):
    me = bpy.data.meshes.new(nome)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    return me


def _anel_pts(r, z, seed):
    rnd = random.Random(seed)
    return [Vector((math.cos(a) * r * k, math.sin(a) * r * k, z))
            for a, k in ((2 * math.pi * i / SEG, rnd.uniform(0.86, 1.12)) for i in range(SEG))]


def _inteira():
    pecas = []
    for k, (z0, z1, r0, r1) in enumerate(CAMADAS):
        a, b = _anel_pts(r0, z0, 10 + k), _anel_pts(r1, z1, 10 + k)
        faces = [(i, (i + 1) % SEG, SEG + (i + 1) % SEG, SEG + i) for i in range(SEG)]
        faces += [tuple(range(SEG - 1, -1, -1)), tuple(range(SEG, 2 * SEG))]
        pecas.append(core.obj_from_mesh(f'alvo_int{k}', _malha(f'alvo_int{k}', a + b, faces), _mat(k),
                                        loc=tuple(ROCHA), outline=0.016))
    return pecas


def _cunhas():
    """Cada camada partida em gomos: (nome, centro no mundo, vértices em volta do centro, faces, cor)."""
    out = []
    for k, (z0, z1, r0, r1) in enumerate(CAMADAS):
        a, b = _anel_pts(r0, z0, 10 + k), _anel_pts(r1, z1, 10 + k)
        for i in range(SEG):
            j = (i + 1) % SEG
            v = [Vector((0, 0, z0)), a[i], a[j], Vector((0, 0, z1)), b[i], b[j]]
            c = sum(v, Vector()) / 6
            faces = [(0, 2, 1), (3, 4, 5), (1, 2, 5, 4), (0, 1, 4, 3), (2, 0, 3, 5)]
            out.append((f'alvo_c{k}_{i}', ROCHA + c, [p - c for p in v], faces, k))
    return out


def _seixo(rnd, r):
    base = [Vector((math.cos(a) * r * rnd.uniform(0.7, 1.2), math.sin(a) * r * rnd.uniform(0.7, 1.2), 0))
            for a in (2 * math.pi * i / 5 for i in range(5))]
    v = base + [Vector((rnd.uniform(-0.3, 0.3) * r, rnd.uniform(-0.3, 0.3) * r, s * r * rnd.uniform(0.6, 0.9)))
                for s in (1, -1)]
    faces = [(i, (i + 1) % 5, 5) for i in range(5)] + [((i + 1) % 5, i, 6) for i in range(5)]
    return v, faces


def _perto_do_saitama(p, raio):
    """Distância do pedaço ao corpo do Saitama (segmento vertical na pedra chata)."""
    z = min(1.45, max(0.35, p.z))
    return (p - Vector((SAI.x, SAI.y, z))).length < 0.55 + raio


def _pos(p0, p1, alto, u):
    return p0.lerp(p1, u) + Vector((0, 0, 4 * alto * u * (1 - u)))


def _pouso(verts, q, x, y):
    return Vector((x, y, -min((q @ v).z for v in verts)))


def _plano():
    """Sorteios fixos: [(nome, p0, p1, alto, giro final, verts, faces, cor, atraso, duração)]."""
    rnd = random.Random(2024)
    lista = []

    def gira():
        eixo = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized()
        return Quaternion(eixo, math.radians(rnd.uniform(70, 175)))

    for nome, p0, verts, faces, cor in _cunhas():          # a rocha explode para trás e para os lados
        q = gira()
        for _ in range(200):
            x = rnd.uniform(5.0, 11.5)
            y = ROCHA.y + rnd.uniform(-3.4, 3.2)
            p1, alto = _pouso(verts, q, x, y), rnd.uniform(0.3, 2.6)
            if not any(_perto_do_saitama(_pos(p0, p1, alto, i / 20), 0.7) for i in range(21)):
                break
        lista.append((nome, p0, p1, alto, q, verts, faces, cor, rnd.uniform(0.0, 0.08), rnd.uniform(0.9, 1.7)))
    n = 0
    while n < 26:                                          # blocos arrancados do chão EM VOLTA do Saitama
        r = rnd.uniform(0.08, 0.24)
        verts, faces = _seixo(rnd, r)
        lado = 1 if n % 2 else -1
        p0 = Vector((rnd.uniform(0.4, 2.9), SAI.y + lado * rnd.uniform(0.9, 2.1), 0.05))
        q = gira()
        p1 = _pouso(verts, q, rnd.uniform(4.6, 9.5), p0.y + lado * rnd.uniform(0.0, 1.4))
        alto = rnd.uniform(0.9, 2.6)
        if any(_perto_do_saitama(_pos(p0, p1, alto, i / 20), r) for i in range(21)):
            continue
        lista.append((f'alvo_chao{n}', p0, p1, alto, q, verts, faces, n % 4, rnd.uniform(-0.3, 0.9),
                      rnd.uniform(1.0, 1.8)))
        n += 1
    n = 0
    while n < 34:                                          # cascalho que vem da explosão e passa por cima/dos lados
        r = rnd.uniform(0.05, 0.14)
        verts, faces = _seixo(rnd, r)
        p0 = ROCHA + Vector((rnd.uniform(-0.8, 0.4), rnd.uniform(-0.8, 0.8), rnd.uniform(0.6, 3.0)))
        q = gira()
        lado = 1 if n % 2 else -1
        p1 = _pouso(verts, q, rnd.uniform(3.9, 5.6), SAI.y + lado * rnd.uniform(1.3, 3.4))
        alto = rnd.uniform(0.4, 1.9)
        if any(_perto_do_saitama(_pos(p0, p1, alto, i / 20), r) for i in range(21)):
            continue
        lista.append((f'alvo_casc{n}', p0, p1, alto, q, verts, faces, (n + 1) % 4, rnd.uniform(0.0, 0.25),
                      rnd.uniform(0.7, 1.5)))
        n += 1
    return lista


def _obj(nome, verts, faces, cor):
    o = core.obj_from_mesh(nome, _malha(nome, verts, faces), _mat(cor), outline=0.01)
    o.rotation_mode = 'QUATERNION'
    return o


def inteira():
    _inteira()


def entulho():
    """Depois da explosão: toco da base + tudo no lugar onde caiu."""
    _toco()
    for nome, _p0, p1, _alto, q, verts, faces, cor, _atr, _dur in _plano():
        o = _obj(nome, verts, faces, cor)
        o.location = p1
        o.rotation_quaternion = q


def _nuvem(nome, centro, t0, n, raio, alcance, vida, seed, cor='#e6c094', alfa=0.55):
    """Poeirão: bolas que incham, sobem e somem (uma vez, sem piscar)."""
    rnd = random.Random(seed)
    m = core.spirit_material(f'{nome}_m', cor, rim=cor, alpha=alfa, strength=1.0)
    for i in range(n):
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0, 0.8)))
        p0 = Vector(centro) + d * raio * 0.4
        p1 = Vector(centro) + d * alcance + Vector((0, 0, rnd.uniform(0.2, 1.0)))
        o = core.obj_from_mesh(f'{nome}_{i}', core.mesh_ellipsoid('pz', (raio, raio, raio), 12, 8), m, loc=tuple(p0),
                               shadow=False)
        t = t0 + rnd.uniform(0.0, 0.25)
        fim = t + vida * rnd.uniform(0.7, 1.25)
        D.vis(o, 0.0, False)
        D.vis(o, t, True)
        for u, s in ((0.0, 0.25), (0.12, 1.0), (0.55, 1.35), (1.0, 0.03)):
            D.loc(o, t + (fim - t) * u, tuple(p0.lerp(p1, u ** 0.5)))
            D.scl(o, t + (fim - t) * u, s * rnd.uniform(0.7, 1.2))
        D.vis(o, fim, False)


def explode(c, t_exp):
    """Bloco e: a rocha inteira até t_exp; depois os pedaços voam e ficam onde caíram."""
    inteiras = _inteira()
    for o in inteiras:
        D.vis(o, 0.0, True)
        D.vis(o, t_exp, False)
    toco = _toco()
    D.vis(toco, 0.0, False)
    D.vis(toco, t_exp, True)
    for nome, p0, p1, alto, q, verts, faces, cor, atraso, dur in _plano():
        o = _obj(nome, verts, faces, cor)
        t = t_exp + atraso
        D.vis(o, 0.0, False)
        # gomo da rocha aparece no MESMO quadro em que a rocha inteira some (com atraso ela sumia e voltava: piscava)
        D.vis(o, t_exp if nome.startswith('alvo_c') else t, True)
        f0, f1 = c.F(t), c.F(t + dur)
        for f in range(f0, f1 + 1):
            u = (f - f0) / max(1, f1 - f0)
            o.location = _pos(p0, p1, alto, u)
            o.rotation_quaternion = Quaternion().slerp(q, u)
            o.keyframe_insert('location', frame=f)
            o.keyframe_insert('rotation_quaternion', frame=f)
        if nome.startswith('alvo_c') and int(nome[-1]) % 2 == 0:
            _nuvem(f'{nome}_po', (p1.x, p1.y, 0.1), t + dur, 3, 0.16, 0.5, 0.9, sum(map(ord, nome)))
    _nuvem('alvo_poeirao', ROCHA + Vector((0, 0, 1.4)), t_exp, 34, 0.62, 2.9, 3.2, 5)
    _nuvem('alvo_poeirabase', ROCHA + Vector((0, 0, 0.2)), t_exp + 0.1, 20, 0.5, 3.4, 3.8, 9)


def _toco():
    r0 = CAMADAS[0][2]
    a, b = _anel_pts(r0, 0.0, 10), _anel_pts(r0 * 0.94, 0.42, 31)
    rnd = random.Random(7)
    for p in b:
        p.z = rnd.uniform(0.22, 0.6)                       # topo quebrado
    faces = [(i, (i + 1) % SEG, SEG + (i + 1) % SEG, SEG + i) for i in range(SEG)] + [tuple(range(SEG, 2 * SEG))]
    return core.obj_from_mesh('alvo_toco', _malha('alvo_toco', a + b, faces), _mat(0), loc=tuple(ROCHA),
                              outline=0.016)
