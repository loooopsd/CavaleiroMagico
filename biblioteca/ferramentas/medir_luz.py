# medir_luz.py — compara a luz de imagens (referencia x nossos renders).
# Mede: L* medio, contraste (desvio de L*), p5/p95, croma medio, e a COR das sombras (25 % mais escuros)
# e dos brilhos (10 % mais claros) em a*/b* (b* < 0 = azul/frio, b* > 0 = amarelo/quente), e nitidez (laplaciano).
# uso: python medir_luz.py img1 img2 ...   (aceita pastas)
import sys, os, numpy as np
from PIL import Image


def lab(rgb):
    c = rgb / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    L = 116 * f[..., 1] - 16; a = 500 * (f[..., 0] - f[..., 1]); b = 200 * (f[..., 1] - f[..., 2])
    return L, a, b


def medir(p, legenda_fora=True):
    im = Image.open(p).convert('RGB'); w, h = im.size
    im = im.resize((360, int(360 * h / w)))
    a_ = np.asarray(im).astype(np.float32)
    if legenda_fora:  # tira a faixa da legenda (meio) dos frames do Ricks Clips
        hh = a_.shape[0]; a_ = np.concatenate([a_[:int(hh * .42)], a_[int(hh * .58):]])
    L, A, B = lab(a_)
    Lf, Af, Bf = L.ravel(), A.ravel(), B.ravel()
    q25, q90 = np.percentile(Lf, 25), np.percentile(Lf, 90)
    sh, hi = Lf <= q25, Lf >= q90
    g = np.asarray(im.convert('L')).astype(np.float32)
    lap = np.abs(g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]).mean()
    return dict(L=Lf.mean(), Lstd=Lf.std(), p5=np.percentile(Lf, 5), p95=np.percentile(Lf, 95),
                croma=np.hypot(Af, Bf).mean(), sh_a=Af[sh].mean(), sh_b=Bf[sh].mean(), sh_L=Lf[sh].mean(),
                hi_a=Af[hi].mean(), hi_b=Bf[hi].mean(), nitidez=lap)


if __name__ == '__main__':
    arqs = []
    for x in sys.argv[1:]:
        if os.path.isdir(x): arqs += [os.path.join(x, f) for f in sorted(os.listdir(x)) if f.lower().endswith(('.png', '.jpg'))]
        else: arqs.append(x)
    cols = ['L', 'Lstd', 'p5', 'p95', 'croma', 'sh_L', 'sh_a', 'sh_b', 'hi_a', 'hi_b', 'nitidez']
    print('%-28s' % 'imagem' + ''.join('%8s' % c for c in cols))
    for p in arqs:
        m = medir(p)
        print('%-28s' % os.path.basename(p)[:28] + ''.join('%8.1f' % m[c] for c in cols))
