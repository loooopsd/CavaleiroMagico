"""olho_design.py: o "olho de editor". Mede regras de design/retenção num vídeo JÁ EXPORTADO.

Complementa o olho espacial (blender/lib/olho.py, que mede a geometria no Blender). Este aqui olha o mp4 final,
como um espectador/editor, e mede o que dá para medir das regras de design do SOP (pesquisa/05-regras-design-youtube.md):

  - ritmo: cortes, duração dos planos, trechos "parados" (sem movimento de câmera nem de personagem)
  - hierarquia de movimento: o que mexe mais, o centro (assunto) ou a borda (fundo)?
  - hierarquia visual: o assunto "salta"? (mapa de saliência por contraste de cor, Achanta 2009)
  - cor 60/30/10: proporção das 3 famílias de cor dominantes + se o "10%" cai no assunto
  - desfoque usado para separar (borda borrada x centro nítido), barras pretas, resolução/fps
  - folhas de contato (1 quadro/s) para a revisão a olho: comunicação em um quadro, tema, consistência

Uso:
  python -I blender/tools/olho_design.py renders/final/video_completo.mp4 [capitulos.txt] [--sem-folhas]
Saída: renders/olho/design/<nome>/ (resumo.txt, medidas.json, por_segundo.csv, folhas/folha_XX.jpg)
Os números são INDÍCIOS: confirmar sempre nas folhas antes de concluir.
"""
import json, os, subprocess, sys, re
import numpy as np
import cv2

sys.stdout.reconfigure(encoding='utf-8')
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
VIDEO = ARGS[0]
CAPS = ARGS[1] if len(ARGS) > 1 else re.sub(r'\.mp4$', '_capitulos.txt', VIDEO)
FOLHAS = '--sem-folhas' not in sys.argv
NOME = os.path.splitext(os.path.basename(VIDEO))[0]
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(RAIZ, 'renders', 'olho', 'design', NOME)
os.makedirs(os.path.join(OUT, 'folhas'), exist_ok=True)

# limiares (calibrados no piloto; ver resumo)
PARADO_MOV = 0.06      # px/quadro a 160 px de largura: abaixo disso nada se mexe de verdade
PARADO_MIN = 2.0       # s: trecho parado que já pesa (o SOP: 5 s parado "mata o ritmo")
CORTE_CORR = 0.55      # correlação de histograma abaixo disso = corte


def probe(v):
    o = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                        'stream=width,height,r_frame_rate:format=duration', '-of', 'json', v],
                       capture_output=True, text=True).stdout
    j = json.loads(o)
    s = j['streams'][0]
    n, d = s['r_frame_rate'].split('/')
    return int(s['width']), int(s['height']), float(n) / float(d), float(j['format']['duration'])


def frames(v, fps, w, h):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', v, '-vf', f'fps={fps},scale={w}:{h}:flags=area',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    n = w * h * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    p.wait()


def capitulos(path):
    caps = []
    if os.path.exists(path):
        for ln in open(path, encoding='utf-8', errors='replace'):
            m = re.match(r'\s*(\d+):(\d+\.\d+)\s+(\S+)\s+(.*?)\s+\(', ln)
            if m:
                caps.append((int(m[1]) * 60 + float(m[2]), m[3], m[4]))
    return caps


def secao(t, caps):
    s = caps[0][1] if caps else '-'
    for t0, nome, _ in caps:
        if t >= t0 - 1e-6:
            s = nome
    return s


def mmss(t):
    return f'{int(t // 60)}:{t % 60:05.2f}'


# ---------------------------------------------------------------- passada A: 10 q/s, 160x90 (movimento, cortes)
def passada_movimento(v):
    prev = None; ph = None
    out = []
    cx0, cx1, cy0, cy1 = 40, 120, 22, 68          # caixa central (metade da largura e da altura)
    mask_c = np.zeros((90, 160), bool); mask_c[cy0:cy1, cx0:cx1] = True
    for i, f in enumerate(frames(v, 10, 160, 90)):
        g = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)
        hsv = cv2.cvtColor(f, cv2.COLOR_RGB2HSV)
        h = cv2.calcHist([hsv], [0, 1], None, [24, 16], [0, 180, 0, 256]); cv2.normalize(h, h)
        rec = {'t': i / 10}
        if prev is not None:
            corr = float(cv2.compareHist(ph, h, cv2.HISTCMP_CORREL))
            fl = cv2.calcOpticalFlowFarneback(prev, g, None, 0.5, 3, 9, 3, 5, 1.1, 0)
            mag = np.linalg.norm(fl, axis=2)
            glob = np.median(fl.reshape(-1, 2), axis=0)            # movimento de câmera (dominante)
            res = np.linalg.norm(fl - glob, axis=2)                # o que se mexe além da câmera
            rec.update(corr=corr, mov=float(mag.mean()) / 3, cam=float(np.linalg.norm(glob)) / 3,
                       res_c=float(res[mask_c].mean()) / 3, res_b=float(res[~mask_c].mean()) / 3,
                       dif=float(np.abs(g.astype(int) - prev.astype(int)).mean()))
        out.append(rec)
        prev, ph = g, h
    return out   # mov/cam/res em px por quadro de 30 q/s (dividido por 3 porque a amostra é 10 q/s)


# ---------------------------------------------------------------- passada B: 1 q/s, 480x270 (composição, cor)
def saliencia(lab):
    """Achanta (frequency-tuned): distância de cada pixel (suavizado) à cor média do quadro."""
    b = cv2.GaussianBlur(lab, (5, 5), 0)
    m = lab.reshape(-1, 3).mean(0)
    s = np.linalg.norm(b - m, axis=2)
    return s / (s.max() + 1e-6)


def familias_cor(lab_small):
    """k-means k=6 em Lab, depois junta grupos parecidos (ΔE<18) em 'famílias'. Devolve [(fração, Lab, idx)]."""
    px = lab_small.reshape(-1, 3).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, lab_idx, cent = cv2.kmeans(px, 6, None, crit, 2, cv2.KMEANS_PP_CENTERS)
    lab_idx = lab_idx.ravel()
    frac = np.bincount(lab_idx, minlength=6) / len(lab_idx)
    ordem = list(np.argsort(-frac))
    grupo = {}
    fams = []
    for k in ordem:
        for f in fams:
            if np.linalg.norm(cent[k] - f['c']) < 18:
                f['ks'].append(k); f['fr'] += frac[k]; grupo[k] = f; break
        else:
            f = {'c': cent[k].copy(), 'ks': [k], 'fr': frac[k]}; fams.append(f); grupo[k] = f
    fams.sort(key=lambda f: -f['fr'])
    fam_idx = np.zeros_like(lab_idx)
    for j, f in enumerate(fams):
        for k in f['ks']:
            fam_idx[lab_idx == k] = j
    return fams, fam_idx


def passada_composicao(v, thumbs):
    out = []
    H, W = 270, 480
    yy, xx = np.mgrid[0:H, 0:W]
    centro = np.zeros((H, W), bool); centro[H // 4:3 * H // 4, W // 4:3 * W // 4] = True
    for i, f in enumerate(frames(v, 1, W, H)):
        if thumbs is not None:
            thumbs.append(cv2.resize(f, (320, 180), interpolation=cv2.INTER_AREA))
        lab = cv2.cvtColor(f.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)
        g = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)
        s = saliencia(lab)
        tot = s.sum() + 1e-6
        thr = np.quantile(s, 0.90)
        top = s >= thr
        conc = float(s[top].sum() / tot)                     # 0,10 = espalhado; >0,30 = assunto bem destacado
        cxs = float((s * xx).sum() / tot / W); cys = float((s * yy).sum() / tot / H)
        # desfoque: nitidez (variância do Laplaciano) borda x centro
        lap = cv2.Laplacian(g, cv2.CV_64F)
        nit_c = float(lap[centro].var()); nit_b = float(lap[~centro].var())
        # contraste assunto x fundo (ΔE entre a média do topo de saliência e o resto)
        de = float(np.linalg.norm(lab[top].mean(0) - lab[~top].mean(0)))
        # bordas = "bagunça" (densidade de contornos)
        ed = cv2.Canny(g, 80, 160)
        bag = float((ed > 0).mean())
        # cor 60/30/10
        sm = cv2.resize(lab, (96, 54), interpolation=cv2.INTER_AREA)
        fams, fidx = familias_cor(sm)
        fr = [float(x['fr']) for x in fams] + [0, 0, 0]
        s_sm = cv2.resize(s, (96, 54), interpolation=cv2.INTER_AREA).ravel()
        top_sm = s_sm >= np.quantile(s_sm, 0.90)
        # "lift" do destaque: as famílias pequenas (3ª em diante) aparecem mais no assunto do que no quadro?
        acento = fidx >= 2
        lift = float((acento & top_sm).mean() / max(acento.mean() * top_sm.mean(), 1e-6)) if acento.any() else 0.0
        sat = float(cv2.cvtColor(f, cv2.COLOR_RGB2HSV)[..., 1].mean() / 255)
        luz = float(g.mean() / 255)
        barras = bool(g[:6].mean() < 6 and g[-6:].mean() < 6 and g[20:-20].mean() > 20)
        out.append(dict(t=i, conc=conc, cx=cxs, cy=cys, nit_c=nit_c, nit_b=nit_b, dE=de, bag=bag,
                        f1=fr[0], f2=fr[1], f3=fr[2], resto=float(max(0, 1 - fr[0] - fr[1] - fr[2])),
                        nfam=int(sum(1 for x in fr if x >= 0.05)), lift=lift, sat=sat, luz=luz, barras=barras))
    return out


def regra_603010(r):
    return 0.45 <= r['f1'] <= 0.75 and 0.15 <= r['f2'] <= 0.40 and 0.04 <= r['f3'] <= 0.20 and r['resto'] <= 0.12


def folhas(thumbs, caps):
    n_por = 30
    for k in range(0, len(thumbs), n_por):
        blk = thumbs[k:k + n_por]
        cols = 6; rows = (len(blk) + cols - 1) // cols
        sheet = np.full((rows * 196, cols * 320, 3), 20, np.uint8)
        for j, th in enumerate(blk):
            t = k + j
            r, c = divmod(j, cols)
            im = cv2.cvtColor(th, cv2.COLOR_RGB2BGR).copy()
            lab = f'{mmss(t)[:-3]} {secao(t, caps)}'
            cv2.rectangle(im, (0, 0), (150, 20), (0, 0, 0), -1)
            cv2.putText(im, lab, (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
            sheet[r * 196:r * 196 + 180, c * 320:(c + 1) * 320] = im
        cv2.imwrite(os.path.join(OUT, 'folhas', f'folha_{k // n_por:02d}.jpg'), sheet, [cv2.IMWRITE_JPEG_QUALITY, 82])


def main():
    W, H, FPS, DUR = probe(VIDEO)
    caps = capitulos(CAPS)
    print(f'{VIDEO}: {W}x{H} {FPS:.0f} q/s {mmss(DUR)}')
    bruto = os.path.join(OUT, 'movimento_bruto.json')
    if '--reusar' in sys.argv and os.path.exists(bruto):
        mv = json.load(open(bruto))            # reaproveita a passada lenta (só para recalibrar limiares)
    else:
        mv = passada_movimento(VIDEO)
    print('movimento ok', len(mv))
    thumbs = [] if FOLHAS else None
    cp = passada_composicao(VIDEO, thumbs)
    print('composição ok', len(cp))
    if FOLHAS:
        folhas(thumbs, caps)

    json.dump(mv, open(os.path.join(OUT, 'movimento_bruto.json'), 'w'))
    # ---- cortes e planos: histograma muda muito OU a diferença salta bem acima dos vizinhos (mesmo cenário dos dois
    # lados do corte não muda o histograma; o salto de diferença pega). Movimento de câmera rápido sobe a diferença
    # de forma contínua, por isso comparar com a mediana dos vizinhos (±1 s, sem o próprio quadro).
    difs = np.array([r.get('dif', 0) for r in mv])
    cortes = []
    for i, r in enumerate(mv[1:], 1):
        viz = difs[max(1, i - 10):i]          # só os quadros ANTERIORES: corte = salto; câmera rápida = rampa
        base = float(np.median(viz)) if len(viz) else 0
        if (r['corr'] < CORTE_CORR and r['dif'] > 8) or (r['dif'] > 12 and r['dif'] > 3.5 * base + 4):
            cortes.append(r['t'])
    cortes2 = []
    for t in cortes:                       # junta cortes a < 0,3 s (flash, fade)
        if not cortes2 or t - cortes2[-1] > 0.3:
            cortes2.append(t)
    lim = [0.0] + cortes2 + [DUR]
    planos = [(lim[i], lim[i + 1] - lim[i]) for i in range(len(lim) - 1)]
    dur_pl = np.array([d for _, d in planos])

    # ---- trechos parados
    parados = []; ini = None
    for r in mv[1:]:
        quieto = r['mov'] < PARADO_MOV
        if quieto and ini is None:
            ini = r['t']
        if not quieto and ini is not None:
            if r['t'] - ini >= PARADO_MIN:
                parados.append((ini, r['t'] - ini))
            ini = None
    if ini is not None and DUR - ini >= PARADO_MIN:
        parados.append((ini, DUR - ini))

    # ---- hierarquia de movimento (só quando algo se mexe além da câmera)
    hm = [r for r in mv[1:] if r['res_b'] + r['res_c'] > 0.15 and r['corr'] > CORTE_CORR]
    borda_vence = [r for r in hm if r['res_b'] > 1.5 * r['res_c']]

    # ---- composição
    def stats(chave, rows=cp):
        a = np.array([r[chave] for r in rows]); return float(np.median(a)), float(np.percentile(a, 10)), float(np.percentile(a, 90))
    fit = [regra_603010(r) for r in cp]
    fraco_foco = [r for r in cp if r['conc'] < 0.20 and r['luz'] > 0.08]
    blur_sep = [r for r in cp if r['nit_b'] < 0.25 * r['nit_c'] and r['nit_c'] > 50]
    barras = [r['t'] for r in cp if r['barras']]

    # ---- por seção
    por_sec = {}
    for t0, nome, titulo in caps or [(0, '-', '')]:
        t1 = next((c[0] for c in caps if c[0] > t0), DUR) if caps else DUR
        pl = [d for s, d in planos if t0 <= s < t1]
        c_ = [r for r in cp if t0 <= r['t'] < t1]
        m_ = [r for r in mv[1:] if t0 <= r['t'] < t1]
        par = sum(min(d, t1 - s) for s, d in parados if t0 <= s < t1)
        por_sec[nome] = dict(titulo=titulo, dur=round(t1 - t0, 1), planos=len(pl),
                             plano_medio=round(float(np.mean(pl)), 2) if pl else None,
                             plano_max=round(float(max(pl)), 1) if pl else None,
                             parado_s=round(par, 1),
                             mov_mediano=round(float(np.median([r['mov'] for r in m_])), 3) if m_ else None,
                             cam_pct=round(100 * float(np.mean([r['cam'] > 0.1 for r in m_])), 0) if m_ else None,
                             foco_mediano=round(float(np.median([r['conc'] for r in c_])), 3) if c_ else None,
                             cor_603010_pct=round(100 * float(np.mean([regra_603010(r) for r in c_])), 0) if c_ else None,
                             nfam_mediano=float(np.median([r['nfam'] for r in c_])) if c_ else None,
                             dE_mediano=round(float(np.median([r['dE'] for r in c_])), 1) if c_ else None)

    med = dict(video=VIDEO, w=W, h=H, fps=FPS, dur=DUR,
               cortes=len(cortes2), plano_medio=float(dur_pl.mean()), plano_mediano=float(np.median(dur_pl)),
               plano_p90=float(np.percentile(dur_pl, 90)), plano_max=float(dur_pl.max()),
               planos_maiores_8s=[(round(s, 1), round(d, 1)) for s, d in planos if d > 8],
               parados=[(round(s, 1), round(d, 1)) for s, d in parados],
               parado_total=float(sum(d for _, d in parados)),
               mov_quadros_pct_mexendo=100 * float(np.mean([r['mov'] >= PARADO_MOV for r in mv[1:]])),
               cam_pct=100 * float(np.mean([r['cam'] > 0.1 for r in mv[1:]])),
               hier_mov_amostras=len(hm), hier_mov_borda_vence_pct=100 * len(borda_vence) / max(len(hm), 1),
               hier_mov_borda_vence_t=sorted({int(r['t']) for r in borda_vence}),
               foco=stats('conc'), foco_fraco_pct=100 * len(fraco_foco) / len(cp),
               foco_fraco_t=[r['t'] for r in fraco_foco],
               centro_x=stats('cx'), centro_y=stats('cy'), dE=stats('dE'), bagunca=stats('bag'),
               cor_603010_pct=100 * float(np.mean(fit)), f1=stats('f1'), f2=stats('f2'), f3=stats('f3'),
               resto=stats('resto'), nfam=stats('nfam'), lift_acento=stats('lift'),
               sat=stats('sat'), luz=stats('luz'),
               desfoque_separando_pct=100 * len(blur_sep) / len(cp), desfoque_t=[r['t'] for r in blur_sep],
               barras_pretas_t=barras, por_secao=por_sec)
    json.dump(med, open(os.path.join(OUT, 'medidas.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, 'por_segundo.csv'), 'w', encoding='utf-8') as fo:
        ks = list(cp[0].keys())
        fo.write('secao,' + ','.join(ks) + ',mov,cam\n')
        for r in cp:
            m_ = [x for x in mv[1:] if r['t'] <= x['t'] < r['t'] + 1]
            fo.write(secao(r['t'], caps) + ',' + ','.join(f'{r[k]:.3f}' if isinstance(r[k], float) else str(r[k]) for k in ks)
                     + f",{np.mean([x['mov'] for x in m_]) if m_ else 0:.3f},{np.mean([x['cam'] for x in m_]) if m_ else 0:.3f}\n")

    L = []
    L.append(f'OLHO DE EDITOR — {NOME}  ({W}x{H}, {FPS:.0f} q/s, {mmss(DUR)})')
    L.append(f'Planos: {len(planos)} | médio {med["plano_medio"]:.1f}s | mediano {med["plano_mediano"]:.1f}s | '
             f'p90 {med["plano_p90"]:.1f}s | maior {med["plano_max"]:.1f}s | >8s: {len(med["planos_maiores_8s"])}')
    L.append(f'Parado (nada mexe ≥{PARADO_MIN:.0f}s): {len(parados)} trechos, {med["parado_total"]:.1f}s no total; '
             f'quadros com movimento: {med["mov_quadros_pct_mexendo"]:.1f}%; câmera mexendo: {med["cam_pct"]:.0f}%')
    for s, d in parados:
        L.append(f'   parado {mmss(s)} por {d:.1f}s ({secao(s, caps)})')
    L.append(f'Hierarquia de movimento: borda mexe >1,5x o centro em {med["hier_mov_borda_vence_pct"]:.0f}% das amostras com movimento próprio')
    L.append(f'Foco (concentração da saliência; 0,10 = espalhado): mediana {med["foco"][0]:.2f} (p10 {med["foco"][1]:.2f}); '
             f'fraco (<0,20) em {med["foco_fraco_pct"]:.0f}% dos segundos')
    L.append(f'Centro da atenção: x {med["centro_x"][0]:.2f} (p10–p90 {med["centro_x"][1]:.2f}–{med["centro_x"][2]:.2f}), '
             f'y {med["centro_y"][0]:.2f}')
    L.append(f'Contraste assunto×fundo ΔE: mediana {med["dE"][0]:.0f}; bagunça (bordas): {med["bagunca"][0]*100:.1f}%')
    L.append(f'Cor 60/30/10: cabe em {med["cor_603010_pct"]:.0f}% dos segundos | famílias: 1ª {med["f1"][0]*100:.0f}% '
             f'2ª {med["f2"][0]*100:.0f}% 3ª {med["f3"][0]*100:.0f}% resto {med["resto"][0]*100:.0f}% | '
             f'famílias ≥5%: {med["nfam"][0]:.0f} | acento no assunto (lift): {med["lift_acento"][0]:.1f}x')
    L.append(f'Borda sem detalhe (fundo liso, vinheta de flashback ou desfoque — conferir qual): '
             f'{med["desfoque_separando_pct"]:.0f}% dos segundos | barras pretas: {len(barras)} s')
    # ---- metas (pesquisa/05-regras-design-youtube.md) e o piloto como referência
    rel = 100 * float(np.mean([r['f1'] >= 0.40 and r['f1'] + r['f2'] + r['f3'] >= 0.80 for r in cp]))
    med['cor_603010_relaxado_pct'] = rel
    maior_par = max([d for _, d in parados], default=0)
    metas = [
        ('plano médio ≤ 4 s', med['plano_medio'] <= 4, f'{med["plano_medio"]:.1f}s', '3.5s'),
        ('planos > 8 s ≤ 6 por 10 min', len(med['planos_maiores_8s']) <= 6 * DUR / 600, str(len(med['planos_maiores_8s'])), '14'),
        ('nenhum trecho parado ≥ 5 s (SOP)', maior_par < 5, f'maior {maior_par:.1f}s', '5.3s'),
        ('parado ≥ 2 s ≤ 2% do vídeo', med['parado_total'] <= 0.02 * DUR, f'{100*med["parado_total"]/DUR:.1f}%', '7.5%'),
        ('intro (1ª seção) com plano médio ≤ vídeo', (list(por_sec.values())[0]['plano_medio'] or 99) <= med['plano_medio'] if por_sec else True,
         f'{list(por_sec.values())[0]["plano_medio"]}s' if por_sec else '-', '6.9s'),
        ('borda mexe mais que o centro ≤ 25%', med['hier_mov_borda_vence_pct'] <= 25, f'{med["hier_mov_borda_vence_pct"]:.0f}%', '39%'),
        ('cor base/apoio/destaque (relaxado) ≥ 70%', rel >= 70, f'{rel:.0f}%', '56%'),
        ('destaque de cor no assunto (lift) ≥ 2', med['lift_acento'][0] >= 2, f'{med["lift_acento"][0]:.1f}x', '2.7x'),
        ('foco fraco ≤ 30% dos segundos', med['foco_fraco_pct'] <= 30, f'{med["foco_fraco_pct"]:.0f}%', '40%'),
        ('sem barras pretas', not barras, f'{len(barras)}s', '0s'),
    ]
    L.append('')
    L.append('METAS (✓/✗ | este vídeo | piloto 08/11):')
    for nome, ok, val, piloto in metas:
        L.append(f'  {"✓" if ok else "✗"} {nome:45s} {val:>10s} | piloto {piloto}')
    L.append('Revisão a olho que o número não faz: teste do mudo, tamanho do assunto, nuca/cabelo em primeiro plano, texto '
             'legível, tema nativo, marcador de progressão nas viradas.')
    json.dump(med, open(os.path.join(OUT, 'medidas.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    L.append('')
    L.append('Por seção: planos | plano médio | maior | parado | câmera mexendo | foco | 60/30/10 | famílias | ΔE')
    for k, v in por_sec.items():
        L.append(f'  {k} {v["titulo"][:28]:28s} {v["planos"]:3d} | {v["plano_medio"]}s | {v["plano_max"]}s | '
                 f'{v["parado_s"]}s | {v["cam_pct"]:.0f}% | {v["foco_mediano"]} | {v["cor_603010_pct"]:.0f}% | '
                 f'{v["nfam_mediano"]:.0f} | {v["dE_mediano"]}')
    L.append('')
    L.append('Planos > 8 s: ' + ', '.join(f'{mmss(s)} ({d:.0f}s)' for s, d in med['planos_maiores_8s']))
    open(os.path.join(OUT, 'resumo.txt'), 'w', encoding='utf-8').write('\n'.join(L))
    print('\n'.join(L))


if __name__ == '__main__':
    main()
