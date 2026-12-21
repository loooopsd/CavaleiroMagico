# nav_cidade.py — checagem de colisao/caminhada da cidade a partir do layout.json (roda fora do Blender).
#   python nav_cidade.py [layout.json] [saida.png]
#   Confere: predios sobrepostos, predios invadindo ruas, cameras de chao livres (e o ponto do heroi 4 m a frente),
#   e se da para andar do prado ate a praca e ate o castelo (estrada -> ponte -> portao -> rua -> praca -> castelo).
#   Gera um mapa (predios, muralha, ruas, rio, cameras, trajeto) para planejar cenas.
import sys, json, math, os
import numpy as np, cv2

DIR = r'D:\medieval\biblioteca\cenarios\cidade_medieval'
RES = 0.5                      # metros por celula
X0, X1, Y0, Y1 = -130.0, 130.0, -235.0, 125.0


def cel(x, y): return int((x - X0) / RES), int((Y1 - y) / RES)   # coluna, linha (y para cima no mapa)


def poly_px(pts): return np.array([cel(x, y) for x, y in pts], np.int32)


def obb(x, y, w, d, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return [(x + u * c - v * s, y + u * s + v * c) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]


def faixa(img, pts, larg, val):
    for a, b in zip(pts, pts[1:]):
        cv2.line(img, cel(*a), cel(*b), val, max(1, int(round(larg / RES))))


def main(lay_path, out_png):
    L = json.load(open(lay_path, encoding='utf-8'))
    W, Hh = int((X1 - X0) / RES), int((Y1 - Y0) / RES)
    rep = {}
    # ---- predios: contagem de sobreposicao por celula
    cont = np.zeros((Hh, W), np.uint8); ocup = np.zeros((Hh, W), np.uint8)
    for p in L['predios']:
        m = np.zeros((Hh, W), np.uint8); cv2.fillPoly(m, [poly_px(obb(p['x'], p['y'], p['w'] * 0.96, p['d'] * 0.96, p['yaw']))], 1)
        cont += m
    ocup[cont > 0] = 1
    sobre = int((cont > 1).sum()); rep['celulas_sobrepostas_m2'] = round(sobre * RES * RES, 1)
    # pares sobrepostos (> 1 m2)
    pares = []
    P = L['predios']
    for i in range(len(P)):
        for j in range(i + 1, len(P)):
            a, b = P[i], P[j]
            if math.hypot(a['x'] - b['x'], a['y'] - b['y']) > (max(a['w'], a['d']) + max(b['w'], b['d'])) * 0.75: continue
            ma = np.zeros((Hh, W), np.uint8); mb = np.zeros((Hh, W), np.uint8)
            cv2.fillPoly(ma, [poly_px(obb(a['x'], a['y'], a['w'] * 0.96, a['d'] * 0.96, a['yaw']))], 1)
            cv2.fillPoly(mb, [poly_px(obb(b['x'], b['y'], b['w'] * 0.96, b['d'] * 0.96, b['yaw']))], 1)
            ov = int((ma & mb).sum()) * RES * RES
            if ov > 1.0: pares.append((a['kit'], b['kit'], round(ov, 1), (a['x'], a['y'])))
    rep['pares_sobrepostos'] = pares[:20]; rep['n_pares_sobrepostos'] = len(pares)
    # ---- ruas, estrada, rio, muralha
    ruas = np.zeros((Hh, W), np.uint8)
    for nm, (pts, lg) in L['ruas'].items(): faixa(ruas, pts, lg - 0.6, 1)
    estrada = np.zeros((Hh, W), np.uint8); faixa(estrada, L['estrada'], 4.0, 1)
    rio = np.zeros((Hh, W), np.uint8); faixa(rio, L['rio'], 9.0, 1)
    mur = np.zeros((Hh, W), np.uint8); V = L['muralha']
    cv2.polylines(mur, [poly_px(V)], True, 1, int(4.0 / RES))
    # portao no vertice 0 (sul): abre um vao de 5 m
    gx, gy = V[0]; cv2.rectangle(mur, cel(gx - 2.5, gy + 4), cel(gx + 2.5, gy - 4), 0, -1)
    inv = int((ocup & ruas).sum()) * RES * RES; rep['predio_sobre_rua_m2'] = round(inv, 1)
    # ---- props como obstaculos pequenos
    props = np.zeros((Hh, W), np.uint8)
    for p in L['props']: cv2.circle(props, cel(p['x'], p['y']), max(1, int(p.get('r', 0.6) / RES)), 1, -1)
    # ---- andavel: nao predio, nao muralha, nao rio (exceto onde a estrada cruza = ponte), nao prop
    bloq = (ocup | mur | props | (rio & (1 - estrada))).astype(np.uint8)
    livre = 1 - bloq
    # ---- cameras
    cams = L.get('cameras', {}); rc = {}
    for nm, c in cams.items():
        x, y = c['loc'][:2]
        if not c.get('chao'):
            if c['loc'][2] < 20:   # camera alta dentro da cidade: so confere se nao esta dentro de um predio
                cx, cy = cel(x, y); rc[nm] = {'camera_livre': bool(0 <= cx < W and 0 <= cy < Hh and not ocup[cy, cx])}
            continue
        ax, ay = c['alvo'][:2]; dx, dy = ax - x, ay - y; n = math.hypot(dx, dy) or 1
        hx, hy = x + 4 * dx / n, y + 4 * dy / n
        cx, cy = cel(x, y); hxp, hyp = cel(hx, hy)
        ok_cam = bool(0 <= cx < W and 0 <= cy < Hh and livre[cy, cx])
        r = int(1.0 / RES); sub = livre[max(0, hyp - r):hyp + r + 1, max(0, hxp - r):hxp + r + 1]
        rc[nm] = {'camera_livre': ok_cam, 'heroi_4m_livre_pct': round(float(sub.mean()) * 100) if sub.size else 0, 'heroi_xy': [round(hx, 1), round(hy, 1)]}
    rep['cameras'] = rc
    # ---- trajeto (BFS) prado -> praca -> castelo
    def bfs(a, b):
        from collections import deque
        sx, sy = cel(*a); tx, ty = cel(*b)
        prev = -np.ones((Hh, W), np.int64); prev[sy, sx] = sy * W + sx; q = deque([(sx, sy)])
        while q:
            x, y = q.popleft()
            if (x, y) == (tx, ty): break
            for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + ddx, y + ddy
                if 0 <= nx < W and 0 <= ny < Hh and livre[ny, nx] and prev[ny, nx] < 0:
                    prev[ny, nx] = y * W + x; q.append((nx, ny))
        if prev[ty, tx] < 0: return None
        path = []; cur = ty * W + tx
        while True:
            y, x = divmod(cur, W); path.append((x, y))
            if cur == prev[y, x]: break
            cur = prev[y, x]
        return path[::-1]
    pc = cams.get('prado', {}).get('loc', [8, -190])[:2]
    rotas = {'prado->praca': (pc, (0, -20)), 'praca->castelo': ((0, -20), (0, 50)), 'praca->taverna': ((0, -20), (-8, 18)), 'praca->beco': ((0, -20), (-58, 4.8))}
    paths = {}
    for nm, (a, b) in rotas.items():
        pth = bfs(a, b); paths[nm] = pth
        rep.setdefault('rotas', {})[nm] = None if pth is None else round(len(pth) * RES, 1)
    # ---- mapa
    img = np.full((Hh, W, 3), (120, 190, 110), np.uint8)
    img[ruas > 0] = (170, 180, 190); img[estrada > 0] = (110, 160, 205); img[rio > 0] = (220, 160, 70)
    img[ocup > 0] = (90, 110, 200); img[cont > 1] = (0, 0, 255); img[mur > 0] = (80, 80, 80); img[props > 0] = (40, 90, 140)
    for nm, pth in paths.items():
        if pth:
            for (x, y) in pth[::2]: img[y, x] = (255, 255, 255)
    for nm, c in cams.items():
        x, y = c['loc'][:2]; ax, ay = c['alvo'][:2]
        p0 = cel(x, y); d = math.hypot(ax - x, ay - y) or 1; p1 = cel(x + (ax - x) / d * 14, y + (ay - y) / d * 14)
        col = (0, 220, 255) if c.get('chao') else (255, 0, 255)
        if 0 <= p0[0] < W and 0 <= p0[1] < Hh:
            cv2.arrowedLine(img, p0, p1, col, 2, tipLength=0.3); cv2.putText(img, nm, (p0[0] + 4, p0[1] - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.imwrite(out_png, img)
    return rep


if __name__ == '__main__':
    lay = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DIR, 'layout.json')
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(DIR, 'previews', 'mapa_navegacao.png')
    print(json.dumps(main(lay, out), ensure_ascii=False, indent=1))
