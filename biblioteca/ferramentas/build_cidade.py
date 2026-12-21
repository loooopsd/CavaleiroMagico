# build_cidade.py — monta a cidade medieval completa a partir do kit (kit_cidade + kit_pecas), ref aerea_1.
#   montar()          terreno, rio, estrada, muralha, ruas, praca, casas, castelo, campos, natureza, nuvens, camera
#   luz(modo)         dia / tarde / noite (toon_lib.luz_modo + lanternas)
#   cameras()         pontos de camera CAM_* (9:16) para os videos
#   Layout salvo em cenarios\cidade_medieval\layout.json (pegadas, ruas, props) para checar trajetos (nav_cidade.py).
import bpy, bmesh, math, random, importlib, sys, json
from mathutils import Vector, Matrix, noise
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import toon_lib as T
import kit_cidade as K
import kit_pecas as P
import numpy as np
DIR = r'D:\medieval\biblioteca\cenarios\cidade_medieval'
C = Vector((0.0, 12.0))       # centro da muralha
R_MUR = 95.0
CASTELO = Vector((0.0, 70.0)); H_MORRO = 9.0
PRACA = Vector((0.0, 4.0)); R_PRACA = 18.0
MOINHO = Vector((-92.0, -168.0))
RIO = [(-420, -70), (-300, -92), (-180, -112), (-90, -131), (-20, -129), (40, -123), (120, -136), (220, -126), (420, -100)]
ESTRADA = [(0, -82), (0, -96), (3, -110), (-1, -127), (-1, -139), (7.5, -150), (11, -163), (8, -176), (4.5, -186), (6, -200), (14, -222), (9, -255), (-4, -310), (-20, -390)]
PRADO_CAM = Vector((8.0, -190.0))   # camera de abertura (sobre uma elevacao suave, para ver o rio)


def _arco(a0, a1, r, passo=22, centro=None):
    c_ = centro if centro is not None else C
    n = max(2, int(abs(a1 - a0) / passo)); return [(round(c_.x + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), 1), round(c_.y + r * math.sin(math.radians(a0 + (a1 - a0) * k / n)), 1)) for k in range(n + 1)]


R_MEIO = 44.0      # anel medio (em volta da fonte)
R_ANEL = 74.0      # anel junto a muralha (em volta do centro da muralha)


def _ate_anel(a_deg):
    """distancia, a partir da fonte, ate o anel da muralha na direcao a_deg."""
    u = Vector((math.cos(math.radians(a_deg)), math.sin(math.radians(a_deg)))); d = PRACA - C; du = d.dot(u)
    return -du + math.sqrt(du * du - d.length_squared + R_ANEL ** 2)


def _radial(a_deg, r0, r1, curva=0.0, n=6):
    """rua saindo da fonte: angulo a_deg, de r0 a r1 metros, com leve curva lateral (m)."""
    out = []
    for k in range(n + 1):
        t = k / n; r = r0 + (r1 - r0) * t; a = math.radians(a_deg) + curva * math.sin(math.pi * t) / max(r, 1.0)
        out.append((round(PRACA.x + r * math.cos(a), 2), round(PRACA.y + r * math.sin(a), 2)))
    return out


def gerar_ruas():
    """traçado radial a partir da fonte (centro da praça): 6 ruas radiais, anel medio, anel da muralha,
    e becos estreitos (3.2 m) ligando os aneis. Casas em fileira dos dois lados de cada uma."""
    R = {}
    R['principal'] = (_radial(-90, R_PRACA - 1, 84.0, 0.0), 7.0)          # fonte -> portao (sul)
    R['castelo'] = (_radial(90, R_PRACA - 1, 47.0, 4.0), 6.0)             # fonte -> castelo (norte, sobe o morro)
    for nm, a, cv in (('leste', -30, 3.0), ('nordeste', 30, -3.0), ('noroeste', 150, 3.0), ('sudoeste', 210, -3.0)):
        R[nm] = (_radial(a, R_PRACA - 1, _ate_anel(a) + 1.0, cv), 6.0)
    for a in (-60, 0, 60, 120, 180, 240):                                     # becos estreitos (3.2 m) entre os aneis, com fileiras dos dois lados
        R[f'beco_{a % 360}'] = (_radial(a, R_MEIO - 1, _ate_anel(a) + 0.5, 2.0, n=4), 3.2)
    # os aneis pulam o morro do castelo, mas TERMINAM nos becos de 60 e 120 graus (nunca rua sem saida):
    # anel medio vai de 120 a 420 graus em volta da fonte; anel da muralha ate o fim de cada beco (angulo em volta de C)
    fim60 = Vector(R['beco_60'][0][-1]) - C; a_m = math.degrees(math.atan2(fim60.y, fim60.x))
    R['anel_medio'] = (_arco(120, 420, R_MEIO, passo=6, centro=PRACA), 5.0)
    R['anel_muro'] = (_arco(180 - a_m, 360 + a_m, R_ANEL, passo=5, centro=C), 4.5)
    return R


rnd = random.Random(42)
RUAS = gerar_ruas()


# ------------------------------------------------------------------ geometria 2D
def seg_dist(p, a, b):
    ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9))); return (p - (a + ab * t)).length


def poly_dist(p, pts):
    P_ = [Vector(q) for q in pts]; return min(seg_dist(p, P_[i], P_[i + 1]) for i in range(len(P_) - 1))


def suave(pts, passo=1.5):
    """amostra uma polilinha com Catmull-Rom a cada ~passo metros."""
    V = [Vector(p) for p in pts]; out = []
    for i in range(len(V) - 1):
        p0 = V[max(i - 1, 0)]; p1 = V[i]; p2 = V[i + 1]; p3 = V[min(i + 2, len(V) - 1)]
        n = max(2, int((p2 - p1).length / passo))
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(V[-1]); return out


def smooth(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)


RIO_S = None


def H(x, y):
    """altura do terreno."""
    p = Vector((x, y)); r = (p - C).length
    h = 0.0
    # campo ondulado fora da muralha, colinas maiores ao longe (como o frame C)
    n1 = noise.noise(Vector((x / 70, y / 55, 0.0))); n2 = noise.noise(Vector((x / 22, y / 22, 3.0)))
    out = smooth(104, 175, r)
    h += out * (1.6 * n1 + 0.35 * n2) + max(0.0, r - 200) * 0.06 * (0.55 + 0.45 * (n1 * 0.5 + 0.5)) + max(0.0, r - 200) * 0.012 * n2 * 3
    # morro do castelo (plato) e morro do moinho
    dc = (p - CASTELO).length; h += H_MORRO * smooth(46, 24, dc)
    dm = (p - MOINHO).length; h += 6.5 * math.exp(-(dm / 20) ** 2)
    dp_ = (p - PRADO_CAM).length; h += 1.3 * math.exp(-(dp_ / 20) ** 2)
    # vale do rio
    dr = poly_dist(p, RIO) if abs(y + 118) < 60 else 99
    h = h * smooth(5, 26, dr) - 1.0 * smooth(7.5, 2.5, dr)
    return h


def dentro(p, poly):
    x, y = p; ins = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins


# ------------------------------------------------------------------ muralha (vertices CCW, portao no sul)
def muralha_vertices(n=16):
    V = []
    for k in range(n):
        a = math.radians(-90 + 360 * k / n); r = R_MUR + (0 if k in (0, 1, n - 1) else rnd.uniform(-5, 5))
        V.append(Vector((C.x + r * math.cos(a), C.y + r * math.sin(a))))
    return V


# ------------------------------------------------------------------ malhas
def terreno(c, mur_poly, size=900, step=2.0):
    m = K.mats(); bm = bmesh.new(); n = int(size / step)
    bmesh.ops.create_grid(bm, x_segments=n, y_segments=n, size=size / 2)
    for v in bm.verts:
        v.co.z = H(v.co.x, v.co.y)
    me = bpy.data.meshes.new('TERRENO'); bm.to_mesh(me); bm.free()
    me.materials.append(m['grama']); me.materials.append(m['paralelepipedo']); me.materials.append(m['terra'])
    for poly in me.polygons:
        cx, cy = poly.center.x, poly.center.y
        if abs(cx) < 110 and -100 < cy < 120 and dentro((cx, cy), mur_poly):
            q = Vector((cx, cy))
            if (q - PRACA).length < R_PRACA - 0.6 or any(poly_dist(q, pts) < lg / 2 - 1.6 for pts, lg in RUAS.values()): poly.material_index = 1
        elif abs(cy + 118) < 70 and poly_dist(Vector((cx, cy)), RIO) < 6.0: poly.material_index = 2   # leito do rio (agua transparente)
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new('TERRENO', me); c.objects.link(ob); return ob


def faixa(nome, pts, largura, mat, c, dz=0.05, z_fixo=None, passo=1.5, borda=None):
    """fita (estrada, rio, rua) acompanhando o terreno."""
    S = suave(pts, passo); bm = bmesh.new(); L, Rr = [], []
    for i, p in enumerate(S):
        a = S[max(i - 1, 0)]; b = S[min(i + 1, len(S) - 1)]; t = (b - a).normalized(); nrm = Vector((-t.y, t.x))
        w = largura / 2 * (1 + 0.08 * noise.noise(Vector((p.x / 9, p.y / 9, 1))))
        for side, lst in ((1, L), (-1, Rr)):
            q = p + nrm * w * side
            if z_fixo is not None: z = z_fixo
            else:
                g = math.hypot(H(q.x + 1, q.y) - H(q.x - 1, q.y), H(q.x, q.y + 1) - H(q.x, q.y - 1)) / 2
                z = H(q.x, q.y) + dz + 0.35 * g   # ladeira: sobe um pouco para o terreno (grade de 2 m) nao atravessar
            lst.append(bm.verts.new((q.x, q.y, z)))
    for i in range(len(S) - 1):
        bm.faces.new((Rr[i], Rr[i + 1], L[i + 1], L[i]))
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(nome, me); c.objects.link(ob); return ob


def calcadas(nome, pts, largura, mat, c, larg_c=0.8, alt=0.12, outras=(), passo=0.8):
    """calcada dos dois lados da rua (de largura/2 a largura/2+larg_c), com meio-fio; some onde cruza outra rua ou a praca."""
    S = suave(pts, passo); bm = bmesh.new()
    def corta(q):
        if (q - PRACA).length < R_PRACA + 0.2: return True
        return any(poly_dist(q, op) < ol / 2 + 0.15 for op, ol in outras)
    for lado in (1, -1):
        for i in range(len(S) - 1):
            a, b = S[i], S[i + 1]; t = (b - a).normalized(); n = Vector((-t.y, t.x)) * lado
            mid = (a + b) / 2; a, b = a - t * 0.07, b + t * 0.07   # sobreposicao: sem fresta de grama entre as placas na curva
            if corta(mid + n * (largura / 2 + larg_c / 2)): continue
            w0, w1 = largura / 2, largura / 2 + larg_c
            q = [a + n * w0, b + n * w0, b + n * w1, a + n * w1]
            zt = [H(v.x, v.y) + alt for v in q]
            top = [bm.verts.new((v.x, v.y, z)) for v, z in zip(q, zt)]
            bot = [bm.verts.new((q[0].x, q[0].y, zt[0] - alt - 0.1)), bm.verts.new((q[1].x, q[1].y, zt[1] - alt - 0.1))]
            f = bm.faces.new(top if lado == 1 else top[::-1])
            bm.faces.new((bot[0], bot[1], top[1], top[0]) if lado == 1 else (top[0], top[1], bot[1], bot[0]))   # meio-fio
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    ob = bpy.data.objects.new(nome, me); c.objects.link(ob); return ob


def disco(nome, centro, r, mat, c, dz=0.06, seg=72):
    bm = bmesh.new(); cv = bm.verts.new((centro.x, centro.y, H(centro.x, centro.y) + dz)); ring = []
    for k in range(seg):
        a = 2 * math.pi * k / seg; x, y = centro.x + r * math.cos(a), centro.y + r * math.sin(a); ring.append(bm.verts.new((x, y, H(x, y) + dz)))
    for k in range(seg): bm.faces.new((cv, ring[k], ring[(k + 1) % seg]))
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    ob = bpy.data.objects.new(nome, me); c.objects.link(ob); return ob


def inst(nome_kit, loc, yaw=0.0, s=1.0, c=None, nome=None):
    e = bpy.data.objects.new(nome or ('I_' + nome_kit), None); e.instance_type = 'COLLECTION'
    e.instance_collection = bpy.data.collections['KIT_' + nome_kit]
    (c or bpy.context.scene.collection).objects.link(e)
    e.location = (loc[0], loc[1], loc[2] if len(loc) > 2 else H(loc[0], loc[1])); e.rotation_euler.z = yaw; e.scale = (s, s, s)
    e.empty_display_size = 0.5
    return e


def pegada(nome_kit):
    ob = bpy.data.collections['KIT_' + nome_kit].objects[0]
    if 'pegada' in ob.keys():
        p = list(ob['pegada']); return p[0], p[1] + (p[2] if len(p) > 2 else 0)
    xs = [v.co.x for v in ob.data.vertices]; ys = [v.co.y for v in ob.data.vertices]
    return max(xs) - min(xs), max(ys) - min(ys)


# ------------------------------------------------------------------ ocupacao (grade de 1 m)
class Grade:
    def __init__(s, x0=-110, y0=-95, x1=110, y1=115, cel=0.5):
        s.x0, s.y0, s.cel = x0, y0, cel; s.a = np.zeros((int((y1 - y0) / cel), int((x1 - x0) / cel)), dtype=np.uint8)

    def ij(s, x, y): return int((y - s.y0) / s.cel), int((x - s.x0) / s.cel)

    def rect_cells(s, cx, cy, w, d, yaw, margem=0.0):
        cs, sn = math.cos(yaw), math.sin(yaw); out = []
        hw, hd = w / 2 + margem, d / 2 + margem
        for u in np.arange(-hw, hw + 0.01, s.cel * 0.7):
            for v in np.arange(-hd, hd + 0.01, s.cel * 0.7):
                x = cx + u * cs - v * sn; y = cy + u * sn + v * cs
                out.append(s.ij(x, y))
        return out

    def livre(s, cells):
        H_, W_ = s.a.shape
        for i, j in cells:
            if i < 0 or j < 0 or i >= H_ or j >= W_ or s.a[i, j]: return False
        return True

    def marca(s, cells, v=1):
        H_, W_ = s.a.shape
        for i, j in cells:
            if 0 <= i < H_ and 0 <= j < W_: s.a[i, j] = v

    def marca_faixa(s, pts, largura):
        S = suave(pts, 0.7)
        for p in S:
            r = largura / 2
            for dx in np.arange(-r, r + 0.01, s.cel * 0.7):
                for dy in np.arange(-r, r + 0.01, s.cel * 0.7):
                    if dx * dx + dy * dy <= r * r: s.marca([s.ij(p.x + dx, p.y + dy)])

    def marca_disco(s, c, r):
        for dx in np.arange(-r, r + 0.01, s.cel * 0.7):
            for dy in np.arange(-r, r + 0.01, s.cel * 0.7):
                if dx * dx + dy * dy <= r * r: s.marca([s.ij(c[0] + dx, c[1] + dy)])


PESOS = [('casa_enx_2a', 3), ('casa_enx_3a', 2), ('casa_loja', 2), ('casa_estreita', 3), ('casa_pedra', 1), ('casa_enx_2b', 2),
         ('casa_loja_2', 2), ('casa_enx_1a', 3), ('casa_canto', 1), ('casa_palha', 0.6)]


def sorteia(pesos=None):
    pesos = pesos or PESOS
    tot = sum(w for _, w in pesos); r = rnd.uniform(0, tot)
    for n, w in pesos:
        r -= w
        if r <= 0: return n
    return pesos[0][0]


def coloca(G, nome, cx, cy, yaw, c, layout, margem=0.25, zmax=1.5):
    w, d = pegada(nome)
    cells = G.rect_cells(cx, cy, w, d, yaw, margem)
    if not G.livre(cells): return None
    # altura: menor canto (alicerce entra no morro)
    cs, sn = math.cos(yaw), math.sin(yaw)
    zs = [H(cx + u * cs - v * sn, cy + u * sn + v * cs) for u in (-w / 2, w / 2) for v in (-d / 2, d / 2)]
    if max(zs) - min(zs) > zmax: return None
    G.marca(cells)
    e = inst(nome, (cx, cy, min(zs) - 0.05), yaw, 1.0, c)
    layout['predios'].append({'kit': nome, 'x': round(cx, 2), 'y': round(cy, 2), 'yaw': round(yaw, 3), 'w': round(w, 2), 'd': round(d, 2)})
    return e


def casas_na_rua(G, pts, largura, c, layout, lados=(1, -1), prob=1.0, recuo=0.85, pesos=None):
    """fileira de casas encostadas dos dois lados da rua, todas com a frente para a rua (frente = -Y local)."""
    S = suave(pts, 0.5)
    for lado in lados:
        i = 0
        while i < len(S) - 1:
            nome = sorteia(pesos); w, d = pegada(nome)
            # avanca ate ter espaco w
            j = i; dist = 0.0
            while j < len(S) - 1 and dist < w / 2: dist += (S[j + 1] - S[j]).length; j += 1
            if j >= len(S) - 1: break
            p = S[j]; t = (S[min(j + 1, len(S) - 1)] - S[max(j - 1, 0)]).normalized(); n = Vector((-t.y, t.x)) * lado
            ctr = p + n * (largura / 2 + recuo + d / 2)
            yaw = math.atan2(-n.x, n.y)
            ok = rnd.random() < prob and coloca(G, nome, ctr.x, ctr.y, yaw, c, layout, margem=-0.1)
            # avanca o resto da largura + vao (encostadas; se nao coube, anda 1 m e tenta de novo)
            dist = 0.0; alvo = (w / 2 + rnd.uniform(0.0, 0.15)) if ok else -w / 2 + 1.0
            while j < len(S) - 1 and dist < alvo: dist += (S[j + 1] - S[j]).length; j += 1
            i = j


# ------------------------------------------------------------------ MONTAR
def limpar():
    for nm in ('CIDADE', 'CIDADE_casas', 'CIDADE_muralha', 'CIDADE_props', 'CIDADE_natureza', 'CIDADE_chao', 'CIDADE_ceu', 'CIDADE_luzes', 'CIDADE_grama', 'PREVIEW_KIT'):
        c = bpy.data.collections.get(nm)
        if c:
            for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
    for nm in ('PV_cam',):
        o = bpy.data.objects.get(nm)
        if o: bpy.data.objects.remove(o, do_unlink=True)


def montar_base():
    """terreno, rio, estrada, ruas e muralha. Devolve contexto (grade, layout, colecoes)."""
    limpar()
    root = T.coll('CIDADE'); cc = {k: T.coll('CIDADE_' + k, root) for k in ('chao', 'muralha', 'casas', 'props', 'natureza', 'ceu', 'luzes')}
    m = K.mats(); layout = {'predios': [], 'props': [], 'ruas': {k: v for k, v in RUAS.items()}, 'estrada': ESTRADA, 'rio': RIO}
    V = muralha_vertices(); mur_poly = [(v.x, v.y) for v in V]; layout['muralha'] = [[round(v.x, 2), round(v.y, 2)] for v in V]
    terreno(cc['chao'], mur_poly)
    faixa('RIO_agua', RIO, 10.5, m['agua'], cc['chao'], z_fixo=-0.45, passo=3.0)
    faixa('ESTRADA', ESTRADA, 4.6, m['terra'], cc['chao'], dz=0.06)
    for i, (nm, (pts_, lg)) in enumerate(RUAS.items()):
        faixa('RUA_' + nm, pts_, lg, m['paralelepipedo'], cc['chao'], dz=0.07 + 0.004 * i, passo=1.0)
        outras = [v for k, v in RUAS.items() if k != nm]
        calcadas('CALCADA_' + nm, pts_, lg, m['pedra_lisa'], cc['chao'], outras=outras)
    disco('PRACA_chao', PRACA, R_PRACA + 0.2, m['paralelepipedo'], cc['chao'], dz=0.12)
    for nm, (pts_, lg) in RUAS.items():   # esquina em L: ponta de rua que encontra outra rua
        for idx in (0, -1):
            p = Vector(pts_[idx])
            if (p - PRACA).length < R_PRACA + 2: continue
            outras = [(op, ol) for on, (op, ol) in RUAS.items() if on != nm and poly_dist(p, op) < ol / 2 + 1.0]
            if outras:
                r_ = max([lg] + [ol for _, ol in outras]) / 2 + 0.6
                g = math.hypot(H(p.x + 1, p.y) - H(p.x - 1, p.y), H(p.x, p.y + 1) - H(p.x, p.y - 1)) / 2
                disco(f'ESQUINA_{nm}_{idx}', p, r_, m['paralelepipedo'], cc['chao'], dz=0.1 + 0.35 * g + 0.02)
    # muralha: torres nos vertices, trechos entre elas, portao no vertice 0
    G = Grade()
    port = V[0]; inst('portao', (port.x, port.y, 0.0), 0.0, 1.0, cc['muralha'], 'PORTAO')
    tor_esq = port + Vector((-8.5, 0)); tor_dir = port + Vector((8.5, 0))
    pts = [tor_dir] + V[1:] + [tor_esq]
    for k in range(1, len(V)):
        inst('torre', (V[k].x, V[k].y, 0.0), rnd.uniform(0, 6.28), 1.0, cc['muralha'], f'TORRE_{k}')
    for k in range(len(pts) - 1):
        a, b = pts[k], pts[k + 1]; L = (b - a).length; u = (b - a) / L; mid = (a + b) / 2
        P.k_muralha(L, nome=f'muralha_{k}')
        inst(f'muralha_{k}', (mid.x, mid.y, 0.0), math.atan2(u.y, u.x), 1.0, cc['muralha'], f'MURALHA_{k}')
        G.marca_faixa([(a.x, a.y), (b.x, b.y)], 6.5)
    for v in V: G.marca_disco((v.x, v.y), 5.0)
    G.marca_disco((port.x, port.y), 9.0)
    # fora da muralha bloqueado (para o preenchimento interno)
    Hh, Ww = G.a.shape
    for i in range(Hh):
        for j in range(Ww):
            x = G.x0 + (j + 0.5) * G.cel; y = G.y0 + (i + 0.5) * G.cel
            if not dentro((x, y), mur_poly): G.a[i, j] = 2
    for nm, (pts_, lg) in RUAS.items(): G.marca_faixa(pts_, lg + 0.4)   # rua (+ folga de quantizacao da grade de 0.5 m; casas ficam a lg/2+0.85)
    G.marca_disco((PRACA.x, PRACA.y), R_PRACA + 0.7)
    G.marca_disco((CASTELO.x, CASTELO.y), 26.0)
    return dict(G=G, layout=layout, cc=cc, V=V, mur_poly=mur_poly)


def montar_predios(ctx):
    """do centro para fora: castelo, igreja e taverna de frente para a praca, anel de casas em volta da fonte,
    depois fileiras nas ruas radiais, becos e aneis. Miolo dos quarteiroes = quintais de grama."""
    G, layout, cc = ctx['G'], ctx['layout'], ctx['cc']
    inst('castelo', (CASTELO.x, CASTELO.y, H(CASTELO.x, CASTELO.y) - 0.1), 0.0, 1.2, cc['casas'], 'CASTELO')   # 1.2x: aparece acima da muralha na CAM_prado
    G.marca(G.rect_cells(CASTELO.x, CASTELO.y, 42, 42, 0.0, 0.2))
    layout['predios'].append({'kit': 'castelo', 'x': CASTELO.x, 'y': CASTELO.y, 'yaw': 0, 'w': 41, 'd': 41})
    def de_frente_praca(nome, a_deg, w, d):
        # cabe entre a praca e o anel medio (antes a igreja de 30 m passava por cima do anel = rua por baixo da igreja)
        livre = (R_MEIO - RUAS['anel_medio'][1] / 2 - 1.0) - (R_PRACA + 0.8); s = min(1.0, livre / d); w, d = w * s, d * s
        u = Vector((math.cos(math.radians(a_deg)), math.sin(math.radians(a_deg)))); ctr = PRACA + u * (R_PRACA + 0.8 + d / 2)
        yaw = math.atan2(-u.x, u.y)    # frente (-Y local) aponta para a fonte
        G.marca(G.rect_cells(ctr.x, ctr.y, w, d, yaw, 0.2)); inst(nome, (ctr.x, ctr.y, H(ctr.x, ctr.y) - 0.05), yaw, s, cc['casas'], nome.upper())
        layout['predios'].append({'kit': nome, 'x': round(ctr.x, 2), 'y': round(ctr.y, 2), 'yaw': round(yaw, 3), 'w': w, 'd': d})
        return ctr, yaw
    ctx['igreja'] = de_frente_praca('igreja', 0, 12, 30)
    ctx['taverna'] = de_frente_praca('taverna', 120, 12, 17)
    # ferraria na rua sudoeste, entre os aneis
    S = suave(RUAS['sudoeste'][0], 0.5); k = int(len(S) * 0.72); p = S[k]; t = (S[k + 1] - S[k - 1]).normalized(); n = Vector((-t.y, t.x))
    ctr = p + n * (RUAS['sudoeste'][1] / 2 + 0.8 + 4.0); yaw = math.atan2(-n.x, n.y)
    G.marca(G.rect_cells(ctr.x, ctr.y, 15, 8, yaw, 0.2)); inst('ferraria', (ctr.x, ctr.y, H(ctr.x, ctr.y) - 0.05), yaw, 1.0, cc['casas'], 'FERRARIA')
    layout['predios'].append({'kit': 'ferraria', 'x': round(ctr.x, 2), 'y': round(ctr.y, 2), 'yaw': round(yaw, 3), 'w': 15, 'd': 8})
    ctx['ferraria'] = (ctr, yaw)
    # anel de casas em volta da fonte (frente para a praca): circulo CCW, lado de fora = -1
    circ = _arco(0, 360, R_PRACA, passo=3, centro=PRACA)
    casas_na_rua(G, circ, 0.0, cc['casas'], layout, lados=(-1,), recuo=0.8,
                 pesos=[('casa_enx_3a', 3), ('casa_enx_2a', 3), ('casa_loja', 3), ('casa_loja_2', 3), ('casa_estreita', 2), ('casa_canto', 1)])
    # fileiras: ruas radiais, becos, aneis (nessa ordem: radiais ficam com as esquinas)
    ordem = ['principal', 'castelo', 'leste', 'nordeste', 'noroeste', 'sudoeste'] + [k for k in RUAS if k.startswith('beco')] + \
            ['anel_medio', 'anel_muro']   # becos antes dos aneis: ganham fileiras estreitas dos dois lados
    for nm in ordem:
        pts, lg = RUAS[nm]
        pesos = [('casa_estreita', 4), ('casa_enx_2a', 3), ('casa_enx_1a', 2), ('casa_enx_2b', 2)] if nm.startswith('beco') else None
        casas_na_rua(G, pts, lg, cc['casas'], layout, pesos=pesos)
    # casas fora do portao (arrabalde) e fazendas
    G2 = Grade(-220, -260, 140, -75)
    for nm, (pts_, lg) in (('estrada', (ESTRADA, 4.6)),): G2.marca_faixa(pts_, lg + 1.0)
    for (x, y) in suave(RIO, 2.0): G2.marca_disco((x, y), 7.0)
    G2.marca_disco((MOINHO.x, MOINHO.y), 9.0)
    for (x, y) in [(v.x, v.y) for v in ctx['V']]: G2.marca_disco((x, y), 12)
    casas_na_rua(G2, ESTRADA[1:4], 4.6, cc['casas'], layout, prob=0.7, recuo=1.8)
    for (x, y, yaw, nome) in ((-112, -150, 0.4, 'casa_palha'), (-74, -188, -0.3, 'casa_palha'), (-128, -186, 1.2, 'casa_pedra'), (46, -160, -0.6, 'casa_palha'), (-60, -150, 0.9, 'casa_enx_1a')):
        coloca(G2, nome, x, y, yaw, cc['casas'], layout, zmax=4)
    inst('moinho', (MOINHO.x, MOINHO.y, H(MOINHO.x, MOINHO.y) - 0.2), 0.5, 1.0, cc['casas'], 'MOINHO')
    ctx['G2'] = G2
    return len(layout['predios'])


# ------------------------------------------------------------------ PROPS
# Regras de props (QA do usuario, 2026-12-13): nada comum (barril, vaso, caixote, carrinho, banco) na pista da rua, no
# meio da praca ou solto no gramado. Todo prop fica ENCOSTADO em algo que justifique (parede de casa, barraca, poco,
# carroca) e inteiro fora da pista (calcada pode).
PROPS_COMUNS = ('barril', 'barris', 'caixotes', 'carrinho_mao', 'vasos', 'banco', 'feno')


def raio_kit(kit):
    w, d = pegada(kit); return 0.5 * math.hypot(w, d) if kit in ('barris', 'caixotes', 'carrinho_mao') else 0.5 * max(w, d)


def na_rua(p, r=0.0):
    """True se o circulo (p, r) invade a pista de alguma rua/estrada (a calcada nao conta)."""
    p = Vector(p[:2])
    for pts, lg in RUAS.values():
        if poly_dist(p, pts) < lg / 2 + r: return True
    return poly_dist(p, ESTRADA) < 2.4 + r


def dist_predio(p, predios):
    """distancia (m) do ponto p ate a parede do predio mais perto (retangulos girados do layout)."""
    p = Vector(p[:2]); best = 1e9
    for b_ in predios:
        if abs(p.x - b_['x']) > 40 or abs(p.y - b_['y']) > 40: continue
        cs, sn = math.cos(-b_['yaw']), math.sin(-b_['yaw']); dx, dy = p.x - b_['x'], p.y - b_['y']
        u, v = dx * cs - dy * sn, dx * sn + dy * cs
        qx, qy = max(abs(u) - b_['w'] / 2, 0.0), max(abs(v) - b_['d'] / 2, 0.0)
        best = min(best, math.hypot(qx, qy))
    return best


def _luz(nome, loc, energia=150, cor='#FFB24A', c=None, raio=0.15):
    d = bpy.data.lights.new(nome, 'POINT'); d.energy = energia; d.color = T.hexcol(cor)[:3]; d.shadow_soft_size = raio
    try: d.use_shadow = False
    except Exception: pass
    o = bpy.data.objects.new(nome, d); (c or bpy.context.scene.collection).objects.link(o); o.location = loc
    o['luz_noite'] = energia; o['energia'] = energia
    # tremor leve de chama: energia = energia_do_modo x (0.82..1.0), soma de senoides com fase propria
    fc = d.driver_add('energy'); dr = fc.driver; dr.type = 'SCRIPTED'
    v = dr.variables.new(); v.name = 'e'; v.type = 'SINGLE_PROP'; v.targets[0].id_type = 'OBJECT'; v.targets[0].id = o; v.targets[0].data_path = '["energia"]'
    f = rnd.uniform(0, 50)
    dr.expression = f'e*(0.91+0.045*sin(frame*0.83+{f:.2f})+0.03*sin(frame*2.17+{f * 1.7:.2f})+0.015*sin(frame*5.3+{f * 2.3:.2f}))'
    return o


def poste(loc, yaw, cc, layout):
    e = inst('poste_lanterna', loc, yaw, 1.0, cc['props'])
    off = Matrix.Rotation(yaw, 3, 'Z') @ Vector((0.55, 0, 2.95))
    _luz('LUZ_poste', Vector(e.location) + off, 160, c=cc['luzes'])
    layout['props'].append({'kit': 'poste_lanterna', 'x': round(loc[0], 2), 'y': round(loc[1], 2), 'r': 0.3})


def postes_na_rua(pts, largura, cc, layout, passo=16.0):
    S = suave(pts, 0.5); acum = 0.0; lado = 1
    for i in range(1, len(S)):
        acum += (S[i] - S[i - 1]).length
        if acum >= passo:
            acum = 0.0; t = (S[min(i + 1, len(S) - 1)] - S[i - 1]).normalized(); n = Vector((-t.y, t.x)) * lado
            p = S[i] + n * (largura / 2 + 0.35)   # na calcada
            poste((p.x, p.y), math.atan2(-n.y, -n.x), cc, layout); lado = -lado


CORES_BANDEIRINHA = ['#D8342C', '#2F5FC4', '#F2C230', '#3FA046', '#F6F0E4', '#E07B2A', '#7A4FC0']


def _mats_bandeirinha():
    M = dict(K.mats())
    for i, h in enumerate(CORES_BANDEIRINHA):
        nm = f'k_bandeirinha_{i}'
        M[f'bi{i}'] = bpy.data.materials.get(nm) or T.toon(nm, h, brush=0.03, tex=K.TEXMAP['k_bandeira'])
    return M


def bandeirola(c, a, b, n=16, sag=0.8, nome='BANDEIROLA', fase=0.0):
    """cordao (catenaria continua, presa exatamente em a e b) com bandeirinhas coloridas penduradas; vento por GN."""
    import vento as VT; importlib.reload(VT)
    bl = T.Builder(); a = Vector(a); b = Vector(b)
    ponto = lambda t: a.lerp(b, t) + Vector((0, 0, -sag * 4 * t * (1 - t)))
    m = n * 3
    for k in range(m):   # cordao: segmentos encadeados
        p0, p1 = ponto(k / m), ponto((k + 1) / m); d = p1 - p0; dh = math.hypot(d.x, d.y)
        bl.box('ferro', (p0 + p1) / 2, (d.length + 0.01, 0.018, 0.018), rot=(0, -math.atan2(d.z, dh), math.atan2(d.y, d.x)))
    yaw = math.atan2((b - a).y, (b - a).x)
    for k in range(n):
        t = (k + 0.5) / n; q = ponto(t)
        bl.box(f'bi{k % len(CORES_BANDEIRINHA)}', q + Vector((0, 0, -0.215)), (0.3, 0.012, 0.3), rot=(0, math.pi / 4, yaw))
    ob = bl.obj(nome, c, _mats_bandeirinha()); ob['A'] = list(a); ob['B'] = list(b); ob['sag'] = sag
    VT.cordao(ob, a, b, sag, fase)
    return ob


def suporte(c, p, n, bl):
    """suporte de ferro na fachada: placa + braco curto saindo da parede (n = direcao para fora da parede)."""
    yaw = math.atan2(n.y, n.x)
    bl.box('ferro', p - n * 0.02, (0.04, 0.16, 0.22), rot=(0, 0, yaw))
    bl.box('ferro', p + n * 0.12, (0.26, 0.03, 0.03), rot=(0, 0, yaw))


def fachada(sc, dg, p, n, alcance):
    """raio horizontal de p na direcao n: devolve o ponto na parede (ou None)."""
    r = sc.ray_cast(dg, Vector(p), Vector((n.x, n.y, 0.0)).normalized(), distance=alcance)
    return (r[1], r[2]) if r[0] else None


def montar_props(ctx):
    cc, layout, G = ctx['cc'], ctx['layout'], ctx['G']; c = cc['props']
    pr = lambda kit, x, y, yaw=0.0, r=0.8, s=1.0: (inst(kit, (x, y), yaw, s, c), layout['props'].append({'kit': kit, 'x': round(x, 2), 'y': round(y, 2), 'r': r}))
    # praca: fonte, barracas em anel, poco, carroca, bancos, vasos, barris
    layout['props'].append({'kit': 'fonte_rochosa', 'x': PRACA.x, 'y': PRACA.y, 'r': 3.6})   # fonte_rochosa.montar()
    for k in range(7):
        a = math.radians(200 + k * 28); r = 11.5
        x, y = PRACA.x + r * math.cos(a), PRACA.y + r * math.sin(a)
        pr('barraca_verm' if k % 2 else 'barraca_azul', x, y, math.atan2(math.cos(a), -math.sin(a)) + math.pi, 1.7)
    pr('poco', PRACA.x - 11.5, PRACA.y + 6.5, 0.3, 1.4)
    pr('carroca_feno', PRACA.x + 10.5, PRACA.y + 6.0, 2.2, 2.2)
    # bancos de frente para a fonte (lugar de sentar, nao de passagem); vasos/barris/caixotes ENCOSTADOS nas barracas,
    # no poco e na carroca (nada solto no meio da praca)
    for a in (160, 20):
        u_ = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)))); q = PRACA + u_ * 4.6
        pr('banco', q.x, q.y, math.atan2(u_.y, u_.x) - math.pi / 2, 1.0); layout['props'][-1]['ancora'] = 'fonte'
    for k in range(7):
        a = math.radians(200 + k * 28); u = Vector((-math.sin(a), math.cos(a))); rad = Vector((math.cos(a), math.sin(a)))
        lado = 1 if k % 2 else -1; kit = ('vasos', 'barril', 'caixotes')[k % 3]
        q = PRACA + rad * 11.9 + u * lado * (1.75 + raio_kit(kit) * 0.8)
        pr(kit, q.x, q.y, math.atan2(rad.y, rad.x) + rnd.uniform(-0.3, 0.3), raio_kit(kit))
    for (dx, dy, kit) in ((-1.6, -0.9, 'barril'), (1.7, 1.0, 'caixotes')):   # junto do poco e da carroca
        pr(kit, PRACA.x - 11.5 + dx, PRACA.y + 6.5 + dy, rnd.uniform(0, 6), raio_kit(kit))
    pr('barris', PRACA.x + 10.5 + 0.4, PRACA.y + 6.0 + 2.3, 0.5, raio_kit('barris'))
    # postes nas ruas principais e em volta da praca
    for nm in ('principal', 'castelo', 'leste', 'nordeste', 'noroeste', 'sudoeste', 'anel_medio'):
        postes_na_rua(RUAS[nm][0], RUAS[nm][1], {'props': c, 'luzes': cc['luzes']}, layout)
    for k in range(6):
        a = math.radians(k * 60 + 18); poste((PRACA.x + (R_PRACA - 1.0) * math.cos(a), PRACA.y + (R_PRACA - 1.0) * math.sin(a)), a + math.pi, cc, layout)
    # props junto das casas de rua (35 %): ENCOSTADOS na fachada, num canto (longe da porta), inteiros fora da pista.
    # Se nao cabe na calcada, tenta um menor; se nenhum cabe, a casa fica sem prop.
    for b_ in layout['predios']:
        if not b_['kit'].startswith('casa') or rnd.random() > 0.35: continue
        yaw = b_['yaw']; f = Vector((math.sin(yaw), -math.cos(yaw))); u = Vector((math.cos(yaw), math.sin(yaw)))
        lado = rnd.choice((-1, 1)); opcoes = ['vasos', 'barril', 'banco', 'caixotes', 'barris', 'carrinho_mao']; rnd.shuffle(opcoes)
        for kit in sorted(opcoes, key=lambda k_: -raio_kit(k_))[:3] + ['vasos', 'barril']:
            pw, pd = pegada(kit); prof = min(pw, pd) / 2 if kit == 'banco' else raio_kit(kit)
            p = Vector((b_['x'], b_['y'])) + f * (b_['d'] / 2 + prof + 0.04) + u * lado * (b_['w'] / 2 - raio_kit(kit) - 0.15)
            if (p - PRACA).length < R_PRACA + 1 or na_rua(p, prof * 0.9): continue
            pr(kit, p.x, p.y, yaw + (0.0 if kit == 'banco' else rnd.uniform(-0.3, 0.3)), raio_kit(kit))
            layout['props'][-1]['ancora'] = 'parede'; break
    # bandeirolas: nas ruas, presas nas fachadas (suporte de ferro onde o raio acerta a parede); na praca, em mastros
    bpy.context.view_layer.update(); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    sup = T.Builder(); nb = 0
    for nm, passo in (('principal', 9.0), ('leste', 11.0), ('noroeste', 11.0), ('castelo', 12.0), ('beco_180', 6.0), ('nordeste', 13.0)):
        pts, lg = RUAS[nm]; S = suave(pts, 0.5); acum = passo * 0.6
        for i in range(2, len(S) - 2):
            acum += (S[i] - S[i - 1]).length
            if acum < passo or (S[i] - PRACA).length < R_PRACA + 4: continue
            t = (S[i + 1] - S[i - 1]).normalized(); n = Vector((-t.y, t.x)); z = H(S[i].x, S[i].y) + 5.0
            ha = fachada(sc, dg, (S[i].x, S[i].y, z), n, lg / 2 + 3.0); hb = fachada(sc, dg, (S[i].x, S[i].y, z), -n, lg / 2 + 3.0)
            if not ha or not hb: continue
            n3 = Vector((n.x, n.y, 0.0)); pa = ha[0] - n3 * 0.24; pb = hb[0] + n3 * 0.24
            suporte(c, ha[0], -n3, sup); suporte(c, hb[0], n3, sup)
            bandeirola(c, pa, pb, n=max(6, int((pa - pb).length / 0.42)), sag=0.35 + 0.04 * (pa - pb).length, nome=f'BANDEIROLA_{nm}_{i}', fase=nb * 1.3)
            acum = 0.0; nb += 1
    # praca: 6 mastros de madeira com argola no topo; cordoes entre mastros vizinhos e 3 atravessando sobre a fonte
    mastros = []
    for k in range(6):
        a = math.radians(k * 60 + 18); q = PRACA + Vector((math.cos(a), math.sin(a))) * (R_PRACA - 2.2); z0 = H(q.x, q.y) + 0.12
        sup.cyl('madeira', (q.x, q.y, z0 + 3.9), 0.11, 7.8, seg=10, r2=0.08)
        sup.cyl('pedra_base', (q.x, q.y, z0 + 0.25), 0.32, 0.5, seg=10)
        sup.ring('ferro', (q.x, q.y, z0 + 7.55), 0.12, 0.08, 0.06, seg=10)
        mastros.append(Vector((q.x, q.y, z0 + 7.55)))
        layout['props'].append({'kit': 'mastro', 'x': round(q.x, 2), 'y': round(q.y, 2), 'r': 0.35})
    for k in range(6):
        bandeirola(c, mastros[k], mastros[(k + 1) % 6], n=22, sag=1.1, nome=f'BANDEIROLA_praca_{k}', fase=k * 0.9 + 3)
    for k in range(3):
        bandeirola(c, mastros[k], mastros[k + 3], n=42, sag=2.4, nome=f'BANDEIROLA_praca_x{k}', fase=k * 1.7 + 5)
    sup.obj('SUPORTES_bandeirolas', c, K.mats())
    # portao: tochas (luz) e placa
    port = ctx['V'][0]
    for sx in (-1, 1): _luz('LUZ_tocha', (port.x + sx * 2.65, port.y - 3.95, 3.6), 220, '#FF8A2E', cc['luzes'], 0.2)
    for chave, prof, z, en, cor, rr in (('taverna', 9.7, 2.5, 180, '#FFB24A', 0.15), ('ferraria', 5.0, 1.6, 400, '#FF6A1A', 0.4)):
        ctr, yaw = ctx[chave]; f = Vector((math.sin(yaw), -math.cos(yaw))); q = ctr + f * prof
        _luz('LUZ_' + ('forja' if chave == 'ferraria' else chave), (q.x, q.y, H(q.x, q.y) + z), en, cor, cc['luzes'], rr)
    # fora: cercas dos dois lados da estrada no prado (com falhas), feno, carroca, placa (composicao da ref prado_1)
    S = suave(ESTRADA, 0.5)
    for lado in (1, -1):
        for i in range(0, len(S) - 6, 6):
            p = S[i]
            if p.y > -134 or p.y < -232: continue
            t = (S[i + 6] - p).normalized(); n = Vector((-t.y, t.x)); q = p + n * 3.3 * lado + t * 1.5
            if poly_dist(q, RIO) < 8 or (q - PRADO_CAM).length < 5: continue
            if rnd.random() < (0.12 if lado == 1 else 0.35): continue
            inst('cerca', (q.x, q.y), math.atan2(t.y, t.x), 1.0, c)
    fenos = []
    for (x, y, k) in ((-4, -146, 'feno'), (19, -131, 'feno'), (-7, -150, 'feno'), (26, -170, 'carroca_feno'), (2.6, -180.5, 'placa_direcao'),
                      (-70, -158, 'feno'), (-104, -160, 'carroca_feno'), (-78, -192, 'feno'), (21, -150, 'rocha_b'), (-14, -172, 'rocha_a')):
        if k == 'feno' and poly_dist(Vector((x, y)), RIO) < 16: continue   # sem cerca perto do rio/ponte: nao entra
        if k == 'feno' and poly_dist(Vector((x, y)), ESTRADA) < 30:   # (fenos: lista dos ja colocados)   # feno encostado atras da cerca da estrada
            q = Vector((x, y)); Sx = suave(ESTRADA, 0.5); e = min(Sx, key=lambda s_: (s_ - q).length); d_ = (q - e).normalized()
            q = e + d_ * (3.3 + 1.1)
            ti = Sx.index(e); tg = (Sx[min(ti + 1, len(Sx) - 1)] - Sx[max(ti - 1, 0)]).normalized()
            while any((q - f_).length < 2.6 for f_ in fenos): q = q + tg * 2.6   # um fardo do lado do outro, sem encavalar
            fenos.append(q); x, y = q.x, q.y
        elif k == 'feno':   # feno da fazenda: junto da carroca/casa mais perto
            alvo = min(((-104, -160), (-112, -150), (-74, -188), (-60, -150)), key=lambda a_: math.hypot(a_[0] - x, a_[1] - y))
            d_ = Vector((x - alvo[0], y - alvo[1])); d_ = d_.normalized() if d_.length > 0 else Vector((1, 0)); x, y = alvo[0] + d_.x * 4.2, alvo[1] + d_.y * 4.2
        inst(k, (x, y), rnd.uniform(0, 6.28), 1.0, c)
        layout['props'].append({'kit': k, 'x': round(x, 2), 'y': round(y, 2), 'r': 1.0, 'ancora': 'cerca/fazenda', 'fora': 1})
    # ponte de madeira onde a estrada cruza o riacho
    Sr = suave(ESTRADA, 0.5); best = min(Sr, key=lambda p: poly_dist(p, RIO))
    i = Sr.index(best); t = (Sr[i + 2] - Sr[i - 2]).normalized()
    inst('ponte', (best.x, best.y, -0.12), math.atan2(t.y, t.x) - math.pi / 2, 1.0, c, 'PONTE')
    ctx['ponte'] = (best.x, best.y)


# ------------------------------------------------------------------ NATUREZA
def na_frente_cam(p, dist=45.0, folga=7.0):
    """True se p (xy) cai no cone de visao de uma camera de chao (z<4) a menos de dist metros: ali nao entram arvores."""
    p = Vector(p[:2])
    for nm, (loc, alvo, lente, nev) in CAMS.items():
        if loc[2] > 4: continue
        o = Vector(loc[:2]); f = Vector(alvo[:2]) - o; d = p - o; L = d.length
        if L < 2.0: return True
        if L > dist or f.length < 1e-6: continue
        hf = math.atan(10.125 / lente) + math.radians(folga)
        if d.normalized().dot(f.normalized()) > math.cos(hf): return True
    return False


def montar_natureza(ctx, n_arv=2400):
    cc, G = ctx['cc'], ctx['G']; c = cc['natureza']; m = K.mats()
    # campos cultivados perto do moinho (faixas)
    campos = []
    for i, (cx, cy, w, d, ang) in enumerate(((-130, -150, 38, 26, 0.2), (-150, -178, 30, 22, 0.15), (-118, -205, 34, 20, 0.25), (-70, -215, 26, 30, -0.1),
                                             (-160, -125, 30, 18, 0.3), (70, -175, 36, 24, -0.2), (90, -150, 28, 20, -0.25), (60, -205, 30, 22, -0.15))):
        mat = T.toon(f'k_campo_{i}', rnd.choice(('#E2C452', '#9FCB4A', '#C9D45A', '#7FBE45', '#D9B44A')), pattern='listras',
                     pat={'cor2': '#B79A3A' if i % 2 else '#6FA83A', 'larg': 1.4, 'eixo': 0}, brush=0.04, haze=(18, 300, 0.72),
                     tex=dict(id='reed_roof_04' if i % 2 else 'leafy_grass', escala=4.0, forca=0.55, croma=0.0, bump=0.0))
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=int(w / 2), y_segments=int(d / 2), size=0.5)
        for v in bm.verts:
            x, y = v.co.x * w, v.co.y * d; X = cx + x * math.cos(ang) - y * math.sin(ang); Y = cy + x * math.sin(ang) + y * math.cos(ang)
            v.co = (x, y, 0); v.co.z = 0
            v.co = Vector((x, y, H(X, Y) + 0.07))
        me = bpy.data.meshes.new(f'CAMPO_{i}'); bm.to_mesh(me); bm.free(); me.materials.append(mat)
        ob = bpy.data.objects.new(f'CAMPO_{i}', me); c.objects.link(ob); ob.location = (cx, cy, 0); ob.rotation_euler.z = ang
        # o z ja foi calculado no mundo: desfaz rotacao so em xy
        for v in me.vertices:
            pass
        campos.append((Vector((cx, cy)), max(w, d) / 2 + 2))
    def livre_fora(p):
        r = (p - C).length
        if r < R_MUR + 8: return False
        if poly_dist(p, ESTRADA) < 5.5 or (abs(p.y + 118) < 70 and poly_dist(p, RIO) < 9): return False
        if (p - MOINHO).length < 14: return False
        for cc_, rr in campos:
            if (p - cc_).length < rr: return False
        return True
    tipos = [('arvore_g', 3), ('arvore_m', 4), ('arvore_p', 2), ('pinheiro_g', 2), ('pinheiro_m', 2)]
    tot = sum(w for _, w in tipos); feitos = 0; tent = 0
    while feitos < n_arv and tent < n_arv * 8:
        tent += 1
        # mais densidade longe (florestas), pouca no prado da camera
        r = 110 + (rnd.random() ** 0.6) * 420; a = rnd.uniform(0, 6.283)
        p = C + Vector((r * math.cos(a), r * math.sin(a)))
        if abs(p.x) < 60 and -250 < p.y < -140 and rnd.random() < 0.85: continue
        if not livre_fora(p) or na_frente_cam(p): continue
        rr = rnd.uniform(0, tot); k = tipos[0][0]
        for nm, w in tipos:
            rr -= w
            if rr <= 0: k = nm; break
        if r > 250 and rnd.random() < 0.5: k = rnd.choice(('pinheiro_g', 'pinheiro_m'))
        esc = rnd.uniform(0.85, 1.3) * (1.0 + 0.9 * smooth(140, 380, r))   # longe: maiores (copa Poly Haven e mais rala que a antiga)
        inst(k, (p.x, p.y, H(p.x, p.y) - 0.1), rnd.uniform(0, 6.283), esc, c); feitos += 1
    # arvores e arbustos marcando a estrada e o rio (como na ref do prado)
    for i, p in enumerate(suave(ESTRADA, 9.0)):
        if p.y > -95 or p.y < -300: continue
        for lado in (-1, 1):
            if rnd.random() < 0.45:
                q = p + Vector((lado * rnd.uniform(7, 13), rnd.uniform(-3, 3)))
                if livre_fora(q) and not na_frente_cam(q, 60): inst(rnd.choice(('arvore_g', 'arvore_m', 'arbusto_a', 'arbusto_b')), q, rnd.uniform(0, 6.28), rnd.uniform(0.9, 1.3), c)
    for p in suave(RIO, 11.0):
        for lado in (-1, 1):
            q = p + Vector((rnd.uniform(-3, 3), lado * rnd.uniform(7.5, 10)))
            if rnd.random() < 0.6 and poly_dist(q, ESTRADA) > 6 and not na_frente_cam(q, 16): inst(rnd.choice(('arbusto_a', 'arbusto_b', 'rocha_a', 'arvore_p')), q, rnd.uniform(0, 6.28), rnd.uniform(0.8, 1.2), c)
    # moitas de arvores que emolduram a CAM_prado (bordas do quadro), como na ref prado_1
    for (cx, cy, nn, rr) in ((16.5, -156, 3, 4.5), (-5, -165, 3, 4.0), (-13, -134, 2, 3.5), (15, -104, 3, 5.0), (-22, -112, 3, 5.0), (30, -128, 2, 4.0)):
        for k in range(nn):
            q = Vector((cx + rnd.uniform(-rr, rr), cy + rnd.uniform(-rr, rr)))
            if poly_dist(q, ESTRADA) < 4.5 or poly_dist(q, RIO) < 7: continue
            inst(rnd.choice(('arvore_g', 'arvore_m', 'arvore_m', 'pinheiro_m')), q, rnd.uniform(0, 6.28), rnd.uniform(0.85, 1.2), c)
        for k in range(2):
            q = Vector((cx + rnd.uniform(-rr, rr) * 1.3, cy + rnd.uniform(-rr, rr) * 1.3))
            if poly_dist(q, ESTRADA) > 3.5 and poly_dist(q, RIO) > 6: inst(rnd.choice(('arbusto_a', 'arbusto_b')), q, rnd.uniform(0, 6.28), rnd.uniform(0.8, 1.2), c)
    # arbustos/arvores ao pe da muralha e no morro do castelo
    for k in range(70):
        a = rnd.uniform(0, 6.283); r = R_MUR + rnd.uniform(5, 14); p = C + Vector((r * math.cos(a), r * math.sin(a)))
        if poly_dist(p, ESTRADA) > 6 and not na_frente_cam(p, 30): inst(rnd.choice(('arbusto_a', 'arbusto_b', 'arvore_p', 'rocha_a')), p, rnd.uniform(0, 6.28), rnd.uniform(0.8, 1.3), c)
    for k in range(40):
        a = rnd.uniform(0, 6.283); r = rnd.uniform(25, 40); p = CASTELO + Vector((r * math.cos(a), r * math.sin(a)))
        cells = G.rect_cells(p.x, p.y, 2.5, 2.5, 0)
        if G.livre(cells): G.marca(cells); inst(rnd.choice(('arvore_m', 'arvore_p', 'arbusto_a', 'pinheiro_m')), p, rnd.uniform(0, 6.28), rnd.uniform(0.8, 1.2), c)
    # quintais: sobras da grade dentro da muralha viram jardins (arvore, arbusto, feno, barris)
    # Arvore/arbusto pode ficar solto no gramado; barril, caixote, feno, carrinho e vaso so ENCOSTADOS no fundo de
    # uma casa (ate 0.4 m da parede) e longe da rua. Perto das cameras de chao: so arbusto (nao tapa a vista).
    pts = [(x, y) for x in np.arange(-90, 90, 2.5) for y in np.arange(-80, 106, 2.5)]; rnd.shuffle(pts); q = 0
    predios = ctx['layout']['predios']
    for (x, y) in pts:
        cells = G.rect_cells(x, y, 2.2, 2.2, 0)
        if not G.livre(cells) or rnd.random() >= 0.3: continue
        if na_rua((x, y), 1.2): continue
        dp = dist_predio((x, y), predios)
        perto_cam = na_frente_cam((x, y), 25)
        if dp < 1.8 and rnd.random() < 0.45:
            kit = rnd.choice(('barris', 'caixotes', 'feno', 'carrinho_mao', 'vasos', 'barril'))
            if dp > raio_kit(kit) + 0.25 or dp < raio_kit(kit) * 0.6: kit = 'arbusto_a'
        else:
            kit = rnd.choice(('arbusto_a', 'arbusto_b')) if perto_cam else rnd.choice(('arvore_p', 'arvore_m', 'arvore_p', 'arbusto_a', 'arbusto_b', 'arbusto_a', 'arbusto_b'))
        G.marca(cells); q += 1
        inst(kit, (x, y), rnd.uniform(0, 6.28), rnd.uniform(0.7, 1.0) if kit not in PROPS_COMUNS else 1.0, c)
        ctx['layout']['props'].append({'kit': kit, 'x': round(float(x), 2), 'y': round(float(y), 2), 'r': round(raio_kit(kit), 2),
                                       'ancora': 'parede' if kit in PROPS_COMUNS else 'natureza', 'quintal': 1})
    return {'arvores': feitos, 'quintais': q}


# ------------------------------------------------------------------ CEU / MONTANHAS
def montar_ceu(ctx):
    c = ctx['cc']['ceu']
    tx = dict(id='aerial_grass_rock', escala=90.0, forca=0.6, croma=0.0, bump=0.4)
    m_mont = T.toon('k_montanha', '#6E9FBC', pos=(0.35, 0.7), brush=0.06, brush_scale=0.02, haze=(250, 1600, 0.5), tex=tx)
    m_mont2 = T.toon('k_montanha_verde', '#5E9A62', pos=(0.35, 0.7), brush=0.08, brush_scale=0.03, haze=(250, 1400, 0.55), tex=tx)
    for i in range(14):
        a = 2 * math.pi * i / 14 + rnd.uniform(-0.1, 0.1); R = rnd.uniform(850, 1100); s = rnd.uniform(160, 260)
        cx, cy = C.x + R * math.cos(a), C.y + R * math.sin(a)
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=120, y_segments=60, size=1)
        for v in bm.verts:
            x, y = v.co.x * s * 3, v.co.y * s; rr = math.hypot(v.co.x * 2.2, v.co.y * 2)
            v.co = (x, y, max(0, 1 - rr) ** 1.3 * s * (0.8 + 0.3 * noise.noise(Vector((x / 60, y / 60, i)))) + max(0, 1 - rr) * s * 0.25 * abs(noise.noise(Vector((x / 22, y / 22, i + 9)))) - 5)
        me = bpy.data.meshes.new(f'MONTANHA_{i}'); bm.to_mesh(me); bm.free(); me.materials.append(m_mont if i % 3 else m_mont2)
        for p in me.polygons: p.use_smooth = True
        ob = bpy.data.objects.new(f'MONTANHA_{i}', me); c.objects.link(ob); ob.location = (cx, cy, 0); ob.rotation_euler.z = a + math.pi / 2
    for k in range(26):
        a = rnd.uniform(0, 6.283); R = rnd.uniform(380, 900); z = rnd.uniform(110, 300)
        e = inst(rnd.choice(('nuvem_a', 'nuvem_b', 'nuvem_c')), (C.x + R * math.cos(a), C.y + R * math.sin(a), z), rnd.uniform(0, 6.28), rnd.uniform(0.8, 1.6), c)
        e.scale.z *= 0.75
        vel = rnd.uniform(1.5, 3.5) * (1.0 + (z - 110) / 300)   # m/s, as mais altas andam mais rapido
        for eixo, ve in ((0, vel), (1, vel * 0.35)):
            fc = e.driver_add('location', eixo); fc.driver.type = 'SCRIPTED'
            x0 = e.location[eixo]; fc.driver.expression = f'{x0:.2f}+frame/24*{ve:.3f}'
    lua(c)


def lua(c, az=4.0, elev=18.0, dist=1500.0, raio=62.0):
    """lua grande ao norte (na frente das cameras principais), so no modo noite; emissao pura, sem nevoa."""
    m, n, l = T.new_mat('k_lua'); n.clear(); N = T._N(m)
    out = N('ShaderNodeOutputMaterial'); nz = N('ShaderNodeTexNoise', Scale=3.5, Detail=2.0); N.set(nz, 'Vector', T._coord(N))
    cor = N.mix(N.math('GREATER_THAN', nz.outputs['Fac'], 0.56), T.hexcol('#F4F6FF'), T.hexcol('#C9D3F0'))
    em = N('ShaderNodeEmission'); N.set(em, 0, cor); N.set(em, 1, 2.2); N.l.new(em.outputs[0], out.inputs[0])
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=raio)
    me = bpy.data.meshes.new('LUA'); bm.to_mesh(me); bm.free(); me.materials.append(m)
    for p_ in me.polygons: p_.use_smooth = True
    ob = bpy.data.objects.new('LUA', me); c.objects.link(ob)
    a, e = math.radians(az), math.radians(elev)
    ob.location = (C.x + dist * math.sin(a) * math.cos(e), C.y + dist * math.cos(a) * math.cos(e) - 150, dist * math.sin(e))
    ob['so_noite'] = 1; ob.visible_shadow = False; ob.hide_render = ob.hide_viewport = True
    return ob


# ------------------------------------------------------------------ CAMERAS E RENDER
CAMS = {  # nome: (local, alvo, lente, nevoa)
    'prado': ((8, -190, 1.55), (-4, -83, -3), 26, 1.0),
    'portao_fora': ((5, -113, 1.6), (0, -83, 7.0), 28, 1.0),
    'ponte': ((15, -141, 1.5), (-2, -126, 1.6), 30, 1.0),
    'rua': ((1, -74, 1.7), (-1, -30, 5.5), 30, 1.0),
    'praca': ((4, -12, 4.2), (-3, 12, 1.0), 26, 1.0),   # dentro do circulo da praca (nunca tem casa)
    'taverna': ((-3, 11, 1.7), (-13.6, 27.6, 3.6), 24, 1.0),
    'castelo': ((-1.0, 21, 1.6), (0, 62, 15), 26, 1.0),
    'muralha': ((-26, -78, 10.4), (14, -20, 4), 32, 0.8),
    'beco': ((-47.8, 4.0, 1.6), (-70, 4.8, 3.0), 22, 1.0),
    'igreja': ((5, 2, 1.7), (33.8, 4, 11), 22, 1.0),
    'fonte': ((3.2, -2.6, 1.75), (0, 4, 1.0), 32, 1.0),   # detalhe: fonte da praca (agua animada)
    'aerea': ((-150, -262, 150), (0, 5, 0), 30, 0.22),
    'zoomout': ((10, -420, 330), (0, 0, 0), 32, 0.2),
}


def grama_cameras(nomes=('prado', 'portao_fora', 'ponte')):
    import grama3d as G3; importlib.reload(G3)
    c = T.coll('CIDADE_grama', bpy.data.collections['CIDADE']); feitos = {}
    bpy.context.view_layer.update()   # matrix_world das cameras recem-movidas
    def excluir(x, y):
        p = Vector((x, y))
        # a estrada tem meia largura 2.3 (+-8 % de ruido): a grama nasce a 1.85 m do eixo, por cima da borda da terra
        return poly_dist(p, ESTRADA) < 1.85 + 0.12 * noise.noise(Vector((x / 3.0, y / 3.0, 7.0))) or \
            (abs(y + 118) < 70 and poly_dist(p, RIO) < 5.6) or (p - C).length < R_MUR + 1.0   # muralha/torres escondem o que entra
    for nm in nomes:
        ob = G3.grama_camera(bpy.data.objects['CAM_' + nm], H, 0.6, 22.0, excluir, c, passo=0.3, margem=1.6)
        feitos[nm] = len(ob.data.polygons)
    return feitos


def cameras():
    sc = bpy.context.scene; col = T.coll('CAMERAS')
    for nm, (loc, alvo, lente, nev) in CAMS.items():
        o = bpy.data.objects.get('CAM_' + nm)
        if not o:
            cd = bpy.data.cameras.new('CAM_' + nm); o = bpy.data.objects.new('CAM_' + nm, cd); col.objects.link(o)
        o.data.lens = lente; o.data.sensor_fit = 'VERTICAL'; o.data.sensor_height = 36; o.data.clip_end = 5000; o.data.clip_start = 0.1
        if loc[2] < 4: loc = (loc[0], loc[1], loc[2] + H(loc[0], loc[1])); alvo = (alvo[0], alvo[1], alvo[2] + H(alvo[0], alvo[1]))
        o.location = loc; o.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        o['nevoa'] = nev
    return list(CAMS)


def luz(modo='dia'):
    T.luz_modo(modo)


def render_vista(nome, modo='dia', pct=50, amostras=16, sufixo=''):
    import time
    sc = bpy.context.scene; cam = bpy.data.objects['CAM_' + nome]; sc.camera = cam
    for ob in bpy.data.objects:
        if ob.name.startswith('GRAMA_') and 'camera' in ob: ob.hide_render = ob['camera'] != cam.name
    T.luz_modo(modo); T.set_global(HazeMul=T.MODOS[modo]['glob']['HazeMul'] * cam.get('nevoa', 1.0))
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, pct
    T.eevee(amostras); sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = DIR + rf'\previews\vista_{nome}_{modo}{sufixo}.png'
    t = time.time(); bpy.ops.render.render(write_still=True); return round(time.time() - t, 1)


def salvar_layout(ctx):
    cams = {}
    for nm, (loc, alvo, lente, nev) in CAMS.items():
        o = bpy.data.objects.get('CAM_' + nm)
        if o: cams[nm] = {'loc': [round(v, 2) for v in o.location], 'alvo': list(alvo), 'lente': lente, 'chao': loc[2] < 4}
    ctx['layout']['cameras'] = cams
    with open(DIR + r'\layout.json', 'w', encoding='utf-8') as f:
        json.dump(ctx['layout'], f, ensure_ascii=False)


def montar():
    import time; t = time.time(); ctx = montar_base(); n = montar_predios(ctx); montar_props(ctx); nat = montar_natureza(ctx); montar_ceu(ctx)
    cameras(); g = grama_cameras(); T.eevee(16); T.luz_modo('dia'); salvar_layout(ctx)
    bpy.context.view_layer.layer_collection.children['KIT'].exclude = True
    return {'predios': n, 'props': len(ctx['layout']['props']), **nat, 'grama': g, 's': round(time.time() - t, 1)}
