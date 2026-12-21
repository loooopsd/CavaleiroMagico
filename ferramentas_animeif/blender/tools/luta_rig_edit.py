"""luta_rig_edit.py: opção E do teste de luta (vídeo 03) = rig no Blender + EDIT EM PYTHON.

Mesma cena e mesmo roteiro de efeitos/câmera da montagem no After (ae_luta.py), feitos em Python com o visual do
luta_edit.py (fogo saturado, anéis com brilho, linhas de foco, impact frames) e o fundo do Vazio Infinito vindo de um
VÍDEO do Google Flow (galáxia), encaixado onde a máscara do Blender diz que a esfera do domínio aparece.

Entradas (pasta da luta):
  D/base_####.png      render do Blender (cena inteira, visual do canal)
  D/mask_####.png      máscara do Vazio (luta_rig.py modo 'mascara'): alfa = esfera do domínio, personagens recortados
  D/luta_dados.json    câmera e pontos 3D por quadro
  F/galaxia_flow.mp4   fundo de galáxia gerado no Flow
  ae/sfx.wav           trilha de SFX
Uso: python -I blender/tools/luta_rig_edit.py <pasta_luta> <saida.mp4>
"""
import json
import math
import os
import random
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motion_jjk as MJ  # noqa: E402

BASE, SAIDA = sys.argv[1], sys.argv[2]
DADOS = json.load(open(os.path.join(BASE, 'D', 'luta_dados.json')))
W, H, FPS = DADOS['w'], DADOS['h'], DADOS['fps']
FR = DADOS['frames']
N = len(FR)
TMP = os.path.join(BASE, 'F', 'quadros')
os.makedirs(TMP, exist_ok=True)


# ------------------------------------------------------------------ utilidades
def proj(fr, p):
    c = fr['cam']
    X, Y, Z, T = c[0], c[1], c[2], c[3]
    d = [p[i] - T[i] for i in range(3)]
    x = sum(d[i] * X[i] for i in range(3))
    y = sum(d[i] * Y[i] for i in range(3))
    z = sum(d[i] * Z[i] for i in range(3))
    if z > -0.02:
        return None
    k = fr['lens'] / 36.0 * W / (-z)
    return (W / 2 + k * x, H / 2 - k * y, k)


def curva(ts, vs, t):
    """Interpola chaves (t, v) com suavização entre elas (como o Bezier automático do After)."""
    if t <= ts[0]:
        return vs[0]
    for (t0, v0), (t1, v1) in zip(zip(ts, vs), zip(ts[1:], vs[1:])):
        if t <= t1:
            u = 0 if t1 == t0 else (t - t0) / (t1 - t0)
            u = u * u * (3 - 2 * u)
            return v0 + (v1 - v0) * u
    return vs[-1]


def rgba_sobre(base, top, a=1.0):
    al = np.clip(top[..., 3:] * a, 0, 1)
    return base * (1 - al) + top[..., :3] * al


def soma(base, top, a=1.0):
    return np.clip(base + top * a, 0, 1)


def ler(p, alfa=False):
    im = Image.open(p).convert('RGBA' if alfa else 'RGB')
    return np.asarray(im, np.float32) / 255.0


# ------------------------------------------------------------------ kit de edição (do luta_edit.py, aprovado no B)
def chama(raio, t, seed=1):
    raio = max(4, raio)
    s = int(raio * 3.2)
    m = np.zeros((s, s), np.float32)
    cv2.circle(m, (s // 2, s // 2 + int(raio * 0.15)), int(raio), 1.0, -1)
    out = MJ.vazio(s, s)
    base = cv2.GaussianBlur(m, (0, 0), raio * 0.35)
    sobe = np.linspace(1.35, 0.75, s, dtype=np.float32)[:, None]
    for k, (cor, lim, esc) in enumerate((((200, 30, 20), 0.18, 26), ((255, 120, 30), 0.34, 18), ((255, 220, 90), 0.56, 12),
                                         ((255, 250, 220), 0.78, 9))):
        e = max(3, int(esc * raio / 70))
        n = cv2.GaussianBlur(MJ._ruido(s, s, e, seed + k * 7, t * (4 + k * 2)), (0, 0), e * 0.2)
        f = base * (0.55 + 0.75 * n) * sobe
        out = MJ.pinta(out, cor, cv2.GaussianBlur(np.clip((f - lim) * 5, 0, 1), (0, 0), 1.0))
    return out


def cola_c(img, sp, cx, cy, a=1.0):
    lay = MJ.sobre(MJ.vazio(H, W), sp, int(cx - sp.shape[1] / 2), int(cy - sp.shape[0] / 2))
    return rgba_sobre(img, lay, a)


def linhas_foco(cx, cy, n=90, r0=380, seed=1, cor=(0, 0, 0), alpha=0.85):
    rnd = random.Random(seed)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    R = 1800
    for i in range(n):
        a = rnd.uniform(0, math.tau)
        w = rnd.uniform(0.004, 0.018)
        r1 = r0 * rnd.uniform(0.8, 1.5)
        p = [(cx + math.cos(a) * r1, cy + math.sin(a) * r1),
             (cx + math.cos(a - w) * R, cy + math.sin(a - w) * R), (cx + math.cos(a + w) * R, cy + math.sin(a + w) * R)]
        d.polygon(p, fill=cor + (int(255 * alpha),))
    return np.asarray(im, np.float32) / 255.0


def linhas_velocidade(y0, y1, seed, dx=0, n=40, cor=(255, 255, 255), alpha=0.8):
    rnd = random.Random(seed)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i in range(n):
        y = rnd.uniform(y0, y1)
        x = (rnd.uniform(-400, W) + dx) % (W + 400) - 200
        L = rnd.uniform(150, 500)
        d.line([(x, y), (x + L, y)], fill=cor + (int(255 * alpha * rnd.uniform(0.4, 1)),), width=rnd.choice((2, 3, 4)))
    return np.asarray(im, np.float32) / 255.0


def impact_frame(img, cx, cy, inverte=False, seed=1):
    g = cv2.cvtColor((img * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    g = cv2.GaussianBlur(g, (0, 0), 1.2)
    bw = (g > 150).astype(np.float32)
    if inverte:
        bw = 1 - bw
    out = np.repeat(bw[..., None], 3, axis=2)
    lf = linhas_foco(cx, cy, n=120, r0=180, seed=seed, cor=(255, 255, 255) if not inverte else (0, 0, 0), alpha=1.0)
    return rgba_sobre(out, lf)


def ondulacao(img, cx, cy, t, raio=260, amp=10.0):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    r = np.sqrt(dx * dx + dy * dy) + 1e-3
    falloff = np.clip(1 - r / raio, 0, 1) ** 1.5
    off = np.sin(r * 0.08 - t * 0.9) * amp * falloff
    return cv2.remap(img, xx + dx / r * off, yy + dy / r * off, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def bloom(img, limiar=0.82, raio=14, forca=0.9):
    """Brilho só do que é colorido e forte (fogo, anéis): pele e cabelo brancos não estouram."""
    sat = (img.max(axis=2) - img.min(axis=2))[..., None]
    br = np.clip((img - limiar * 0.75) / (1 - limiar * 0.75), 0, 1) * np.clip(sat * 2.2, 0, 1)
    return np.clip(img + cv2.GaussianBlur(br, (0, 0), raio) * forca, 0, 1)


def aberracao(img, px):
    if px < 1:
        return img
    out = img.copy()
    out[..., 0] = np.roll(img[..., 0], int(px), axis=1)
    out[..., 2] = np.roll(img[..., 2], -int(px), axis=1)
    return out


def borrao_h(img, px):
    if px < 2:
        return img
    k = np.full((1, int(px)), 1.0 / int(px), np.float32)
    return cv2.filter2D(img, -1, k)


def borrao_radial(img, cx, cy, amt):
    if amt < 2:
        return img
    acc = img.copy()
    n = 6
    for i in range(1, n + 1):
        z = 1 + amt / 400.0 * i / n
        M = cv2.getRotationMatrix2D((cx, cy), 0, z)
        acc += cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    return acc / (n + 1)


def camera(img, zoom, ang, shake):
    M = cv2.getRotationMatrix2D((W / 2, H / 2), ang, zoom)
    M[0, 2] += shake[0]
    M[1, 2] += shake[1]
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


TXT_DOM = MJ.texto('DOMAIN EXPANSION', 150, brilho=(70, 180, 245), contorno=13)
TXT_VOID = MJ.texto('UNLIMITED VOID', 120, cor=(235, 248, 255), brilho=(70, 180, 245), contorno=11)


def texto_em(img, txt, cx, cy, larg, a=1.0, sh=(0, 0)):
    esc = larg / txt.shape[1]
    t = cv2.resize(txt, (max(1, int(txt.shape[1] * esc)), max(1, int(txt.shape[0] * esc))), interpolation=cv2.INTER_AREA)
    lay = MJ.sobre(MJ.vazio(H, W), t, int(cx - t.shape[1] / 2 + sh[0]), int(cy - t.shape[0] / 2 + sh[1]))
    return rgba_sobre(img, lay, a)


# ------------------------------------------------------------------ galáxia do Flow (vídeo) + rastros do Vazio
cap = cv2.VideoCapture(os.path.join(BASE, 'F', 'galaxia_flow.mp4'))
GAL = []
while True:
    ok, fr = cap.read()
    if not ok:
        break
    GAL.append(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
cap.release()
print('[edit] galáxia:', len(GAL), 'quadros')


def galaxia(t, fr):
    """Quadro da galáxia (24 fps -> 30 fps), com leve paralaxe seguindo o giro da câmera e rastros de informação."""
    g = GAL[min(len(GAL) - 1, int(max(0.0, t - 2.72) * 24) % len(GAL))].astype(np.float32) / 255.0
    g = cv2.resize(g, (W, H))
    fwd = [-fr['cam'][2][i] for i in range(3)]
    yaw = math.atan2(fwd[1], fwd[0])
    pitch = math.asin(max(-1, min(1, fwd[2])))
    dx, dy = (yaw * 260) % W, pitch * 220
    z = 1.25 + 0.03 * max(0, t - 3.1)
    M = cv2.getRotationMatrix2D((W / 2, H / 2), (t - 2.7) * 2.5, z)
    M[0, 2] += math.sin(yaw) * 120
    M[1, 2] += dy
    g = cv2.warpAffine(g, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    g = np.clip((g - 0.03) * 1.25, 0, 1)                      # mais contraste e azul saturado
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rnd = random.Random(7)
    f = t * FPS
    for i in range(60):                                         # excesso de informação puxado para o centro
        a = rnd.uniform(0, math.tau)
        v = rnd.uniform(0.6, 1.4)
        u = ((f * 0.025 * v) + rnd.random()) % 1.0
        r1 = 1100 * (1 - u)
        r0 = r1 - rnd.uniform(60, 200) * (1 - u)
        c = (200, 235, 255) if i % 3 else (120, 190, 255)
        d.line([(W / 2 + math.cos(a) * r1, H / 2 + math.sin(a) * r1), (W / 2 + math.cos(a) * r0, H / 2 + math.sin(a) * r0)],
               fill=c + (int(200 * min(1, u * 2)),), width=2)
    return rgba_sobre(g, np.asarray(lay, np.float32) / 255.0)


# ------------------------------------------------------------------ dados da cena (mesmos tempos da montagem no After)
fogo = [proj(fr, fr['fogo']) for fr in FR]
R_FOGO = 0.17
T_SOLTA, T_PARA, T_REVELA = 0.42, 0.95, 2.2
ANEIS = [0.95, 1.17, 1.39, 1.61, 1.83, 2.02]
CAM_T = [0, 0.40, 0.42, 0.50, 0.93, 0.95, 0.99, 1.08, 1.4, 2.18, 2.2, 2.3, 2.58, 2.6, 2.66, 2.7, 2.72, 2.76, 2.82, 3.06,
         3.08, 3.2, 4.0, 4.99]
CAM_S = [106, 108, 114, 106, 106, 128, 112, 116, 110, 112, 124, 108, 108, 118, 106, 106, 132, 104, 112, 118, 108, 106, 109, 116]
CAM_R = [-3, -1, -7, 2, 0, 3, -2, 0, 0, 0, -4, 0, 0, 6, -1, 0, -5, 2, 0, 0, -3, 0, 0, 0]
TRE_T = [0, 0.4, 0.42, 0.55, 0.95, 0.98, 1.3, 2.2, 2.4, 2.72, 2.75, 3.1, 3.3, 4.99]
TRE_V = [2, 3, 14, 5, 3, 30, 4, 22, 5, 36, 30, 20, 5, 5]
ABE_T = [0, 0.42, 0.5, 0.95, 0.97, 1.2, 2.2, 2.25, 2.6, 2.72, 2.8, 3.1, 3.3, 3.8, 4.3, 4.99]
ABE_V = [0, 4, 1, 1, 12, 2, 10, 6, 2, 14, 8, 6, 3, 6, 3, 5]
DIR_T = [0, 0.44, 0.47, 0.7, 0.93, 0.95, 2.19, 2.2, 2.23, 2.59, 2.6, 2.63, 3.07, 3.08, 3.11]
DIR_V = [0, 0, 26, 38, 12, 0, 0, 30, 0, 0, 40, 0, 0, 30, 0]
RAD_T = [0, 2.19, 2.2, 2.27, 2.59, 2.6, 2.66, 2.71, 2.72, 2.9, 3.08, 3.09, 3.2, 4.99]
RAD_V = [0, 0, 70, 0, 0, 55, 0, 0, 80, 35, 60, 60, 0, 0]
FLASH_T = [0, 0.4, 0.42, 0.5, 2.18, 2.2, 2.27, 2.95, 3.06, 3.09, 3.24]
FLASH_V = [0, 0, 0.7, 0, 0, 0.85, 0, 0, 1.0, 1.0, 0]
brasas = []
rnd_b = random.Random(11)


def quadro(i):
    fr = FR[i]
    t = fr['t']
    img = ler(os.path.join(BASE, 'D', f'base_{i + 1:04d}.png'))
    m = ler(os.path.join(BASE, 'D', f'mask_{i + 1:04d}.png'), alfa=True)[..., 3:]
    if m.max() > 0.01:                                          # Vazio: galáxia do Flow no lugar da esfera
        gal = galaxia(t, fr)
        borda = np.clip(cv2.GaussianBlur(m, (0, 0), 9)[..., None] if m.ndim == 2 else cv2.GaussianBlur(m, (0, 0), 9), 0, 1)
        borda = borda.reshape(H, W, 1)
        aro = np.clip((borda - m) * 3.0, 0, 1) * (1.0 if t < 3.1 else 0.0)
        img = img * (1 - m) + gal * m
        img = soma(img, aro * np.array([0.5, 0.85, 1.0], np.float32))
    p = fogo[i]
    k_fogo = 0.0
    if p and 0.08 <= t < T_REVELA:
        k_fogo = 1.0 if t >= T_SOLTA else 0.25 + 0.75 * ((t - 0.08) / 0.34) ** 1.5
    # Infinito: o espaço dobra em volta do fogo parado
    if p and T_PARA <= t < T_REVELA:
        img = ondulacao(img, p[0], p[1], i, raio=max(120, 0.6 * p[2]), amp=8 + 10 * max(0, 1 - (t - T_PARA) / 0.25))
    # rastro + linhas de velocidade no voo
    if p and T_SOLTA <= t < T_PARA:
        img = rgba_sobre(img, linhas_velocidade(p[1] - 140, p[1] + 140, i, dx=i * 70, n=24, cor=(255, 200, 120)), 0.8)
        for gh in range(1, 5):
            j = i - gh * 2
            if j >= 0 and fogo[j]:
                pj = fogo[j]
                img = cola_c(img, chama(R_FOGO * pj[2] * (1 - gh * 0.15), i - gh, seed=gh + 1), pj[0], pj[1],
                             0.55 - gh * 0.12)
    # brasas (partículas que sobem)
    if p and 0.1 <= t < T_REVELA:
        nb = 2 if t < T_SOLTA else (6 if t < T_PARA else 2)
        for _ in range(nb):
            brasas.append([p[0] + rnd_b.uniform(-0.6, 0.6) * R_FOGO * p[2], p[1] + rnd_b.uniform(-0.5, 0.5) * R_FOGO * p[2],
                           rnd_b.uniform(-2, 2), rnd_b.uniform(-6, -2), 1.0, rnd_b.uniform(2, 5)])
    lay = np.zeros((H, W, 3), np.float32)
    for b in brasas:
        b[0] += b[2]
        b[1] += b[3]
        b[4] -= 0.045
        if b[4] > 0:
            cv2.circle(lay, (int(b[0]), int(b[1])), int(b[5]), (1.0 * b[4], 0.6 * b[4], 0.15 * b[4]), -1)
    brasas[:] = [b for b in brasas if b[4] > 0]
    img = soma(img, cv2.GaussianBlur(lay, (0, 0), 1.5) * 1.4)
    if p and k_fogo > 0:
        img = cola_c(img, chama(R_FOGO * p[2] * k_fogo, i), p[0], p[1])
    # anéis do Infinito (em perspectiva, no plano do fogo)
    for t0 in ANEIS:
        if t0 <= t < t0 + 0.55:
            c = [fr['fogo'][0] - 0.12, fr['fogo'][1], fr['fogo'][2]]
            pc, py, pz = proj(fr, c), proj(fr, [c[0], c[1] + 0.3, c[2]]), proj(fr, [c[0], c[1], c[2] + 0.3])
            if pc and py and pz:
                u = (t - t0) / 0.55
                gr = 0.3 + 1.25 * (1 - (1 - u) ** 2)
                ax = (int(math.hypot(py[0] - pc[0], py[1] - pc[1]) * gr), int(math.hypot(pz[0] - pc[0], pz[1] - pc[1]) * gr))
                ang = math.degrees(math.atan2(pz[1] - pc[1], pz[0] - pc[0])) + 90
                ring = np.zeros((H, W, 3), np.float32)
                cv2.ellipse(ring, (int(pc[0]), int(pc[1])), (max(1, ax[0]), max(1, ax[1])), ang, 0, 360,
                            (0.47, 0.84, 1.0), max(2, int(7 * (1 - u))), cv2.LINE_AA)
                a = (1 - u) ** 1.3
                img = soma(img, (cv2.GaussianBlur(ring, (0, 0), 7) * 1.6 + ring) * a)
    # Seis Olhos: risco de luz azul nos olhos na revelação
    if T_REVELA <= t < 2.6:
        po = proj(fr, fr['olhos_gojo'])
        if po:
            gl = np.zeros((H, W, 3), np.float32)
            cv2.ellipse(gl, (int(po[0]), int(po[1] - 228)), (int(po[2] * 0.16), int(po[2] * 0.02)), 0, 0, 360,
                        (0.5, 0.88, 1.0), -1)
            img = soma(img, cv2.GaussianBlur(gl, (0, 0), 12) * (0.9 * (0.5 + 0.5 * max(0, 1 - (t - 2.2) / 0.25))))
    img = bloom(img, 0.8, 16, 0.7 if t < 3.0 else 0.45)
    # Expansão de Domínio: linhas de foco, texto batendo
    cv_ = proj(fr, [fr['centro_vazio'][0] + 0.2, 0, 1.25]) or (W / 2, H / 2, 1)
    foco = (fogo[i][0], fogo[i][1]) if (t < 2 and fogo[i]) else (cv_[0], cv_[1])
    if 0.95 <= t < 1.12 or 2.72 <= t < 2.95:
        img = rgba_sobre(img, linhas_foco(foco[0], foco[1], n=110, r0=260, seed=i // 2, cor=(0, 0, 0), alpha=0.85))
    img = borrao_radial(img, foco[0], foco[1], curva(RAD_T, RAD_V, t))
    img = borrao_h(img, curva(DIR_T, DIR_V, t))
    if 2.72 <= t < 3.12:
        larg = 0.62 * W * curva([2.72, 2.78, 2.82, 3.1], [2.6, 0.94, 1.0, 1.06], t)
        a = curva([2.72, 2.74, 3.04, 3.1], [0, 1, 1, 0], t)
        amp = curva([2.72, 3.1], [18, 4], t)
        r = random.Random(i)
        img = texto_em(img, TXT_DOM, W / 2, H * 0.2, larg, a, (r.uniform(-amp, amp), r.uniform(-amp, amp)))
    if 3.3 <= t < 4.85:
        a = curva([3.3, 3.55, 4.6, 4.85], [0, 1, 1, 0], t)
        img = texto_em(img, TXT_VOID, W / 2, H * 0.13, 0.5 * W * curva([3.3, 4.85], [0.92, 1.04], t), a)
    # impact frames (2 tons + negativo)
    if i in (29, 30, 82, 83):
        img = impact_frame(img, foco[0], foco[1], inverte=i in (30, 83), seed=i)
    img = soma(img, np.ones_like(img), curva(FLASH_T, FLASH_V, t))
    if 2.7 <= t < 2.9:
        img = soma(img, np.full_like(img, 1.0) * np.array([0.55, 0.85, 1.0], np.float32), curva([2.7, 2.72, 2.8, 2.9], [0, 0.6, 0.2, 0], t))
    # câmera viva por cima (zoom-soco, chicote, tremor) + borrões + aberração
    amp = curva(TRE_T, TRE_V, t)
    r = random.Random(i * 7 + 3)
    img = camera(img, curva(CAM_T, CAM_S, t) / 100.0, curva(CAM_T, CAM_R, t), (r.uniform(-amp, amp), r.uniform(-amp, amp)))
    img = aberracao(img, curva(ABE_T, ABE_V, t))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)          # vinheta
    v = np.clip(1 - 0.45 * (((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2) ** 1.2, 0.45, 1)
    return np.clip(img * v[..., None], 0, 1)


for i in range(N):
    q = quadro(i)
    Image.fromarray((q * 255).astype(np.uint8)).save(os.path.join(TMP, f'e_{i + 1:04d}.png'))
    if i % 30 == 0:
        print('[edit] quadro', i)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(TMP, 'e_%04d.png'),
                '-i', os.path.join(BASE, 'ae', 'sfx.wav'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16',
                '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-t', '5',
                SAIDA], check=True)
print('[luta_rig_edit] OK', SAIDA)
