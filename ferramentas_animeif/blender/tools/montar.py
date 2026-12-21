"""Monta o vídeo completo a partir das seções finalizadas (renders/final/secXX.mp4 + stems).

Uso: python -I montar.py [nome_saida] [n_secoes]
  (vídeo 02+) títulos dos capítulos em producao/capitulos.json ({"sec01": "..."}); usa secXX_motion.mp4 (com o cartaz
  de motion por cima) quando existe, senão secXX.mp4.
Sai: renders/final/<nome>.mp4 (vídeo + mix), <nome>_voz.wav, <nome>_sfx.wav, <nome>_sfx_ambiente.wav,
     <nome>_sfx_pontual.wav e <nome>_musica.wav (stems para o Premiere),
     <nome>_capitulos.txt (onde começa cada seção, para conferir).
As seções já saem todas no mesmo formato (1080p30, x264 crf 17, AAC 256k), então o vídeo é concatenado sem
re-encodar; os stems são concatenados em WAV.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))  # raiz do repo
from animeif_cfg import ROOT  # noqa: E402
OUT = os.path.join(ROOT, 'renders', 'final')
NAME = sys.argv[1] if len(sys.argv) > 1 else 'video_completo'
N = int(sys.argv[2]) if len(sys.argv) > 2 else 10
SECS = [f'sec{i:02d}' for i in range(1, N + 1)]
TITLES_V01 = {'sec01': 'Cold open: o teste dos sinos + título', 'sec02': 'How it happened', 'sec03': 'The rules',
          'sec04': 'The second childhood', 'sec05': 'The problems', 'sec06': 'The notes', 'sec07': 'The montage',
          'sec08': 'The fox', 'sec09': 'The rain village', 'sec10': 'The war, coda e CTA'}
_cap = os.path.join(ROOT, 'producao', 'capitulos.json')
TITLES = __import__('json').load(open(_cap, encoding='utf-8')) if os.path.exists(_cap) else TITLES_V01


def vid(s):
    m = os.path.join(OUT, f'{s}_motion.mp4')
    return m if os.path.exists(m) else os.path.join(OUT, f'{s}.mp4')


def dur(p):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


missing = [s for s in SECS if not os.path.exists(os.path.join(OUT, f'{s}.mp4'))]
if missing:
    sys.exit(f'faltam seções: {missing}')
lst = os.path.join(OUT, f'{NAME}_lista.txt')
with open(lst, 'w', encoding='utf-8') as fh:
    for s in SECS:
        fh.write(f"file '{vid(s)}'\n")                        # a versão com os cartazes (motion), se houver
final = os.path.join(OUT, f'{NAME}.mp4')
# 23/11: áudio pelo filtro concat (decodificado). O concat demuxer com AAC derrubava a loudness 2,5 dB e deixava pico
# acima de 0 dBFS (medido no v04: seções -15, junção -17,6). Vídeo segue copiado.
_ins = sum((['-i', vid(s)] for s in SECS), [])
_fc = ''.join(f'[{i + 1}:a]' for i in range(len(SECS))) + f'concat=n={len(SECS)}:v=0:a=1,alimiter=limit=0.85:level=false[o]'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst] + _ins +
               ['-filter_complex', _fc, '-map', '0:v', '-map', '[o]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k',
                '-movflags', '+faststart', final], check=True)
# stems: cada trecho é completado/cortado na duração EXATA do vídeo da seção (senão os efeitos escorregam no Premiere)
durs = {s: dur(vid(s)) for s in SECS}
stems = ['voz', 'sfx', 'musica']
# (v3, 08/11) ambiente e pontual separados: só quando TODAS as seções já saíram do finalize novo
if all(os.path.exists(os.path.join(OUT, f'{s}_sfx_pontual.wav')) for s in SECS):
    stems += ['sfx_ambiente', 'sfx_pontual']
else:
    print('[montar] aviso: nem toda seção tem sfx_ambiente/sfx_pontual (rodar o finalize novo); saindo só o sfx somado')
for stem in stems:
    ins, fc = [], ''
    for i, s in enumerate(SECS):
        _m = os.path.join(OUT, f'{s}_motion_{stem}.wav')     # stems com a luta sonorizada (v08_luta_som.py)
        ins += ['-i', _m if os.path.exists(_m) else os.path.join(OUT, f'{s}_{stem}.wav')]
        fc += f'[{i}:a]aresample=48000,apad,atrim=0:{durs[s]:.6f},asetpts=N/SR/TB[a{i}];'
    fc += ''.join(f'[a{i}]' for i in range(len(SECS))) + f'concat=n={len(SECS)}:v=0:a=1[o]'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + ins + ['-filter_complex', fc, '-map', '[o]', '-c:a', 'pcm_s24le',
                    os.path.join(OUT, f'{NAME}_{stem}.wav')], check=True)
os.remove(lst)
t = 0.0
lines = []
for s in SECS:
    d = durs[s]
    lines.append(f'{int(t // 60)}:{t % 60:05.2f}  {s}  {TITLES.get(s, s)}  ({d:.1f} s)')
    t += d
lines.append(f'total {int(t // 60)}:{t % 60:05.2f}')
open(os.path.join(OUT, f'{NAME}_capitulos.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
print('[montar]', final, f'{os.path.getsize(final) / 1e6:.0f} MB')

# 06/12 (v08, 6:50): a luta de Shibuya saiu MUDA e eu tratei o "silêncio morto" do qa_video como intencional.
# Nunca é: luta com rig sai sem áudio do Blender e eu sonorizo (producao/v08_luta_som.py). Silêncio >= 1,2 s = erro.
_sd = subprocess.run(['ffmpeg', '-i', final, '-af', 'silencedetect=noise=-50dB:d=1.2', '-f', 'null', '-'],
                     capture_output=True, text=True).stderr
_mudos = [l.split('silence_start:')[1].strip() for l in _sd.splitlines() if 'silence_start:' in l]
if _mudos:
    sys.exit(f'[montar] ERRO: trecho MUDO (>= 1,2 s) em {", ".join(_mudos)} s -> sonorizar (luta/peça sem áudio?)')
print('[montar] sem trecho mudo')
