"""curvas.py: curvas de movimento para as edits em Python (motion, letreiros, figurinhas, zooms) — 20/11/2026.

Reescrita em Python da família de curvas do anime.js (github.com/juliangarnier/anime, MIT): as mesmas fórmulas
clássicas (quad, cubic, quart, quint, sine, expo, circ, back, elastic, bounce) em in/out/inOut/outIn, a mola com
física (massa, rigidez, amortecimento, velocidade), cubic-bezier, steps e o stagger (atraso em cascata).

Uso nas edits (blender/tools/*_edit.py, motion_*.py):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import curvas as K
    k = K.anima(t, t0=1.2, dur=0.25, de=0.0, para=1.0, curva='outBack(2.2)')   # pop do letreiro
    s = K.POP(u)                                # predefinição do canal, u em 0..1
    atraso = K.stagger(i, n=5, cada=0.04, de='centro')   # figurinhas entrando do meio para fora
    v = K.chaves(t, [(0.0, 1.0), (0.12, 1.35, 'outQuad'), (0.30, 1.0, 'outElastic(1, .4)')])   # vários tempos

Todas as curvas recebem u em 0..1 (fora disso é preso) e devolvem ~0..1; back/elastic/mola PASSAM de 1 de propósito
(é o "overshoot" que dá vida). Regra do canal: entrada com pop/overshoot, saída seca (outExpo/inQuad), nunca linear.
"""
import math
import re

__all__ = ['curva', 'anima', 'chaves', 'stagger', 'mola', 'cubic_bezier', 'steps', 'NOMES',
           'POP', 'ENTRADA', 'SAIDA', 'CHICOTE', 'QUIQUE', 'IMPACTO', 'MOLA', 'SUAVE']


def _c(u):
    return 0.0 if u <= 0 else 1.0 if u >= 1 else float(u)


# ------------------------------------------------------------------ bases "in" (anime.js: easeIn das funções)
def _poly(p):
    return lambda u: u ** p


def _sine(u):
    return 1 - math.cos(u * math.pi / 2)


def _expo(u):
    return 0.0 if u == 0 else 2 ** (10 * u - 10)


def _circ(u):
    return 1 - math.sqrt(max(0.0, 1 - u * u))


def _back(s=1.70158):
    return lambda u: u * u * ((s + 1) * u - s)


def _elastic(amp=1.0, per=0.3):
    amp = max(1.0, amp)
    s = per / (2 * math.pi) * math.asin(1 / amp)

    def f(u):
        if u in (0.0, 1.0):
            return u
        return -amp * 2 ** (10 * (u - 1)) * math.sin((u - 1 - s) * (2 * math.pi) / per)
    return f


def _bounce_out(u):
    n, d = 7.5625, 2.75
    if u < 1 / d:
        return n * u * u
    if u < 2 / d:
        u -= 1.5 / d
        return n * u * u + 0.75
    if u < 2.5 / d:
        u -= 2.25 / d
        return n * u * u + 0.9375
    u -= 2.625 / d
    return n * u * u + 0.984375


def _bounce(u):
    return 1 - _bounce_out(1 - u)


_BASES = {
    'linear': lambda *a: (lambda u: u),
    'quad': lambda *a: _poly(2), 'cubic': lambda *a: _poly(3), 'quart': lambda *a: _poly(4),
    'quint': lambda *a: _poly(5), 'sine': lambda *a: _sine, 'expo': lambda *a: _expo, 'circ': lambda *a: _circ,
    'back': lambda *a: _back(*a), 'elastic': lambda *a: _elastic(*a), 'bounce': lambda *a: _bounce,
    'in': lambda *a: _poly(a[0] if a else 1.68),            # anime.js v4: 'in(p)' = potência p
}


def _modo(base, modo):
    if modo == 'in':
        return base
    if modo == 'out':
        return lambda u: 1 - base(1 - u)
    if modo == 'inOut':
        return lambda u: base(2 * u) / 2 if u < 0.5 else 1 - base(2 - 2 * u) / 2
    if modo == 'outIn':
        return lambda u: (1 - base(1 - 2 * u)) / 2 if u < 0.5 else (base(2 * u - 1) + 1) / 2
    raise ValueError(modo)


_CACHE = {}


def curva(nome):
    """'outBack', 'outBack(2.2)', 'inOutQuart', 'outElastic(1, .4)', 'mola(1,180,12)', 'bezier(.2,.8,.2,1)',
    'steps(4)', 'linear' ou uma função -> função u(0..1) -> valor."""
    if callable(nome):
        return nome
    if nome in _CACHE:
        return _CACHE[nome]
    m = re.fullmatch(r'\s*([A-Za-z]+)\s*(?:\(([^)]*)\))?\s*', nome)
    if not m:
        raise ValueError(f'curva desconhecida: {nome}')
    nm, args = m.group(1), [float(x) for x in (m.group(2) or '').split(',') if x.strip()]
    if nm in ('mola', 'spring'):
        f = mola(*args)
    elif nm in ('bezier', 'cubicBezier'):
        f = cubic_bezier(*args)
    elif nm == 'steps':
        f = steps(int(args[0]) if args else 4)
    elif nm == 'linear':
        f = lambda u: u                                       # noqa: E731
    else:
        mm = re.fullmatch(r'(inOut|outIn|in|out)([A-Z]\w*)?', nm)
        if not mm:
            raise ValueError(f'curva desconhecida: {nome}')
        modo, base = mm.group(1), (mm.group(2) or '').lower()
        if not base:                                          # 'out(3)' = potência 3
            base = 'in'
        if base not in _BASES:
            raise ValueError(f'curva desconhecida: {nome}')
        f = _modo(_BASES[base](*args), modo)
    g = lambda u, f=f: f(_c(u))                                # noqa: E731
    _CACHE[nome] = g
    return g


NOMES = [f'{m}{b}' for m in ('in', 'out', 'inOut', 'outIn')
         for b in ('Quad', 'Cubic', 'Quart', 'Quint', 'Sine', 'Expo', 'Circ', 'Back', 'Elastic', 'Bounce')]


# ------------------------------------------------------------------ mola (anime.js spring: oscilador amortecido)
def mola(massa=1.0, rigidez=100.0, amortecimento=10.0, velocidade=0.0):
    """Mola física normalizada: vai de 0 a 1 e assenta. A função recebe u = 0..1 da DURAÇÃO DE ASSENTAMENTO
    (f.duracao, em segundos, é quanto a mola leva para parar: use como 'dur' em anima()).
    Mais rigidez = mais rápida; menos amortecimento = mais quiques."""
    w0 = math.sqrt(rigidez / massa)
    zeta = amortecimento / (2 * math.sqrt(rigidez * massa))
    wd = w0 * math.sqrt(1 - zeta * zeta) if zeta < 1 else 0.0
    b = (zeta * w0 - velocidade) / wd if zeta < 1 else -velocidade + w0

    def x(t):
        if zeta < 1:
            p = math.exp(-zeta * w0 * t) * (math.cos(wd * t) + b * math.sin(wd * t))
        else:
            p = (1 + b * t) * math.exp(-t * w0)
        return 1 - p

    dur, t, dt, quieto = 0.0, 0.0, 1 / 120, 0          # assenta: 0,1 s seguido dentro de 0,1 %
    while t < 10:
        t += dt
        if abs(1 - x(t)) < 1e-3:
            quieto += 1
            if quieto >= 12:
                dur = t - 11 * dt
                break
        else:
            quieto = 0
    dur = dur or 10.0
    f = lambda u: 1.0 if u >= 1 else x(_c(u) * dur)              # noqa: E731
    f.duracao = round(dur, 3)
    return f


# ------------------------------------------------------------------ cubic-bezier (CSS / anime.js)
def cubic_bezier(x1, y1, x2, y2):
    def bx(s):
        return 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s * s * x2 + s ** 3

    def by(s):
        return 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s * s * y2 + s ** 3

    def f(u):
        lo, hi = 0.0, 1.0
        for _ in range(30):                                  # bissecção: x(s) é monotônica com 0<=x1,x2<=1
            mid = (lo + hi) / 2
            if bx(mid) < u:
                lo = mid
            else:
                hi = mid
        return by((lo + hi) / 2)
    return f


def steps(n=4, pular_inicio=False):
    """Degraus (animação "em quadros", tipo cartaz piscando de propósito — use com moderação: regra do pisca)."""
    return lambda u: min(1.0, (math.floor(u * n) + (1 if pular_inicio else 0)) / n)


# ------------------------------------------------------------------ uso
def anima(t, t0, dur, de=0.0, para=1.0, curva_='outCubic', **kw):
    """Valor no tempo t de uma animação que começa em t0 e dura dur, de 'de' até 'para'. Aceita curva=... também."""
    c = curva(kw.get('curva', curva_))
    u = (t - t0) / dur if dur > 0 else 1.0
    return de + (para - de) * c(u)


def chaves(t, pontos):
    """Várias chaves: [(t, valor), (t, valor, 'curva até aqui'), ...] (tempos crescentes). Antes/depois = segura."""
    if t <= pontos[0][0]:
        return pontos[0][1]
    for a, b in zip(pontos, pontos[1:]):
        if t <= b[0]:
            c = curva(b[2] if len(b) > 2 else 'inOutQuad')
            return a[1] + (b[1] - a[1]) * c((t - a[0]) / max(1e-9, b[0] - a[0]))
    return pontos[-1][1]


def stagger(i, n, cada=0.05, de='inicio', inicio=0.0, curva_=None, grade=None):
    """Atraso do item i de n (anime.js stagger). de: 'inicio' | 'fim' | 'centro' | índice. grade=(cols, linhas) faz a
    cascata em 2D (distância até o ponto 'de'). curva_ espalha os atrasos de forma não linear (ex.: 'inQuad')."""
    if grade:
        cols, linhas = grade
        x, y = i % cols, i // cols
        if de == 'centro':
            ox, oy = (cols - 1) / 2, (linhas - 1) / 2
        elif de == 'fim':
            ox, oy = cols - 1, linhas - 1
        elif isinstance(de, int):
            ox, oy = de % cols, de // cols
        else:
            ox, oy = 0, 0
        d = math.hypot(x - ox, y - oy)
        dmax = max(math.hypot(cx - ox, cy - oy) for cx in (0, cols - 1) for cy in (0, linhas - 1))
    else:
        o = {'inicio': 0, 'fim': n - 1, 'centro': (n - 1) / 2}.get(de, de)
        d = abs(i - o)
        dmax = max(abs(0 - o), abs(n - 1 - o))
    if curva_ and dmax > 0:
        d = curva(curva_)(d / dmax) * dmax
    return inicio + d * cada


# ------------------------------------------------------------------ predefinições do canal (u = 0..1)
POP = curva('outBack(2.2)')            # letreiro/figurinha entrando (aprovado: "pop + clarão")
ENTRADA = curva('outExpo')             # algo chegando rápido e freando (whip, slide)
SAIDA = curva('inQuad')                # saída seca, sem chamar atenção
CHICOTE = curva('inOutQuart')          # troca de painéis / whip pan
QUIQUE = curva('outBounce')            # objeto caindo e quicando no chão
IMPACTO = curva('outElastic(1, .35)')  # zoom/tremor de impacto que vibra e assenta
MOLA = mola(1, 180, 12)                # balanço vivo de PNG pendurado / cartaz (MOLA.duracao segundos)
SUAVE = curva('inOutSine')             # câmera respirando, zoom lento de plano


if __name__ == '__main__':                                   # autoteste: pontas, overshoot e mola
    for nm in NOMES + ['linear', 'steps(4)', 'bezier(.2,.8,.2,1)', 'mola(1,180,12)', 'out(3)']:
        f = curva(nm)
        a, b = f(0.0), f(1.0)
        pico = max(f(k / 200) for k in range(201))
        assert abs(a) < 1e-6 and abs(b - 1) < 1e-3, (nm, a, b)
        if nm in ('outBack', 'outElastic', 'inOutBack', 'mola(1,180,12)'):
            assert pico > 1.0, (nm, pico)
    assert abs(stagger(2, 5, 0.1, 'centro')) < 1e-9 and abs(stagger(0, 5, 0.1, 'centro') - 0.2) < 1e-9
    assert abs(chaves(0.12, [(0, 1), (0.12, 1.35, 'outQuad'), (0.3, 1)]) - 1.35) < 1e-9
    print('curvas ok:', len(NOMES), 'clássicas + mola/bezier/steps; MOLA assenta em', MOLA.duracao, 's;',
          'POP pico', round(max(POP(k / 100) for k in range(101)), 3))
