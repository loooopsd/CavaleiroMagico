"""Prévia SÓ dos trechos corrigidos (23/11, pedido do usuário: corrigir o máximo ANTES do render 100%).

Renderiza poucos quadros (a cada PASSO) em 50% numa pasta própria (renders/previa_trecho/<sec>/) — nunca pisa nos
quadros do render final — e monta UMA folha pequena por trecho para conferir de olho. O olho (com as checagens de
câmera) roda junto, porque o fechar() mede antes de renderizar: leia o resumo impresso no fim.

Uso:
  python -I blender/tools/previa_trecho.py sec05 3.0-6.5 15-20 [--parte a] [--passo 6] [--pct 50]
  (tempos LOCAIS da seção, em segundos; para tempo do vídeo inteiro use --video 3:52-3:57, que desconta o início da
   seção pelo producao/capitulos + durações das timelines)
Sai: renders/previa_trecho/<sec>/folha_<t0>-<t1>.jpg  + o relatório do olho (sev3 = 0 para seguir para o 100%).
"""
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, ROOT)
from animeif_cfg import BLENDER  # noqa: E402

FPS = 30
a = sys.argv[1:]
sec = a[0]


def opt(nome, padrao):
    return a[a.index(nome) + 1] if nome in a else padrao


parte, passo, pct = opt('--parte', ''), int(opt('--passo', '6')), opt('--pct', '50')
video = '--video' in a
trechos = [x for i, x in enumerate(a[1:], 1) if '-' in x and not x.startswith('--') and a[i - 1] not in ('--parte', '--passo', '--pct')]


def seg(s):
    if ':' in s:
        m, x = s.split(':')
        return int(m) * 60 + float(x)
    return float(s)


inicio = 0.0
if video:                                     # início da seção = soma das durações das seções anteriores
    n = int(sec[3:])
    for k in range(1, n):
        tl = json.load(open(os.path.join(ROOT, 'audio', f'sec{k:02d}', 'timeline.json'), encoding='utf-8'))
        inicio += tl.get('dur') or tl.get('duracao') or max(l['end'] for l in (tl.get('linhas') or tl.get('lines')))
faixas = []
for t in trechos:
    t0, t1 = (seg(x) - inicio for x in t.split('-'))
    faixas.append((t0, t1, int(t0 * FPS) + 1, int(t1 * FPS) + 1))
out = os.path.join(ROOT, 'renders', 'previa_trecho', sec)
os.makedirs(out, exist_ok=True)
for f in glob.glob(os.path.join(out, 'f_*.png')):
    os.remove(f)
env = dict(os.environ, RENDER_OUT=out, RENDER_PASSO=str(passo),
           RENDER_FRAMES=','.join(f'{f0}-{f1}' for *_, f0, f1 in faixas))
cmd = [BLENDER, '-b', '--factory-startup', '-P', os.path.join(ROOT, 'blender', 'secoes', f'{sec}.py'), '--',
       os.path.join(ROOT, 'audio', sec if sec.startswith('short') else sec[:5], 'timeline.json'), 'render', pct] + ([parte] if parte else [])
log = os.path.join(out, 'blender.log')
with open(log, 'w', encoding='utf-8', errors='replace') as fh:
    subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, env=env)
txt = open(log, encoding='utf-8', errors='replace').read()
if '[olho_rig]' in txt:
    print(txt[txt.index('[olho_rig]'):].split('Info:')[0].strip()[:4000])
for t0, t1, f0, f1 in faixas:
    qs = sorted(q for q in glob.glob(os.path.join(out, 'f_*.png')) if f0 <= int(os.path.basename(q)[2:-4]) <= f1)
    if not qs:
        print(f'[previa] {t0:.1f}-{t1:.1f}: nenhum quadro (fora da janela/parte?)')
        continue
    qs = qs[:12]
    lst = os.path.join(out, '_lista.txt')
    open(lst, 'w').write(''.join(f"file '{q}'\n" for q in qs))
    folha = os.path.join(out, f'folha_{t0:.1f}-{t1:.1f}.jpg')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-vf',
                    f'scale=320:-2,tile={min(4, len(qs))}x{(len(qs) + 3) // 4}', '-frames:v', '1', folha])
    print(f'[previa] {t0:.1f}-{t1:.1f} s ({len(qs)} quadros) -> {folha}')
