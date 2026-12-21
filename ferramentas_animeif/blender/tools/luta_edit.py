"""luta_edit.py: luta montada como EDIT (estilo After Effects) em Python, em cima de camadas do Blender.

Teste do vídeo 03 (ação 5): Jogo lança fogo -> o fogo para no Infinito -> o Gojo tira a venda -> DOMAIN EXPANSION ->
Jogo congelado no Vazio Infinito. 5 s, 30 fps, 1920x1080.

Kit de edição (reaproveitável em outras lutas): câmera 2D (zoom/pan/tremor), chicote com borrão, linhas de foco,
impact frame (2 tons invertido + linhas), aberração cromática, rastro de movimento, chama procedural, anéis/ondulação
do Infinito, fundo do Vazio Infinito, texto na fonte do anime (motion_jjk).

Uso: python -I blender/tools/luta_edit.py <pasta_camadas> <pasta_saida>
"""
import os
import sys
import math
import random
import subprocess
import numpy as np
import cv2
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motion_jjk as MJ  # noqa: E402

W, H, FPS, N = 1920, 1080, 30, 150
CAM, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
CHAO = 860                                          # linha do chão no fundo do parque


# ------------------------------------------------------------------ camadas
def carrega(nome, altura=None):
    im = np.asarray(Image.open(os.path.join(CAM, nome + '.png')).convert('RGBA'), np.float32) / 255.0
    ys, xs = np.where(im[..., 3] > 0.02)
    im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    if altura:
        s = altura / im.shape[0]
        im = cv2.resize(im, (max(1, int(im.shape[1] * s)), int(altura)), interpolation=cv2.INTER_AREA)
    return im


BG = cv2.resize(np.asarray(Image.open(os.path.join(CAM, 'bg_parque.png')).convert('RGB'), np.float32) / 255.0, (W, H),
                interpolation=cv2.INTER_AREA)
SP = {
    'gojo_venda': carrega('gojo_venda', 560), 'gojo_sinal': carrega('gojo_sinal', 560),
    'jogo_arma': carrega('jogo_arma', 430), 'jogo_lanca': carrega('jogo_lanca', 430),
    'jogo_choque': carrega('jogo_choque', 520), 'gojo_mao': carrega('gojo_mao', 980),
    'gojo_olhos_close': carrega('gojo_olhos_close', 1000), 'jogo_close': carrega('jogo_choque_close', 1150),
}
SP['gojo_venda'] = SP['gojo_venda'][:, ::-1].copy() if False else SP['gojo_venda']


def cola(base, sp, cx, base_y, s=1.0, a=1.0, flip=False):
    """Cola o sprite com os pés em (cx, base_y)."""
    if flip:
        sp = sp[:, ::-1]
    if s != 1.0:
        sp = cv2.resize(sp, (max(1, int(sp.shape[1] * s)), max(1, int(sp.shape[0] * s))), interpolation=cv2.INTER_LINEAR)
    h, w = sp.shape[:2]
    x, y = int(cx - w / 2), int(base_y - h)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return base
    t = sp[y0 - y:y1 - y, x0 - x:x1 - x]
    al = t[..., 3:] * a
    base[y0:y1, x0:x1] = base[y0:y1, x0:x1] * (1 - al) + t[..., :3] * al
    return base


def rgba_sobre(base, top, a=1.0):
    al = np.clip(top[..., 3:] * a, 0, 1)
    return base * (1 - al) + top[..., :3] * al


# ------------------------------------------------------------------ câmera e efeitos de edição
def camera(img, zoom=1.0, cx=W / 2, cy=H / 2, shake=(0, 0), ang=0.0):
    M = cv2.getRotationMatrix2D((cx, cy), ang, zoom)
    M[0, 2] += W / 2 - cx + shake[0]
    M[1, 2] += H / 2 - cy + shake[1]
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def borrao_h(img, px):
    if px < 2:
        return img
    k = np.zeros((1, int(px)), np.float32)
    k[:] = 1.0 / int(px)
    return cv2.filter2D(img, -1, k)


def tremor(f, ini, dur, amp, seed=1):
    t = f - ini
    if t < 0 or t > dur:
        return (0, 0)
    k = (1 - t / dur) ** 2
    r = random.Random(seed * 1000 + f)
    return (r.uniform(-1, 1) * amp * k, r.uniform(-1, 1) * amp * k)


def aberracao(img, px):
    if px < 1:
        return img
    out = img.copy()
    out[..., 0] = np.roll(img[..., 0], int(px), axis=1)
    out[..., 2] = np.roll(img[..., 2], -int(px), axis=1)
    return out


def linhas_foco(cx, cy, n=90, r0=380, seed=1, cor=(0, 0, 0), alpha=0.85):
    """Linhas de foco de mangá: cunhas finas apontando para o centro (camada RGBA)."""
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
        L = rnd.uniform(200, 700)
        d.line([(x, y), (x + L, y)], fill=cor + (int(255 * alpha * rnd.uniform(0.4, 1)),), width=rnd.choice((2, 3, 5)))
    return np.asarray(im, np.float32) / 255.0


def impact_frame(img, cx, cy, inverte=False, seed=1):
    """Quadro de impacto: imagem em 2 tons (preto/branco) + linhas de foco; 'inverte' alterna o negativo."""
    g = cv2.cvtColor((img * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    g = cv2.GaussianBlur(g, (0, 0), 1.2)
    bw = (g > 118).astype(np.float32)
    if inverte:
        bw = 1 - bw
    out = np.repeat(bw[..., None], 3, axis=2)
    lf = linhas_foco(cx, cy, n=120, r0=260, seed=seed, cor=(255, 255, 255) if not inverte else (0, 0, 0), alpha=1.0)
    out = rgba_sobre(out, lf)
    return out


def ondulacao(img, cx, cy, t, raio=260, amp=10.0):
    """Ondulação radial (o espaço 'dobrando' no Infinito)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    r = np.sqrt(dx * dx + dy * dy) + 1e-3
    falloff = np.clip(1 - r / raio, 0, 1) ** 1.5
    off = np.sin(r * 0.08 - t * 0.9) * amp * falloff
    return cv2.remap(img, xx + dx / r * off, yy + dy / r * off, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


# ------------------------------------------------------------------ fogo e Infinito
def chama(raio, t, seed=1):
    """Bola de fogo procedural (RGBA): núcleo amarelo, corpo laranja, borda vermelha e línguas que sobem."""
    s = int(raio * 3.2)
    m = np.zeros((s, s), np.float32)
    cv2.circle(m, (s // 2, s // 2 + int(raio * 0.15)), int(raio), 1.0, -1)
    out = MJ.vazio(s, s)
    base = cv2.GaussianBlur(m, (0, 0), raio * 0.35)
    sobe = np.linspace(1.35, 0.75, s, dtype=np.float32)[:, None]
    for k, (cor, lim, esc) in enumerate((((200, 30, 20), 0.18, 26), ((255, 120, 30), 0.34, 18), ((255, 220, 90), 0.56, 12),
                                         ((255, 250, 220), 0.78, 9))):
        n = cv2.GaussianBlur(MJ._ruido(s, s, esc, seed + k * 7, t * (4 + k * 2)), (0, 0), esc * 0.2)
        f = base * (0.55 + 0.75 * n) * sobe
        out = MJ.pinta(out, cor, cv2.GaussianBlur(np.clip((f - lim) * 5, 0, 1), (0, 0), 1.0))
    return out


def aneis(img, cx, cy, t, n=4, cor=(120, 215, 255)):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k in range(n):
        u = ((t / 22.0) + k / n) % 1.0
        r = 40 + u * 330
        a = int(255 * (1 - u) ** 1.3)
        d.ellipse([cx - r * 0.45, cy - r, cx + r * 0.45, cy + r], outline=cor + (a,), width=int(3 + 6 * (1 - u)))
    arr = np.asarray(lay, np.float32) / 255.0
    glow = cv2.GaussianBlur(arr, (0, 0), 6)
    img = rgba_sobre(img, glow, 0.8)
    return rgba_sobre(img, arr)


# ------------------------------------------------------------------ Vazio Infinito
def fundo_vazio(seed=5):
    rnd = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt((xx - W / 2) ** 2 + (yy - H / 2) ** 2) / (W * 0.6)
    img = np.zeros((H, W, 3), np.float32)
    c0, c1 = np.array([0.55, 0.85, 1.0]), np.array([0.01, 0.015, 0.06])
    k = np.clip(r, 0, 1)[..., None] ** 0.55
    img[:] = c0 * (1 - k) * 0.35 + c1 * k + c1
    for _ in range(1400):                                  # estrelas
        x, y = int(rnd.uniform(0, W)), int(rnd.uniform(0, H))
        b = rnd.uniform(0.4, 1.0)
        cv2.circle(img, (x, y), int(rnd.choice((1, 1, 1, 2))), (b, b, min(1, b + 0.1)), -1)
    anel = np.zeros((H, W), np.float32)                     # anel brilhante (o "olho" do vazio)
    cv2.ellipse(anel, (W // 2, H // 2), (420, 150), -12, 0, 360, 1.0, 10)
    anel = cv2.GaussianBlur(anel, (0, 0), 14) * 1.6
    img = np.clip(img + anel[..., None] * np.array([0.6, 0.85, 1.0]), 0, 1)
    return img


VAZIO = None


def vazio(f):
    """Fundo do vazio com rastros de informação puxados para o centro (animado)."""
    global VAZIO
    if VAZIO is None:
        VAZIO = fundo_vazio()
    img = VAZIO.copy()
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rnd = random.Random(7)
    for i in range(70):
        a = rnd.uniform(0, math.tau)
        v = rnd.uniform(0.6, 1.4)
        u = ((f * 0.025 * v) + rnd.random()) % 1.0
        r1 = 1300 * (1 - u)
        r0 = r1 - rnd.uniform(60, 220) * (1 - u)
        c = (200, 235, 255) if i % 3 else (120, 190, 255)
        d.line([(W / 2 + math.cos(a) * r1, H / 2 + math.sin(a) * r1), (W / 2 + math.cos(a) * r0, H / 2 + math.sin(a) * r0)],
               fill=c + (int(255 * min(1, u * 2)),), width=2)
    return rgba_sobre(img, np.asarray(lay, np.float32) / 255.0)


# ------------------------------------------------------------------ texto
TXT_DOM = MJ.texto('DOMAIN EXPANSION', 150, brilho=(70, 180, 245), contorno=13)
TXT_VOID = MJ.texto('UNLIMITED VOID', 120, cor=(235, 248, 255), brilho=(70, 180, 245), contorno=11)


def texto_em(img, txt, cx, cy, esc=1.0, a=1.0, sh=(0, 0)):
    t = MJ.transforma(txt, esc, 0) if esc != 1.0 else txt
    h, w = t.shape[:2]
    lay = MJ.vazio(H, W)
    lay = MJ.sobre(lay, t, int(cx - w / 2 + sh[0]), int(cy - h / 2 + sh[1]))
    return rgba_sobre(img, lay, a)


# ------------------------------------------------------------------ a luta
GX, JX = 520, 1440                                       # x do Gojo e do Jogo no fundo
FOGO_SAI, FOGO_PARA = 13, 27
FOGO_X0, FOGO_X1, FOGO_Y = JX - 190, GX + 210, 560


def ease_in(p):
    return p * p * p


def ease_out(p):
    return 1 - (1 - p) ** 3


def quadro(f):
    # ---------------- 0–54: no parque
    if f < 55:
        img = BG.copy()
        jogo = SP['jogo_arma'] if f < FOGO_SAI else SP['jogo_lanca']
        jit = random.Random(f).uniform(-3, 3) if f < FOGO_SAI else 0
        img = cola(img, SP['gojo_venda'], GX, CHAO, 1.0)
        img = cola(img, jogo, JX + jit, CHAO, 1.0)
        # fogo
        fx = None
        if f >= FOGO_SAI - 2:
            p = min(1.0, max(0.0, (f - FOGO_SAI) / (FOGO_PARA - FOGO_SAI)))
            fx = FOGO_X0 + (FOGO_X1 - FOGO_X0) * ease_in(p)
            if f >= FOGO_PARA:
                fx = FOGO_X1 + random.Random(f).uniform(-6, 6)
            raio = 70 if f >= FOGO_SAI else 30 + 20 * (f - FOGO_SAI + 2)
            fy = FOGO_Y + (random.Random(f + 3).uniform(-5, 5) if f >= FOGO_PARA else 0)
            if FOGO_SAI <= f < FOGO_PARA:                # rastro do fogo
                for g in range(4):
                    ch = chama(raio * (1 - g * 0.15), f - g, seed=g + 1)
                    lay = MJ.sobre(MJ.vazio(H, W), ch, int(fx + g * 70 - ch.shape[1] / 2), int(fy - ch.shape[0] / 2))
                    img = rgba_sobre(img, lay, 0.55 - g * 0.12)
                img = rgba_sobre(img, linhas_velocidade(FOGO_Y - 120, FOGO_Y + 120, f, dx=f * 90, n=26, cor=(255, 200, 120)))
            ch = chama(raio, f)
            lay = MJ.sobre(MJ.vazio(H, W), ch, int(fx - ch.shape[1] / 2), int(fy - ch.shape[0] / 2))
            img = rgba_sobre(img, lay)
        if f >= FOGO_PARA:                               # Infinito: o espaço dobra e os anéis azuis pulsam
            img = ondulacao(img, FOGO_X1 - 60, FOGO_Y, f, raio=240, amp=9)
            img = aneis(img, FOGO_X1 - 75, FOGO_Y, f - FOGO_PARA)
        # câmera: começa no Jogo, chicote até o Gojo seguindo o fogo, e empurra no Gojo
        if f < FOGO_SAI:
            z, cx, cy = 1.25 + 0.02 * f, JX - 80, 620
        elif f < FOGO_PARA:
            p = ease_in((f - FOGO_SAI) / (FOGO_PARA - FOGO_SAI))
            z, cx, cy = 1.3, (JX - 80) + ((GX + 140) - (JX - 80)) * p, 620
        else:
            p = ease_out(min(1, (f - FOGO_PARA) / 27))
            z, cx, cy = 1.3 + 0.55 * p, GX + 140 - 60 * p, 620 - 70 * p
        sh = tremor(f, FOGO_PARA, 10, 34, 1)
        sh2 = tremor(f, FOGO_SAI, 5, 10, 2)
        img = camera(img, z, cx, cy, (sh[0] + sh2[0], sh[1] + sh2[1]))
        if FOGO_SAI + 3 <= f < FOGO_PARA:                # borrão do chicote
            img = borrao_h(img, 10 + 50 * ease_in((f - FOGO_SAI) / (FOGO_PARA - FOGO_SAI)))
        if f in (FOGO_PARA, FOGO_PARA + 1):              # IMPACT FRAME
            img = impact_frame(img, W * 0.55, H * 0.5, inverte=(f == FOGO_PARA + 1), seed=f)
        if f == FOGO_SAI - 1:
            img = np.clip(img + 0.35, 0, 1)
        img = aberracao(img, 6 * max(0, 1 - (f - FOGO_PARA) / 8) if f >= FOGO_PARA else 0)
        return img
    # ---------------- 55–80: close do Gojo (mão na venda -> olhos)
    if f < 81:
        g = np.zeros((H, W, 3), np.float32) + np.array([0.05, 0.07, 0.16])
        img = rgba_sobre(g, linhas_foco(W * 0.5, H * 0.42, n=110, r0=430, seed=f // 2, cor=(220, 235, 255), alpha=0.35))
        sp = SP['gojo_mao'] if f < 66 else SP['gojo_olhos_close']
        z = 1.0 + 0.004 * (f - 55)
        img = cola(img, sp, W / 2, H + 40, z)
        if f >= 66:                                       # brilho azul dos Seis Olhos
            glow = np.zeros((H, W), np.float32)
            cv2.ellipse(glow, (int(W / 2), int(H * 0.45)), (520, 18), 0, 0, 360, 1.0, -1)
            glow = cv2.GaussianBlur(glow, (0, 0), 22) * (0.9 if f < 72 else 0.55)
            img = np.clip(img + glow[..., None] * np.array([0.35, 0.75, 1.0]), 0, 1)
        img = camera(img, 1.0, W / 2, H / 2, tremor(f, 66, 8, 22, 3))
        if 66 <= f < 69:
            img = np.clip(img + (0.9 - 0.3 * (f - 66)), 0, 1)
        img = aberracao(img, 5 if 66 <= f < 72 else 0)
        return img
    # ---------------- 81–100: DOMAIN EXPANSION (o vazio engole o parque a partir do Gojo)
    if f < 101:
        img = cola(BG.copy(), SP['jogo_choque'], JX, CHAO, 0.83)
        img = cola(img, SP['gojo_sinal'], GX + 60, CHAO, 1.05)
        p = ease_in(min(1, (f - 84) / 14)) if f >= 84 else 0
        if p > 0:
            mask = np.zeros((H, W), np.float32)
            cv2.circle(mask, (GX + 60, 560), int(30 + 2300 * p), 1.0, -1)
            mask = cv2.GaussianBlur(mask, (0, 0), 6)[..., None]
            vz = cola(vazio(f), SP['gojo_sinal'], GX + 60, CHAO, 1.05)
            img = img * (1 - mask) + vz * mask
        z = 1.15 + 0.01 * (f - 81)
        img = camera(img, z, W / 2 - 120, H / 2 + 30, tremor(f, 81, 14, 28, 4))
        if f in (81, 82):
            img = impact_frame(img, GX + 200, 520, inverte=(f == 82), seed=f)
        img = texto_em(img, TXT_DOM, W / 2, H * 0.2, esc=1.0 + 1.3 * max(0, 1 - (f - 81) / 5) ** 2,
                       a=min(1, (f - 80) / 2), sh=tremor(f, 81, 10, 18, 5))
        if f >= 97:
            img = np.clip(img + (f - 96) * 0.22, 0, 1)
        return aberracao(img, 4)
    # ---------------- 101–149: Jogo congelado no Vazio Infinito
    img = vazio(f)
    t = f - 101
    if f < 130:
        bob = math.sin(t * 0.12) * 8
        z = 1.0 + 0.006 * t
        img = cola(img, SP['jogo_choque'], W * 0.5, H * 0.86 + bob, 1.15 * z)
    else:
        a = min(1, (f - 130) / 6)
        im1 = cola(img.copy(), SP['jogo_choque'], W * 0.5, H * 0.86, 1.15 * (1 + 0.006 * t))
        im2 = cola(img.copy(), SP['jogo_close'], W * 0.5, H + 60, 1.0 + 0.006 * (f - 130))
        img = im1 * (1 - a) + im2 * a
    if f < 101 + 4:
        img = np.clip(img + (1 - t / 4), 0, 1)
    img = texto_em(img, TXT_VOID, W / 2, H * 0.12, a=min(1, max(0, (f - 106) / 8)) * (1 if f < 140 else (149 - f) / 9))
    pulse = 3 + 3 * abs(math.sin(t * 0.3))
    img = camera(img, 1.0 + 0.004 * t, W / 2, H / 2, tremor(f, 101, 30, 6, 6))
    return aberracao(img, pulse)


for f in range(N):
    q = quadro(f)
    Image.fromarray((np.clip(q, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, f'p_{f + 1:04d}.png'))
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(OUT, 'p_%04d.png'),
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', os.path.join(OUT, 'luta_edit.mp4')], check=True)
print('[luta_edit] OK', N, 'quadros')
