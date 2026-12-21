# build_heroi.py v3 — heroi recorrente (2.5D) a partir de biblioteca\refs\heroi\heroi_ref.jpg
# Estrutura modular (regra do usuario):
#   HEROI > HEROI_base (rig + boneco nu plano + HEROI_rosto: olhos/sobrancelhas/boca com shape keys)
#         > FIG_aventureiro (tunica e capa com textura de tecido, cinto/bolsa de couro, armadura 3D de metal, pocoes 3D de vidro)
#         > ACC_escudo, ACC_espada (metal 3D)
# Regras (FLUXO_CANAL.md sec. 7): metal/vidro 3D realistas, rosto dinamico (sem sprites), capa e liquidos com molas.
# Coordenadas medidas em px na vista frontal da ref (1344x756): S m/px, origem nos pes. -Y = em direcao a camera.
import bpy, bmesh, math
from mathutils import Vector, Matrix

S = 0.004
OX, OY = 345, 530
LS = 0.02
INKD = 0.005
INK_T = 0.013
INK_SHIFT = (0.002, -0.003)

def P(px, py): return ((px - OX) * S, (OY - py) * S)
def PS(pts): return [P(*p) for p in pts]
def L(i): return -i * LS

def lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def hexcol(h):
    h = h.lstrip('#'); return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)

# ================= MATERIAIS =================
MATS = {}
def _new_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes.get('Principled BSDF')

def _set(b, name, val):
    try: b.inputs[name].default_value = val
    except Exception: pass

def mat(name, hexc, rough=0.6, metal=0.0):
    if name in MATS: return MATS[name]
    m, n, l, b = _new_mat(name)
    _set(b, 'Base Color', hexcol(hexc)); _set(b, 'Roughness', rough); _set(b, 'Metallic', metal)
    m.diffuse_color = hexcol(hexc); MATS[name] = m; return m

def _noise(n, scale, detail=8, rough=0.6, x=-700, y=0):
    t = n.new('ShaderNodeTexNoise'); t.location = (x, y)
    t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = detail; t.inputs['Roughness'].default_value = rough
    return t

def _maprange(n, lo, hi, x=-400, y=0):
    r = n.new('ShaderNodeMapRange'); r.location = (x, y)
    r.inputs[1].default_value = 0.0; r.inputs[2].default_value = 1.0; r.inputs[3].default_value = lo; r.inputs[4].default_value = hi
    return r

def metal_mat(name, hexc, rough=0.2, bump=0.25, coat=0.5, hammer=45, scratch=22):
    """Metal realista: martelado (bump de ruido), riscos (voronoi), rugosidade variando, coat brilhante."""
    if name in MATS: return MATS[name]
    m, n, l, b = _new_mat(name)
    _set(b, 'Base Color', hexcol(hexc)); _set(b, 'Metallic', 1.0)
    _set(b, 'Coat Weight', coat); _set(b, 'Coat Roughness', 0.03)
    _set(b, 'Specular IOR Level', 0.7)
    tc = n.new('ShaderNodeTexCoord'); tc.location = (-1000, 0)
    nz = _noise(n, hammer, 6, 0.55, -750, 150); l.new(tc.outputs['Object'], nz.inputs['Vector'])
    vo = n.new('ShaderNodeTexVoronoi'); vo.location = (-750, -150); vo.feature = 'DISTANCE_TO_EDGE'
    vo.inputs['Scale'].default_value = scratch; l.new(tc.outputs['Object'], vo.inputs['Vector'])
    rr = _maprange(n, rough * 0.55, rough * 1.6, -450, 250); l.new(nz.outputs['Fac'], rr.inputs[0]); l.new(rr.outputs[0], b.inputs['Roughness'])
    # riscos finos e esparsos (so 25% das bordas do voronoi, bem estreitos) — nada de "vidro rachado"
    sc = _maprange(n, 0.18, 0.0, -450, -150); sc.inputs[1].default_value = 0.0; sc.inputs[2].default_value = 0.006
    l.new(vo.outputs['Distance'], sc.inputs[0])
    nm = _noise(n, 3, 2, 0.5, -750, -350); l.new(tc.outputs['Object'], nm.inputs['Vector'])
    gate = _maprange(n, 0.0, 1.0, -450, -350); gate.inputs[1].default_value = 0.55; gate.inputs[2].default_value = 0.62
    l.new(nm.outputs['Fac'], gate.inputs[0])
    sg = n.new('ShaderNodeMath'); sg.location = (-300, -250); sg.operation = 'MULTIPLY'
    l.new(sc.outputs[0], sg.inputs[0]); l.new(gate.outputs[0], sg.inputs[1])
    mx = n.new('ShaderNodeMath'); mx.location = (-250, 0); mx.operation = 'MULTIPLY_ADD'
    mx.inputs[1].default_value = 0.35
    l.new(nz.outputs['Fac'], mx.inputs[0]); l.new(sg.outputs[0], mx.inputs[2])
    bp = n.new('ShaderNodeBump'); bp.location = (-80, -200)
    bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.002
    l.new(mx.outputs[0], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = hexcol(hexc); m.metallic = 1.0; MATS[name] = m; return m

def fabric_mat(name, hexc, rough=0.85, sheen=0.35, weave=260):
    """Tecido: trama fina (ondas cruzadas) + ruido de manchas, sheen."""
    if name in MATS: return MATS[name]
    m, n, l, b = _new_mat(name)
    _set(b, 'Base Color', hexcol(hexc)); _set(b, 'Roughness', rough); _set(b, 'Sheen Weight', sheen)
    tc = n.new('ShaderNodeTexCoord'); tc.location = (-1100, 0)
    w1 = n.new('ShaderNodeTexWave'); w1.location = (-800, 150); w1.inputs['Scale'].default_value = weave; w1.bands_direction = 'X'
    w2 = n.new('ShaderNodeTexWave'); w2.location = (-800, -50); w2.inputs['Scale'].default_value = weave; w2.bands_direction = 'Z'
    for w in (w1, w2): l.new(tc.outputs['Object'], w.inputs['Vector'])
    nz = _noise(n, 12, 6, 0.6, -800, -250); l.new(tc.outputs['Object'], nz.inputs['Vector'])
    ad = n.new('ShaderNodeMath'); ad.location = (-550, 50); ad.operation = 'ADD'
    l.new(w1.outputs['Fac'], ad.inputs[0]); l.new(w2.outputs['Fac'], ad.inputs[1])
    bp = n.new('ShaderNodeBump'); bp.location = (-300, -150); bp.inputs['Strength'].default_value = 0.18; bp.inputs['Distance'].default_value = 0.001
    l.new(ad.outputs[0], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    # manchas de uso escurecem a cor
    mix = n.new('ShaderNodeMix'); mix.location = (-300, 200); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 0.35
    mix.inputs[6].default_value = hexcol(hexc)
    l.new(nz.outputs['Color'], mix.inputs[7]); l.new(mix.outputs[2], b.inputs['Base Color'])
    m.diffuse_color = hexcol(hexc); MATS[name] = m; return m

def leather_mat(name, hexc, rough=0.55):
    if name in MATS: return MATS[name]
    m, n, l, b = _new_mat(name)
    _set(b, 'Base Color', hexcol(hexc)); _set(b, 'Roughness', rough); _set(b, 'Coat Weight', 0.15); _set(b, 'Coat Roughness', 0.3)
    tc = n.new('ShaderNodeTexCoord'); tc.location = (-1000, 0)
    vo = n.new('ShaderNodeTexVoronoi'); vo.location = (-750, 0); vo.inputs['Scale'].default_value = 140
    nz = _noise(n, 90, 8, 0.65, -750, -220)
    for t in (vo, nz): l.new(tc.outputs['Object'], t.inputs['Vector'])
    ad = n.new('ShaderNodeMath'); ad.location = (-500, 0); ad.operation = 'ADD'
    l.new(vo.outputs['Distance'], ad.inputs[0]); l.new(nz.outputs['Fac'], ad.inputs[1])
    bp = n.new('ShaderNodeBump'); bp.location = (-280, -150); bp.inputs['Strength'].default_value = 0.3; bp.inputs['Distance'].default_value = 0.001
    l.new(ad.outputs[0], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = hexcol(hexc); MATS[name] = m; return m

def glass_mat(name):
    if name in MATS: return MATS[name]
    m, n, l, b = _new_mat(name)
    # vidro "blended": liquido aparece atraves dele no EEVEE; brilho vem do coat + especular forte
    _set(b, 'Base Color', (0.92, 0.97, 1.0, 1)); _set(b, 'Roughness', 0.02); _set(b, 'IOR', 1.47)
    _set(b, 'Transmission Weight', 0.0); _set(b, 'Coat Weight', 1.0); _set(b, 'Coat Roughness', 0.0)
    _set(b, 'Alpha', 0.22); _set(b, 'Specular IOR Level', 1.0)
    lw = n.new('ShaderNodeLayerWeight'); lw.location = (-500, -200); lw.inputs['Blend'].default_value = 0.35
    am = _maprange(n, 0.18, 0.75, -280, -200); l.new(lw.outputs['Fresnel'], am.inputs[0]); l.new(am.outputs[0], b.inputs['Alpha'])
    for attr, v in (('surface_render_method', 'BLENDED'), ('use_backface_culling', False), ('show_transparent_back', False)):
        try: setattr(m, attr, v)
        except Exception: pass
    m.diffuse_color = (0.9, 0.95, 1, 0.3); MATS[name] = m; return m

def liquid_mat(name, hexc, glow=0.6):
    if name in MATS: return MATS[name]
    m, n, l, b = _new_mat(name)
    c = hexcol(hexc)
    _set(b, 'Base Color', c); _set(b, 'Roughness', 0.05); _set(b, 'IOR', 1.34); _set(b, 'Transmission Weight', 0.85)
    _set(b, 'Emission Color', c); _set(b, 'Emission Strength', glow); _set(b, 'Subsurface Weight', 0.2)
    try: m.use_raytrace_refraction = True
    except Exception: pass
    m.diffuse_color = c; MATS[name] = m; return m

# ================= GEOMETRIA 2D =================
def area(p): return sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p))) / 2
def ccw(p): return p if area(p) > 0 else p[::-1]

def ellipse(c, rx, rz, n=48, lowerx=1.0, a0=0.0):
    out = []
    for i in range(n):
        t = a0 + 2 * math.pi * i / n
        x, z = rx * math.cos(t), rz * math.sin(t)
        if z < 0: x *= lowerx
        out.append((c[0] + x, c[1] + z))
    return out

def superellipse(c, rx, rz, e=3.0, n=64):
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n; ct, st = math.cos(t), math.sin(t)
        out.append((c[0] + rx * math.copysign(abs(ct) ** (2 / e), ct), c[1] + rz * math.copysign(abs(st) ** (2 / e), st)))
    return out

def chaikin(p, it=2):
    for _ in range(it):
        q = []
        for i in range(len(p)):
            a, b = p[i], p[(i + 1) % len(p)]
            q += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
        p = q
    return p

def resample(p, n):
    """Reamostra poligono fechado em n pontos igualmente espacados (mais aneis = relevo mais liso)."""
    seg = [(Vector(p[i]), Vector(p[(i + 1) % len(p)])) for i in range(len(p))]
    lens = [(b - a).length for a, b in seg]; tot = sum(lens); out = []
    for k in range(n):
        d = tot * k / n; i = 0
        while d > lens[i] and i < len(lens) - 1: d -= lens[i]; i += 1
        a, b = seg[i]; t = d / lens[i] if lens[i] else 0
        q = a.lerp(b, t); out.append((q.x, q.y))
    return out

def offset(p, t):
    p = ccw(p); out = []
    for i in range(len(p)):
        p0, p1, p2 = Vector(p[i - 1]), Vector(p[i]), Vector(p[(i + 1) % len(p)])
        e1, e2 = p1 - p0, p2 - p1
        if e1.length < 1e-9 or e2.length < 1e-9: out.append(tuple(p1)); continue
        e1.normalize(); e2.normalize()
        n1, n2 = Vector((e1.y, -e1.x)), Vector((e2.y, -e2.x)); nv = n1 + n2
        if nv.length < 1e-6: nv = n1
        nv.normalize(); q = p1 + nv * (t / max(0.35, nv.dot(n1))); out.append((q.x, q.y))
    return out

def bez(p0, p1, p2, n=14):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in [i / (n - 1) for i in range(n)]]

def widths3(n, w0, wm, w1):
    return [(w0 + (wm - w0) * (i / (n - 1)) / 0.5) if i / (n - 1) <= 0.5 else (wm + (w1 - wm) * ((i / (n - 1)) - 0.5) / 0.5) for i in range(n)]

def stroke(pts, ws):
    Ls, Rs = [], []
    for i in range(len(pts)):
        p = Vector(pts[i])
        d = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        nr = Vector((-d.y, d.x)); w = ws[i] / 2
        Ls.append(tuple(p + nr * w)); Rs.append(tuple(p - nr * w))
    return Ls + Rs[::-1]

def capsule(a, b, w0, w1, n=10):
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); nr = Vector((-d.y, d.x))
    a0 = math.atan2(nr.y, nr.x); pts = []
    for i in range(n + 1):
        t = a0 - math.pi * i / n; pts.append(tuple(b + Vector((math.cos(t), math.sin(t))) * w1 / 2))
    for i in range(n + 1):
        t = a0 + math.pi - math.pi * i / n; pts.append(tuple(a + Vector((math.cos(t), math.sin(t))) * w0 / 2))
    return pts

def mirror(pts): return [(2 * OX - x, y) for x, y in pts]

def ring_mesh(p, rings, cen=None):
    if cen is None: cen = (sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p))
    cx, cz = cen; n = len(p); v = [(cx, cz)]; r = [0.0]; f = []
    for k in range(1, rings + 1):
        s = k / rings; v += [(cx + (x - cx) * s, cz + (z - cz) * s) for x, z in p]; r += [s] * n
    for i in range(n): f.append([0, 1 + i, 1 + (i + 1) % n])
    for k in range(1, rings):
        b0, b1 = 1 + (k - 1) * n, 1 + k * n
        for i in range(n): f.append([b0 + i, b1 + i, b1 + (i + 1) % n, b0 + (i + 1) % n])
    return v, f, r

# ================= MALHAS =================
def _mesh(name, v2, faces, y, m, coll, normals=None, ys=None, smooth=False):
    verts = [(x, (ys[i] if ys else y), z) for i, (x, z) in enumerate(v2)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for mm in (m if isinstance(m, list) else [m]): me.materials.append(mm)
    if normals:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        me.normals_split_custom_set_from_vertices([normals(x, z) for x, z in v2])
    elif smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    return ob

def ink_of(name, pts, y, coll):
    ip = [(x + INK_SHIFT[0], z + INK_SHIFT[1]) for x, z in offset(ccw(pts), INK_T)]
    return _mesh(name + '_tinta', ip, [list(range(len(ip)))], y + INKD, MAT_INK, coll)

def mk(name, pts, y, m, coll, rings=0, normals=None, ink=True):
    """Peca PLANA (boneco). y em metros."""
    pts = ccw(pts)
    if rings: v2, f, _ = ring_mesh(pts, rings)
    else: v2, f = pts, [list(range(len(pts)))]
    obs = [_mesh(name, v2, f, y, m, coll, normals)]
    if ink: obs.append(ink_of(name, pts, y, coll))
    return obs

def _inside(px, pz, poly):
    c = False; n = len(poly)
    for i in range(n):
        x1, z1 = poly[i]; x2, z2 = poly[(i + 1) % n]
        if (z1 > pz) != (z2 > pz) and px < (x2 - x1) * (pz - z1) / (z2 - z1) + x1: c = not c
    return c

def _seg_dist(px, pz, poly):
    best = 1e9; bp = None
    for i in range(len(poly)):
        ax, az = poly[i]; bx, bz = poly[(i + 1) % len(poly)]
        dx, dz = bx - ax, bz - az; L2 = dx * dx + dz * dz
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L2))
        qx, qz = ax + t * dx, az + t * dz; d = math.hypot(px - qx, pz - qz)
        if d < best: best, bp = d, (qx, qz)
    return best, bp

def grid_relief(poly, step):
    """Grade uniforme recortada no contorno (borda encaixada no poligono) + distancia ate a borda por vertice."""
    xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
    x0, x1, z0, z1 = min(xs) - step, max(xs) + step, min(zs) - step, max(zs) + step
    nx, nz = int((x1 - x0) / step) + 2, int((z1 - z0) / step) + 2
    ins = [[_inside(x0 + i * step, z0 + j * step, poly) for j in range(nz)] for i in range(nx)]
    vid = {}; v2 = []; faces = []
    def V(i, j):
        if (i, j) not in vid: vid[(i, j)] = len(v2); v2.append((x0 + i * step, z0 + j * step))
        return vid[(i, j)]
    for i in range(nx - 1):
        for j in range(nz - 1):
            if ins[i][j] and ins[i + 1][j] and ins[i + 1][j + 1] and ins[i][j + 1]:
                faces.append([V(i, j), V(i + 1, j), V(i + 1, j + 1), V(i, j + 1)])
    ec = {}
    for fc in faces:
        for a in range(4):
            e = tuple(sorted((fc[a], fc[(a + 1) % 4]))); ec[e] = ec.get(e, 0) + 1
    border = set()
    for (a, b), c in ec.items():
        if c == 1: border.update((a, b))
    ds = []
    for k, (x, z) in enumerate(v2):
        d, q = _seg_dist(x, z, poly)
        if k in border: v2[k] = q; d = 0.0
        ds.append(d)
    return v2, faces, ds, border

def mk3d(name, pts, y, m, coll, depth, rings=10, n=96, perfil='parabola', extra=None, ink=True, cen=None, step=None):
    """Peca com RELEVO 3D real (grade uniforme -> reflexo liso, sem 'estrela'). extra(x,z,r)->profundidade adicional."""
    pts = resample(ccw(pts), n)
    xs = [p[0] for p in pts]; zs = [p[1] for p in pts]
    size = min(max(xs) - min(xs), max(zs) - min(zs))
    step = step or max(0.0025, min(0.006, size / 22))
    v2, f, ds, border = grid_relief(pts, step)
    dmax = max(ds) or 1.0
    nb = [set() for _ in v2]
    for face in f:
        for a in range(4): i, j = face[a], face[(a + 1) % 4]; nb[i].add(j); nb[j].add(i)
    t = [d / dmax for d in ds]
    for _ in range(12):   # amacia o vinco do eixo medial
        t = [t[i] if i in border or not nb[i] else 0.5 * t[i] + 0.5 * sum(t[j] for j in nb[i]) / len(nb[i]) for i in range(len(v2))]
    tm = max(t) or 1.0
    hs = []
    for v in t:
        v = v / tm
        if perfil == 'esfera': h = math.sqrt(max(0.0, 1 - (1 - v) ** 2))
        elif perfil == 'plato': h = min(1.0, v * 3.0) ** 0.7
        else: h = 1 - (1 - v) ** 2
        hs.append(h)
    rr = [1 - h for h in hs]
    ys = [y - depth * h - (extra(x, z, r) if extra else 0.0) for (x, z), r, h in zip(v2, rr, hs)]
    obs = [_mesh(name, v2, f, y, m, coll, ys=ys, smooth=True)]
    if ink: obs.append(ink_of(name, pts, y, coll))
    obs[0]['relevo'] = {'y': y, 'depth': depth, 'perfil': perfil}
    return obs

def surface_y(ob, x, z):
    """Profundidade da superficie de uma peca mk3d no ponto (x,z): raycast ao longo de Y."""
    hit, loc, nrm, idx = ob.ray_cast(Vector((x, -5.0, z)), Vector((0, 1, 0)))
    return loc.y if hit else None

def sphere_obj(name, c3, r, m, coll, seg=16):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2), radius=r)
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(m)
    ob = bpy.data.objects.new(name, me); ob.location = c3; coll.objects.link(ob); return ob

def rivets(prefix, base_ob, pts_px, r_px, m, coll):
    out = []
    for i, (px, py) in enumerate(pts_px):
        x, z = P(px, py); y = surface_y(base_ob, x, z)
        if y is None: continue
        out.append(sphere_obj(f'{prefix}_rebite{i}', (x, y + r_px * S * 0.35, z), r_px * S, m, coll, 12))
    return out

def lathe(name, prof, c3, m, coll, seg=40, cap_top=False):
    """Solido de revolucao em torno do eixo Z local. prof = [(raio, altura)] de baixo para cima (raio 0 = polo)."""
    verts, faces, rings = [], [], []
    for r, h in prof:
        if r < 1e-6: rings.append([len(verts)]); verts.append((0, 0, h))
        else:
            ring = []
            for s in range(seg):
                a = 2 * math.pi * s / seg; ring.append(len(verts)); verts.append((r * math.cos(a), r * math.sin(a), h))
            rings.append(ring)
    for A, B in zip(rings[:-1], rings[1:]):
        if len(A) == 1 and len(B) > 1:
            for s in range(seg): faces.append([A[0], B[s], B[(s + 1) % seg]])
        elif len(B) == 1 and len(A) > 1:
            for s in range(seg): faces.append([A[s], B[0], A[(s + 1) % seg]])
        elif len(A) > 1:
            for s in range(seg): faces.append([A[s], A[(s + 1) % seg], B[(s + 1) % seg], B[s]])
    if cap_top and len(rings[-1]) > 1: faces.append(rings[-1][::-1])
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(m)
    ob = bpy.data.objects.new(name, me); ob.location = c3; coll.objects.link(ob)
    # normais para fora
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return ob

def sphere_normals(c, rx, rz, k=0.85):
    def f(x, z):
        a, b = (x - c[0]) / rx * k, (z - c[1]) / rz * k
        r2 = min(a * a + b * b, 0.92); return Vector((a, -math.sqrt(1 - r2), b)).normalized()
    return f

def cyl_normals(cx, rx, k=0.7):
    def f(x, z):
        a = max(-0.95, min(0.95, (x - cx) / rx * k)); return Vector((a, -math.sqrt(1 - a * a), 0)).normalized()
    return f

# ================= ROSTO DINAMICO (shape keys) =================
# Pecas: olho.R/L (pupila + esclera + aro, 3 faces), sobrancelha.R/L, boca. Mesmo numero de vertices em todas as formas.
NB = 10   # pontos da linha central das sobrancelhas
NM = 12   # pontos da linha central da boca
NE = 24   # pontos do contorno dos olhos

def _eye_parts(c, pupil, sclera):
    """pupil/sclera: listas de NE pontos px. Retorna pontos px de (aro, esclera, pupila)."""
    return [offset(ccw(sclera), 2.5) if area(sclera) != 0 else sclera, sclera, pupil]

def _oval(c, rx, ry, flat_top=None, dy=0, dx=0):
    pts = ellipse((c[0] + dx, c[1] + dy), rx, ry, NE, a0=math.pi)
    if flat_top is not None: pts = [(x, max(y, c[1] + dy - flat_top)) for x, y in pts]   # px: y menor = mais alto
    return pts

def _tiny(c): return ellipse(c, 0.4, 0.4, NE, a0=math.pi)

def eye_shapes(c):
    big = _oval(c, 13, 15)
    return {
        'Basis':       _eye_parts(c, _oval(c, 5.5, 8), _tiny(c)),
        'panico':      _eye_parts(c, _oval(c, 3.2, 3.2, dy=2), big),
        'semicerrado': _eye_parts(c, _oval(c, 6.5, 8, flat_top=1.5, dy=1.5), _tiny(c)),
        'piscar':      _eye_parts(c, _oval(c, 7, 0.9, dy=2), _tiny(c)),
        'olhar_x':     _eye_parts(c, _oval(c, 5.5, 8, dx=4), _tiny(c)),
        'olhar_y':     _eye_parts(c, _oval(c, 5.5, 8, dy=-3), _tiny(c)),
    }

def brow_shapes(side):
    D = {
        'Basis':      (bez((306, 171), (320, 169), (334, 172), NB), (4, 6, 7)),
        'bravo':      (bez((303, 166), (320, 171), (336, 181), NB), (3, 7, 10)),
        'preocupado': (bez((303, 171), (318, 164), (333, 158), NB), (3, 6, 8)),
        'erguido':    (bez((304, 166), (318, 152), (334, 162), NB), (3, 7, 6)),
    }
    out = {}
    for k, (pts, w) in D.items():
        if side == 'L': pts = mirror(pts)
        out[k] = [stroke(pts, widths3(NB, *w))]
    return out

def _mouth_ellipse(c, rx, ry):
    bottom = [(c[0] + rx * math.cos(a), c[1] + ry * math.sin(a)) for a in [math.pi - math.pi * i / (NM - 1) for i in range(NM)]]
    top = [(c[0] + rx * math.cos(a), c[1] + ry * math.sin(a)) for a in [-math.pi * i / (NM - 1) for i in range(NM)]]
    return bottom + top

def mouth_shapes():
    S_ = lambda p0, c, p1, w: [stroke(bez(p0, c, p1, NM), widths3(NM, *w))]
    return {
        'Basis':   S_((338, 214), (346, 214.5), (354, 214), (3, 3, 3)),
        'triste':  S_((337, 216), (346, 210), (355, 216), (3, 3.4, 3)),
        'sorriso': S_((335, 210), (346, 220), (357, 210), (2.5, 4, 2.5)),
        'maroto':  S_((334, 214), (350, 219), (362, 206), (2, 4, 2)),
        'aberto':  [_mouth_ellipse((346, 221), 10, 13)],
    }

def face_part(name, shapes, y, mats, mat_idx, dys, coll):
    """shapes: {key: [poligono_px por face]}. Cria malha com shape keys (mesma ordem de vertices)."""
    base = shapes['Basis']
    flip = [area(PS(poly)) < 0 for poly in base]
    def verts_of(polys):
        vs = []
        for fi, poly in enumerate(polys):
            pp = PS(poly)
            if flip[fi]: pp = pp[::-1]
            vs += [(x, y + dys[fi], z) for x, z in pp]
        return vs
    vb = verts_of(base); faces = []; i0 = 0
    for poly in base: faces.append(list(range(i0, i0 + len(poly)))); i0 += len(poly)
    me = bpy.data.meshes.new(name); me.from_pydata(vb, [], faces); me.update()
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index', mat_idx)
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    ob.shape_key_add(name='Basis', from_mix=False)
    for k, polys in shapes.items():
        if k == 'Basis': continue
        kb = ob.shape_key_add(name=k, from_mix=False)
        for i, co in enumerate(verts_of(polys)): kb.data[i].co = co
        if k.startswith('olhar'): kb.slider_min = -1.0
        kb.value = 0.0   # Blender 5.x cria shape key com valor 1
    ob.visible_shadow = False
    return ob

# ================= CENA =================
def coll(name, parent):
    c = bpy.data.collections.new(name); parent.children.link(c); return c

def build():
    global MAT_INK
    sc = bpy.context.scene
    C_HEROI = coll('HEROI', sc.collection)
    C_BASE = coll('HEROI_base', C_HEROI)
    C_ROSTO = coll('HEROI_rosto', C_BASE)
    C_FIG = coll('FIG_aventureiro', C_HEROI)
    C_ESC = coll('ACC_escudo', C_HEROI)
    C_ESP = coll('ACC_espada', C_HEROI)

    MAT_INK = mat('tinta', '#2A1B16', 0.9)
    M_LIMB = mat('membros', '#1E1512', 0.8)
    M_SKIN = mat('pele_cabeca', '#FCF7F4', 0.55)
    M_BODY = mat('corpo_nu', '#E6DED1', 0.7)
    M_WHITE = mat('olho_branco', '#FFFFFF', 0.4)

    # ---------- RIG ----------
    ad = bpy.data.armatures.new('HEROI_rig'); rig = bpy.data.objects.new('HEROI_rig', ad); C_BASE.objects.link(rig)
    ad.display_type = 'STICK'; rig.show_in_front = True
    for o in list(sc.objects): o.select_set(False)
    bpy.context.view_layer.objects.active = rig; rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = ad.edit_bones
    def B(name, h, t, parent=None, connect=False, deform=True):
        b = eb.new(name); hx, hz = P(*h); tx, tz = P(*t)
        b.head = (hx, 0, hz); b.tail = (tx, 0, tz); b.align_roll(Vector((0, -1, 0)))
        if parent: b.parent = eb[parent]; b.use_connect = connect
        b.use_deform = deform; return b
    B('root', (345, 530), (345, 490), deform=False)
    B('hips', (345, 440), (345, 420), 'root')
    B('spine', (345, 420), (345, 245), 'hips', True)
    B('head', (345, 245), (345, 120), 'spine', True)
    B('capa_1', (345, 246), (345, 319), 'spine')
    B('capa_2', (345, 319), (345, 392), 'capa_1', True)
    B('capa_3', (345, 392), (345, 465), 'capa_2', True)
    for side in ('R', 'L'):
        X = (lambda x: x) if side == 'R' else (lambda x: 2 * OX - x)
        B('upper_arm.' + side, (X(303), 262), (X(283), 318), 'spine')
        B('forearm.' + side, (X(283), 318), (X(270), 372), 'upper_arm.' + side, True)
        B('hand.' + side, (X(270), 372), (X(266), 392), 'forearm.' + side, True)
        B('thigh.' + side, (X(327), 438), (X(325), 480), 'hips')
        B('shin.' + side, (X(325), 480), (X(323), 518), 'thigh.' + side, True)
        B('foot.' + side, (X(323), 518), (X(303), 524), 'shin.' + side, True)
        B('IK_hand.' + side, (X(270), 372), (X(266), 392), 'root', deform=False)
        B('pole_arm.' + side, (X(245), 318), (X(245), 300), 'root', deform=False)
        B('IK_foot.' + side, (X(323), 518), (X(303), 524), 'root', deform=False)
        B('pole_leg.' + side, (X(300), 480), (X(300), 462), 'root', deform=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'

    def add_ik(bone, target, pole):
        pb = rig.pose.bones[bone]; rb = ad.bones[bone]
        c = pb.constraints.new('IK'); c.target = rig; c.subtarget = target
        c.pole_target = rig; c.pole_subtarget = pole; c.chain_count = 2
        best = None
        for ang in (0, 90, -90, 180):
            c.pole_angle = math.radians(ang); bpy.context.view_layer.update()
            err = (pb.head - rb.head_local).length + (pb.tail - rb.tail_local).length
            if best is None or err < best[0]: best = (err, ang)
        c.pole_angle = math.radians(best[1]); bpy.context.view_layer.update(); return best
    ik_report = {}
    for s in ('R', 'L'):
        ik_report['arm.' + s] = add_ik('forearm.' + s, 'IK_hand.' + s, 'pole_arm.' + s)
        ik_report['leg.' + s] = add_ik('shin.' + s, 'IK_foot.' + s, 'pole_leg.' + s)
        for b, t in (('hand.' + s, 'IK_hand.' + s), ('foot.' + s, 'IK_foot.' + s)):
            cr = rig.pose.bones[b].constraints.new('COPY_ROTATION'); cr.target = rig; cr.subtarget = t
    bpy.context.view_layer.update()

    def par(obs, bone):
        bpy.context.view_layer.update()   # matrix_world fica velha depois de setar .location
        for ob in obs:
            mw = ob.matrix_world.copy()
            ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = bone
            bpy.context.view_layer.update(); ob.matrix_world = mw

    # =============== BONECO NU (plano) ===============
    hc = P(345, 188); hrx, hrz = 62 * S, 64 * S
    par(mk('cabeca', ellipse(hc, hrx, hrz, 64, lowerx=1.03), L(12), M_SKIN, C_BASE, rings=6, normals=sphere_normals(hc, hrx, hrz)), 'head')
    bc = P(345, 340)
    par(mk('corpo', superellipse(bc, 47 * S, 102 * S, 3.2), L(2), M_BODY, C_BASE, rings=5, normals=cyl_normals(bc[0], 47 * S)), 'spine')
    for s in ('R', 'L'):
        X = (lambda x: x) if s == 'R' else (lambda x: 2 * OX - x)
        segs = [('upper_arm', (303, 262), (283, 318), 9, 8, 8), ('forearm', (283, 318), (270, 372), 8, 7, 8),
                ('thigh', (327, 438), (325, 480), 10, 9, 1), ('shin', (325, 480), (323, 518), 9, 8, 1)]
        for bone, a, b, w0, w1, lay in segs:
            par(mk(f'{bone}.{s}', capsule(P(X(a[0]), a[1]), P(X(b[0]), b[1]), w0 * S, w1 * S), L(lay), M_LIMB, C_BASE, ink=False), f'{bone}.{s}')
        par(mk(f'mao.{s}', ellipse(P(X(268), 381), 11 * S, 11 * S, 24), L(10.5), M_LIMB, C_BASE, ink=False), f'hand.{s}')
        foot = chaikin([(331, 511), (332, 531), (297, 531), (295, 525), (306, 519)], 1)
        if s == 'L': foot = mirror(foot)
        par(mk(f'pe.{s}', PS(foot), L(1), M_LIMB, C_BASE, ink=False), f'foot.{s}')

    # =============== ROSTO DINAMICO ===============
    yf = L(13)
    for s, c in (('R', (322, 190)), ('L', (368, 190))):
        par([face_part(f'olho.{s}', eye_shapes(c), yf, [MAT_INK, M_WHITE], [0, 1, 0], [0.005, 0.0, -0.005], C_ROSTO)], 'head')
        par([face_part(f'sobrancelha.{s}', brow_shapes(s), yf, [MAT_INK], [0], [0.0], C_ROSTO)], 'head')
    par([face_part('boca', mouth_shapes(), yf, [MAT_INK], [0], [0.0], C_ROSTO)], 'head')

    # =============== FIGURINO ===============
    M_TUN = fabric_mat('fig_tunica', '#3F7F8C')
    M_CAPE = fabric_mat('fig_capa', '#9C2F2E', 0.8, 0.45, 200)
    M_STEEL = metal_mat('fig_aco', '#B9BEC4', 0.16, 0.3, 0.6)
    M_STEEL_D = metal_mat('fig_aco_escuro', '#8E949B', 0.22, 0.3, 0.5)
    M_LEATHER = leather_mat('fig_couro', '#6B4426')
    M_LEATHER_D = leather_mat('fig_couro_escuro', '#5C3A22', 0.6)
    M_GOLD = metal_mat('fig_fivela', '#D9B45A', 0.18, 0.2, 0.4, 70, 30)
    M_CORK = leather_mat('fig_rolha', '#8A6A45', 0.8)
    M_GLASS = glass_mat('fig_vidro')

    # --- capa: grade deformada por 3 ossos-mola, com dobras 3D ---
    def capa_edges(t):
        lx = [(0, 292), (0.2, 272), (0.61, 264), (1.0, 254)]
        for (t0, x0), (t1, x1) in zip(lx[:-1], lx[1:]):
            if t <= t1: return x0 + (x1 - x0) * (t - t0) / (t1 - t0)
        return lx[-1][1]
    R_, C_ = 14, 14
    def capa_grid(grow, ydepth, dy0):
        verts, uvt = [], []
        for i in range(R_ + 1):
            t = i / R_
            for j in range(C_ + 1):
                u = j / C_
                xl = capa_edges(t); xr = 2 * OX - xl
                cx = (xl + xr) / 2; half = (xr - xl) / 2 + grow / S
                px = cx + (u - 0.5) * 2 * half
                bottom = 462 + 4 * math.cos(2 * math.pi * u) + grow / S
                top = 246 - (grow / S) * 0.4
                py = top + t * (bottom - top)
                x, z = P(px, py)
                fold = -ydepth * (0.5 + 0.5 * math.cos(2 * math.pi * 3.5 * u)) * (0.3 + 0.7 * t)
                verts.append((x + (INK_SHIFT[0] if grow else 0), dy0 + fold, z + (INK_SHIFT[1] if grow else 0))); uvt.append(t)
        faces = [[i * (C_ + 1) + j, i * (C_ + 1) + j + 1, (i + 1) * (C_ + 1) + j + 1, (i + 1) * (C_ + 1) + j] for i in range(R_) for j in range(C_)]
        return verts, faces, uvt
    def capa_obj(name, grow, m, y0, depth):
        v, f, uvt = capa_grid(grow, depth, y0)
        me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(m)
        ob = bpy.data.objects.new(name, me); C_FIG.objects.link(ob)
        vg = [ob.vertex_groups.new(name=n) for n in ('capa_1', 'capa_2', 'capa_3')]
        for i, t in enumerate(uvt):
            pos = t * 3.0  # 0..3
            for k in range(3):
                w = max(0.0, 1.0 - abs(pos - (k + 0.5)) / 1.0) if 0 < pos else (1.0 if k == 0 else 0.0)
                if k == 0 and pos <= 0.5: w = 1.0
                if k == 2 and pos >= 2.5: w = 1.0
                if w > 0: vg[k].add([i], w, 'REPLACE')
        ob.parent = rig; md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = rig
        return ob
    capa_obj('capa', 0.0, M_CAPE, 0.012, 0.02)          # dobras nunca passam na frente das pernas (L(1))
    capa_obj('capa_tinta', INK_T, MAT_INK, 0.012 + INKD, 0.02)

    # --- tunica (tecido, levemente abaulada) ---
    tun = chaikin([(300, 242), (390, 242), (402, 262), (404, 330), (410, 440), (345, 446), (280, 440), (286, 330), (288, 262)], 2)
    par(mk3d('tunica', PS(tun), L(3), M_TUN, C_FIG, 0.012, rings=6, n=80), 'spine')

    # --- peitoral 3D com friso central ---
    pe_pts = PS(chaikin([(302, 250), (388, 250), (396, 268), (392, 325), (370, 343), (345, 348), (320, 343), (298, 325), (294, 268)], 2))
    friso = lambda x, z, r: 0.008 * max(0.0, 1 - abs(x) / (5 * S)) * (1 - r * r)
    peit = mk3d('peitoral', pe_pts, L(4), M_STEEL, C_FIG, 0.045, rings=12, n=120, extra=friso)
    par(peit, 'spine')
    par(rivets('peitoral', peit[0], [(310, 262), (380, 262), (306, 318), (384, 318)], 3.2, M_STEEL_D, C_FIG), 'spine')

    # --- ombreiras 3D POR CIMA dos bracos (camada 8.6 > bracos 8) ---
    for cx in (304, 386):
        sd = 'R' if cx < 345 else 'L'
        omb = mk3d(f'ombreira.{sd}', PS(ellipse((cx, 258), 17, 13, 48)), L(8.6), M_STEEL_D, C_FIG, 0.03, rings=8, n=64, perfil='esfera')
        par(omb, 'spine')
        par(rivets(f'ombreira.{sd}', omb[0], [(cx, 252)], 2.6, M_STEEL, C_FIG), 'spine')

    # --- cinto, fivela, bolsa (couro com relevo) ---
    par(mk3d('cinto', PS([(288, 352), (404, 356), (404, 372), (288, 369)]), L(6), M_LEATHER, C_FIG, 0.008, rings=4, n=64, perfil='plato'), 'spine')
    par(mk3d('fivela', PS([(339, 353), (353, 353.5), (353, 372), (339, 371)]), L(8), M_GOLD, C_FIG, 0.008, rings=4, n=40, perfil='plato'), 'spine')
    par(mk3d('bolsa', PS(chaikin([(292, 377), (337, 377), (337, 398), (292, 398)], 1)), L(10), M_LEATHER_D, C_FIG, 0.018, rings=6, n=64), 'spine')

    # --- pocoes 3D: frasco de vidro (torno) + liquido que se mantem nivelado (mola) + rolha ---
    Rb = 7.5 * S
    prof_glass = [(0.0, 0.0)]
    for i in range(1, 15):
        a = -math.pi / 2 + (math.pi / 2 + math.radians(62)) * i / 14
        prof_glass.append((Rb * math.cos(a), Rb + Rb * math.sin(a)))
    neck_r = 2.3 * S
    prof_glass += [(neck_r, Rb + Rb * math.sin(math.radians(62)) + 0.002), (neck_r, Rb + 0.052), (neck_r * 1.3, Rb + 0.054), (neck_r * 1.3, Rb + 0.058), (0.0, Rb + 0.058)]
    pot_cols = [('vermelha', '#E0283F'), ('azul', '#2E67F0'), ('verde', '#2FD25A')]
    for i, x_px in enumerate((301, 315, 329)):
        x, z = P(x_px, 369); yc = L(8.25) + (0.016 if i == 1 else 0.0)   # do meio um pouco atras: frascos nao se cruzam
        bottom = (x, yc, z - Rb)
        gl = lathe(f'pocao_{i}_vidro', prof_glass, bottom, M_GLASS, C_FIG, 40)
        Rl = Rb * 0.86; fill = 0.25 * Rl   # nivel acima do centro
        lp = [(0.0, -Rl)]
        for k in range(1, 13):
            a = -math.pi / 2 + (math.asin(fill / Rl) + math.pi / 2) * k / 12
            lp.append((Rl * math.cos(a), Rl * math.sin(a)))
        lp.append((0.0, fill))
        lq = lathe(f'pocao_{i}_liquido', lp, (x, yc, z), liquid_mat(f'fig_pocao_{pot_cols[i][0]}', pot_cols[i][1]), C_FIG, 32)
        lq['mola'] = 'liquido'
        ck = lathe(f'pocao_{i}_rolha', [(0.0, 0.0), (neck_r * 1.05, 0.0), (neck_r * 1.15, 0.009), (0.0, 0.009)], (x, yc, z - Rb + Rb + 0.054), M_CORK, C_FIG, 16)
        par([gl, ck], 'spine')
        mw = lq.matrix_world.copy(); lq.parent = gl; bpy.context.view_layer.update(); lq.matrix_world = mw
        gl.visible_shadow = False

    # --- elmo 3D (osso head) ---
    par(mk3d('elmo_ponta', PS(chaikin([(336, 97), (354, 97), (346, 56)], 1)), L(14), M_STEEL, C_FIG, 0.02, rings=6, n=48, perfil='esfera'), 'head')
    gpts = chaikin([(252, 166), (291, 166), (289, 200), (279, 226), (258, 228), (251, 200)], 1)
    par(mk3d('elmo_guarda.R', PS(gpts), L(14), M_STEEL_D, C_FIG, 0.025, rings=8, n=64), 'head')
    par(mk3d('elmo_guarda.L', PS(mirror(gpts)), L(14), M_STEEL_D, C_FIG, 0.025, rings=8, n=64), 'head')
    dome = chaikin([(262, 158), (268, 128), (286, 102), (312, 88), (345, 83), (378, 88), (404, 102), (422, 128), (428, 158)], 2) + [(428, 162), (262, 162)]
    ridge = lambda x, z, r: 0.012 * max(0.0, 1 - abs(x) / (7 * S)) * max(0.0, 1 - r)
    cup = mk3d('elmo_cupula', PS(dome), L(14.5), M_STEEL, C_FIG, 0.05, rings=14, n=140, perfil='esfera', extra=ridge, cen=P(345, 150))
    par(cup, 'head')
    aba = bez((256, 152), (345, 143), (434, 152), 16) + bez((436, 170), (345, 163), (254, 170), 16)
    abo = mk3d('elmo_aba', PS(aba), L(18), M_STEEL_D, C_FIG, 0.018, rings=5, n=120, perfil='plato')
    par(abo, 'head')
    par(rivets('elmo_aba', abo[0], [(270 + 25 * k, 158 - (2 if 1 <= k <= 5 else 0)) for k in range(7)], 2.6, M_STEEL, C_FIG), 'head')

    # =============== ACC_escudo (3D convexo, espelho) ===============
    M_SH_RIM = metal_mat('acc_escudo_aro', '#858A90', 0.22, 0.35, 0.5)
    M_SH_FACE = metal_mat('acc_escudo_espelho', '#E4E8EC', 0.035, 0.03, 0.8, 30, 12)
    sc_c = P(2 * OX - 260, 385)
    aro = mk3d('escudo_aro', ellipse(sc_c, 52 * S, 52 * S, 96), L(11.5), M_SH_RIM, C_ESC, 0.03, rings=8, n=128, perfil='esfera')
    par(aro, 'hand.L')
    par(mk3d('escudo_face', ellipse(sc_c, 44 * S, 44 * S, 96), L(11.5) - 0.022, M_SH_FACE, C_ESC, 0.025, rings=10, n=128, perfil='esfera', ink=False), 'hand.L')
    par(rivets('escudo', aro[0], [(2 * OX - 260 + 48 * math.cos(a), 385 + 48 * math.sin(a)) for a in [k * math.pi / 4 for k in range(8)]], 2.4, M_STEEL, C_ESC), 'hand.L')

    # =============== ACC_espada (3D: lamina com aresta central) ===============
    M_BLADE = metal_mat('acc_espada_lamina', '#D5DADF', 0.08, 0.08, 0.7, 25, 10)
    M_GRIP = leather_mat('acc_espada_cabo', '#5B3A22', 0.6)
    hx, hy = 268, 381
    def Q(pts): return PS([(hx + x, hy + y) for x, y in pts])
    gx = P(hx, 0)[0]
    aresta = lambda x, z, r: 0.006 * max(0.0, 1 - abs(x - gx) / (8 * S))
    par(mk3d('espada_lamina', Q([(-8, -22), (8, -22), (8, -185), (0, -205), (-8, -185)]), L(9), M_BLADE, C_ESP, 0.0, rings=6, n=100, extra=aresta), 'hand.R')
    par(mk3d('espada_guarda', Q(chaikin([(-25, -14), (25, -14), (25, -22), (-25, -22)], 1)), L(9.5), M_STEEL, C_ESP, 0.012, rings=4, n=64, perfil='plato'), 'hand.R')
    par(mk3d('espada_cabo', Q([(-4, -13), (4, -13), (4, 14), (-4, 14)]), L(9.5), M_GRIP, C_ESP, 0.01, rings=4, n=48), 'hand.R')
    par(mk3d('espada_pomo', Q(ellipse((0, 21), 7, 7, 24)), L(9.5), M_STEEL, C_ESP, 0.014, rings=6, n=48, perfil='esfera'), 'hand.R')

    return rig, ik_report

def pose_ref(rig):
    """Pose da folha de ref: espada erguida na mao direita."""
    pb = rig.pose.bones
    def put(b, px, py):
        m = pb[b].matrix.copy(); x, z = P(px, py); m.translation = Vector((x, 0, z)); pb[b].matrix = m
        bpy.context.view_layer.update()
    put('IK_hand.R', 232, 345); put('pole_arm.R', 240, 290)
    pb['IK_hand.R'].rotation_euler = (0, 0, math.radians(18))
    put('IK_hand.L', 430, 350)
    bpy.context.view_layer.update()

def preview_scene(rig, out_png):
    sc = bpy.context.scene
    C = bpy.data.collections.new('CENA_preview'); sc.collection.children.link(C)
    M_FLOOR = mat('cena_chao', '#D3CCC1', 0.85); M_WALL = mat('cena_fundo', '#DDD6CB', 0.9)
    def plane(name, size, loc, rot, m):
        me = bpy.data.meshes.new(name); h = size / 2
        me.from_pydata([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], [], [[0, 1, 2, 3]]); me.materials.append(m)
        ob = bpy.data.objects.new(name, me); ob.location = loc; ob.rotation_euler = rot; C.objects.link(ob); return ob
    plane('chao', 30, (0, 4, 0), (0, 0, 0), M_FLOOR)
    plane('fundo', 30, (0, 1.6, 6), (math.pi / 2, 0, 0), M_WALL)
    # rebatedores fora de quadro: dao o reflexo "uau" no metal e no vidro
    def softbox(name, loc, size, strength, col='#FFFFFF'):
        m = bpy.data.materials.new(name); m.use_nodes = True
        nt = m.node_tree; nt.nodes.clear()
        em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = hexcol(col); em.inputs[1].default_value = strength
        out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0])
        ob = plane(name, size, loc, (0, 0, 0), m)
        tq = (Vector((0, 0, 0.9)) - Vector(loc)).to_track_quat('Z', 'Y'); ob.rotation_euler = tq.to_euler()
        ob.visible_camera = False; ob.visible_shadow = False; return ob
    softbox('rebatedor_chave', (-2.2, -2.6, 2.8), 1.6, 3.0)
    softbox('rebatedor_quente', (2.4, -1.2, 1.4), 1.0, 2.5, '#FFD9A8')
    softbox('rebatedor_topo', (0.2, -1.0, 3.6), 1.2, 2.0)
    cam_d = bpy.data.cameras.new('CAM_preview'); cam_d.lens = 50
    cam = bpy.data.objects.new('CAM_preview', cam_d); C.objects.link(cam)
    cam.location = (0, -4.2, 0.95); cam.rotation_euler = (math.pi / 2, 0, 0); sc.camera = cam
    sun_d = bpy.data.lights.new('SOL', 'SUN'); sun_d.energy = 3.0; sun_d.angle = math.radians(3)
    sun = bpy.data.objects.new('SOL', sun_d); C.objects.link(sun)
    d = Vector((0.55, 0.75, -0.9)).normalized(); sun.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    rim_d = bpy.data.lights.new('RIM', 'AREA'); rim_d.energy = 120; rim_d.size = 0.6; rim_d.color = (1.0, 0.92, 0.82)
    rim = bpy.data.objects.new('RIM', rim_d); C.objects.link(rim); rim.location = (1.6, 1.0, 2.2)
    rim.rotation_euler = (Vector((0, 0, 1.0)) - rim.location).to_track_quat('-Z', 'Y').to_euler()
    w = bpy.data.worlds.new('mundo'); sc.world = w
    try: w.use_nodes = True
    except Exception: pass
    # ambiente com gradiente (chao escuro, horizonte quente claro, ceu frio): da contraste aos reflexos do metal/vidro
    nt = w.node_tree; bg = nt.nodes.get('Background'); bg.inputs[1].default_value = 0.8
    tcw = nt.nodes.new('TextureCoordinate') if False else nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tcw.outputs['Generated'], sep.inputs[0])
    zr = nt.nodes.new('ShaderNodeMapRange'); zr.inputs[1].default_value = -1.0; zr.inputs[2].default_value = 1.0
    nt.links.new(sep.outputs['Z'], zr.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(zr.outputs[0], ramp.inputs[0])
    els = ramp.color_ramp.elements
    els[0].position = 0.42; els[0].color = hexcol('#3A2E26')
    els[1].position = 1.0; els[1].color = hexcol('#BFD3E6')
    mid = els.new(0.52); mid.color = hexcol('#FFF1DC')
    nt.links.new(ramp.outputs['Color'], bg.inputs[0])
    lt = rig.constraints.new('LOCKED_TRACK'); lt.target = cam; lt.track_axis = 'TRACK_NEGATIVE_Y'; lt.lock_axis = 'LOCK_Z'
    r = sc.render; r.engine = 'BLENDER_EEVEE'; r.resolution_x = 1080; r.resolution_y = 1920; r.resolution_percentage = 100
    for a, v in (('use_raytracing', True), ('taa_render_samples', 96), ('use_shadows', True)):
        try: setattr(sc.eevee, a, v)
        except Exception: pass
    try:
        sc.eevee.ray_tracing_options.resolution_scale = '1'
        sc.eevee.ray_tracing_method = 'SCREEN'
    except Exception: pass
    sc.view_settings.view_transform = 'Standard'
    r.image_settings.media_type = 'IMAGE'; r.image_settings.file_format = 'PNG'
    r.filepath = out_png
