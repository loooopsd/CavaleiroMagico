"""Base comum dos blocos da LUTA FINAL do vídeo 09 (sec08). Cada bloco (blender/secoes/v09_luta_X.py) só escreve a
coreografia e a câmera; janelas, elenco, troca de forma, golpes com contato real, auras e checagens moram aqui.
Uso de um bloco: blender -b --factory-startup -P blender/secoes/v09_luta_X.py -- <olho|teste|render|encosta> [pct]
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

from animeif_cfg import ROOT
from . import core, cast, characters as C, director as D, rig as R, acao as AC
from . import rig_dragonball as RD, fx_v09 as FX, sets_v09 as SA, sets_v09b as SB, destroco_v09 as DE

LN = {l['id']: l for l in json.load(open(os.path.join(ROOT, 'audio', 'sec08', 'timeline.json'),
                                         encoding='utf-8'))['linhas']}
FIM_SEC = json.load(open(os.path.join(ROOT, 'audio', 'sec08', 'timeline.json'), encoding='utf-8'))['fim']


def _g(t):
    return round(t * 30) / 30


# janela de cada bloco na sec08 (a edit e a junção usam as mesmas)
JANELAS = {'a': (0.0, _g(LN['n02']['start'] - 3.4)), 'b': (_g(LN['n02']['start'] - 3.4), _g(LN['sa01']['end'] + 0.2))}
_ant = JANELAS['b'][1]
for _k, _fim in (('c', LN['sa02']['end'] + 0.2), ('d', LN['sa03']['end'] + 0.2), ('e', LN['sa04']['end'] + 0.2),
                 ('f', LN['sa05']['end'] + 0.2), ('g', LN['sa06']['start'] - 0.08), ('h', FIM_SEC)):
    JANELAS[_k] = (_ant, _g(_fim))
    _ant = _g(_fim)

# posições fixas (iguais às do bloco B)
G0 = Vector((-1.6, 0.0, 0.0))
FG, FACE, FT = 68.0, 79.0, -76.0
DIRX = Vector((1, 0, 0))
ALTO = 0.24                                              # soco acerta o alto da careca (a cabeça do Goku é enorme)
AURAS = {'base': ('#f4f4ff', '#ffffff', 0.5, 1.8, (0.4, 0.25)),
         'ssj2': ('#ffbe14', '#fff49a', 0.56, 2.05, (0.62, 0.5)),
         'ssj3': ('#ffbe14', '#fff49a', 0.62, 2.2, (0.62, 0.5)),
         'god': ('#ff3a5a', '#ffb0b0', 0.52, 1.9, (0.5, 0.36)),
         'blue': ('#1e9aff', '#bfeaff', 0.56, 2.05, (0.62, 0.5)),
         'kaioken': ('#ff1408', '#ff5a3a', 0.72, 2.4, (0.72, 0.58)),
         'ui': ('#c8d4f4', '#ffffff', 0.54, 2.0, (0.4, 0.3))}
CLARAO = {'ssj3': (1.0, 0.9, 0.5), 'god': (1.0, 0.55, 0.55), 'blue': (0.6, 0.85, 1.0), 'kaioken': (1.0, 0.4, 0.3),
          'ui': (0.86, 0.9, 1.0)}


class Bloco:
    def __init__(self, letra, cortes):
        """cortes = instantes (segundos do BLOCO) em que cada plano começa, sem o 0 nem o fim."""
        argv = sys.argv[sys.argv.index('--') + 1:]
        self.modo = argv[0] if argv else 'teste'
        pct = int(argv[1]) if len(argv) > 1 else 100
        self.letra = letra
        self.w0, self.w1 = JANELAS[letra]
        cs = [0.0] + [round(x, 4) for x in cortes] + [self.w1 - self.w0]
        assert all(b - a > 0.15 for a, b in zip(cs, cs[1:])), ('cortes fora de ordem', cs)
        self.c = AC.Cena(f'v09_luta_{letra}', list(zip(cs[:-1], cs[1:])), pct=pct)
        self.T, self.DUR = self.c.T, self.c.DUR
        self.hits, self.janelas, self.auras = [], {}, []
        self.fx = {'tremores': [], 'linhas': [], 'clarao': None, 'impact': None, 'zoom': []}
        print(f'[luta_{letra}] janela {self.w0:.2f}->{self.w1:.2f} planos', [round(a, 2) for a, _ in self.c.PL])

    # ------------------------------------------------------------ falas (tempo do bloco)
    def r(self, t):
        return t - self.w0

    def ini(self, lid):
        return self.r(LN[lid]['start'])

    def fim(self, lid):
        return self.r(LN[lid]['end'])

    def palavra(self, lid, prefixo):
        return self.r(next(w for w in LN[lid]['palavras'] if w['w'].lower().startswith(prefixo.lower()))['t0'])

    def linha(self, lid):
        l = LN[lid]
        return dict(l, start=self.r(l['start']), end=self.r(l['end']),
                    palavras=[dict(w, t0=self.r(w['t0']), t1=self.r(w['t1'])) for w in l['palavras']])

    def fala(self, ch, lid, base='flat'):
        if ch is not getattr(self, 'sai', None):
            D.lipsync(ch, self.linha(lid), base)
            return
        boquinha(ch, self.linha(lid), base)

    def fala_goku(self, ch, lid, forma='grin'):
        for w in self.linha(lid)['palavras']:
            a, b = w['t0'], w['t1']
            for t, v in ((a - 0.03, 0.0), (a + 0.06, 0.85), (b, 0.1)):
                RD.boca(ch, t, forma, v)

    # ------------------------------------------------------------ cenário e elenco
    def cenario(self, saitama=True, folheto=True):
        c = self.c
        self.cen = SA.build_deserto()
        SB.caixa_ovos('ovos', self.cen['laje_ovos'])
        if self.letra in 'abcd':                    # a rocha atrás do Saitama: inteira até o Kamehameha (bloco e)
            DE.inteira()
        elif self.letra in 'fgh':
            DE.entulho()
        self.S = Vector((1.7, 0.2, self.cen['laje_saitama'][2]))
        if folheto:
            SB.folheto('folheto', (1.04, -0.62, 0.032))
        self.sai = cast.build('saitama', 'Saitama', loc=tuple(self.S), facing_deg=-68)
        self.vegeta = cast.build('vegeta', 'Vegeta', loc=(-6.2, 2.8, 0), facing_deg=58)
        self.beerus = cast.build('beerus', 'Beerus', loc=(3.7, 4.0, 0), facing_deg=-40)
        self.whis = cast.build('whis', 'Whis', loc=(4.7, 4.2, 0), facing_deg=-45)
        self.plateia = [self.vegeta, self.beerus, self.whis]
        bpy.context.view_layer.update()
        self.HC = self.sai.head.matrix_world.translation.copy()
        self.RH = max(C.PROPS['adult']['head'][:2])
        D.expr(self.sai, 'bored', 0.0)
        D.alive(self.sai, 0.0, c.DUR, seed=4, amp=0.008)
        for i, ch in enumerate(self.plateia):
            D.alive(ch, 0.0, c.DUR, seed=7 + i)
        return self

    def olham(self, t, alvo, quem=None):
        for ch in quem or self.plateia:
            D.look(ch, t, tuple(alvo))

    def goku(self, rec, t0=0.0, t1=None, loc=G0, face=FG):
        """Goku com rig na forma `rec`, visível só de t0 a t1."""
        t1 = self.DUR if t1 is None else t1
        ch = self.c.ator(RD.rigado(rec, rec, tuple(loc), face))
        ch.folga_tronco = 0.28
        if t0 > 0:
            D.show(ch, 0.0, False)
            D.show(ch, t0, True)
        if t1 < self.DUR - 1e-3:
            D.show(ch, t1, False)
        self.janelas[ch.rig.name] = (ch, t0, t1)
        self.c.lugar(ch, 0.0, loc, face)
        for lado in 'LR':                                # sem isto a 1ª chave do mocap vale para o passado
            ch.an.loc(f'ik_foot.{lado}', t0, (0, 0, 0), AC.SW)
        return ch

    # ------------------------------------------------------------ poses
    def agarra(self, ch, t, sobe=0.0, abre=0.14, frente=0.12, agacha=0.07):
        ch.an.loc('pelvis', t, (0, 0, -agacha))
        for lado, s in (('L', 1), ('R', -1)):
            ch.an.loc(f'ik_hand.{lado}', t, (s * abre, -frente, 0.1 + sobe))

    def treme(self, ch, a, b, amp=1.6, base=-4, passo=0.13):
        k, t = 0, a
        while t <= b:
            ch.an.rot('chest', t, (base + amp * (k % 2), 0, 0))
            k, t = k + 1, t + passo

    def grito(self, ch, a, b, abre_em=0.2):
        for t, v in ((a, 0.0), (a + abre_em, 1.0), (b - 0.15, 1.0), (b, 0.0)):
            RD.boca(ch, t, 'shout', v)

    def parado(self, ch, a, b, face=FG, loc=G0, amp=1.4, ini=0.0):
        """Guarda em pé, respirando (Idle do mocap nos braços e pernas)."""
        self.c.lugar(ch, a, loc, face)
        self.c.mocap(ch, [(a, b, 'q:Idle_Loop', ini, 0.9)], partes=('bracos', 'pernas'), transicao=0.03)
        self.c.vivo(ch, a, b, amp)

    # ------------------------------------------------------------ golpes com contato de verdade
    def ponta(self, ch, t, osso):
        self.c.sc.frame_set(self.c.F(t))
        return Vector(self.c.osso(ch, osso))

    def pico(self, ch, a, b, osso='hand.R', direcao=None):
        """Instante de a..b em que o osso vai mais longe para a frente (ou na direção dada)."""
        c = self.c
        melhor, quando = -9.0, a
        for f in range(c.F(a), c.F(b) + 1):
            c.sc.frame_set(f)
            fr = Vector(direcao) if direcao else ch.root.matrix_world.to_quaternion() @ Vector((0, -1, 0))
            v = (Vector(c.osso(ch, osso)) - ch.root.matrix_world.translation).dot(fr)
            if v > melhor:
                melhor, quando = v, (f - 1) / 30
        return quando

    def onde(self, ch, t_hit, osso, alvo, base, face):
        self.c.sc.frame_set(self.c.F(t_hit))
        ch.root.location = base
        ch.root.rotation_euler = (0, 0, math.radians(face))
        bpy.context.view_layer.update()
        tip = ch.rig.matrix_world @ ch.rig.pose.bones[osso].tail
        d = alvo - tip
        return base + Vector((d.x, d.y, 0.0))

    def contato(self, z, lado=1.0, dy=-0.05, folga=0.05):
        """Ponto na frente da parte mais saliente do Saitama (cabeça, gola, cotos, nós) à altura z."""
        mais = None
        HC = self.HC
        pecas = [o for o in self.sai.root.children_recursive if o.type == 'MESH' and not o.hide_render
                 and max(o.scale) > 0.05 and 'outline' not in o.name]
        for o in pecas:
            inv = o.matrix_world.inverted()
            d = (inv.to_3x3() @ Vector((lado, 0, 0))).normalized()
            for ey in (-0.07, 0.0, 0.07):
                for ez in (-0.07, 0.0, 0.07):
                    ok, q, _n, _i = o.ray_cast(inv @ Vector((HC.x - lado * 2.0, HC.y + dy + ey, z + ez)), d)
                    if ok:
                        x = (o.matrix_world @ q).x
                        if mais is None or (x - mais) * lado < 0:
                            mais = x
        if mais is None:
            mais = HC.x - lado * self.RH
        return Vector((mais - lado * folga, HC.y + dy, z))

    def anel(self, t, alvo, r=0.36, lado=1.0, cor='#fff6d8', tre=4.0, dura=0.18):
        FX.anel(self.c, f'anel_{len(self.hits)}', alvo, Vector((lado, -0.9, 0)), t, r=r, cor=cor)
        self.hits.append((t, tuple(alvo)))
        if tre:
            self.fx['tremores'].append((t, tre, dura))

    def soco(self, ch, t0, t1, clip='q:Punch_Cross', ini=0.0, vel=1.0, z=ALTO, lado=1.0, dy=-0.06, osso='hand.R',
             de=0.5, volta=0.15, r=0.34, folga=0.05, tre=4.0, anel=True, cor='#fff6d8', mocap=True):
        """Um golpe: aplica o clipe, acha o instante do braço esticado, encosta a ponta na pele do Saitama e faz a
        entrada e o recuo. lado=+1 vem da esquerda, -1 da direita. z = altura acima do centro da cabeça."""
        c = self.c
        face = FACE if lado > 0 else FT
        if mocap:
            c.mocap(ch, [(t0, t1, clip, ini, vel)], transicao=0.03)
        th = self.pico(ch, t0 + 0.04, t0 + (t1 - t0) * 0.8, osso)
        alvo = self.contato(self.HC.z + z, lado=lado, dy=dy, folga=folga)
        base = Vector((self.HC.x - lado * 1.0, self.HC.y, 0.0))
        c.lugar(ch, th, base, face)
        sobe = max(0.0, alvo.z - self.ponta(ch, th, osso).z)
        P = self.onde(ch, th, osso, alvo, base, face) + Vector((0, 0, sobe))
        c.trajeto(ch, t0, th, P + Vector((-lado * de, 0, 0)), P, face, ease='o')
        c.trajeto(ch, th, t1 - 1 / 30, P, P + Vector((-lado * volta, 0, 0)), face, ease='i')
        if anel:
            self.anel(th, alvo, r, lado, cor, tre)
        return th, P, alvo

    def risco(self, nome, a, b, t, cor, dura=0.16, esp=0.014):
        """Risco de velocidade 3D de a até b (some logo; nunca pisca)."""
        o = core.curve_line(nome, [tuple(a), tuple(b)], esp, core.emission_material(f'{nome}_m', cor, 2.0))
        D.vis(o, 0.0, False)
        D.vis(o, t, True)
        D.vis(o, t + dura, False)
        return o

    # ------------------------------------------------------------ câmera
    def cam(self, n, pos0, alvo0, lens0, pos1=None, alvo1=None, lens1=None, roll0=0.0, roll1=None, ease='io'):
        self.c.plano_cam(n, pos0, alvo0, lens0, pos1, alvo1, lens1, roll0, roll1, ease)

    def close(self, n, ch, d0=2.4, d1=2.1, lente0=47, lente1=53, off=(0.1, -0.35, -0.12), roll0=-5.0, roll1=-2.0,
              sobe=-0.01):
        """Close que acompanha a cabeça do Goku (3/4, nunca nuca)."""
        c = self.c

        def fn(t):
            u = (t - c.T(n)) / (c.T(n, 1) - c.T(n))
            c.sc.frame_set(c.F(t))
            hd = (Vector(c.osso(ch, 'head', ponta=False)) + Vector(c.osso(ch, 'head'))) / 2
            fr = ch.root.matrix_world.to_quaternion() @ Vector((0, -1, 0))
            return (hd + fr * (d0 + (d1 - d0) * u) + Vector(off), hd + Vector((0, 0, sobe)),
                    lente0 + (lente1 - lente0) * u, roll0 + (roll1 - roll0) * u)

        c.especial(n, fn)

    def face_sai(self, n, d0=2.2, d1=1.9, lente=55, lado=-0.35, alto=0.1, roll=0.0, mira=-0.03):
        """Close no rosto do Saitama, de frente-lado."""
        fr = self.sai.root.matrix_world.to_quaternion() @ Vector((0, -1, 0))
        HC = self.HC
        d = (fr + Vector((0, -0.55 if lado else 0, 0))).normalized()
        self.c.plano_cam(n, HC + d * d0 + Vector((0, 0, alto)), HC + Vector((0, 0, mira)), lente,
                         HC + d * d1 + Vector((0, 0, alto * 0.8)), None, None, roll, roll)

    # ------------------------------------------------------------ efeitos
    def aura(self, ch, forma, t0=0.0, t1=None, forca=None, seed=4):
        t1 = self.DUR if t1 is None else t1
        fora, dentro, larg, alto, alpha = AURAS[forma]
        a = FX.Aura(self.c, f'aura_{forma}_{len(self.auras)}', fora, dentro, larg=larg, alto=alto, seed=seed,
                    alpha=alpha)
        a.tremular(t0, t1)
        self.auras.append((a, ch, t0, t1, forca))
        return a

    def clarao(self, t, forma, tre=12, dura=0.8):
        self.fx['clarao'] = (t, CLARAO[forma])
        self.fx['tremores'].append((t, tre, dura))

    def impacto(self, t, ponto, tre=11):
        self.fx['impact'] = (t, tuple(ponto))
        self.fx['tremores'].append((t, tre, 0.45))
        self.fx['zoom'].append((t, 1.05))

    # ------------------------------------------------------------ fechamento
    def _auras(self):
        c = self.c
        for a, ch, t0, t1, forca in self.auras:
            for f in sorted({1, max(1, c.F(t0) - 1)}):
                if t0 > 0:
                    a.piv.scale = (0.001,) * 3
                    a.piv.keyframe_insert('scale', frame=f)
            a.seguir(ch, t0, t1 - 1 / 30 if t1 < self.DUR - 1e-3 else t1, forca=forca)
            if t1 < self.DUR - 1e-3:
                a.apagar(t1)

    def _encosta(self):
        from mathutils.bvhtree import BVHTree
        c = self.c

        def arvore(o):
            e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
            me = e.to_mesh()
            v = [e.matrix_world @ q.co for q in me.vertices]
            t = BVHTree.FromPolygons(v, [list(pg.vertices) for pg in me.polygons])
            e.to_mesh_clear()
            return t

        def pecas(ch):
            return [o for o in ch.root.children_recursive if o.type == 'MESH' and not o.hide_render
                    and max(o.matrix_world.to_scale()) > 0.05 and 'outline' not in o.name]

        res = {}
        for f in range(1, c.N + 1, 3):
            t = (f - 1) / 30
            c.sc.frame_set(f)
            vivos = [ch for ch, a, b in self.janelas.values() if a <= t < b]
            if not vivos:
                continue
            alvo = [(o.name, arvore(o)) for o in pecas(self.sai)]
            for ch in vivos:
                for o in pecas(ch):
                    tg = arvore(o)
                    for nome, ts in alvo:
                        if tg.overlap(ts):
                            res.setdefault((o.name, nome), []).append(round(t, 2))
        for k, v in sorted(res.items(), key=lambda kv: -len(kv[1]))[:14]:
            print('[encosta]', k[0], '->', k[1], v[:5], len(v))
        print('[encosta] pares:', len(res))

    def fechar(self, ignorar=(), voa=(), extra=None, pontos=None, atores_planos=None):
        c = self.c
        for ch, _a, _b in self.janelas.values():
            for t_ in (0.0, c.DUR):
                for lado, s in (('L', 1), ('R', -1)):
                    if not _tem_chave(ch, f'pole_arm.{lado}', c.F(t_)):
                        ch.an.loc(f'pole_arm.{lado}', t_, (s * 0.85, 0.15, 0))
            R.suavizar(ch.rig)
        self._auras()
        if self.modo == 'encosta':
            self._encosta()
            return
        olho = {n: [ch for ch, a, b in self.janelas.values() if a < c.T(n, 1) - 0.02 and b > c.T(n) + 0.02]
                for n in range(1, len(c.PL) + 1)}
        olho.update(atores_planos or {})
        meio = [v[0] for v in self.janelas.values()]
        pts = {'goku': lambda: c.osso(_vivo(self, meio), 'chest', ponta=False), 'saitama': lambda: list(self.HC)}
        pts.update(pontos or {})
        c.fechar(self.modo, pontos=pts,
                 extra={'janela_sec08': [self.w0, self.w1], 'hits': self.hits, 'fx': self.fx, **(extra or {})},
                 olho_planos=olho,
                 ignorar=('surge_do_nada',) + tuple(ignorar) + tuple(('flutua', n_) for n_ in voa))


def boquinha(ch, linha, base='flat'):
    """Saitama fala sem sorrir: a boca só vira um 'o' pequeno (a boca 'talk' padrão parece risada)."""
    for ta, tb in D.mouth_segments(linha):
        C.set_mouth(ch, 'o', D.F(ta))
        C.set_mouth(ch, base, max(D.F(ta) + 1, D.F(tb)))
    C.set_mouth(ch, base, D.F(linha['end'] + 0.02))


def _vivo(b, lista):
    t = (b.c.sc.frame_current - 1) / 30
    for ch, a, z in b.janelas.values():
        if a <= t < z:
            return ch
    return lista[0]


def _tem_chave(ch, osso, f):
    ad = ch.rig.animation_data
    if not ad or not ad.action:
        return False
    return any(abs(kp.co[0] - f) < 0.5 for fc in R._fcurves(ad.action)
               if fc.data_path == f'pose.bones["{osso}"].location' for kp in fc.keyframe_points)


def gotas(nome, pontos, t0, cor='#bfe6ff', cai=0.35, r=0.028, cada=0.35):
    """Gotas de suor que escorrem (ponto -> para baixo), uma de cada vez."""
    m = core.emission_material(f'{nome}_m', cor, 1.2)
    for i, p in enumerate(pontos):
        o = core.obj_from_mesh(f'{nome}_{i}', core.mesh_ellipsoid('gt', (r * 0.7, r * 0.7, r), 10, 8), m,
                               loc=tuple(p), shadow=False)
        t = t0 + i * cada
        D.vis(o, 0.0, False)
        D.vis(o, t, True)
        D.loc(o, t, tuple(p))
        D.loc(o, t + 0.5, (p[0], p[1], p[2] - cai))
        D.vis(o, t + 0.5, False)


def vapor(nome, centro, t0, t1, n=22, seed=3, cor='#f4f4f4'):
    """Fumacinha branca que sobe devagar (pele seca depois do raio)."""
    rnd = random.Random(seed)
    m = core.spirit_material(f'{nome}_m', cor, rim=cor, alpha=0.4, strength=1.1)
    for i in range(n):
        t = t0 + rnd.uniform(0.0, max(0.1, t1 - t0 - 1.2))
        p = Vector((centro[0] + rnd.uniform(-0.3, 0.3), centro[1] + rnd.uniform(0.0, 0.3),
                    centro[2] + rnd.uniform(0.28, 0.5)))
        o = core.obj_from_mesh(f'{nome}_{i}', core.mesh_ellipsoid('vp', (0.05, 0.05, 0.05), 10, 8), m, loc=tuple(p),
                               shadow=False)
        D.vis(o, 0.0, False)
        D.vis(o, t, True)
        D.loc(o, t, tuple(p))
        D.loc(o, t + 1.2, (p.x + rnd.uniform(-0.12, 0.12), p.y, p.z + 0.7))
        for tt, s in ((t, 0.3), (t + 0.45, 1.3), (t + 1.2, 0.05)):
            D.scl(o, tt, s)
        D.vis(o, t + 1.2, False)
