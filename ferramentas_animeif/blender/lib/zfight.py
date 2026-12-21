"""zfight.py: acha superfícies COINCIDENTES (mesmo plano, sobrepostas) de objetos diferentes — causa do pisca-pisca
(z-fighting), o erro mais grave do canal (feedback 15/11: chão da ilha × mar em z=0; faixa × tampa do baú).
Roda em toda parte montada (runner) e imprime '[PISCA-GEOM]'. Corrigir afastando ≥ 2 cm uma das superfícies.
"""
import bpy
from mathutils import Vector

TOL_D = 0.004          # m: planos mais perto que isso brigam
MIN_AREA = 0.01        # m² somados por par: abaixo disso (asa de gaivota, mecha de cabelo) não vira mancha
MIN_FACE = 2e-4        # m²: um cós em volta do tronco tem faces pequenas que só somadas aparecem (pisca 08/12)


def _faces(sc):
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in sc.objects:
        if o.type != 'MESH' or o.hide_render or not o.visible_get():
            continue
        oe = o.evaluated_get(dg)
        me = o.data                                   # malha SEM modificadores: a casca do contorno (outline)
        mw = oe.matrix_world                          # fica 1 cm para fora de propósito e dava alarme falso
        rot = mw.to_3x3()
        for p in me.polygons:
            if p.area < 1e-6:
                continue
            n = (rot @ p.normal).normalized()
            if n.z < -0.9:                            # base virada para o chão: ninguém vê
                continue
            c = mw @ p.center
            vs = [mw @ me.vertices[i].co for i in p.vertices]
            m = me.materials[p.material_index] if p.material_index < len(me.materials) else None
            out.append(((o.name, m.name if m else ''), n, n.dot(c), vs))
    return out


def _proj(vs, n):
    a = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    u = n.cross(a).normalized()
    v = n.cross(u)
    us, ws = [p.dot(u) for p in vs], [p.dot(v) for p in vs]
    return min(us), max(us), min(ws), max(ws)


def checar(sc, tag='', limite=12):
    faces = _faces(sc)
    buckets = {}
    for i, (nm, n, d, vs) in enumerate(faces):
        key = (round(n.x, 2), round(n.y, 2), round(n.z, 2), round(d / TOL_D))
        buckets.setdefault(key, []).append(i)
    achados = {}
    for key, idx in buckets.items():
        viz = list(idx)
        for dk in (-1, 1):
            viz += buckets.get(key[:3] + (key[3] + dk,), [])
        if len({faces[i][0] for i in viz}) < 2:
            continue
        for a in idx:
            na, n, da, va = faces[a]
            ra = _proj(va, n)
            for b in viz:
                nb, _, db, vb = faces[b]
                if nb == na or (na[1] and nb[1] == na[1]) or abs(da - db) > TOL_D:   # mesma cor não pisca
                    continue
                if (nb, na) in achados:
                    continue
                rb = _proj(vb, n)
                ox = min(ra[1], rb[1]) - max(ra[0], rb[0])
                oy = min(ra[3], rb[3]) - max(ra[2], rb[2])
                if ox > 0 and oy > 0 and ox * oy > MIN_FACE:
                    k = (na, nb)
                    achados[k] = achados.get(k, 0) + ox * oy
    achados = {k: v for k, v in achados.items() if v > MIN_AREA}
    for (a, b), ar in sorted(achados.items(), key=lambda x: -x[1])[:limite]:
        print(f'[PISCA-GEOM] {tag} {a[0]}:{a[1]} × {b[0]}:{b[1]}: superfícies coincidentes ({ar:.3f} m²) -> afastar 2 cm')
    if not achados:
        print(f'[PISCA-GEOM] {tag} nenhuma superfície coincidente')
    return achados
