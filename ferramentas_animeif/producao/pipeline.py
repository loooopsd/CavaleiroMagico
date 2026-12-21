"""Roda uma seção do começo ao fim:  python producao/pipeline.py sec01 [--so-audio]

1. vozes (ElevenLabs, com cache: fala já gerada não é paga de novo)
2. linha do tempo a partir dos tempos reais das palavras
3. marcações de efeitos/música + biblioteca de sons (gera só o que falta)
4. render no Blender (1080p, 30 fps)
5. pós-produção (filtro de memória, mixagem voz + efeitos; SEM legenda e SEM música) -> renders/final/<secao>.mp4
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')))  # raiz do repo
from animeif_cfg import ROOT, BLENDER as BL  # noqa: E402
sec = sys.argv[1]
so_audio = '--so-audio' in sys.argv
A = os.path.join(ROOT, 'audio', sec)
P = os.path.join(ROOT, 'producao')
py = [sys.executable, '-I']


def run(cmd):
    print('>>', ' '.join(os.path.basename(c) if os.path.sep in c else c for c in cmd[:4]))
    subprocess.run(cmd, check=True)


run(py + [os.path.join(ROOT, 'audio', 'fish.py'), os.path.join(P, f'{sec}.json'), A])   # vozes: Fish Audio grátis
run(py + [os.path.join(ROOT, 'audio', 'timeline.py'), os.path.join(P, f'{sec}.json'), os.path.join(A, 'tempos.json'),
          os.path.join(A, 'timeline.json')])
run(py + [os.path.join(P, f'{sec}_audio.py'), os.path.join(A, 'timeline.json'), os.path.join(A, 'cues.json')])
run(py + [os.path.join(ROOT, 'audio', 'efeitos.py'), 'sfx'])   # sem música: o usuário põe a trilha no Premiere
if so_audio:
    sys.exit(0)
run([BL, '-b', '--factory-startup', '-P', os.path.join(ROOT, 'blender', 'secoes', f'{sec}.py'), '--',
     os.path.join(A, 'timeline.json'), 'render'])
run(py + [os.path.join(ROOT, 'blender', 'tools', 'finalize.py'), sec])
