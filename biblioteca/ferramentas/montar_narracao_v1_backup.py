"""Junta as falas do el_audio.py tts numa narração única, com ritmo, pausas e tempos por palavra.

Uso: python biblioteca/ferramentas/montar_narracao.py <pasta_narracao> [pal_por_s_alvo]
  lê   <pasta>/falas.json (campo "pausa" = silêncio antes da fala) e <pasta>/tempos.json
  grava <pasta>/narracao.wav (-14 LUFS) e <pasta>/narracao_tempos.json (segundos no áudio final)
"""
import json
import os
import re
import subprocess
import sys
import wave

import numpy as np

TAXA = 44100
INICIO = 0.10      # primeira palavra
FIM = 0.20         # sobra depois da última palavra
CABECA, CAUDA = 0.12, 0.12   # folga no corte de cada fala
ALVO_PADRAO = 3.3  # palavras por segundo (só fala, sem pausas)


def ler(arquivo, ini, fim, fator):
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{ini:.3f}', '-to', f'{fim:.3f}', '-i', arquivo,
                          '-af', f'atempo={fator:.4f}', '-ac', '1', '-ar', str(TAXA), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(pcm, np.float32).copy()
    n = int(0.008 * TAXA)
    x[:n] *= np.linspace(0, 1, n)
    x[-n:] *= np.linspace(1, 0, n)
    return x


def main(pasta, alvo):
    falas = {f['id']: f for f in json.load(open(os.path.join(pasta, 'falas.json'), encoding='utf-8'))}
    tempos = json.load(open(os.path.join(pasta, 'tempos.json'), encoding='utf-8'))
    n_palavras = sum(len(t['palavras']) for t in tempos)
    fala = sum(t['palavras'][-1]['t1'] - t['palavras'][0]['t0'] for t in tempos)
    fator = max(1.0, min(1.18, alvo / (n_palavras / fala)))

    trechos, saida, fim_anterior = [], [], 0.0
    for i, t in enumerate(tempos):
        p = t['palavras']
        corte = max(0.0, p[0]['t0'] - CABECA)
        audio = ler(t['mp3'], corte, p[-1]['t1'] + CAUDA, fator)
        primeira = INICIO if i == 0 else fim_anterior + falas[t['id']]['pausa']
        pos = primeira - (p[0]['t0'] - corte) / fator
        palavras = [{'w': w['w'], 't0': round(pos + (w['t0'] - corte) / fator, 3),
                     't1': round(pos + (w['t1'] - corte) / fator, 3)} for w in p]
        fim_anterior = palavras[-1]['t1']
        trechos.append((int(round(pos * TAXA)), audio))
        saida.append({'id': t['id'], 'texto': t['texto'], 't0': palavras[0]['t0'], 't1': fim_anterior,
                      'palavras': palavras})

    total = fim_anterior + FIM
    mix = np.zeros(int(round(total * TAXA)), np.float32)
    for pos, audio in trechos:
        if pos < 0:
            audio, pos = audio[-pos:], 0
        audio = audio[:len(mix) - pos]
        mix[pos:pos + len(audio)] += audio

    bruto = os.path.join(pasta, '_bruto.wav')
    final = os.path.join(pasta, 'narracao.wav')
    with wave.open(bruto, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes((np.clip(mix, -1, 1) * 32767).astype('<i2').tobytes())
    # loudnorm em duas passadas (ganho linear, sem bombear)
    medida = subprocess.run(['ffmpeg', '-hide_banner', '-i', bruto, '-af', 'loudnorm=I=-14:TP=-1:LRA=7:print_format=json',
                             '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', medida).group(0))
    filtro = (f"loudnorm=I=-14:TP=-1:LRA=7:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}")
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', bruto, '-af', filtro, '-ar', str(TAXA), final], check=True)
    os.remove(bruto)

    json.dump({'duracao': round(total, 3), 'atempo': round(fator, 4), 'falas': saida},
              open(os.path.join(pasta, 'narracao_tempos.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'duracao={total:.2f}s atempo={fator:.3f} palavras={n_palavras} pal/s={n_palavras / total:.2f}')
    for s in saida:
        print(f"  {s['id']} {s['t0']:6.2f}-{s['t1']:6.2f}")


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else ALVO_PADRAO)
