"""ElevenLabs: narração com tempos por palavra, SFX e música, com rotação de contas.

Uso (a partir de D:\\medieval):
  python biblioteca/ferramentas/el_audio.py tts   <falas.json> <pasta>
  python biblioteca/ferramentas/el_audio.py sfx   <lista.json> <pasta_sfx>
  python biblioteca/ferramentas/el_audio.py musica <prompt.json> <saida.mp3>

  falas.json  = [{"id", "voz": voice_id, "texto", "tag": "excited" (opcional)}]
  lista.json  = [{"arquivo": "criaturas/rugido.mp3", "prompt", "dur": s}]
  prompt.json = {"prompt", "ms"}

Nada é pago duas vezes: arquivo existente com o mesmo pedido é reaproveitado.
Quota esgotada -> conta marcada "sem_credito" e troca para a próxima. Qualquer outro erro para tudo.
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHAVES = os.path.join(RAIZ, '.secrets', 'elevenlabs_keys.json')
API = 'https://api.elevenlabs.io'
MODELO_TTS = 'eleven_v4'


class Falha(Exception):
    def __init__(self, codigo, status, mensagem):
        super().__init__(f'{codigo} {status}: {mensagem}')
        self.codigo, self.status = codigo, status


def _post(caminho, corpo):
    """POST com rotação de contas. Devolve (bytes, conta)."""
    dados = json.load(open(CHAVES, encoding='utf-8'))
    for conta in dados['chaves']:
        if conta['status'] != 'ativa':
            continue
        req = urllib.request.Request(
            API + caminho, data=json.dumps(corpo).encode('utf-8'),
            headers={'xi-api-key': conta['chave'], 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read(), conta['conta']
        except urllib.error.HTTPError as e:
            bruto = e.read().decode('utf-8', 'replace')
            try:
                det = json.loads(bruto).get('detail', {})
                status, msg = det.get('status') or det.get('code'), det.get('message')
            except (ValueError, AttributeError):
                status, msg = None, bruto[:300]
            if status != 'quota_exceeded':
                raise Falha(e.code, status, msg)
            # Quota insuficiente para ESTE pedido; só marca a conta se ela estiver quase zerada.
            print(f"[conta {conta['conta']}] sem credito para este pedido: {msg}")
            if _restante(conta['chave']) < 100:
                conta['status'] = 'sem_credito'
                with open(CHAVES, 'w', encoding='utf-8') as fh:
                    json.dump(dados, fh, ensure_ascii=False, indent=2)
    raise Falha(0, 'todas_sem_credito', 'nenhuma conta ativa tem credito para o pedido')


def _restante(chave):
    req = urllib.request.Request(API + '/v1/user/subscription', headers={'xi-api-key': chave})
    with urllib.request.urlopen(req, timeout=30) as r:
        j = json.load(r)
    return j['character_limit'] - j['character_count']


def _ja_feito(arquivo, pedido):
    meta = arquivo + '.json'
    if os.path.exists(arquivo) and os.path.exists(meta):
        return json.load(open(meta, encoding='utf-8')).get('pedido') == pedido
    return False


def _salvar(arquivo, audio, meta):
    os.makedirs(os.path.dirname(os.path.abspath(arquivo)), exist_ok=True)
    with open(arquivo, 'wb') as fh:
        fh.write(audio)
    with open(arquivo + '.json', 'w', encoding='utf-8') as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)


def _palavras(al):
    """Tempos por caractere -> por palavra, ignorando as tags de emoção entre colchetes."""
    saida, atual, t0, t1, tag = [], '', None, None, False
    for ch, ini, fim in zip(al['characters'], al['character_start_times_seconds'],
                            al['character_end_times_seconds']):
        if ch == '[':
            tag = True
        if tag:
            tag = ch != ']'
            continue
        if ch.isspace():
            if atual:
                saida.append({'w': atual, 't0': t0, 't1': t1})
            atual, t0 = '', None
            continue
        if t0 is None:
            t0 = ini
        atual += ch
        t1 = fim
    if atual:
        saida.append({'w': atual, 't0': t0, 't1': t1})
    return saida


def tts(falas, pasta):
    resumo = []
    for i, f in enumerate(falas):
        texto = f"[{f['tag']}] {f['texto']}" if f.get('tag') else f['texto']
        pedido = {'voz': f['voz'], 'texto': texto, 'modelo': MODELO_TTS}
        mp3 = os.path.join(pasta, f"{f['id']}.mp3")
        if f.get('velocidade'):
            pedido['velocidade'] = f['velocidade']
        if not _ja_feito(mp3, pedido):
            corpo = {'text': texto, 'model_id': MODELO_TTS}
            if f.get('velocidade'):
                corpo['voice_settings'] = {'speed': f['velocidade']}
            if i > 0 and falas[i - 1]['voz'] == f['voz']:
                corpo['previous_text'] = falas[i - 1]['texto']
            if i + 1 < len(falas) and falas[i + 1]['voz'] == f['voz']:
                corpo['next_text'] = falas[i + 1]['texto']
            bruto, conta = _post(f"/v1/text-to-speech/{f['voz']}/with-timestamps?output_format=mp3_44100_128", corpo)
            r = json.loads(bruto)
            _salvar(mp3, base64.b64decode(r['audio_base64']),
                    {'pedido': pedido, 'conta': conta, 'palavras': _palavras(r['alignment'])})
            print(f"[tts] {f['id']} (conta {conta})")
        meta = json.load(open(mp3 + '.json', encoding='utf-8'))
        resumo.append({'id': f['id'], 'texto': f['texto'], 'mp3': mp3, 'palavras': meta['palavras']})
    with open(os.path.join(pasta, 'tempos.json'), 'w', encoding='utf-8') as fh:
        json.dump(resumo, fh, ensure_ascii=False, indent=1)


def sfx(lista, pasta):
    for f in lista:
        arq = os.path.join(pasta, f['arquivo'])
        pedido = {'prompt': f['prompt'], 'dur': f['dur']}
        if _ja_feito(arq, pedido):
            continue
        audio, conta = _post('/v1/sound-generation?output_format=mp3_44100_128',
                             {'text': f['prompt'], 'duration_seconds': f['dur'], 'prompt_influence': 0.5})
        _salvar(arq, audio, {'pedido': pedido, 'conta': conta})
        print(f"[sfx] {f['arquivo']} (conta {conta})")


def musica(p, saida):
    pedido = {'prompt': p['prompt'], 'ms': p['ms']}
    if _ja_feito(saida, pedido):
        return
    audio, conta = _post('/v1/music?output_format=mp3_44100_128',
                         {'prompt': p['prompt'], 'music_length_ms': p['ms'], 'force_instrumental': True})
    _salvar(saida, audio, {'pedido': pedido, 'conta': conta})
    print(f'[musica] {saida} (conta {conta})')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    cmd, entrada, destino = sys.argv[1:4]
    try:
        {'tts': tts, 'sfx': sfx, 'musica': musica}[cmd](json.load(open(entrada, encoding='utf-8')), destino)
    except Falha as erro:
        print('PAROU:', erro)
        sys.exit(2)
