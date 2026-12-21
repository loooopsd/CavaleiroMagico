"""Pós-produção de uma seção: frames + falas + efeitos -> mp4 final (SEM legenda e SEM música).

O usuário edita no Premiere e põe a própria trilha; por isso também saem as faixas separadas
(stems) de voz e de efeitos, já com o mesmo ganho do master.

Uso: python -I finalize.py <secao>      (ex.: sec01)
Lê: audio/<secao>/timeline.json, audio/<secao>/cues.json, audio/<secao>/post.json, renders/<secao>/f_####.png
Sai: renders/final/<secao>.mp4, renders/final/<secao>_voz.wav, renders/final/<secao>_sfx.wav

Mixagem sem "bombeamento": cada fala é normalizada sozinha (ganho FIXO, medido em LUFS) e o master leva um ganho
fixo até -14 LUFS + limitador só nos picos. (O loudnorm dinâmico antigo abaixava o narrador quando entrava o bass drop.)

Efeitos (v3, 08/11, aprendido da edição do usuário no Premiere, regras 7c):
- AMBIENTE (cue com 'dur') e PONTUAL vão em stems SEPARADOS: <secao>_sfx_ambiente.wav e <secao>_sfx_pontual.wav
  (+ <secao>_sfx.wav = soma, por compatibilidade).
- Ambiente: nível pelo PICO pedido em 'db' (como antes) e compressor leve chaveado pela voz.
- Pontual: nível pela LOUDNESS percebida (máximo da janela de 400 ms do trecho usado) RELATIVA À VOZ.
  - Alvo REL_VOZ = -2,5 dB.
  - 'rel' no cue sobrescreve.
  - Sem 'rel', o 'db' antigo vira um ajuste em volta do alvo (efeito grande sobe, sutil desce).
  - Sem fala por perto (cena silenciosa): 3 dB a menos.
  - SEM compressor chaveado pela voz: era ele que deixava os efeitos 15 dB abaixo da voz.
- (v4, 17/11) ambiente +8 dB; AJUSTE_NOME (efeitos que ele sempre baixou); aviso de sincronia com a piada.
- Avisos no log: pico tardio (> 0,15 s depois do início), cauda longa sem 'corte', efeito passando do fim da seção.
Uso de teste (só áudio, em renders/teste_audio, sem tocar no vídeo nem nos stems entregues):
python -I finalize.py <secao> --teste
"""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))  # raiz do repo
from animeif_cfg import ROOT, MUSIC, SFX  # noqa: E402
SEC = sys.argv[1]
A = os.path.join(ROOT, 'audio', SEC)
LIB = os.path.join(ROOT, 'audio', 'biblioteca')
FR = os.environ.get('FRAMES_DIR') or os.path.join(ROOT, 'renders', SEC)   # FRAMES_DIR: quadros já editados
TESTE = '--teste' in sys.argv
sys.stdout.reconfigure(encoding='utf-8')
OUT = os.path.join(ROOT, 'renders', 'teste_audio' if TESTE else 'final')
os.makedirs(OUT, exist_ok=True)
tl = json.load(open(os.path.join(A, 'timeline.json'), encoding='utf-8'))
cues = json.load(open(os.path.join(A, 'cues.json'), encoding='utf-8'))
post = json.load(open(os.path.join(A, 'post.json'), encoding='utf-8'))
FPS = post['fps']
END = tl['fim']
VOICE_LUFS = {'narrador': -18.0}      # alvo por papel (personagens: -18 também; grito do Naruto não estoura)
MASTER_LUFS = -14.0
MUSIC_OFFSET = -1.0  # (25/11, Premiere do v04) ele baixou a música inteira em -5 dB: era 4.0
_MUSIC_OLD = 4.0      # v2: medido na sec01, a música ficava 17 dB abaixo da voz depois do ducking (baixa demais)
# (v3) efeito pontual relativo à voz. A loudness momentânea típica da fala ≈ a integrada (medido no piloto: -14,9 vs
# -14,6), então a referência é o alvo da voz.
VOICE_REF = VOICE_LUFS['narrador']
REL_VOZ = -2.5          # mediana medida na edição do usuário (84 pedaços aprovados: -2,5; os 21 efeitos dele: -2,4)
REL_SILENCIO = -3.0     # sem fala por perto: efeito mais baixo (ele: "cena silenciosa, efeito baixo")
FOLEY_LOOP = {'crayon_scribble', 'quill_write'}   # têm 'dur', mas são ação na tela: contam como pontual
# (v4, 17/11, edição do usuário no vídeo 02) ele subiu o stem de ambiente inteiro em +8 dB (Audio Gain)
AMB_OFFSET = 8.0
# (25/11, Premiere do v04) camadas medidas a -45 LUFS (fogueira, pássaros, bolhas: arquivo com pico alto) ficaram
# inaudíveis e ele subiu +15 dB (-> ~-30); as que saíram entre -33 e -36 ele não mexeu. Piso por loudness da cama:
AMB_PISO = -34.0
# efeitos que ele baixou ~10 dB TODAS as vezes que apareceram (vídeo 02): desconto fixo por nome
AJUSTE_NOME = {'Comical Duck Quack': -10.0, 'Comical Turn Around': -10.0, 'Epic Twinkle-Bling': -10.0,
               'seagull_call': -10.0, 'rope_climb': -10.0}
# sincronia com a piada (v4): o efeito da punchline entra 0,1–0,3 s DEPOIS da última palavra da piada, na pausa.
# Os meus caíam 0,15–0,5 s atrasados, pisando no começo da frase seguinte; ele adiantou 10 de 11.
# Aviso (não erro): no vídeo 02 pegou 5 dos 8 que ele adiantou; som que ANUNCIA a próxima fala (grito, whoosh de
# entrada) pode ficar onde está.


def ff(args):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + args, check=True)


def _stderr(args):
    return subprocess.run(['ffmpeg', '-hide_banner', '-nostats'] + args, capture_output=True, text=True).stderr


def lufs(path):
    txt = _stderr(['-i', path, '-af', 'ebur128', '-f', 'null', '-'])
    hits = re.findall(r'I:\s+(-?[\d.]+) LUFS', txt)
    return float(hits[-1]) if hits else None


def peak_db(path):
    m = re.search(r'max_volume:\s+(-?[\d.]+) dB', _stderr(['-i', path, '-af', 'volumedetect', '-f', 'null', '-']))
    return float(m.group(1)) if m else 0.0


# ---------------------------------------------------------------- vídeo: frames + filtro de memória + flash do slam
# 'fb_ranges' = vários trechos de memória [[a,b],...] (v05 sec03: dois flashbacks do anime na mesma seção)
_rg = post.get('fb_ranges') or [post['fb_frames']]
en = "enable='" + '+'.join(f'between(n,{a - 1},{b - 1})' for a, b in _rg) + "'"
# 'sepia' (seção 1): memória sépia cheia. 'gold' (seção 2): metade sépia, mantém a luz dourada e o laranja do chakra.
style = post.get('fb_style', 'sepia')
k = {'sepia': 1.0, 'gold': 0.3, 'dourado': 0.7}[style]   # 'dourado' (v07): flash do anime, quase sépia e quente
S = ((.393, .769, .189), (.349, .686, .168), (.272, .534, .131))
M = [k * S[r][c] + (1 - k) * (1.0 if r == c else 0.0) for r in range(3) for c in range(3)]
mx = ':'.join(f'{v:.3f}' for v in (M[0], M[1], M[2], 0, M[3], M[4], M[5], 0, M[6], M[7], M[8]))
# grão mais leve no 'gold': memória longa (22 s) com grão forte deixava o arquivo com ~90 Mbps
grain = 14 if style == 'sepia' else 7
vf = [f"colorchannelmixer={mx}:{en}", f"vignette=angle=PI/3.2:{en}", f"noise=alls={grain}:allf=t:{en}"]
for i, fr in enumerate(post.get('flash_frames', [])):
    vf.append(f"drawbox=x=0:y=0:w=iw:h=ih:color=white@{0.75 if i == 0 else 0.35}:t=fill:"
              f"enable='eq(n,{fr - 1})'")
if post.get('fade_out'):                  # v2: entre seções é CORTE SECO (o usuário ama); fade só onde pedido
    vf.append(f"fade=t=out:st={END - 0.45:.2f}:d=0.45")
video = os.path.join(A, 'video_mudo.mp4')
if not TESTE:
    ff(['-framerate', str(FPS), '-i', os.path.join(FR, 'f_%04d.png'), '-vf', ','.join(vf), '-c:v', 'libx264',
        '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p', video])

# ---------------------------------------------------------------- áudio
ins, fc, voice_labels, voice_gains = [], [], [], []


def add_input(p, loop=False):
    if loop:
        ins.extend(['-stream_loop', '-1'])
    ins.extend(['-i', p])
    return ins.count('-i') - 1


for ln in tl['linhas']:
    if not ln.get('mp3'):
        continue
    k = add_input(ln['mp3'])
    measured = lufs(ln['mp3'])
    target = VOICE_LUFS.get(ln['voz'], -18.0)
    g = max(-15.0, min(15.0, target - measured)) if measured is not None else 0.0
    ms = int(ln['start'] * 1000)
    fc.append(f'[{k}:a]aresample=48000,volume={g:.2f}dB,adelay={ms}|{ms},asetpts=N/SR/TB,apad[v{k}]')
    voice_labels.append(f'[v{k}]')
    voice_gains.append((ln, g))
    print(f"[voz] {ln['id']:4s} {measured} LUFS -> {g:+.1f} dB")
peaks = {}
USER_SFX = SFX
OUVIDO = os.path.join(ROOT, 'audio', 'ouvido')


def sfx_path(s):
    """v2: 'arquivo' = efeito da biblioteca do usuário (caminho relativo a D:\\animeifmusic\\sfx, ou 'fatias/...'
    do ouvido, ou absoluto); 'nome' = efeito gerado por mim (audio/biblioteca/sfx/<nome>.mp3: ambientes e o que a
    biblioteca não tem)."""
    if 'arquivo' in s:
        a = s['arquivo']
        if os.path.isabs(a):
            return a
        if a.startswith('fatias'):
            return os.path.join(OUVIDO, a)
        return os.path.join(USER_SFX, a)
    return os.path.join(LIB, 'sfx', s['nome'] + '.mp3')


def is_pontual(s):
    return s.get('pontual', (not s.get('dur')) or s.get('nome') in FOLEY_LOOP)


def medir_trecho(p, filtros, dur=None):
    """O trecho EXATO que entra no mix (mesmos filtros ini/corte/tom): loudness momentânea máxima (BS.1770, janela
    400 ms), tempo até ela (pico) e duração audível."""
    import numpy as np
    from scipy.signal import lfilter
    af = 'aresample=48000,' + filtros + (f'atrim=0:{dur:.3f},' if dur else '') + 'anull'
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-af', af, '-ac', '2', '-ar', '48000', '-f', 'f32le', '-'],
                       capture_output=True)
    x = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).astype(np.float64)
    if len(x) < 10:
        return -70.0, 0.0, 0.0
    a = np.abs(x).max(axis=1)
    alive = np.nonzero(a > a.max() * 0.1)[0]          # cauda até -20 dB do pico
    comp = (alive[-1] / 48000) if len(alive) else 0.0
    y = lfilter([1.0, -2.0, 1.0], [1, -1.99004745483398, 0.99007225036621],
                lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285],
                        [1, -1.69065929318241, 0.73248077421585], x, axis=0), axis=0)
    pw = (y ** 2).sum(axis=1)
    w = 19200                                            # 400 ms
    if len(pw) < w:
        pw = np.pad(pw, (0, w - len(pw)))
    c = np.concatenate([[0], np.cumsum(pw)])
    ms_ = (c[w::480] - c[:-w:480][:len(c[w::480])]) / w
    m = -0.691 + 10 * np.log10(np.maximum(ms_, 1e-12))
    pico_t = float(np.argmax(a) / 48000)
    medir_trecho.ultimo = m                              # curva momentânea (usada para medir a voz)
    return float(m.max()), pico_t, comp


# referência REAL da voz nesta seção: mediana da loudness momentânea da fala, já com o ganho de cada linha
# (na sec03 a fala ficou ~1 dB abaixo do alvo integrado; assumir o alvo deixava os efeitos 1 dB quentes)
_vf = []
for ln, g_ in voice_gains:
    medir_trecho(ln['mp3'], '')
    mv = medir_trecho.ultimo + g_
    _vf.extend(mv[mv > VOICE_LUFS.get(ln['voz'], -18.0) - 20].tolist())
if _vf:
    import numpy as _np
    VOICE_REF = float(_np.median(_vf))
print(f'[voz] referência (mediana momentânea da fala): {VOICE_REF:.1f} LUFS')


def fala_perto(t0, t1, pad=2.0):
    return any(ln.get('mp3') and ln['start'] < t1 + pad and ln.get('end', ln['start'] + 3) > t0 - pad
               for ln in tl['linhas'])


PALAVRAS = sorted((w['t0'], w['t1'], w['w']) for ln in tl['linhas'] for w in ln.get('palavras', []))


def checar_piada(t):
    """Efeito que cai numa PAUSA entre falas: tem que colar no fim da fala anterior, não no começo da próxima."""
    ant = [w for w in PALAVRAS if w[1] <= t + 0.02]
    prox = [w for w in PALAVRAS if w[0] >= t - 0.02]
    if not ant or not prox or prox[0][0] - ant[-1][1] < 0.45:      # não é pausa (efeito no meio da frase)
        return ''
    fim, ini = ant[-1][1], prox[0][0]
    if ini - t < t - fim and ini - t < 0.5:          # mais perto da próxima frase que da piada
        return (f"fora da piada: {t - fim:+.2f}s depois de '{ant[-1][2]}' e {ini - t:.2f}s antes de '{prox[0][2]}' "
                f"(colar no fim da piada: t≈{fim + 0.15:.2f})")
    return ''


amb_labels, pon_labels, avisos, pontuais = [], [], [], []
amb_lufs = {}
for s in cues['sfx']:
    p = sfx_path(s)
    if not os.path.exists(p):
        print('[sfx] faltando', p)
        continue
    dur = s.get('dur')                     # ambiente em loop por 'dur' segundos (com fade de entrada e saída)
    k = add_input(p, loop=bool(dur))
    ms = int(max(0, s['t']) * 1000)
    pre_f = ''
    if s.get('ini'):                       # pula o silêncio/começo do arquivo
        pre_f += f"atrim=start={s['ini']:.3f},asetpts=PTS-STARTPTS,"
    if s.get('corte'):                     # corta o rabo longo (com fade curto)
        c = s['corte']
        pre_f += f"atrim=0:{c:.3f},afade=t=out:st={max(0.0, c - 0.12):.3f}:d=0.12,"
    if s.get('tom'):                       # variação de tom (+/- semitons) para não repetir igual
        r = 2 ** (s['tom'] / 12)
        pre_f += f"asetrate=48000*{r:.4f},aresample=48000,"
    lp = f'atrim=0:{dur:.3f},afade=t=in:d=0.4,afade=t=out:st={max(0.0, dur - 0.6):.3f}:d=0.6,' if dur else ''
    nome = s.get('arquivo') or s.get('nome')
    if is_pontual(s):
        mmax, pico_t, comp = medir_trecho(p, pre_f, dur)
        if 'rel' in s:
            rel = s['rel']
        elif 'db' in s:                    # intenção antiga (pico) vira desvio em volta do alvo: -20 dB = neutro
            rel = REL_VOZ + max(-4.0, min(5.0, (s['db'] + 20.0) * 0.5))
        else:
            rel = REL_VOZ
        if not fala_perto(s['t'], s['t'] + comp):
            rel += REL_SILENCIO
        rel += next((v for k_, v in AJUSTE_NOME.items() if k_ in nome), 0.0)
        sinc = checar_piada(s['t'])
        if sinc:
            avisos.append(f"{s['t']:7.2f}s {nome}: {sinc}")
        if pico_t > 0.15 and not dur and 'reverse' not in nome.lower():   # crescendo (reverse) é de propósito
            avisos.append(f"{s['t']:7.2f}s {nome}: pico {pico_t:.2f}s depois do início (alinhar o PICO à ação / 'ini')")
        # cauda: os erros do usuário foram poder/explosão/soco (> 1,5 s); stinger de tensão longo foi aprovado
        cat = nome.replace('\\', '/').split('/')[0]
        if not s.get('corte') and not dur and (comp > 3.0 or (comp > 1.5 and cat in ('poder', 'explosao', 'soco'))):
            avisos.append(f"{s['t']:7.2f}s {nome}: cauda de {comp:.1f}s sem 'corte' (cortar no fim da ação)")
        if s['t'] + comp > END + 0.05:
            avisos.append(f"{s['t']:7.2f}s {nome}: passa do fim da seção ({s['t'] + comp:.2f}s > {END:.2f}s)")
        pontuais.append(dict(k=k, s=s, nome=nome, mmax=mmax, rel=rel, pk=s['t'] + pico_t,
                             filt=f'aresample=48000,{pre_f}{lp}', ms=ms))
        pon_labels.append(f'[s{k}]')
        continue
    if p not in peaks:
        peaks[p] = peak_db(p)
    g = (s['db'] - peaks[p] if 'db' in s else 0.0) + AMB_OFFSET
    if p not in amb_lufs:
        amb_lufs[p] = lufs(p) or -70.0
    cama = amb_lufs[p] + g
    if cama < AMB_PISO and 'eerie' not in nome:          # vento sinistro é camada de baixo de outra cama
        print(f"[sfx ambiente] {s['t']:7.2f}s {nome}: cama a {cama:.1f} LUFS -> sobe para {AMB_PISO:.0f} (piso)")
        g += AMB_PISO - cama
    amb_labels.append(f'[s{k}]')
    # 05/12: asetpts=N/SR/TB depois do adelay: com entrada em loop (-stream_loop) o atraso virava só carimbo de tempo e o
    # wav do stem saía sem o começo (SFX/música adiantados no Premiere). Renumerar os quadros grava o silêncio de verdade.
    fc.append(f'[{k}:a]aresample=48000,{pre_f}{lp}volume={g:.2f}dB,adelay={ms}|{ms},asetpts=N/SR/TB,apad[s{k}]')
# 2ª passada: efeitos empilhados (picos a menos de 0,25 s) somam volume; cada um desce 10·log10(n)
import math
for e in pontuais:
    n = sum(abs(o['pk'] - e['pk']) < 0.25 for o in pontuais)
    g = max(-30.0, min(30.0, VOICE_REF + e['rel'] - e['mmax'] - 10 * math.log10(n)))
    print(f"[sfx pontual] {e['s']['t']:7.2f}s {e['nome'][:40]:40s} loud {e['mmax']:6.1f} -> {e['mmax'] + g:6.1f} LUFS "
          f"(voz {VOICE_REF:.1f}, rel {e['rel']:+.1f}{f', empilhado x{n}' if n > 1 else ''})")
    fc.append(f"[{e['k']}:a]{e['filt']}volume={g:.2f}dB,adelay={e['ms']}|{e['ms']},asetpts=N/SR/TB,apad[s{e['k']}]")
for a_ in avisos:
    print('[sfx AVISO]', a_)


def bus(labels, name):
    if labels:
                fc.append(''.join(labels) + f'amix=inputs={len(labels)}:normalize=0,atrim=0:{END}[{name}]')
    else:
        fc.append(f'anullsrc=r=48000:cl=stereo,atrim=0:{END}[{name}]')

# ---- música (v2): faixas da biblioteca do usuário, com fade, nível relativo à voz e DUCKING automático pela voz
mus_labels = []
for i, m in enumerate(cues.get('musica', [])):
    p = m['arquivo'] if os.path.isabs(m['arquivo']) else os.path.join(MUSIC, m['arquivo'])
    k = add_input(p, loop=True)
    meas = lufs(p) if p not in peaks else peaks[p]
    peaks[p] = meas
    g = m.get('lufs', -27.0) + MUSIC_OFFSET - (meas or -13.0)   # música de fundo (depois do ducking fica ~12 dB abaixo da voz)
    d = m['dur']
    fi, fo = m.get('fade_in', 0.8), m.get('fade_out', 1.0)
    ms = int(max(0, m['t']) * 1000)
    fc.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=start={m.get('ini', 0):.3f},asetpts=PTS-STARTPTS,atrim=0:{d:.3f},"
              f"afade=t=in:d={fi:.2f},afade=t=out:st={max(0.0, d - fo):.3f}:d={fo:.2f},volume={g:.2f}dB,"
              f"adelay={ms}|{ms},asetpts=N/SR/TB,apad[m{i}]")
    mus_labels.append(f'[m{i}]')

fc.append(''.join(voice_labels) + f'amix=inputs={len(voice_labels)}:normalize=0,atrim=0:{END}[vo]')
fc.append('[vo]asplit=4[vo1][vo2][vkey1][vkey2]')
# ambiente: compressor leve chaveado pela voz (a cama abre espaço para a fala)
bus(amb_labels, 'ambraw')
fc.append('[ambraw][vkey1]sidechaincompress=threshold=0.06:ratio=3:attack=8:release=280:makeup=1[amb]')
fc.append('[amb]asplit=2[amb1][amb2]')
# pontual: SEM compressor (o nível já é relativo à voz; o compressor é que sumia com os efeitos)
bus(pon_labels, 'pon')
fc.append('[pon]asplit=2[pon1][pon2]')
fc.append('[amb2][pon2]amix=inputs=2:normalize=0[fx]')
fc.append('[fx]asplit=3[fx1][fx2][fx3]')
if mus_labels:
    fc.append(''.join(mus_labels) + f'amix=inputs={len(mus_labels)}:normalize=0,atrim=0:{END}[muraw]')
    fc.append(f'[vkey2]apad[vk2p];[muraw][vk2p]sidechaincompress=threshold=0.04:ratio=5:attack=20:release=450:makeup=1,atrim=0:{END}[mu]')
else:
    fc.append(f'anullsrc=r=48000:cl=stereo,atrim=0:{END}[mu0];[vkey2]anullsink;[mu0]anull[mu]')
fc.append('[mu]asplit=2[mu1][mu2]')
PA = OUT if TESTE else A                 # no teste, os intermediários também ficam fora de audio/<secao>
pre = (os.path.join(PA, f'pre_voz{"_" + SEC if TESTE else ""}.wav'),
       os.path.join(PA, f'pre_sfx{"_" + SEC if TESTE else ""}.wav'),
       os.path.join(PA, f'pre_musica{"_" + SEC if TESTE else ""}.wav'),
       os.path.join(PA, f'pre_mix{"_" + SEC if TESTE else ""}.wav'),
       os.path.join(PA, f'pre_sfx_ambiente{"_" + SEC if TESTE else ""}.wav'),
       os.path.join(PA, f'pre_sfx_pontual{"_" + SEC if TESTE else ""}.wav'))
fc.append('[vo2][fx2][mu2]amix=inputs=3:normalize=0[mx]')
fc.append('[fx3]anullsink')
ff(ins + ['-filter_complex', ';'.join(fc), '-map', '[vo1]', '-ar', '48000', '-c:a', 'pcm_s24le', pre[0],
          '-map', '[fx1]', '-ar', '48000', '-c:a', 'pcm_s24le', pre[1],
          '-map', '[mu1]', '-ar', '48000', '-c:a', 'pcm_s24le', pre[2],
          '-map', '[mx]', '-ar', '48000', '-c:a', 'pcm_s24le', pre[3],
          '-map', '[amb1]', '-ar', '48000', '-c:a', 'pcm_s24le', pre[4],
          '-map', '[pon1]', '-ar', '48000', '-c:a', 'pcm_s24le', pre[5]])

# master: ganho FIXO até -14 LUFS (medido na mixagem) + limitador só nos picos; stems com o mesmo ganho
gain = MASTER_LUFS - lufs(pre[3])
lim = 'alimiter=limit=0.76:attack=1:release=60:level=disabled'
print(f'[master] ganho fixo {gain:+.1f} dB')
mix = os.path.join(PA, f'mix_{SEC}.wav' if TESTE else 'mix.wav')
ff(['-i', pre[3], '-af', f'volume={gain:.2f}dB,{lim}', '-ar', '48000', mix])
for src, name in ((pre[0], 'voz'), (pre[1], 'sfx'), (pre[2], 'musica'), (pre[4], 'sfx_ambiente'),
                  (pre[5], 'sfx_pontual')):
    ff(['-i', src, '-af', f'volume={gain:.2f}dB,{lim}', '-ar', '48000', '-c:a', 'pcm_s24le',
        os.path.join(OUT, f'{SEC}_{name}.wav')])
if TESTE:
    print('[teste] só áudio em', OUT)
    sys.exit(0)

final = os.path.join(OUT, f'{SEC}.mp4')
ff(['-i', video, '-i', mix, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart',
    final])
print('[final]', final, '| master', lufs(final), 'LUFS')
