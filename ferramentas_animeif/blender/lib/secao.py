"""secao.py: motor das SEÇÕES NORMAIS (narração) do vídeo 03 em diante (19/11/2026), em cima de acao.Cena.

Nasce cumprindo as métricas (regra 19/11: montar já pensando no olho_design/olho/ouvido, medir depois só confere):
- planos de 1,5–3,5 s (média ≤ 3 s, D: plano médio ≤ 4 s); ninguém fica parado: TODO ator tem mocap da biblioteca
  o tempo todo (os buracos são preenchidos com Idle/Idle_Talking; nada de T-pose); câmera SEMPRE andando
  (push-in 10–18 % + arco lateral) e nunca reta (roll leve);
- boca pelas palavras reais da timeline (fala), piscadas naturais (2,5–4,5 s), sobrancelha na emoção da fala;
- janelas das [AÇÃO] (producao/v03_acoes.json) ficam fora do render: a edit põe a luta aprovada ali.

Uso (blender/secoes/secXX.py):
    S = Secao('sec03', TL_PATH, pct)
    A = S.ator(RJ.rigado(...))                                      # elenco
    S.corpo(A, t0, t1, 'q:Idle_FoldArms_Loop')                      # mocap (repete o clipe se a faixa for maior)
    S.fala(A, 'gk01'); S.emocao(A, t0, t1, brow='angry', olho='half')
    S.plano(t0, t1, 'rosto', ch=A, lado=1)  | 'medio' | 'dois' (a, b) | 'geral' (pos0, alvo0, pos1, alvo1) | 'orbita'
    S.fechar(MODO)
"""
import os
import re
import json
import math
import random
import bpy
from mathutils import Vector
from . import acao as AC, rig as R, mocap as M, director as D

ROOT = AC.ROOT
DUR_CLIPE = {}           # duração (s) de cada clipe carregado


def _norm(s):
    return re.sub(r'\W', '', s.lower())


class Secao(AC.Cena):
    def __init__(self, sec, tl_path, pct=100, samples=24, janela=None, parte='', video='v04'):
        self.sec = sec
        self.janela, self.parte = janela, parte          # seção em 2 cenários: cada script renderiza só a sua janela
        self.TL = json.load(open(tl_path, encoding='utf-8'))
        self.LN = {l['id']: l for l in self.TL['linhas']}
        self.END = self.TL['fim']
        super().__init__(sec, [(0.0, self.END)], pct=pct, samples=samples)
        self.FAIXAS = {}
        self.SHOTS = []
        self.SEM_PISCAR = {}
        self.FALA = {}            # ator -> [(t0, t1)] em que está falando (gesto de fala no buraco)
        arq = os.path.join(ROOT, 'producao', f'{video}_acoes.json')     # 22/11: antes lia fixo o v03 (sec08 quebrava)
        mapa = json.load(open(arq)) if os.path.exists(arq) else {}
        self.ACOES = []
        pausas = {f['id']: f.get('pausa_antes', 0.0)
                  for f in json.load(open(os.path.join(ROOT, 'producao', f'{sec}.json'), encoding='utf-8'))}
        for nome, lid, dur in mapa.get(sec, []):
            ln = self.LN[lid]
            t0 = ln['start'] - pausas[lid] + 0.15             # a ação ocupa a pausa antes da fala
            self.ACOES.append((nome, round(t0, 3), round(t0 + dur, 3)))
        self.EDIT = {'acoes': self.ACOES, 'contador': [], 'tremor': [], 'flash': [], 'impacto': [], 'zoom': [], 'texto': [],
                     'chuva': []}

    def ator(self, ch):
        ch = super().ator(ch)
        self.lugar(ch, 0.0, tuple(ch.root.location), math.degrees(ch.root.rotation_euler.z))   # chave inicial (nada 'vaza')
        return ch

    # ---------------------------------------------------------------- tempo pela fala
    def w(self, lid, needle, edge='t0', nth=0):
        k = _norm(needle)
        return [x[edge] for x in self.LN[lid]['palavras'] if _norm(x['w']) == k][nth]

    def ini(self, lid):
        return self.LN[lid]['start']

    def fim(self, lid):
        return self.LN[lid]['end']

    def acao(self, nome):
        return next((a, b) for n, a, b in self.ACOES if n == nome)

    # ---------------------------------------------------------------- corpo (biblioteca)
    def _dur(self, clip):
        if clip not in DUR_CLIPE:
            DUR_CLIPE[clip] = (len(self.clipe(clip)['rot']) - 1) / 30.0
        return DUR_CLIPE[clip]

    def corpo(self, ch, t0, t1, clip, ini=None, vel=1.0, espelho=False, loop=True):
        """Mocap da biblioteca em [t0, t1]; repete o clipe (loop) se a faixa for maior que ele."""
        d = max(0.2, self._dur(clip))
        if ini is None:
            ini = random.Random(hash((ch.name, clip, round(t0, 2)))).uniform(0, d * 0.6) if loop else 0.0
        fx = self.FAIXAS.setdefault(ch.name, [])
        t = t0
        s = ini
        while t < t1 - 1e-3:
            seg = (d - s) / vel if loop else (t1 - t)
            b = min(t1, t + max(0.3, seg))
            fx.append((t, b, self.clipe(clip), s, vel, espelho))
            t, s = b, 0.0
            if not loop:
                break

    def _completa(self, ch, padrao):
        """Buracos sem mocap: Idle (ou gesto de fala quando ele fala)."""
        fx = sorted(self.FAIXAS.get(ch.name, []), key=lambda f: f[0])
        livres, t = [], 0.0
        for a, b, *_ in fx:
            if a - t > 0.25:
                livres.append((t, a))
            t = max(t, b)
        if self.END - t > 0.05:
            livres.append((t, self.END))
        if self.janela:                                   # só preenche dentro das janelas desta parte (render mais rápido)
            livres = [(max(a, j0 - 0.3), min(b, j1 + 0.3)) for a, b in livres for j0, j1 in self._janelas()
                      if min(b, j1 + 0.3) > max(a, j0 - 0.3)]
        for a, b in livres:
            falas = [(x, y) for x, y in self.FALA.get(ch.name, []) if x < b and y > a]
            cur = a
            for x, y in falas:
                x, y = max(a, x - 0.2), min(b, y + 0.3)
                if x - cur > 0.25:
                    self.corpo(ch, cur, x, padrao)
                self.corpo(ch, x, y, 'q:Idle_Talking_Loop')
                cur = y
            if b - cur > 0.05:
                self.corpo(ch, cur, b, padrao)

    # ---------------------------------------------------------------- rosto
    def _pecas(self, ch, grupos, key):
        return [o for k, o in ch.morph.items() if k.split('_')[0] in grupos and o.data.shape_keys
                and key in o.data.shape_keys.key_blocks]

    def fala(self, ch, lid, abre=0.75, chave='grin'):
        m = ch.morph.get('mouth')
        ln = self.LN[lid]
        self.FALA.setdefault(ch.name, []).append((ln['start'], ln['end']))
        if m is None or not m.data.shape_keys or chave not in m.data.shape_keys.key_blocks:
            return
        for x in ln['palavras']:
            t0, t1 = x['t0'], x['t1']
            R.shape(m, chave, t0 - 0.03, 0.0)
            R.shape(m, chave, t0 + 0.06, abre)
            R.shape(m, chave, (t0 + t1) / 2 + 0.04, abre * 0.35)
        R.shape(m, chave, ln['end'] + 0.05, 0.0)

    def boca(self, ch, key, seq):
        m = ch.morph.get('mouth')
        if m is not None and m.data.shape_keys and key in m.data.shape_keys.key_blocks:
            for t, v in seq:
                R.shape(m, key, t, v)

    def emocao(self, ch, t0, t1, brow=None, olho=None, v=1.0, rampa=0.15):
        for grupos, key in ((('brow',), brow), (('eye', 'iris', 'pup', 'hi', 'eyeM', 'irisM', 'pupM', 'hiM'), olho)):
            if not key:
                continue
            if key == 'blink':
                self.SEM_PISCAR.setdefault(ch.name, []).append((t0 - rampa - 0.2, t1 + rampa + 0.2))
            for o in self._pecas(ch, grupos, key):
                for t, val in ((t0 - rampa, 0.0), (t0, v), (t1, v), (t1 + rampa, 0.0)):
                    R.shape(o, key, t, val)

    def piscar(self, ch, seed=1):
        rnd = random.Random(hash(ch.name) + seed)
        pecas = self._pecas(ch, ('eye', 'iris', 'pup', 'hi', 'eyeM', 'irisM', 'pupM', 'hiM'), 'blink')
        t = rnd.uniform(0.6, 2.0)
        while t < self.END - 0.3:
            if any(a <= t <= b for a, b in self.SEM_PISCAR.get(ch.name, [])):
                t += 0.5
                continue
            for o in pecas:
                for dt, val in ((-0.06, 0.0), (0.0, 1.0), (0.07, 0.0)):
                    R.shape(o, 'blink', t + dt, val)
            t += rnd.uniform(2.5, 4.5)

    # ---------------------------------------------------------------- câmera por plano
    def plano(self, t0, t1, tipo, **kw):
        self.SHOTS.append((t0, t1, tipo, kw))

    @staticmethod
    def frente(ch):
        f = ch.root.rotation_euler.z
        return Vector((math.sin(f), -math.cos(f), 0.0))

    def cabeca(self, ch, t):
        bpy.context.scene.frame_set(self.F(t))
        a, b = Vector(self.osso(ch, 'head', False)), Vector(self.osso(ch, 'head', True))
        return a.lerp(b, 0.5)                                 # centro da cabeça-bola (o rosto)

    def peito(self, ch, t):
        bpy.context.scene.frame_set(self.F(t))
        return Vector(self.osso(ch, 'chest', False))

    def _resolve(self, t0, t1, tipo, kw):
        tm = (t0 + t1) / 2
        rnd = random.Random(int(t0 * 100))
        roll = kw.get('roll', rnd.choice((-1, 1)) * rnd.uniform(2.0, 4.5))
        push = kw.get('push', 0.14)
        if tipo in ('rosto', 'medio'):
            ch = kw['ch']
            H = self.cabeca(ch, tm) if tipo == 'rosto' else (self.cabeca(ch, tm) + self.peito(ch, tm)) / 2
            fr = self.frente(ch)
            ang = math.radians(kw.get('ang', 24) * kw.get('lado', 1))
            d = Vector((fr.x * math.cos(ang) - fr.y * math.sin(ang), fr.x * math.sin(ang) + fr.y * math.cos(ang), 0))
            dist = kw.get('dist', 1.85 if tipo == 'rosto' else 2.9)
            alt = kw.get('alt', 0.06 if tipo == 'rosto' else 0.25)
            lente = kw.get('lente', 35 if tipo == 'rosto' else 30)
            p0 = H + d * dist + Vector((0, 0, alt))
            p1 = H + d * dist * (1 - push) + Vector((0, 0, alt - 0.03))
            alvo = H + Vector((0, 0, kw.get('alvo_z', 0.0 if tipo == 'rosto' else -0.15)))
            lat = Vector((-d.y, d.x, 0)) * kw.get('arco', 0.12) * dist
            return (p0 - lat, alvo, lente, roll), (p1 + lat, alvo, lente, roll * 0.6)
        if tipo == 'dois':
            a, b = kw['a'], kw['b']
            Pa, Pb = self.cabeca(a, tm), self.cabeca(b, tm)
            meio = (Pa + Pb) / 2 + Vector((0, 0, kw.get('alvo_z', -0.15)))
            ab = (Pb - Pa)
            ab.z = 0
            n = Vector((-ab.y, ab.x, 0)).normalized() * kw.get('lado', 1)
            dist = kw.get('dist', max(2.4, ab.length * 1.25))
            p0 = meio + n * dist + Vector((0, 0, kw.get('alt', 0.3))) - ab.normalized() * 0.25 * dist * 0.4
            p1 = meio + n * dist * (1 - push) + Vector((0, 0, kw.get('alt', 0.3))) + ab.normalized() * 0.25 * dist * 0.4
            return (p0, meio, kw.get('lente', 30), roll), (p1, meio, kw.get('lente', 30), roll * 0.6)
        if tipo == 'ombro':
            a, b = kw['a'], kw['b']                 # por cima do ombro de a, olhando o rosto de b
            Pa, Pb = self.cabeca(a, tm), self.cabeca(b, tm)
            ab = Pb - Pa
            ab.z = 0
            ab.normalize()
            lado = Vector((-ab.y, ab.x, 0)) * kw.get('lado', 1)
            p0 = Pa - ab * 0.9 + lado * 0.45 + Vector((0, 0, 0.12))
            p1 = Pa - ab * 0.7 + lado * 0.5 + Vector((0, 0, 0.1))
            return (p0, Pb + Vector((0, 0, -0.1)), kw.get('lente', 40), roll), (p1, Pb + Vector((0, 0, -0.1)), kw.get('lente', 40), roll)
        if tipo == 'geral':
            p1 = kw.get('pos1', kw['pos0'])
            return ((Vector(kw['pos0']), Vector(kw['alvo0']), kw.get('lente', 26), roll),
                    (Vector(p1), Vector(kw.get('alvo1', kw['alvo0'])), kw.get('lente1', kw.get('lente', 26)), roll * 0.5))
        raise ValueError(tipo)

    def _cameras(self):
        self.SHOTS.sort(key=lambda s: s[0])
        acoes = [(a, b) for _, a, b in self.ACOES]
        pl = []
        for t0, t1, tipo, kw in self.SHOTS:
            if tipo == 'orbita':
                c, r, a0, a1, z = Vector(kw['centro']), kw['r'], math.radians(kw['a0']), math.radians(kw['a1']), kw.get('z', 1.4)
                lente = kw.get('lente', 28)

                def fn(t, c=c, r=r, a0=a0, a1=a1, z=z, t0=t0, t1=t1, lente=lente):
                    u = (t - t0) / max(1e-3, t1 - t0)
                    e = u * u * (3 - 2 * u)
                    a = a0 + (a1 - a0) * e
                    return c + Vector((r * math.cos(a), r * math.sin(a), z)), c, lente, 3 * math.sin(math.pi * e)
                pl.append((t0, t1, fn))
                continue
            (p0, al0, l0, r0), (p1, al1, l1, r1) = self._resolve(t0, t1, tipo, kw)
            dmin = kw.get('dmin', 1.35 if tipo == 'rosto' else 0.9)   # nunca dentro da cabeça (revisão 19/11)
            for q, al in ((p0, al0), (p1, al1)):
                d = q - al
                if d.length < dmin:
                    q += d.normalized() * (dmin - d.length)
            ease = kw.get('ease', 'io')
            if kw.get('arranque'):                   # zoom lento e suave que de repente dá um ARRANQUE (feedback sec01)
                tq = t0 + (t1 - t0) * kw['arranque']
                pm = p0.lerp(p1, 0.35)
                self.cam(t0, p0, al0, l0, r0, True, 'l')
                self.cam(tq, pm, al0, l0, r0, False, 'o')
                self.cam(t1 - 1e-4, p1 + (al1 - p1) * 0.12, al1, l1 * 1.12, r1, False, 'o')
            else:
                self.cam(t0, p0, al0, l0, r0, True, ease)
                self.cam(t1 - 1e-4, p1, al1, l1, r1, False, ease)
            pl.append((t0, t1, None))
        # planos (para o olho e o PL): cada shot; janelas de ação ficam como planos próprios
        PL = sorted([(a, b) for a, b, _ in pl] + acoes)
        self.PL = PL
        for i, (a, b, fn) in enumerate(pl):
            if fn:
                n = PL.index((a, b)) + 1
                self.esp[n] = fn

    def _janelas(self):
        if not self.janela:
            return [(0.0, 1e9)]
        return self.janela if isinstance(self.janela[0], (list, tuple)) else [self.janela]

    def _na_janela(self, a, b):
        m = (a + b) / 2
        return any(j0 <= m < j1 for j0, j1 in self._janelas())

    # ---------------------------------------------------------------- fechar
    def fechar(self, modo, padrao='q:Idle_Loop', pontos=None, extra=None, ignorar=(), passo=2):
        for ch in self.atores:
            if not hasattr(ch, 'folga_tronco'):
                ch.folga_tronco = 0.16                  # chibi: tronco largo (olho: cotovelo no corpo)
            ab = getattr(ch, 'polo', 0.38)              # cotovelos abertos pelo polo (lição da AÇÃO 8)
            py = getattr(ch, 'polo_y', 0.1)             # polo_y < 0 leva o polo para o LADO (mãos à frente: cotovelo fora)
            ch.an.loc('pole_arm.L', 0.0, (ab, py, 0), AC.SW)
            ch.an.loc('pole_arm.R', 0.0, (-ab, py, 0), AC.SW)
            for _t, _l, _v in getattr(ch, 'polos', []):     # 22/11: polo que muda no tempo [(t, 'L'|'R', (x, y, z))]
                ch.an.loc(f'pole_arm.{_l}', _t, _v, AC.SW)
            self._completa(ch, getattr(ch, 'padrao', padrao))
            fx = sorted(self.FAIXAS.get(ch.name, []), key=lambda f: f[0])
            if fx:
                M.aplicar(ch, fx, partes=getattr(ch, 'partes', ('tronco', 'cabeca', 'quadril', 'bracos', 'pernas')),
                          transicao=0.12, passo=passo)
            self.piscar(ch)
            R.suavizar(ch.rig)
        self._pe_no_chao()
        for fn in getattr(self, 'POS_MOCAP', []):        # ganchos depois do mocap (ex.: objeto preso à luva quadro a quadro)
            fn()
        self._cameras()
        self.EDIT['planos'] = [list(x) for x in self.PL if self._na_janela(*x)]
        if os.environ.get('VERTICAL') != '1':          # shorts não podem sobrescrever o edit.json do longo
            json.dump(self.EDIT, open(os.path.join(self.out, f'edit{self.parte}.json'), 'w'), indent=1)
        json.dump({'fps': self.FPS, 'fb_frames': [0, 0]},
                  open(os.path.join(ROOT, 'audio', self.sec, 'post.json'), 'w'))
        if modo == 'render':                          # pula as janelas das ações (a edit põe a luta aprovada)
            fora = []
            t = 0.0
            for _, a, b in sorted(self.ACOES, key=lambda x: x[1]):
                fora.append((t, a))
                t = b
            fora.append((t, self.END))
            if self.janela:
                fora = [(max(a, j0), min(b, j1)) for a, b in fora for j0, j1 in self._janelas() if min(b, j1) > max(a, j0)]
            self._faixas_render = [(self.F(a), min(self.N, self.F(b) - 1)) for a, b in fora if b - a > 0.02]
        so_acao = {i + 1: [] for i, (a, b) in enumerate(self.PL)
                   if any(abs(a - x) < 1e-6 for _, x, _ in self.ACOES) or not self._na_janela(a, b)}
        return super().fechar('dados' if modo == 'render' else modo, pontos=pontos, extra=extra, ignorar=ignorar,
                              olho_planos=so_acao)

    def _pe_no_chao(self, step=2, tol=0.008):
        """Feedback v1 (pés entrando no chão/sofá): depois do mocap, quadro a quadro, se a sola (cauda do osso do pé)
        fica abaixo do chão do ator (altura da raiz), sobe o rig o necessário (delta_location z, somado aos trajetos).
        Pula quem está deitado (sem 'pernas' nas partes) e quadros fora das janelas."""
        atores = [c for c in self.atores if 'pernas' in getattr(c, 'partes', ('pernas',))]
        if not atores:
            return
        sc = bpy.context.scene
        fr = [f for f in range(1, self.N + 1, step) if self._na_janela((f - 1) / self.FPS, f / self.FPS)]
        dz = {c.name: [] for c in atores}
        # 22/11 (sec04b: 'pé em praca'): o chão de verdade não é só z da raiz; terra da praça (domo de 5 cm), trilha,
        # arena, degraus. Raio de cima para baixo nesses objetos, debaixo de cada pé.
        nomes = ('praca', 'trilha', 'arena', 'degrau', 'chao', 'clareira', 'calcada', 'rua') + tuple(getattr(self, 'CHAO', ()))
        chaos = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.split('.')[0].startswith(nomes)
                 and not o.parent]

        def terreno(x, y, z0):
            h = z0
            for o in chaos:
                inv = o.matrix_world.inverted()
                ok, loc, _, _ = o.ray_cast(inv @ Vector((x, y, z0 + 0.6)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized(),
                                           distance=2.0)
                if ok:
                    hz = (o.matrix_world @ loc).z
                    if hz <= z0 + 0.35:
                        h = max(h, hz)
            return h
        for f in fr:
            sc.frame_set(f)
            for c in atores:
                W, pb = c.rig.matrix_world, c.rig.pose.bones
                if abs(c.root.matrix_world.to_euler().x) > 0.3:          # deitado por rotação da raiz
                    dz[c.name].append(0.0)
                    continue
                z0 = c.root.matrix_world.translation.z
                need = 0.0
                for s in ('L', 'R'):
                    p = W @ pb[f'foot.{s}'].tail
                    need = max(need, terreno(p.x, p.y, z0) - p.z)
                dz[c.name].append(max(0.0, need - tol))
        n = 0
        for c in atores:
            v = dz[c.name]
            if max(v, default=0) < 0.004:
                continue
            for k, f in enumerate(fr):                        # suaviza (máx. da vizinhança) para não tremer
                z = max(v[max(0, k - 2):k + 3])
                c.rig.delta_location = (0, 0, z)
                c.rig.keyframe_insert('delta_location', index=2, frame=f)
            n += 1
            print(f'[pe_no_chao] {c.name}: subiu até {max(v) * 100:.1f} cm')
        print('[pe_no_chao] atores corrigidos', n)

    def render(self):
        sc = self.sc
        out = self.out
        if os.environ.get('VERTICAL') == '1':          # shorts 9:16: renders/<sec>_v, só os quadros pedidos
            out = os.path.normpath(self.out) + '_v'
            os.makedirs(out, exist_ok=True)
        # 23/11: trava em código (vale também dentro de scripts, que o hook não vê): render 100% com sev3 no olho que
        # acabou de rodar neste mesmo fechar() (corpo + câmera) não sai. Passe livre: PORTAO_IGNORAR=1 com o OK do usuário.
        rel = os.path.join(self.out, 'olho_rig.txt')
        if (sc.render.resolution_percentage >= 100 and not os.environ.get('RENDER_OUT')
                and os.environ.get('PORTAO_IGNORAR') != '1' and os.path.exists(rel)):
            sev3 = [l.strip() for l in open(rel, encoding='utf-8') if l.startswith('sev3')]
            pedidos = [tuple(int(v) for v in r.split('-')) for r in os.environ.get('RENDER_FRAMES', '').split(',') if r]
            if pedidos:      # 24/11: short vertical só renderiza alguns quadros: só barra o sev3 que cai DENTRO deles
                def _fr(m):
                    mm, ss = m.split(':')
                    return round((int(mm) * 60 + float(ss)) * self.FPS) + 1
                def _dentro(l):
                    t = re.search(r'(\d+:\d+\.\d+)\s*[–-]\s*(\d+:\d+\.\d+)', l)
                    if not t:
                        return True
                    a, b = _fr(t.group(1)), _fr(t.group(2))
                    return any(a <= y and b >= x for x, y in pedidos)
                sev3 = [l for l in sev3 if _dentro(l)]
            if sev3:
                print(f'[{self.sec}] RENDER 100% BLOQUEADO: {len(sev3)} sev3 no olho:\n  ' + '\n  '.join(sev3[:15]))
                raise SystemExit(3)
        if os.environ.get('RENDER_OUT'):               # 23/11: prévia de trecho em pasta própria (não pisa nos quadros 100%)
            out = os.environ['RENDER_OUT']
            os.makedirs(out, exist_ok=True)
        sc.frame_step = int(os.environ.get('RENDER_PASSO', '1'))
        sc.render.filepath = os.path.join(out, 'f_')
        pedidos = [tuple(int(v) for v in r.split('-')) for r in os.environ.get('RENDER_FRAMES', '').split(',') if r]
        for a, b in self._faixas_render:
            for x, y in (pedidos or [(a, b)]):
                a2, b2 = max(a, x), min(b, y)
                if a2 > b2:
                    continue
                sc.frame_start, sc.frame_end = a2, b2
                bpy.ops.render.render(animation=True)
        print(f'[{self.sec}] render OK', self._faixas_render)


def na_mao(S, obj, ch, t0, t1, lado='R', off=(0.0, 0.0, 0.0)):
    """Prende obj à luva do personagem QUADRO A QUADRO (assado depois do mocap): o parent no osso falhava no
    yuji_sukuna (feedback v1: dedo flutuando). Registra o gancho; roda dentro do fechar()."""
    def fn():
        sc = bpy.context.scene
        luva = [o for o in bpy.data.objects if o.parent == ch.rig and o.parent_bone == f'hand.{lado}' and not o.hide_render]
        if not luva:
            print('[na_mao] sem luva', ch.name)
            return
        obj.parent = None
        for f in range(S.F(t0), S.F(t1) + 1):
            sc.frame_set(f)
            obj.location = luva[0].matrix_world.translation + Vector(off)
            obj.keyframe_insert('location', frame=f)
    S.POS_MOCAP = getattr(S, 'POS_MOCAP', []) + [fn]
    S.na_maos = getattr(S, 'na_maos', []) + [(obj, ch)]          # olho do rig: objeto na mão = obstáculo (22/11)


def nas_duas_maos(S, obj, ch, t0, t1, off=(0.0, 0.0, 0.0)):
    """Objeto carregado com as DUAS mãos (tigela, caixa): fica no meio das duas luvas, quadro a quadro, + off no
    espaço do personagem (off.y negativo = mais à frente). Entra no olho do rig como obstáculo (dono incluído)."""
    def fn():
        sc = bpy.context.scene
        luvas = [[o for o in bpy.data.objects if o.parent == ch.rig and o.parent_bone == f'hand.{s}' and not o.hide_render]
                 for s in ('L', 'R')]
        if not all(luvas):
            print('[nas_duas_maos] sem luva', ch.name)
            return
        obj.parent = None
        for f in range(S.F(t0), S.F(t1) + 1):
            sc.frame_set(f)
            m = (luvas[0][0].matrix_world.translation + luvas[1][0].matrix_world.translation) / 2
            obj.location = m + ch.root.matrix_world.to_quaternion() @ Vector(off)
            obj.rotation_euler = ch.root.matrix_world.to_euler()
            obj.keyframe_insert('location', frame=f)
            obj.keyframe_insert('rotation_euler', frame=f)
    S.POS_MOCAP = getattr(S, 'POS_MOCAP', []) + [fn]
    S.na_maos = getattr(S, 'na_maos', []) + [(obj, ch)]


def vis(objs, t, on):
    D.vis(objs, t, on)
