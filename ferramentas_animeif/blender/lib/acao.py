"""acao.py: motor das CENAS DE AÇÃO (etapa 3.5 da FORMULA_MESTRE, desde 18/11/2026).
Extraído da AÇÃO 8 do vídeo 03 (blender/secoes/acao8.py): rig + Mixamo + poses à mão + câmera com cortes secos +
planos só de edit (fundo transparente) + dados 3D por quadro para a edit + olho do rig.

Uso numa cena (blender/secoes/<video>_acaoN.py):
    from lib import acao as A
    c = A.Cena('v03_acao5', PLANOS, pct=PCT)      # PLANOS = [(t0, t1), ...] na ordem
    ... cenário, elenco (c.ator(ch)), poses (c.pose / c.lugar / c.trajeto / c.mocap / c.neutro) ...
    c.cam(t, pos, alvo, lente, roll=0, corte=False, ease='io'); c.especial(n, fn)   # fn(t)->(pos, alvo, lente, roll)
    c.so_edit(sem_cenario=[...], sem_personagens=[...])
    c.fechar(MODO, pontos={'mao_g': lambda: c.osso(G, 'hand.R')}, extra={...})
"""
import os
import json
import math
import random
import importlib
import bpy
from mathutils import Vector, Quaternion
from . import core, characters as C, director as D, rig as R, mocap as M

SW = 'CONSTANT'
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
MX = os.path.join(ROOT, 'blender', 'assets', 'mocap', 'mixamo')
_Q = os.path.join(ROOT, 'blender', 'assets', 'mocap', 'quaternius')
QUAT = [os.path.join(_Q, 'ual2', 'Universal Animation Library 2[Standard]', 'Unreal-Godot', 'UAL2_Standard.glb'),
        os.path.join(_Q, 'ual1', 'Universal Animation Library[Standard]', 'Unreal-Godot', 'UAL1_Standard.glb')]


def _ease(u, kind):
    if kind == 'i':
        return u ** 3
    if kind == 'o':
        return 1 - (1 - u) ** 3
    if kind == 'l':
        return u
    return u * u * u * (u * (6 * u - 15) + 10)


class Cena:
    def __init__(self, nome, planos, fps=30, samples=24, pct=100):
        self.nome, self.PL, self.FPS = nome, planos, fps
        self.DUR = planos[-1][1]
        self.N = int(round(self.DUR * fps))
        core.clear_scene()
        C._MAT_CACHE.clear()
        core._OUTLINE.clear()
        self.sc = core.setup_render(samples=samples, percent=pct)
        self.sc.frame_start, self.sc.frame_end = 1, self.N
        self.out = os.path.join(ROOT, 'renders', nome)
        os.makedirs(self.out, exist_ok=True)
        self.atores = []
        self.CAM = []
        self.esp = {}
        self.clipes = {}

    # ---------------------------------------------------------------- tempo
    def T(self, n, u=0.0):
        a, b = self.PL[n - 1]
        return a + (b - a) * u

    def F(self, t):
        return int(round(t * self.FPS)) + 1

    # ---------------------------------------------------------------- elenco e poses
    def ator(self, ch):
        ch.an = R.Anim(ch.rig)
        self.atores.append(ch)
        D.vis([ch.root] + list(ch.root.children_recursive), 0, True)
        return ch

    def lugar(self, ch, t, p, face):
        D.loc(ch.root, t, tuple(p), SW)
        D.rot(ch.root, t, (0, 0, face), SW)

    def trajeto(self, ch, t0, t1, p0, p1, face, alto=0.0, ease='l'):
        for f in range(self.F(t0), self.F(t1) + 1):
            u = _ease((f - self.F(t0)) / max(1, self.F(t1) - self.F(t0)), ease)
            ch.root.location = Vector(p0).lerp(Vector(p1), u) + Vector((0, 0, alto * math.sin(math.pi * u)))
            ch.root.keyframe_insert('location', frame=f)
            ch.root.rotation_euler = (0, 0, math.radians(face))
            ch.root.keyframe_insert('rotation_euler', frame=f)

    def pose(self, ch, t, d, interp=None):
        for b, v in d.items():
            ch.an.loc(b, t, v, interp)

    def rot(self, ch, b, seq, interp=None):
        for t, v in seq:
            ch.an.rot(b, t, v, interp)

    def loc(self, ch, b, seq, interp=None):
        for t, v in seq:
            ch.an.loc(b, t, v, interp)

    def neutro(self, ch, t, ossos=('pelvis', 'spine', 'chest', 'head')):
        for b in ossos:
            ch.an.rot(b, t, (0, 0, 0), SW)
        if 'pelvis' in ossos:
            ch.an.loc('pelvis', t, (0, 0, 0), SW)

    def clipe(self, nome):
        """'fast_run' = Mixamo (blender/assets/mocap/mixamo/<nome>.fbx); 'q:Sword_Dash' = Quaternius UAL 1/2 (CC0)."""
        if nome not in self.clipes:
            if nome.startswith('q:'):
                for g in QUAT:
                    M._importa(g)
                self.clipes[nome] = M.carregar(QUAT[0], nome, acao=nome[2:])
            else:
                self.clipes[nome] = M.carregar(os.path.join(MX, nome + '.fbx'), nome)
        return self.clipes[nome]

    def mocap(self, ch, faixas, partes=('tronco', 'cabeca', 'bracos', 'pernas'), transicao=0.05):
        fx = [(a, b, self.clipe(c) if isinstance(c, str) else c, *rest) for a, b, c, *rest in faixas]
        M.aplicar(ch, fx, partes=partes, transicao=transicao)

    @staticmethod
    def shape(o, key, seq):
        for t, v in seq:
            R.shape(o, key, t, v)

    def grupo(self, ch, grupos, key, seq, sk=False):
        pecas = ch.morph_sk if sk else ch.morph
        for k, o in pecas.items():
            if k.split('_')[0] in grupos:
                self.shape(o, key, seq)

    def assentar(self, ch, t0, t1, margem=0.02, passo=1, vel=0.02):
        """Encosta o corpo no chão quadro a quadro entre t0 e t1 (cair, deitar, morrer, sentar no chão): mede o
        vértice mais baixo da malha DEFORMADA (sem props na mão) e desce/sobe a raiz até ele ficar a `margem` do
        chão (raio para baixo). A correção é suavizada (mediana de 5 quadros e no máximo `vel` m por quadro, entrando
        do zero em t0) para não virar flicker. Desde 25/11 (Zabuza flutuando deitado no v05). Chamar DEPOIS de todo
        mocap/trajeto do personagem; t0 = quando ele já está no chão (antes de deitar)."""
        from . import olho_rig
        sc = self.sc
        malhas = [o for o in ch.root.children_recursive if o.type == 'MESH' and not o.hide_render
                  and o.parent_type != 'BONE']
        meus = set([ch.root] + list(ch.root.children_recursive))
        fs = list(range(self.F(t0), self.F(t1) + 1, passo))
        z0, dlt = [], []
        for f in fs:
            sc.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            baixo = None
            for o in malhas:
                ev = o.evaluated_get(dg)
                me = ev.to_mesh()
                M = ev.matrix_world
                vs = me.vertices
                for k in range(0, len(vs), 3):
                    w = M @ vs[k].co
                    if baixo is None or w.z < baixo.z:
                        baixo = w
                ev.to_mesh_clear()
            z0.append(ch.root.matrix_world.translation.z)
            folga = None if baixo is None else olho_rig._ate_o_chao(sc, baixo + Vector((0, 0, 0.3)), meus)
            d = 0.0 if folga is None else -(folga - 0.3 - margem)
            W = ch.rig.matrix_world                         # a sola (osso do pé) nunca entra no chão
            for lado in ('L', 'R'):
                pe = W @ ch.rig.pose.bones[f'foot.{lado}'].tail
                fp = olho_rig._ate_o_chao(sc, pe + Vector((0, 0, 0.3)), meus)
                if fp is not None:
                    d = max(d, -(fp - 0.3 - 0.04))
            dlt.append(d)
        med = [sorted(dlt[max(0, k - 2):k + 3])[len(dlt[max(0, k - 2):k + 3]) // 2] for k in range(len(dlt))]
        atual = 0.0
        for k, f in enumerate(fs):
            alvo = max(med[k], dlt[k]) if dlt[k] > med[k] else med[k]     # subir (sola entrando) sem esperar a mediana
            atual += max(-vel, min(vel * 3, alvo - atual))
            ch.root.location.z = z0[k] + atual
            ch.root.keyframe_insert('location', index=2, frame=f)

    def vivo(self, ch, t0, t1, amp=1.6):
        """Respiração/peso (ninguém congelado). 22/11 (flicker GRAVE da ponte): se o peito já tem chaves do mocap, SOMA
        uma onda contínua a cada chave existente (antes gravava chaves soltas a cada 0,5 s POR CIMA do mocap e a cabeça
        saltava 16–21 cm por 1 quadro e voltava). Sem mocap: chaves leves como antes."""
        fcs = [fc for fc in R._fcurves(ch.rig.animation_data.action) if fc.data_path == 'pose.bones["chest"].rotation_euler'
               ] if ch.rig.animation_data and ch.rig.animation_data.action else []
        f0, f1 = self.F(t0), self.F(t1)
        if any(f0 <= kp.co[0] <= f1 for fc in fcs for kp in fc.keyframe_points):
            for fc in fcs:
                if fc.array_index > 1:
                    continue
                for kp in fc.keyframe_points:
                    if f0 <= kp.co[0] <= f1:
                        t = (kp.co[0] - 1) / self.FPS
                        d = math.radians(amp * (math.sin(t * 3.4) if fc.array_index == 0 else 1.3 * math.sin(t * 1.8)))
                        kp.co[1] += d
                        kp.handle_left[1] += d
                        kp.handle_right[1] += d
                fc.update()
            return
        k = 0
        t = t0
        while t < t1:
            ch.an.rot('chest', t, (amp * math.sin(k * 1.7), 1.3 * amp * math.sin(k * 0.9), 0))
            t += 0.5
            k += 1

    # ---------------------------------------------------------------- câmera
    def cam(self, t, pos, alvo, lente, roll=0.0, corte=False, ease='io'):
        self.CAM.append((t, tuple(pos), tuple(alvo), lente, roll, corte, ease))

    def plano_cam(self, n, pos0, alvo0, lente0, pos1=None, alvo1=None, lente1=None, roll0=0.0, roll1=None, ease='io'):
        """Atalho: o plano n começa com corte em pos0 e anda até pos1 no fim."""
        self.cam(self.T(n), pos0, alvo0, lente0, roll0, True, ease)
        self.cam(self.T(n, 1) - 1e-4, pos1 or pos0, alvo1 or alvo0, lente1 or lente0,
                 roll0 if roll1 is None else roll1, False, ease)

    def especial(self, n, fn):
        self.esp[n] = fn

    def _cam_at(self, t):
        for n, fn in self.esp.items():
            if self.T(n) <= t < self.T(n, 1):
                return fn(t)
        C_ = sorted(self.CAM, key=lambda c: c[0])
        if not C_ and self.esp:  # só planos especiais (órbita): fora deles, prende no plano mais perto
            n = min(self.esp, key=lambda n: min(abs(t - self.T(n)), abs(t - self.T(n, 1))))
            return self.esp[n](min(max(t, self.T(n)), self.T(n, 1) - 1e-4))
        for a, b in zip(C_, C_[1:]):
            if a[0] <= t < b[0]:
                if b[5]:
                    return Vector(a[1]), Vector(a[2]), a[3], a[4]
                e = _ease((t - a[0]) / (b[0] - a[0]), a[6])
                lp = lambda p, q: Vector(p).lerp(Vector(q), e)  # noqa: E731
                return lp(a[1], b[1]), lp(a[2], b[2]), a[3] + (b[3] - a[3]) * e, a[4] + (b[4] - a[4]) * e
        z = C_[-1]
        return Vector(z[1]), Vector(z[2]), z[3], z[4]

    def _monta_camera(self, mao=1.0):
        cd = bpy.data.cameras.new('CAM')
        cd.clip_start, cd.clip_end = 0.03, 600
        cd.sensor_fit, cd.sensor_width = 'HORIZONTAL', 36
        if os.environ.get('VERTICAL') == '1' and not str(self.nome).startswith('short'):
            # 24/11: short reaproveitando seção do longo = recorte 9:16 do CENTRO do quadro 16:9 (mesma altura de
            # imagem do longo). Cena própria de short (shortNN.py) é montada já para o 9:16 e fica como está.
            cd.sensor_fit, cd.sensor_height = 'VERTICAL', 36 * 9 / 16
        cam = bpy.data.objects.new('CAM', cd)
        core.link(cam)
        self.sc.camera = cam
        cam.rotation_mode = 'QUATERNION'
        hh = random.Random(21)
        ph = [hh.uniform(0, 6.28) for _ in range(6)]
        for f in range(1, self.N + 1):
            t = (f - 1) / self.FPS
            p, la, lens, roll = self._cam_at(t)
            p = Vector(p) + mao * Vector((0.006 * math.sin(t * 1.3 + ph[0]), 0.006 * math.sin(t * 1.1 + ph[1]),
                                          0.005 * math.sin(t * 1.7 + ph[2])))
            q = (Vector(la) - p).normalized().to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(roll))
            cam.location, cam.rotation_quaternion, cd.lens = p, q, lens
            cam.keyframe_insert('location', frame=f)
            cam.keyframe_insert('rotation_quaternion', frame=f)
            cd.keyframe_insert('lens', frame=f)
        for fc in R._fcurves(cam.animation_data.action) + R._fcurves(cd.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
        self.camera, self.cd = cam, cd

    # ---------------------------------------------------------------- planos só de edit
    def so_edit(self, sem_cenario=(), sem_personagens=(), so_no=None):
        """sem_cenario: planos com o cenário escondido (a edit põe o fundo); sem_personagens: nem os personagens.
        so_no: {objeto: [planos em que aparece]} para peças que só existem em alguns planos."""
        so_no = so_no or {}
        nomes_ch = tuple(ch.name for ch in self.atores)
        cen = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVE', 'GPENCIL') and not o.name.startswith(nomes_ch)
               and not o.hide_render]                              # já escondidos (bonecos das bibliotecas) ficam escondidos
        for o in cen:
            atual = None
            for n in range(1, len(self.PL) + 1):
                v = (n not in sem_cenario) and (o not in so_no or n in so_no[o])
                if v != atual:
                    o.hide_render = not v
                    o.keyframe_insert('hide_render', frame=self.F(self.T(n)))
                    atual = v
        for n in sem_personagens:
            for ch in self.atores:
                D.vis([ch.root] + list(ch.root.children_recursive), self.T(n), False)
                D.vis([ch.root] + list(ch.root.children_recursive), self.T(n, 1), True)
        self.sc.render.film_transparent = True
        self.sc.render.image_settings.color_mode = 'RGBA'

    # ---------------------------------------------------------------- dados + olho + render
    def osso(self, ch, b, ponta=True):
        pb = ch.rig.pose.bones[b]
        return list(ch.rig.matrix_world @ (pb.tail if ponta else pb.head))

    def fechar(self, modo, pontos=None, extra=None, olho_planos=None, ignorar=(), mao_camera=1.0, teste_us=None):
        self._monta_camera(mao_camera)
        pontos = pontos or {}
        dados = {'fps': self.FPS, 'w': self.sc.render.resolution_x, 'h': self.sc.render.resolution_y,
                 'planos': self.PL, 'frames': [], **(extra or {})}
        for f in range(1, self.N + 1):
            self.sc.frame_set(f)
            fr = {'t': (f - 1) / self.FPS, 'cam': [list(self.camera.matrix_world.col[i][:3]) for i in range(4)],
                  'lens': self.cd.lens}
            for k, fn in pontos.items():
                fr[k] = list(fn())
            dados['frames'].append(fr)
        if os.environ.get('VERTICAL') != '1':  # render vertical (shorts) nunca sobrescreve os dados do longo
            json.dump(dados, open(os.path.join(self.out, 'dados.json'), 'w'))
        from . import olho_rig
        importlib.reload(olho_rig)
        achados = []
        olho_planos = olho_planos or {}
        cenario = olho_rig.obstaculos_padrao()      # 20/11: antes era [] e o cenário nunca era medido (v03: −14 pts)
        print(f'[{self.nome}] olho_rig: {len(cenario)} objetos de cenário medidos')
        for n in range(1, len(self.PL) + 1):
            quem = olho_planos.get(n, self.atores)
            chars = [olho_rig._Ch(ch.rig) for ch in quem]
            if chars:
                achados += [a for a in olho_rig.verificar(chars, cenario, self.F(self.T(n)), self.F(self.T(n, 1)) - 1, 1)
                            if (a[1], n) not in ignorar and a[1] not in ignorar]
        for prop, dono in getattr(self, 'armas', []):             # arma/prop atravessando outro personagem
            outros = [olho_rig._Ch(ch.rig) for ch in self.atores if ch is not dono]
            achados += olho_rig.armas([(prop, dono, outros)], 1, self.N, 1)
        todos = [olho_rig._Ch(ch.rig) for ch in self.atores]
        por_rig = {t.rig: t for t in todos}
        pares = [(o, por_rig[d.rig], todos) for o, d in getattr(self, 'na_maos', []) if d.rig in por_rig]
        if pares:                                                 # 22/11: objeto na mão = obstáculo, dono incluído
            achados += olho_rig.na_mao(pares, 1, self.N, 1)
        quadros = None
        if hasattr(self, '_na_janela'):
            quadros = {f for f in range(1, self.N + 1) if self._na_janela((f - 1) / self.FPS, f / self.FPS)}
        achados += olho_rig.saltos(todos, olho_rig.objetos_animados(), 1, self.N, quadros=quadros)   # 22/11: flicker
        cortes = [self.F(self.T(n)) for n in range(1, len(self.PL) + 1)]     # 23/11: câmera (dentro/tapada/nuca/surge)
        def _plano(f):                                          # 29/11: ignorar (categoria, plano) vale na câmera
            return max([n for n, cf in enumerate(cortes, 1) if cf <= f] or [1])
        achados += [a for a in olho_rig.camera(todos, cenario, 1, self.N, passo=3, cortes=cortes, quadros=quadros)
                    if a[1] not in ignorar and (a[1], _plano(a[4])) not in ignorar]
        n3 = olho_rig.relatorio(achados, os.path.join(self.out, 'olho_rig.txt'))
        print(f'[{self.nome}] olho_rig sev3 =', n3)
        if modo == 'teste':
            for n in range(1, len(self.PL) + 1):
                for u in (teste_us or {}).get(n, (0.5,)):
                    self.sc.frame_set(self.F(self.T(n, u)))
                    core.render_still(os.path.join(self.out, f'teste_p{n:02d}_{int(u * 100):02d}.png'))
        elif modo == 'render':
            fr = os.environ.get('RENDER_FRAMES')
            if fr:
                a, b = (int(x) for x in fr.split('-'))
                self.sc.frame_start, self.sc.frame_end = a, b
            self.sc.render.filepath = os.path.join(self.out, 'f_')
            bpy.ops.render.render(animation=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(self.out, f'{self.nome}_{modo}.blend'))
        print(f'[{self.nome}] OK', modo)
        return n3
