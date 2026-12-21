"""portoes.py: TODAS as checagens automáticas de uma seção num comando só, com resumo curto (20/11/2026).

Uso:  python producao/portoes.py secXX              (lê o que já existe; rápido)
      python producao/portoes.py secXX --pronuncia  (roda também a pronúncia: ~30–40 s por fala na CPU)
      python producao/portoes.py secXX --sem-video  (antes do render: só pronúncia, SFX e olho)

Portões (cada um PASSA, REPROVA ou FALTA):
  pronúncia   audio/secXX/pronuncia.json (ok e mais novo que os mp3)        -> audio/conferir_pronuncia.py
  sfx_regras  cues.json: tela=, LITERAL, EXCESSO                           -> producao/conferir_sfx.py
  olho_rig    renders/secXX/olho_rig*.txt: nenhum sev3                     -> blender/lib/olho_rig.py
  qa_video    renders/final/secXX.mp4: pisca, congelado, preto, LUFS...    -> producao/qa_video.py
  sincronia   SFX no quadro da ação (aviso: SEM_IMAGEM pode ser pop/piada) -> audio/ouvido/ritmo.py
Detalhes ficam nos arquivos de cada ferramenta; aqui só o resumo (economia de tokens). Sai com 1 se algo reprovou.
"""
import contextlib
import glob
import io
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'producao'))
sys.path.insert(0, os.path.join(ROOT, 'audio', 'ouvido'))


def pronuncia(sec, rodar):
    pasta = os.path.join(ROOT, 'audio', sec)
    if rodar:
        subprocess.run([sys.executable, '-u', os.path.join(ROOT, 'audio', 'conferir_pronuncia.py'), sec],
                       capture_output=True)
    p = os.path.join(pasta, 'pronuncia.json')
    if not os.path.exists(p):
        return 'FALTA', 'nunca conferida (use --pronuncia)'
    r = json.load(open(p, encoding='utf-8'))
    novo = max((os.path.getmtime(m) for m in glob.glob(os.path.join(pasta, '*.mp3'))), default=0)
    if novo > r.get('quando', 0) + 1:
        return 'FALTA', 'falas mais novas que a conferência (use --pronuncia)'
    if not r.get('ok'):
        return 'REPROVA', f"{r.get('falhas')} problema(s); variando: {', '.join(r.get('nomes_variando') or []) or '-'}"
    return 'PASSA', f"{r.get('falas')} falas"


def sfx_regras(sec):
    from conferir_sfx import conferir
    cues, tl = (os.path.join(ROOT, 'audio', sec, f) for f in ('cues.json', 'timeline.json'))
    if not (os.path.exists(cues) and os.path.exists(tl)):
        return 'FALTA', 'sem cues/timeline'
    pasta, acoes = os.path.join(ROOT, 'renders', sec), []       # janelas de ação: mesma isenção do secXX_audio.py
    for f in (sorted(os.listdir(pasta)) if os.path.isdir(pasta) else []):
        if f.startswith('edit') and f.endswith('.json'):
            acoes += json.load(open(os.path.join(pasta, f))).get('acoes', [])
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        probs = conferir(json.load(open(cues, encoding='utf-8'))['sfx'], json.load(open(tl, encoding='utf-8'))['linhas'],
                         acoes, False, sec)
    tipos = {}
    for t, *_ in probs:
        tipos[t] = tipos.get(t, 0) + 1
    graves = tipos.get('LITERAL', 0) + tipos.get('EXCESSO', 0)
    txt = ', '.join(f'{k} {v}' for k, v in tipos.items()) or 'ok'
    return ('REPROVA' if graves else 'AVISO' if probs else 'PASSA'), txt


def olho_rig(sec):
    arqs = glob.glob(os.path.join(ROOT, 'renders', sec, 'olho_rig*.txt'))
    if not arqs:
        return 'FALTA', 'sem olho_rig.txt (cena em sprite? então vale o olho clássico)'
    linhas = [l for a in arqs for l in open(a, encoding='utf-8') if l.startswith('sev3')]
    if not linhas:
        return 'PASSA', 'nenhum sev3'
    tipos = {}
    for l in linhas:
        k = l.split()[1]
        tipos[k] = tipos.get(k, 0) + 1
    return 'REPROVA', ', '.join(f'{k} {v}' for k, v in tipos.items())


def qa_video(sec):
    mp4 = os.path.join(ROOT, 'renders', 'final', f'{sec}.mp4')
    if not os.path.exists(mp4):
        return 'FALTA', 'sem renders/final/' + sec + '.mp4'
    out = os.path.join(ROOT, 'renders', 'olho', f'qa_{sec}.json')
    subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'producao', 'qa_video.py'), mp4, '--json', out],
                   capture_output=True)
    r = json.load(open(out, encoding='utf-8'))
    pr = r.get('problemas', [])
    pisca = [p for p in pr if p.startswith('pisca')]
    if not pr:
        return 'PASSA', f"{len(r.get('avisos', []))} aviso(s)"
    resumo = '; '.join(re.sub(r' —.*', '', p) for p in (pisca + [p for p in pr if p not in pisca])[:3])
    return 'REPROVA', f'{len(pr)}: {resumo}' + (' ...' if len(pr) > 3 else '')


def sincronia(sec):
    if not os.path.exists(os.path.join(ROOT, 'renders', 'final', f'{sec}_sfx_pontual.wav')):
        return 'FALTA', 'sem stem de SFX pontual'
    import ritmo
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        r = ritmo.sincronia(sec)
    n = sum(len(v) for v in r.values()) or 1
    fora = len(r['ADIANTADO']) + len(r['ATRASADO'])
    txt = f"{len(r['OK'])}/{n} no quadro, {fora} fora do quadro, {len(r['SEM_IMAGEM'])} sem imagem"
    return ('AVISO' if fora or r['SEM_IMAGEM'] else 'PASSA'), txt


def png_em_cena(sec):
    """Personagem do anime como PNG dentro do cenário 3D = reprova (regra do usuário, repetida 2x em 29/11)."""
    import re
    arq = os.path.join(ROOT, 'blender', 'secoes', f'{sec}.py')
    if not os.path.exists(arq):
        return 'FALTA', 'cena não existe'
    txt = open(arq, encoding='utf-8').read()
    ruins = [m.group(0)[:60] for m in re.finditer(r'figurinha\([^)]*\)', txt)
             if not re.search(r"uso\s*=\s*['\"](cartaz|estandarte|quadro|motion)['\"]", m.group(0))]
    if ruins:
        return 'REPROVA', f'{len(ruins)} figurinha(s) PNG sem uso de cartaz/estandarte/motion: personagem = sprite'
    return 'PASSA', 'nenhum personagem PNG no cenário'


def quadros_velhos(sec):
    """Quadros renderizados ANTES da última mudança da cena ou do cenário que ela importa (v07, 03/12: o 'N' de MUZAN
    corrigido em sets_v07_sala.py continuou cortado porque os quadros da sec01 eram de antes da correção)."""
    import glob
    import re
    arq = os.path.join(ROOT, 'blender', 'secoes', f'{sec}.py')
    qs = glob.glob(os.path.join(ROOT, 'renders', sec, 'f_*.png'))
    if not os.path.exists(arq) or not qs:
        return 'FALTA', 'sem cena ou sem quadros'
    txt = open(arq, encoding='utf-8').read()
    mods = set()
    for m in re.finditer(r'from lib import ([^\n#]+)', txt):
        mods |= {p.strip().split(' ')[0] for p in m.group(1).split(',')}
    fontes = [arq] + [os.path.join(ROOT, 'blender', 'lib', f'{n}.py') for n in mods if n.startswith('sets')]
    fontes = [f for f in fontes if os.path.exists(f)]
    novo = max(fontes, key=os.path.getmtime)
    velho = min(os.path.getmtime(q) for q in qs)
    if os.path.getmtime(novo) > velho:
        return 'AVISO', f'{os.path.basename(novo)} mudou depois de parte dos quadros: renderizar de novo o trecho'
    return 'PASSA', 'quadros mais novos que a cena e o cenário'


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    sec = sys.argv[1]
    rodar = '--pronuncia' in sys.argv
    sem_video = '--sem-video' in sys.argv
    checks = [('pronúncia', lambda: pronuncia(sec, rodar)), ('sfx_regras', lambda: sfx_regras(sec)),
              ('olho_rig', lambda: olho_rig(sec)), ('png_em_cena', lambda: png_em_cena(sec)),
              ('quadros', lambda: quadros_velhos(sec))]
    if not sem_video:
        checks += [('qa_video', lambda: qa_video(sec)), ('sincronia', lambda: sincronia(sec))]
    reprovou = False
    print(f'[portões {sec}]')
    for nome, fn in checks:
        try:
            st, txt = fn()
        except Exception as e:                                   # uma checagem quebrada não esconde as outras
            st, txt = 'ERRO', f'{type(e).__name__}: {e}'
        reprovou |= st in ('REPROVA', 'ERRO')
        print(f'  {nome:11s} {st:8s} {txt}')
    print('  => ' + ('REPROVADO: corrigir antes de renderizar/entregar' if reprovou else 'liberado'))
    sys.exit(1 if reprovou else 0)


if __name__ == '__main__':
    main()
