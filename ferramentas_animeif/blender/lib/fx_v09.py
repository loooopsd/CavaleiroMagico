"""Efeitos 3D da luta do vídeo 09 (nascem DENTRO da cena: nada de adesivo 2D por cima).
aura (silhueta de chama atrás do lutador, de frente para a câmera), faíscas elétricas, rachaduras no chão, pedras que
levitam na transformação e anel de impacto. Nada pisca: a chama muda de forma em rampa, sem ligar e desligar.
"""
import math
import random
import bpy
from mathutils import Vector, Quaternion
from . import core, director as D


def _luz(nome, cor, alpha=1.0, forca=1.0):
    return core.spirit_material(nome, cor, rim=cor, alpha=alpha, strength=forca)


def _obj(nome, verts, faces, mat, parent=None):
    me = bpy.data.meshes.new(nome)
    me.from_pydata(verts, [], faces)
    me.update()
    return core.obj_from_mesh(nome, me, mat, parent=parent, shadow=False)


def _chama_pts(rnd, larg, alto, n=34):
    """Contorno de chama de anime: gota alta com pontas que sobem."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n - math.pi / 2              # começa embaixo, sobe pela direita
        s, c = math.sin(a), math.cos(a)
        u = (s + 1) / 2                                     # 0 embaixo, 1 em cima
        x = c * larg * (0.62 + 0.38 * math.sin(math.pi * min(1.0, u * 1.35))) * (1 - 0.35 * u * u)
        z = alto * u
        if i % 2:                                           # pontas: puxam para fora e para cima
            k = rnd.uniform(0.10, 0.34) * (0.35 + u)
            x *= 1 + k * 0.9
            z += alto * k * 0.42 * u
        pts.append((x, 0.0, z))
    return pts


class Aura:
    def __init__(self, c, nome, cor_fora, cor_dentro, larg=0.72, alto=2.05, seed=1, alpha=(0.62, 0.5)):
        self.c = c
        self.piv = core.empty(f'{nome}_piv')
        rnd = random.Random(seed)
        self.camadas = []
        for k, (cor, esc, al, fundo) in enumerate(((cor_fora, 1.0, alpha[0], 0.06), (cor_dentro, 0.74, alpha[1], 0.0))):
            formas = [_chama_pts(rnd, larg * esc, alto * (0.86 if k else 1.0)) for _ in range(4)]
            n = len(formas[0])
            verts = [(0, 0, alto * 0.34)] + formas[0]
            faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
            o = _obj(f'{nome}_{k}', verts, faces, _luz(f'{nome}_m{k}', cor, al, 1.25), parent=self.piv)
            o.location.y = fundo
            o.shape_key_add(name='Basis', from_mix=False)
            for j, f in enumerate(formas[1:]):
                sk = o.shape_key_add(name=f'f{j}', from_mix=False)
                for i, p in enumerate(f):
                    sk.data[i + 1].co = p
            self.camadas.append(o)

    def tremular(self, t0, t1, passo=3):
        for k, o in enumerate(self.camadas):
            kb = o.data.shape_keys.key_blocks
            f, j = self.c.F(t0), k
            while f <= self.c.F(t1) + passo:
                for i in range(1, 4):
                    kb[i].value = 1.0 if (j % 4) == i else 0.0
                    kb[i].keyframe_insert('value', frame=f)
                f += passo
                j += 1

    def seguir(self, ch, t0, t1, atras=0.34, forca=None):
        """Chaves por quadro: a chama fica atrás do personagem em relação à câmera e olha para ela. forca(t) = escala."""
        c = self.c
        for f in range(c.F(t0), c.F(t1) + 1):
            t = (f - 1) / c.FPS
            c.sc.frame_set(f)
            base = ch.rig.matrix_world @ ch.rig.pose.bones['pelvis'].head
            chao = ch.root.matrix_world.translation.z
            cam = Vector(c._cam_at(t)[0])
            d = Vector((base.x - cam.x, base.y - cam.y, 0.0)).normalized()
            self.piv.location = (base.x + d.x * atras, base.y + d.y * atras, chao + 0.02)
            self.piv.rotation_euler = (0, 0, math.atan2(-d.x, d.y))
            s = forca(t) if forca else 1.0
            self.piv.scale = (max(0.001, s),) * 3
            for p in ('location', 'rotation_euler', 'scale'):
                self.piv.keyframe_insert(p, frame=f)

    def apagar(self, t):
        D.scl(self.piv, t, 0.001, 'CONSTANT')


def faiscas(c, nome, ch, t0, t1, cor='#bfe8ff', cada=0.22, vida=0.12, seed=3):
    """Raios curtos em volta do corpo (SSJ2/Blue): finos e pequenos, um de cada vez."""
    rnd = random.Random(seed)
    m = core.emission_material(f'{nome}_m', cor, 3.0)
    t, k = t0, 0
    while t < t1 - vida:
        c.sc.frame_set(c.F(t))
        base = ch.root.matrix_world.translation
        a = rnd.uniform(0, 6.28)
        p = Vector((base.x + 0.42 * math.cos(a), base.y + 0.42 * math.sin(a), base.z + rnd.uniform(0.25, 1.35)))
        pts = [p]
        for _ in range(4):
            pts.append(pts[-1] + Vector((rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), rnd.uniform(0.03, 0.14))))
        o = core.curve_line(f'{nome}_{k}', [tuple(q) for q in pts], 0.008, m, nurbs=False)
        D.vis(o, 0.0, False)
        D.vis(o, t, True)
        D.vis(o, t + vida, False)
        t += cada * rnd.uniform(0.7, 1.3)
        k += 1


def rachaduras(c, nome, centro, t0, vel=22.0, alcance=48.0, n=11, seed=5, cor='#4a2a1c', z=0.028):
    """Fendas em zigue-zague que correm do centro para fora (grossas perto, finas longe)."""
    rnd = random.Random(seed)
    m = core.emission_material(f'{nome}_m', cor, 1.0)
    cx, cy = centro[0], centro[1]
    for r in range(n):
        ang = 2 * math.pi * (r + rnd.uniform(-0.3, 0.3)) / n
        d, p, k = 0.35, Vector((cx + 0.35 * math.cos(ang), cy + 0.35 * math.sin(ang))), 0
        w = rnd.uniform(0.085, 0.13)
        while d < alcance:
            passo = rnd.uniform(0.7, 1.2) * (1 + d / 14)
            a = ang + rnd.uniform(-0.5, 0.5)
            q = p + Vector((math.cos(a), math.sin(a))) * passo
            w1 = w * 0.86
            lado = Vector((-math.sin(a), math.cos(a)))
            zz = z + 0.0007 * (r % 5)                       # fendas que se cruzam não ficam coplanares
            v = [(p.x + lado.x * w, p.y + lado.y * w, zz), (q.x + lado.x * w1, q.y + lado.y * w1, zz),
                 (q.x - lado.x * w1, q.y - lado.y * w1, zz), (p.x - lado.x * w, p.y - lado.y * w, zz)]
            o = _obj(f'{nome}_{r}_{k}', v, [(0, 1, 2, 3)], m)
            D.vis(o, 0.0, False)
            D.vis(o, t0 + d / vel, True)
            p, d, w, k = q, d + passo, w1, k + 1


def pedras_subindo(c, nome, centro, t0, t1, n=14, seed=8, cor='#b87848'):
    """Pedrinhas que levitam durante o grito e caem de volta ao chão."""
    rnd = random.Random(seed)
    m = core.toon_material(f'{nome}_m', cor)
    for i in range(n):
        a, d = rnd.uniform(0, 6.28), rnd.uniform(0.65, 2.1)
        r = rnd.uniform(0.035, 0.095)
        p = Vector((centro[0] + d * math.cos(a), centro[1] + d * math.sin(a), r * 0.6))
        o = core.obj_from_mesh(f'{nome}_{i}', core.mesh_ellipsoid('pd', (r, r * 0.8, r * 0.65), 7, 5, smooth=False), m,
                               loc=p, outline=0.006)
        alto = rnd.uniform(0.35, 1.5)
        ini = t0 + rnd.uniform(0.0, 0.45)
        for t, h, giro in ((t0, 0.0, 0), (ini, 0.0, 0), (ini + 0.9, alto, 130), (t1, alto + 0.18, 220),
                           (t1 + 0.35, 0.0, 300)):
            D.loc(o, t, (p.x, p.y, p.z + h))
            D.rot(o, t, (giro * 0.6, giro, 0))


def anel(c, nome, ponto, direcao, t, r=0.55, cor='#fff6d8'):
    """Onda de choque do golpe: anel claro que abre e some em ~0,25 s, no ponto do contato."""
    m = core.emission_material(f'{nome}_m', cor, 1.6)
    o = core.obj_from_mesh(nome, core.mesh_torus(f'{nome}_t', 1.0, 0.03, 40, 6), m, loc=tuple(ponto), shadow=False)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector(direcao).normalized().to_track_quat('Z', 'Y')
    D.vis(o, 0.0, False)
    D.vis(o, t, True)
    D.scl(o, t, r * 0.2)
    D.scl(o, t + 0.1, r * 0.8)
    D.scl(o, t + 0.24, r)
    D.vis(o, t + 0.24, False)
    return o
