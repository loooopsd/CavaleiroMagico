"""Junta as falas do el_audio.py tts numa narração única, sem respiros e acelerada até a duração alvo.

Uso: python biblioteca/ferramentas/montar_narracao.py <pasta_narracao> [duracao_alvo_s]
  lê   <pasta>/tempos.json (tempos por palavra de cada fala)
  grava <pasta>/narracao.wav (-14 LUFS) e <pasta>/narracao_tempos.json (segundos no áudio final)

Regra do canal (2026-12-13): 60 a 65 s, nunca 59 s ou menos; sem pausas. Os silêncios entre
palavras maiores que PAUSA_MAX são cortados e o atempo é calculado pela duração alvo. Se não
der para fechar entre MINIMO e MAXIMO, nada é gravado: quem muda é o roteiro.
"""
import json
import os
import re
import subprocess
import sys
import wave

import numpy as np

TAXA = 44100
INICIO = 0.10                    # primeira palavra
FIM = 0.20                       # sobra depois da última palavra
ALVO, MINIMO, MAXIMO = 62.0, 60.0, 65.0
ATEMPO_MAX = 1.35                # acima disso a voz soa artificial
LIMIAR_DB = -42                  # abaixo disso (em relação ao pico) é silêncio
PAUSA_MAX = 0.08                 # silêncio maior que isso é encurtado
MARGEM = 0.035                   # sobra de cada lado da fala


def decodificar(arquivo, filtro='anull'):
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', arquivo, '-af', filtro, '-ac', '1', '-ar', str(TAXA),
                          '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.float32).copy()


def gravar(arquivo, x):
    with wave.open(arquivo, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


def sem_silencios(x):
    """Encurta só o que está mudo de verdade (energia), nunca pelos tempos das palavras.
    Devolve o áudio e uma função tempo_original -> tempo_novo."""
    q = int(0.010 * TAXA)
    rms = np.array([np.sqrt(np.mean(x[i:i + q] ** 2) + 1e-12) for i in range(0, len(x), q)])
    mudo = rms < rms.max() * 10 ** (LIMIAR_DB / 20)
    blocos, i = [], 0
    while i < len(mudo):
        j = i
        while j < len(mudo) and mudo[j] == mudo[i]:
            j += 1
        if mudo[i]:
            a, b = i * q, min(j * q, len(x))
            borda = int(MARGEM * TAXA)
            ini = a if i == 0 else a + borda
            fim = b if j == len(mudo) else b - borda
            if fim - ini > int(PAUSA_MAX * TAXA) or (i == 0 or j == len(mudo)) and fim > ini:
                blocos.append((ini, fim))
        i = j
    manter = np.ones(len(x), bool)
    for a, b in blocos:
        manter[a:b] = False
    saida = x[manter].copy()
    acumulado = np.concatenate([[0], np.cumsum(manter)])
    n = int(0.004 * TAXA)
    for a, b in blocos:                      # emenda suave
        k = acumulado[a]
        if n <= k <= len(saida) - n:
            saida[k - n:k] *= np.linspace(1, 0.3, n)
            saida[k:k + n] *= np.linspace(0.3, 1, n)
    return saida, lambda t: acumulado[min(len(x), max(0, int(t * TAXA)))] / TAXA


def main(pasta, alvo):
    tempos = json.load(open(os.path.join(pasta, 'tempos.json'), encoding='utf-8'))
    n_palavras = sum(len(t['palavras']) for t in tempos)

    # 1) encurta os silêncios e emenda tudo na velocidade natural
    partes, falas, pos = [], [], 0      # pos em amostras
    for t in tempos:
        x, novo_t = sem_silencios(decodificar(t['mp3']))
        desloc = pos / TAXA
        palavras = [{'w': w['w'], 't0': novo_t(w['t0']) + desloc, 't1': novo_t(w['t1']) + desloc}
                    for w in t['palavras']]
        partes.append(x)
        pos += len(x)
        falas.append({'id': t['id'], 'texto': t['texto'], 'palavras': palavras})

    # 2) atempo para fechar na duração alvo
    natural = pos / TAXA
    fator = max(1.0, min(ATEMPO_MAX, natural / (alvo - INICIO - FIM)))
    lead = INICIO - falas[0]['palavras'][0]['t0'] / fator
    for f in falas:
        for w in f['palavras']:
            w['t0'], w['t1'] = round(lead + w['t0'] / fator, 3), round(lead + w['t1'] / fator, 3)
        f['t0'], f['t1'] = f['palavras'][0]['t0'], f['palavras'][-1]['t1']
    total = falas[-1]['t1'] + FIM
    ritmo = n_palavras / total
    resumo = (f'duracao={total:.2f}s atempo={fator:.3f} palavras={n_palavras} pal/s={ritmo:.2f} '
              f'(natural sem pausas: {natural:.1f}s)')
    if total < MINIMO:
        sys.exit(f'CURTO, nada gravado. {resumo}\nAcrescentar ~{round((alvo - total) * ritmo)} palavras.')
    if total > MAXIMO:
        sys.exit(f'LONGO, nada gravado. {resumo}\nCortar ~{round((total - alvo) * ritmo)} palavras.')

    bruto = os.path.join(pasta, '_bruto.wav')
    rapido = os.path.join(pasta, '_rapido.wav')
    final = os.path.join(pasta, 'narracao.wav')
    gravar(bruto, np.concatenate(partes))
    voz = decodificar(bruto, f'rubberband=tempo={fator:.5f}:pitchq=quality')
    mix = np.zeros(int(round(total * TAXA)), np.float32)
    ini = int(round(lead * TAXA))
    if ini < 0:
        voz, ini = voz[-ini:], 0
    voz = voz[:len(mix) - ini]
    mix[ini:ini + len(voz)] = voz
    gravar(rapido, mix)

    # loudnorm em duas passadas (ganho linear, sem bombear)
    medida = subprocess.run(['ffmpeg', '-hide_banner', '-i', rapido, '-af',
                             'loudnorm=I=-14:TP=-1:LRA=7:print_format=json', '-f', 'null', '-'],
                            capture_output=True, text=True).stderr
    m = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', medida).group(0))
    filtro = (f"loudnorm=I=-14:TP=-1:LRA=7:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}")
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', rapido, '-af', filtro, '-ar', str(TAXA), final], check=True)
    os.remove(bruto)
    os.remove(rapido)

    json.dump({'duracao': round(total, 3), 'atempo': round(fator, 4), 'falas': falas},
              open(os.path.join(pasta, 'narracao_tempos.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(resumo)
    for f in falas:
        print(f"  {f['id']} {f['t0']:6.2f}-{f['t1']:6.2f}")


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else ALVO)
