"""overlay_motion.py: põe o cartaz CREW MEMBERS (motion_onepiece.CartazWanted) por cima do mp4 final de uma seção.

Lê producao/crew_entradas.json: o número novo BATE no início (t0) da palavra; o cartaz entra 0,75 s antes,
fica ~4 s e sai voando. (O 'stamp' do som é posto no mesmo instante pelo producao/som_base.py.)
Uso: python -I blender/tools/overlay_motion.py <secao>
  renders/final/<secao>.mp4 -> renders/final/<secao>_motion.mp4 (áudio copiado sem mexer)
"""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from motion_onepiece import CartazWanted, TINTA, _cola_mask, _texto_mask  # noqa: E402
from motion_naruto import salvar, FPS  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sec = sys.argv[1]
tab = json.load(open(os.path.join(ROOT, 'producao', 'crew_entradas.json'), encoding='utf-8')).get(sec, [])
tl = json.load(open(os.path.join(ROOT, 'audio', sec, 'timeline.json'), encoding='utf-8'))
L = {l['id']: l for l in tl['linhas']}
src = os.path.join(ROOT, 'renders', 'final', f'{sec}.mp4')
dst = os.path.join(ROOT, 'renders', 'final', f'{sec}_motion.mp4')


def _k(s):
    return re.sub(r'\W', '', s.lower())


DUR = 4.0
entradas = []
for i, e in enumerate(tab):
    t = [x['t0'] for x in L[e['linha']]['palavras'] if _k(x['w']) == _k(e['palavra'])][e.get('nth', 0)]
    entradas.append((e['n'], e.get('anterior'), t))
class CartazMulti(CartazWanted):
    """Um cartaz só para entradas seguidas: o número bate de novo a cada tripulante (seq = [(t_bate, n)])."""

    def __init__(self, seq, anterior, t_out, seed=1):
        super().__init__(seq[-1][1], anterior=anterior, t_in=seq[0][0] - 0.75, t_out=t_out, seed=seed)
        self.seq = seq
        self.num = {k: _texto_mask(f'{k} -', 'georgiab.ttf', 72, seed=seed + 10 + k)
                    for k in [n for _, n in seq] + ([anterior] if anterior is not None else [])}

    def _folha(self, t):
        folha = self.base_papel.copy()
        ok = [(tb, n) for tb, n in self.seq if tb <= t]
        if not ok:
            if self.ant is not None:
                folha = _cola_mask(folha, self.num[self.ant], TINTA, self.wp // 2, self.y_num, maxw=self.maxw)
            return folha
        tb, n = ok[-1]
        k = np.clip((t - tb) / 0.12, 0, 1)
        m = self.num[n]
        fit = min(1.0, self.maxw / m.shape[1])
        esc = fit * (1.6 - 0.6 * k)
        yy = self.y_num - int(m.shape[0] * (esc - fit) / 2)
        return _cola_mask(folha, m, (150, 26, 22) if k < 1 else TINTA, self.wp // 2, yy, esc=esc)


# entradas a menos de DUR uma da outra viram UM cartaz que carimba de novo (não empilha dois cartazes)
grupos = []
for n, ant, tb in entradas:
    if grupos and tb - grupos[-1]['seq'][-1][0] < DUR - 0.75:
        grupos[-1]['seq'].append((tb, n))
    else:
        grupos.append(dict(ant=ant, seq=[(tb, n)]))
inputs, filtros, ult = [], [], '0:v'
for i, g in enumerate(grupos):
    t_in = max(0.0, g['seq'][0][0] - 0.75)
    rel = [(tb - t_in, n) for tb, n in g['seq']]
    dur = rel[-1][0] + DUR - 0.75
    pasta = os.path.join(ROOT, 'renders', 'motion', f'{sec}_crew{g["seq"][0][1]}')
    os.makedirs(pasta, exist_ok=True)
    c = CartazMulti(rel, g['ant'], t_out=dur - 0.6)
    c.t_in = 0.0
    nq = int(dur * FPS)
    for q in range(nq):
        salvar(c.quadro(q / FPS), os.path.join(pasta, f'crew_{q:04d}.png'))
    inputs += ['-itsoffset', f'{t_in:.3f}', '-framerate', str(FPS), '-i', os.path.join(pasta, 'crew_%04d.png')]
    k = i + 1
    filtros.append(f'[{k}:v][{ult}]scale2ref=w=iw:h=ih[c{k}][b{k}];[b{k}][c{k}]overlay=eof_action=pass[v{k}]')
    ult = f'v{k}'
    print(f'  cartaz {g["ant"]} -> {[n for _, n in g["seq"]]}: entra {t_in:.2f}s, batidas {[round(t_in + r, 2) for r, _ in rel]}')
if not entradas:
    print('sem entradas de tripulante:', sec)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', src, '-c', 'copy', dst], check=True)
else:
    cmd = ['ffmpeg', '-y', '-v', 'error', '-i', src] + inputs + [
        '-filter_complex', ';'.join(filtros), '-map', f'[{ult}]', '-map', '0:a', '-c:v', 'libx264', '-crf', '18',
        '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'copy', dst]
    subprocess.run(cmd, check=True)
print('ok ->', dst)
