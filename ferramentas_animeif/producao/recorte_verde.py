"""Tira o fundo verde chapado e devolve PNG transparente NO TAMANHO ORIGINAL (sem cortar).

Faz a separação de cor de verdade (como chroma key de vídeo): onde o brilho/aura é semi-transparente sobre o verde,
ele vira pixel semi-transparente com a cor do brilho (o verde é "descontado"), em vez de sumir ou ficar verde.

Uso: python -I producao/recorte_verde.py <entrada> <saida.png> [--largura LxA] [--azul]
--azul: fundo AZUL chapado (#0000FF), para personagem que tem verde (o afro do Gaimon).
"""
import sys
import numpy as np
from PIL import Image, ImageFilter
import scipy.ndimage as ndi

ent, sai = sys.argv[1], sys.argv[2]
im = Image.open(ent).convert('RGB')
if '--largura' in sys.argv:
    w, h = map(int, sys.argv[sys.argv.index('--largura') + 1].split('x'))
    im = im.resize((w, h), Image.LANCZOS)
a = np.asarray(im).astype(np.float32) / 255.0
K = 2 if '--azul' in sys.argv else 1          # canal da cor do fundo
O = [i for i in range(3) if i != K]

# cor do fundo = mediana da moldura (o gerador nem sempre faz o verde puro)
mold = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
bg = np.median(mold, axis=0)
print('fundo', (bg * 255).round())

# "quanto de verde a mais" o pixel tem; o fundo tem o máximo
exc = a[..., K] - np.maximum(a[..., O[0]], a[..., O[1]])
exc_bg = bg[K] - max(bg[O[0]], bg[O[1]])
alfa = 1.0 - np.clip(exc / exc_bg, 0, 1)
# apertar: perto de 1 vira 1 (personagem sólido), perto de 0 vira 0 (fundo limpo)
alfa = np.clip((alfa - 0.06) / 0.88, 0, 1)

# só é fundo o que é ligado às bordas OU semi-transparente (o branco das cabeças nunca some: lá exc ~ 0)
solido = alfa > 0.98
alfa = np.where(solido, 1.0, alfa)

# tirar o verde que sobra (despill) e recompor a cor do primeiro plano: C = a*F + (1-a)*bg  ->  F
den = np.maximum(alfa, 1e-3)[..., None]
F = (a - (1 - alfa)[..., None] * bg) / den
F = np.clip(F, 0, 1)
F[..., K] = np.minimum(F[..., K], np.maximum(F[..., O[0]], F[..., O[1]]) + 0.04)  # nada fica com a cor do fundo

# buraco PEQUENO no meio do personagem (pedra azul do chapéu, detalhe verde) não é fundo: volta ao original
lab, n = ndi.label(alfa < 0.5)
borda = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
tam = ndi.sum(np.ones_like(alfa), lab, index=np.arange(1, n + 1))
lim = 0.003 * alfa.size
for i, t in enumerate(tam, start=1):
    m = lab == i
    # só preenche se o buraco NÃO é a cor do fundo pura (vão entre braço e corpo continua transparente)
    if i not in borda and t < lim and exc[m].mean() < 0.6 * exc_bg:
        alfa[m] = 1.0
        F[m] = a[m]

al = Image.fromarray((alfa * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.4))
out = Image.fromarray((F * 255).astype(np.uint8)).convert('RGBA')
out.putalpha(al)
out.save(sai)
print('ok', out.size)
