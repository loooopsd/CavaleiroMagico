"""Estuda cenas de ação de referência (anime) quadro a quadro (18/11/2026).

Para cada vídeo: lê a 12 fps em baixa resolução, acha os cortes (diferença de histograma), mede o movimento
(diferença entre quadros), calcula a duração média dos planos e os trechos mais intensos, e monta folhas de
quadros (6x6 a 12 fps = 3 s por folha) dos trechos de pico para análise visual.

Uso: python -I blender/tools/analisar_acao.py <pasta_videos> <pasta_saida> [n_folhas_por_video]
Saída: <saida>/<id>_NN.jpg e <saida>/estatisticas.json
"""
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

FPS = 12
W, H = 256, 144


def ler(video):
    cmd = ['ffmpeg', '-v', 'error', '-i', video, '-vf', f'fps={FPS},scale={W}:{H}', '-f', 'rawvideo',
           '-pix_fmt', 'rgb24', '-']
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


def cortes(fr):
    hs = []
    for f in fr:
        h = np.concatenate([np.histogram(f[..., c], 16, (0, 256))[0] for c in range(3)]).astype(float)
        hs.append(h / h.sum())
    d = np.array([0] + [np.abs(hs[i] - hs[i - 1]).sum() for i in range(1, len(hs))])
    return [i for i in range(1, len(d)) if d[i] > 0.55 and d[i] > 2.2 * np.median(d[max(0, i - 6):i + 6] + 1e-3)]


def main():
    pasta, saida = sys.argv[1], sys.argv[2]
    nf = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    os.makedirs(saida, exist_ok=True)
    stats = {}
    for nome in sorted(os.listdir(pasta)):
        if not nome.endswith(('.mp4', '.webm', '.mkv')):
            continue
        vid = nome.rsplit('.', 1)[0]
        fr = ler(os.path.join(pasta, nome))
        n = len(fr)
        g = fr.astype(np.int16).mean(axis=3)
        mov = np.array([0] + [np.abs(g[i] - g[i - 1]).mean() for i in range(1, n)])
        cs = cortes(fr)
        cs_set = set(cs)
        mov_sem_corte = np.array([0 if i in cs_set else m for i, m in enumerate(mov)])
        planos = np.diff([0] + cs + [n]) / FPS
        # intensidade por janela de 3 s = movimento + densidade de cortes
        jan = 3 * FPS
        score = np.array([mov_sem_corte[i:i + jan].mean() + 6 * sum(1 for c in cs if i <= c < i + jan) / 3
                          for i in range(0, max(1, n - jan), FPS)])
        escolhidos = []
        for idx in np.argsort(-score):
            s = idx * FPS
            if all(abs(s - e) >= jan * 2 for e in escolhidos):
                escolhidos.append(s)
            if len(escolhidos) >= nf:
                break
        for k, s in enumerate(sorted(escolhidos)):
            folha = Image.new('RGB', (6 * W, 6 * H + 0))
            dr = ImageDraw.Draw(folha)
            for j in range(36):
                i = s + j
                if i >= n:
                    break
                folha.paste(Image.fromarray(fr[i]), ((j % 6) * W, (j // 6) * H))
                t = i / FPS
                cor = (255, 60, 60) if i in cs_set else (255, 255, 0)
                dr.text(((j % 6) * W + 3, (j // 6) * H + 2), f'{int(t // 60)}:{t % 60:04.1f}' + (' CORTE' if i in cs_set else ''),
                        fill=cor)
            folha.save(os.path.join(saida, f'{vid}_{k + 1:02d}.jpg'), quality=82)
        stats[vid] = {'dur_s': round(n / FPS, 1), 'cortes': len(cs), 'cortes_por_min': round(len(cs) / (n / FPS / 60), 1),
                      'plano_medio_s': round(float(planos.mean()), 2), 'plano_mediano_s': round(float(np.median(planos)), 2),
                      'planos_curtos_<0.5s_%': round(100 * float((planos < 0.5).mean()), 1),
                      'movimento_medio': round(float(mov_sem_corte.mean()), 2),
                      'folhas_em_s': [round(s / FPS, 1) for s in sorted(escolhidos)]}
        print(vid, stats[vid], flush=True)
    json.dump(stats, open(os.path.join(saida, 'estatisticas.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
