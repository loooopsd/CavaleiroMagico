# slime_gosma.py — gelatina VIVA para os slimes do canal (slime_real.py).
#   wobbly, gosmento, molenga, saltitante, grudento, squishy, jiggly, pegajoso, babão, borrachudo, gelatinoso.
# Como funciona:
#   - preparar(ob): treliça (lattice) presa ao corpo; corpo, rosto e bolhas deformam juntos (modificador Lattice).
#     Formas da treliça: lean_x/lean_y (o topo atrasa e balança), oval/oval2 (gelatina chacoalhando no plano),
#     bulge (barriga estufa), topo (cocuruto sobe/desce), espalha (a base gruda e espalha no chão).
#   - pulo()/deslizar(): trajeto do slime (keys de location no PROPRIO objeto, sem pai).
#   - assar(ob, f0, f1): lê o trajeto e simula molas com pouco amortecimento -> escala (amassa/estica com volume
#     constante) + formas da treliça, uma key por quadro. Canais extras opcionais no objeto (keys de custom prop):
#     ['tam'] altura (inflar até gigante), ['x_sq'] amassar(+)/esticar(-) manual, ['x_oval'], ['x_lean'], ['x_espalha'].
#   - Ao descolar do chão: FIOS grudentos que esticam, afinam e arrebentam. Ao pousar: POÇA que espalha e some +
#     RESPINGOS que voam e caem.
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

FPS = 30.0
G = 9.8


# ------------------------------------------------------------------ fcurves (Blender 5.x: layers/strips/channelbags)
def _fcs(idb):
    ad = getattr(idb, 'animation_data', None)
    if not ad or not ad.action: return []
    out = []
    try:
        for ly in ad.action.layers:
            for st in ly.strips:
                for cb in st.channelbags: out += list(cb.fcurves)
    except Exception:
        out = list(getattr(ad.action, 'fcurves', []))
    return out


def _fc(idb, path, index=0, criar=False, valor=None):
    for fc in _fcs(idb):
        if fc.data_path == path and fc.array_index == index: return fc
    if not criar: return None
    # cria com um keyframe e devolve
    if path.startswith('key_blocks'):
        kb = eval('idb.' + path.rsplit('.', 1)[0]); kb.keyframe_insert('value', frame=-999)
    elif path.startswith('["'):
        nm = path[2:-2]
        if nm not in idb: idb[nm] = valor if valor is not None else 0.0
        idb.keyframe_insert(path, frame=-999)
    else:
        idb.keyframe_insert(path, index=index, frame=-999)
    fc = _fc(idb, path, index)
    for kp in list(fc.keyframe_points):
        if kp.co.x == -999: fc.keyframe_points.remove(kp, fast=True)
    return fc


def bake(idb, path, index, pares, interp='LINEAR'):
    """Substitui as keys de [min f, max f] por `pares` [(f, v), ...] (rápido, uma key por item)."""
    if not pares: return
    fc = _fc(idb, path, index, criar=True)
    f0, f1 = min(p[0] for p in pares), max(p[0] for p in pares)
    velhas = [(kp.co.x, kp.co.y, kp.interpolation) for kp in fc.keyframe_points if not (f0 - 0.01 <= kp.co.x <= f1 + 0.01)]
    while len(fc.keyframe_points): fc.keyframe_points.remove(fc.keyframe_points[0], fast=True)
    tudo = sorted([(x, y, i) for x, y, i in velhas] + [(f, v, interp) for f, v in pares])
    fc.keyframe_points.add(len(tudo))
    for kp, (x, y, i) in zip(fc.keyframe_points, tudo):
        kp.co = (x, y); kp.interpolation = i; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
    fc.update()


def valor(idb, path, f, index=0, padrao=0.0):
    fc = _fc(idb, path, index)
    return fc.evaluate(f) if fc else padrao


def pos(ob, f):
    return Vector(tuple(valor(ob, 'location', f, i, ob.location[i]) for i in range(3)))


def tam(ob, f):
    return valor(ob, '["tam"]', f, 0, ob.get('tam', ob.get('alt', ob.scale[2])))


def key_tam(ob, f, h, interp='BEZIER'):
    """altura do slime em f (inflar até gigante, murchar...). Ease automático."""
    if 'tam' not in ob: ob['tam'] = float(ob.get('alt', ob.scale[2]))
    ob['tam'] = float(h); ob.keyframe_insert('["tam"]', frame=f)
    fc = _fc(ob, '["tam"]')
    for kp in fc.keyframe_points:
        if abs(kp.co.x - f) < 0.01: kp.interpolation = interp


def key_extra(ob, canal, f, v, interp='BEZIER'):
    """canais manuais somados à física: x_sq (amassar +, esticar -), x_oval, x_lean, x_espalha, x_bulge"""
    ob[canal] = float(v); ob.keyframe_insert(f'["{canal}"]', frame=f)
    fc = _fc(ob, f'["{canal}"]')
    for kp in fc.keyframe_points:
        if abs(kp.co.x - f) < 0.01: kp.interpolation = interp


# ------------------------------------------------------------------ treliça
LS = (1.9, 1.9, 1.32)    # escala da treliça no espaço do slime (altura 1): cobre x,y +-0.95 e z -0.11..1.21
LZ = 0.55


def _formas():
    def h_(s): return max(0.0, min(1.1, s.z))
    def lean(ax):
        def f(s):
            h = h_(s); d = Vector((0, 0, -0.06 * h * h)); d[ax] = 0.34 * h * h; return s + d
        return f
    def oval(s):
        g = 0.2 + 0.8 * min(1.0, h_(s)); return Vector((s.x * (1 + 0.17 * g), s.y * (1 - 0.17 * g), s.z))
    def oval2(s):
        g = 0.2 + 0.8 * min(1.0, h_(s)); R = Matrix.Rotation(math.pi / 4, 3, 'Z')
        q = R.inverted() @ s; q = Vector((q.x * (1 + 0.17 * g), q.y * (1 - 0.17 * g), q.z)); return R @ q
    def bulge(s):
        h = min(1.0, h_(s)); k = 1 + 0.2 * math.sin(math.pi * h) ** 1.5; return Vector((s.x * k, s.y * k, s.z))
    def topo(s):
        h = h_(s); return Vector((s.x, s.y, s.z + 0.14 * h ** 3))
    def espalha(s):
        h = h_(s); k = 1 + 0.36 * max(0.0, 1 - h / 0.42) ** 2; return Vector((s.x * k, s.y * k, s.z * (1 - 0.12 * max(0.0, 1 - h))))
    return dict(lean_x=lean(0), lean_y=lean(1), oval=oval, oval2=oval2, bulge=bulge, topo=topo, espalha=espalha)


def _pecas(ob):
    """corpo + rosto + bolhas (tudo que deve deformar junto)"""
    out = [ob]
    for c in ob.children_recursive:
        if c.type == 'MESH' and not c.get('gosma_fx'): out.append(c)
    return out


def preparar(ob):
    lat = bpy.data.objects.get(ob.name + '_gosma')
    if lat: return lat
    ld = bpy.data.lattices.new(ob.name + '_gosma')
    ld.points_u, ld.points_v, ld.points_w = 5, 5, 6
    ld.interpolation_type_u = ld.interpolation_type_v = ld.interpolation_type_w = 'KEY_BSPLINE'
    lat = bpy.data.objects.new(ob.name + '_gosma', ld)
    for c in ob.users_collection: c.objects.link(lat)
    lat.parent = ob; lat.location = (0, 0, LZ); lat.scale = LS; lat.hide_render = True; lat['gosma_fx'] = 1
    lat.shape_key_add(name='Basis', from_mix=False)
    base = [Vector(p.co) for p in ld.points]
    for nome, fn in _formas().items():
        kb = lat.shape_key_add(name=nome, from_mix=False); kb.slider_min = -2.0; kb.slider_max = 2.0; kb.value = 0.0
        for i, p in enumerate(base):
            s = Vector((p.x * LS[0], p.y * LS[1], LZ + p.z * LS[2]))
            d = fn(s)
            kb.data[i].co = Vector((d.x / LS[0], d.y / LS[1], (d.z - LZ) / LS[2]))
    for p in _pecas(ob):
        md = p.modifiers.new('gosma', 'LATTICE'); md.object = lat
        i = list(p.modifiers).index(md)
        if i > 0: p.modifiers.move(i, 0)
    ob['gosma'] = 1
    if 'tam' not in ob: ob['tam'] = float(ob.get('alt', ob.scale[2]))
    return lat


# ------------------------------------------------------------------ trajetos
def pulo(ob, f0, f1, p0, p1, n=2, altura=0.8, chao=0.0, contato=0.32):
    """n pulinhos de p0 a p1 (x,y) entre f0 e f1. chao: z do chão (número ou função (x,y)->z).
    Em cada pulo: fica grudado no chão `contato` do tempo (a física amassa), descola (fios), arco, pousa (poça)."""
    zc = chao if callable(chao) else (lambda x, y, c=chao: c)
    d = (f1 - f0) / n
    pts = [Vector(p0).lerp(Vector(p1), i / n) for i in range(n + 1)]
    ar = list(ob.get('ar', []))
    xs, ys, zs = [], [], []
    for i in range(n):
        fa = f0 + i * d; ft = fa + contato * d; fb = fa + d
        a, b = pts[i], pts[i + 1]
        za, zb = zc(a.x, a.y), zc(b.x, b.y)
        for f, p in ((fa, a), (ft, a), (fb, b)): xs.append((f, p.x)); ys.append((f, p.y))
        zs += [(fa, za, 'VEC'), (ft, za, 'VEC'), ((ft + fb) / 2, max(za, zb) + altura * tam(ob, ft), 'AUTO'), (fb, zb, 'VEC')]
        ar.append([round(ft), round(fb)])
    ob['ar'] = ar
    for idx, pares in ((0, xs), (1, ys)):
        for f, v in pares:
            ob.location[idx] = v; ob.keyframe_insert('location', index=idx, frame=f)
    for f, v, _ in zs:
        ob.location[2] = v; ob.keyframe_insert('location', index=2, frame=f)
    fx, fy, fz = _fc(ob, 'location', 0), _fc(ob, 'location', 1), _fc(ob, 'location', 2)
    for fc in (fx, fy):
        for kp in fc.keyframe_points:
            if f0 - 0.01 <= kp.co.x <= f1 + 0.01: kp.interpolation = 'LINEAR'
    tipos = {round(f, 2): t for f, v, t in zs}
    for kp in fz.keyframe_points:
        t = tipos.get(round(kp.co.x, 2))
        if t == 'VEC': kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'VECTOR'
        elif t == 'AUTO': kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
    for fc in (fx, fy, fz): fc.update()
    return pts


def ponto(ob, f, p, interp='BEZIER'):
    """key de posição simples (deslizar/escorregar). p = (x,y,z)."""
    ob.location = p; ob.keyframe_insert('location', frame=f)
    for i in range(3):
        fc = _fc(ob, 'location', i)
        for kp in fc.keyframe_points:
            if abs(kp.co.x - f) < 0.01: kp.interpolation = interp


def no_ar(ob, f):
    for a, b in ob.get('ar', []):
        if a < f < b: return True
    return False


# ------------------------------------------------------------------ física
def assar(ob, f0, f1, idle=1.0, ganho=1.0, seed=1, fios=True, pocas=True, respingos=True, chao=None):
    """Simula a gelatina de f0 a f1 e grava keys (escala + formas da treliça). Chamar DEPOIS do trajeto."""
    lat = preparar(ob)
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.283) for _ in range(8)]
    dt = 1.0 / FPS
    # molas: [valor, velocidade]; k = rigidez (1/s²), c = amortecimento — pouco amortecido = balança várias vezes
    K = dict(lean_x=(95, 3.6), lean_y=(95, 3.6), sq=(150, 5.0), oval=(210, 3.0), oval2=(170, 3.0), bulge=(120, 3.4), topo=(260, 4.0))
    S = {k: [0.0, 0.0] for k in K}
    out = {k: [] for k in ('lean_x', 'lean_y', 'oval', 'oval2', 'bulge', 'topo', 'espalha')}
    sx, sz = [], []
    contato_prev = True
    ev_desc, ev_pouso = [], []
    for f in range(f0 - 12, f1 + 1):   # 12 quadros de aquecimento (estado já balançando no 1º quadro)
        t = f / FPS
        H = max(0.05, tam(ob, f))
        p_, p0, p1 = pos(ob, f - 1), pos(ob, f), pos(ob, f + 1)
        v = (p1 - p_) / (2 * dt); a = (p1 - 2 * p0 + p_) / (dt * dt)
        rz = valor(ob, 'rotation_euler', f, 2, ob.rotation_euler.z)
        al = Matrix.Rotation(-rz, 3, 'Z') @ a; vl = Matrix.Rotation(-rz, 3, 'Z') @ v
        an = al / H; vn = vl / H
        for i in range(3): an[i] = max(-45.0, min(45.0, an[i]))
        noar = no_ar(ob, f)
        contato = not noar
        if contato and not contato_prev and f >= f0: ev_pouso.append((f, p0.copy(), H, -v.z))
        if not contato and contato_prev and f >= f0: ev_desc.append((f, p0.copy(), H))
        if f >= f0 - 1 and contato and not contato_prev:   # pouso: chacoalha tudo
            imp = min(3.5, abs(v.z) / H * 0.5 + 0.5)
            S['oval'][1] += imp * 1.4 * (1 if rnd.random() < 0.5 else -1); S['oval2'][1] += imp * 0.9
            S['bulge'][1] += imp * 1.2; S['topo'][1] -= imp * 1.6
        contato_prev = contato
        # alvos (forças) de cada mola
        hz = math.tau
        idl = lambda fr, amp, i: idle * amp * math.sin(hz * fr * t + ph[i])
        drv = dict(
            lean_x=-0.016 * an.x * ganho + idl(0.85, 0.06, 0) + valor(ob, '["x_lean"]', f),
            lean_y=-0.016 * an.y * ganho + idl(0.7, 0.03, 1),
            sq=(0.0095 * an.z if contato else 0.0062 * an.z * 0.5) * ganho - (0.0 if contato else min(0.25, abs(vn.z) * 0.06)) + idl(1.1, 0.02, 2),
            oval=idl(1.3, 0.09, 3) + valor(ob, '["x_oval"]', f) + 0.004 * abs(an.x),
            oval2=idl(0.95, 0.05, 4),
            bulge=idl(0.6, 0.07, 5) + valor(ob, '["x_bulge"]', f),
            topo=idl(1.7, 0.04, 6),
        )
        for k, (kk, cc) in K.items():
            s = S[k]
            for _ in range(4):
                h = dt / 4; acc = kk * (drv[k] - s[0]) - cc * s[1]; s[1] += acc * h; s[0] += s[1] * h
        if f < f0: continue
        sq = max(-0.45, min(0.6, S['sq'][0] + valor(ob, '["x_sq"]', f)))
        szf = 1 - 0.42 * sq; sxy = 1 / math.sqrt(szf)
        sx.append((f, H * sxy)); sz.append((f, H * szf))
        for k in ('lean_x', 'lean_y', 'oval', 'oval2', 'topo'): out[k].append((f, max(-1.5, min(1.5, S[k][0]))))
        out['bulge'].append((f, max(-1.0, min(1.5, S['bulge'][0] + 0.6 * max(0.0, sq)))))
        esp = (0.25 + 1.1 * max(0.0, sq)) if contato else max(-0.3, -0.4 * min(1.0, abs(vn.z)))
        out['espalha'].append((f, esp + valor(ob, '["x_espalha"]', f)))
    bake(ob, 'scale', 0, sx); bake(ob, 'scale', 1, sx); bake(ob, 'scale', 2, sz)
    key = lat.data.shape_keys
    for k, pares in out.items(): bake(key, f'key_blocks["{k}"].value', 0, pares)
    n = 0
    if fios:
        for i, (f, p, H) in enumerate(ev_desc): n += _fios(ob, f, p, H, seed + i)
    if pocas:
        for i, (f, p, H, vz) in enumerate(ev_pouso): _poca(ob, f, p, H, seed + i)
    if respingos:
        for i, (f, p, H, vz) in enumerate(ev_pouso):
            if vz > 1.0: _respingos(ob, f, p, H, seed + 7 * i)
    return dict(quadros=f1 - f0 + 1, descolou=len(ev_desc), pousou=len(ev_pouso), fios=n)


# ------------------------------------------------------------------ efeitos grudentos
def _coll_fx(ob):
    nm = ob.name.upper() + '_FX'
    c = bpy.data.collections.get(nm)
    if not c:
        c = bpy.data.collections.new(nm); ob.users_collection[0].children.link(c)
    return c


def _mat():
    return bpy.data.materials.get('slime_gelatina')


def _malha_fio():
    me = bpy.data.meshes.get('gosma_fio')
    if me: return me
    bm = bmesh.new(); seg, an = 10, 10
    rings = []
    for j in range(seg + 1):
        z = j / seg; r = 0.32 + 0.68 * abs(2 * z - 1) ** 1.6   # ampulheta: grosso nas pontas, fino no meio
        rings.append([bm.verts.new((r * math.cos(a * math.tau / an), r * math.sin(a * math.tau / an), z)) for a in range(an)])
    for j in range(seg):
        for a in range(an):
            b = (a + 1) % an
            bm.faces.new((rings[j][a], rings[j][b], rings[j + 1][b], rings[j + 1][a]))
    me = bpy.data.meshes.new('gosma_fio'); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if _mat(): me.materials.append(_mat())
    return me


def _malha_gota():
    me = bpy.data.meshes.get('gosma_gota')
    if me: return me
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0)
    for v in bm.verts:
        if v.co.z > 0: v.co.z *= 1.6; v.co.x *= (1 - 0.35 * v.co.z / 1.6); v.co.y *= (1 - 0.35 * v.co.z / 1.6)   # gota
    me = bpy.data.meshes.new('gosma_gota'); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if _mat(): me.materials.append(_mat())
    return me


def _malha_poca():
    me = bpy.data.meshes.get('gosma_poca')
    if me: return me
    bm = bmesh.new(); n = 40
    c = bm.verts.new((0, 0, 0.12)); anel = []
    for i in range(n):
        a = i * math.tau / n; r = 1 + 0.16 * math.sin(a * 5) + 0.08 * math.sin(a * 11 + 1.3)   # borda irregular
        anel.append((bm.verts.new((r * 0.75 * math.cos(a), r * 0.75 * math.sin(a), 0.09)), bm.verts.new((r * math.cos(a), r * math.sin(a), 0.0))))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((c, anel[i][0], anel[j][0])); bm.faces.new((anel[i][0], anel[i][1], anel[j][1], anel[j][0]))
    me = bpy.data.meshes.new('gosma_poca'); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if _mat(): me.materials.append(_mat())
    return me


def _novo(ob, nome, me):
    o = bpy.data.objects.get(nome)
    if not o:
        o = bpy.data.objects.new(nome, me); _coll_fx(ob).objects.link(o)
    o['gosma_fx'] = 1; o.visible_shadow = False
    return o


def _keys_tr(o, f, loc, rot, sc):
    o.location = loc; o.rotation_euler = rot; o.scale = sc
    for p in ('location', 'rotation_euler', 'scale'): o.keyframe_insert(p, frame=f)


def _fios(ob, fd, p, H, seed):
    """fios de gosma entre a base e o chão quando o slime descola: esticam, afinam e arrebentam."""
    rnd = random.Random(seed); me = _malha_fio(); n = 0
    rz = valor(ob, 'rotation_euler', fd, 2, ob.rotation_euler.z)
    for i in range(rnd.choice((3, 4, 4, 5))):
        a = rnd.uniform(0, math.tau); r = rnd.uniform(0.15, 0.48) * H
        off = Vector((r * math.cos(a), r * math.sin(a) * 0.9, 0))
        o = _novo(ob, f'{ob.name}_fio_{fd}_{i}', me); n += 1
        base = p + Matrix.Rotation(rz, 3, 'Z') @ off
        r0 = H * rnd.uniform(0.035, 0.06); Lmax = H * rnd.uniform(0.22, 0.5)
        _keys_tr(o, fd - 1, base, (0, 0, 0), (0, 0, 0))
        f = fd; fim = fd + 14
        while f <= fim:
            sc_ = valor(ob, 'scale', f, 0, H) / max(H, 1e-4)
            top = pos(ob, f) + Matrix.Rotation(valor(ob, 'rotation_euler', f, 2, rz), 3, 'Z') @ (off * sc_) + Vector((0, 0, 0.02 * H))
            d = top - base; L = d.length
            if L > Lmax or f == fim:
                _keys_tr(o, f, base, (0, 0, 0), (0, 0, 0)); break
            rot = d.normalized().to_track_quat('Z', 'Y').to_euler() if L > 1e-4 else (0, 0, 0)
            rr = r0 * math.sqrt(max(0.15, (0.05 * H) / max(L, 0.05 * H)))
            _keys_tr(o, f, base, rot, (rr, rr, max(L, 1e-3)))
            f += 1
        for fc in _fcs(o):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    return n


def _poca(ob, fp, p, H, seed):
    """poça de gosma no chão do pouso: espalha rápido e encolhe devagar (o slime deixa rastro)."""
    rnd = random.Random(seed); o = _novo(ob, f'{ob.name}_poca_{fp}', _malha_poca())
    R = H * rnd.uniform(0.62, 0.78); rz = rnd.uniform(0, math.tau)
    loc = p + Vector((0, 0, 0.004))
    _keys_tr(o, fp - 1, loc, (0, 0, rz), (0, 0, 0))
    _keys_tr(o, fp + 2, loc, (0, 0, rz), (R * 0.7, R * 0.7, H * 0.06))
    _keys_tr(o, fp + 6, loc, (0, 0, rz), (R, R * 0.95, H * 0.045))
    _keys_tr(o, fp + 40, loc, (0, 0, rz), (R * 0.45, R * 0.42, H * 0.03))
    _keys_tr(o, fp + 55, loc, (0, 0, rz), (0, 0, 0))


def _respingos(ob, fp, p, H, seed, n=5):
    """gotas que voam do pouso (balística) e viram mini-poças."""
    rnd = random.Random(seed); me = _malha_gota()
    for i in range(n):
        o = _novo(ob, f'{ob.name}_gota_{fp}_{i}', me)
        a = rnd.uniform(0, math.tau); vh = rnd.uniform(1.2, 2.6) * math.sqrt(H); vz = rnd.uniform(2.0, 3.6) * math.sqrt(H)
        r = H * rnd.uniform(0.025, 0.05)
        p0 = p + Vector((math.cos(a), math.sin(a), 0)) * H * 0.55 + Vector((0, 0, 0.12 * H))
        _keys_tr(o, fp - 1, p0, (0, 0, 0), (0, 0, 0))
        f = fp; z0 = p0.z
        while True:
            t = (f - fp) / FPS
            q = p0 + Vector((math.cos(a) * vh * t, math.sin(a) * vh * t, vz * t - 0.5 * G * t * t))
            vel = Vector((math.cos(a) * vh, math.sin(a) * vh, vz - G * t))
            if q.z < p.z and t > 0.05:
                q.z = p.z + 0.002
                _keys_tr(o, f, q, (0, 0, 0), (r * 1.8, r * 1.8, r * 0.25))   # esborrachou
                _keys_tr(o, f + 20, q, (0, 0, 0), (r * 1.2, r * 1.2, r * 0.15))
                _keys_tr(o, f + 30, q, (0, 0, 0), (0, 0, 0)); break
            rot = vel.normalized().to_track_quat('Z', 'Y').to_euler()
            st = 1 + 0.08 * vel.length
            _keys_tr(o, f, q, rot, (r / math.sqrt(st), r / math.sqrt(st), r * st))
            f += 1
            if f > fp + 60: break
        for fc in _fcs(o):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'


def limpar_fx(ob):
    c = bpy.data.collections.get(ob.name.upper() + '_FX')
    if c:
        for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
    ob['ar'] = []
