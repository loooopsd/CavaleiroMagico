"""prado.py — campo cheio e grama com vento, para qualquer cenário externo (roda dentro do Blender)
  vento(forca)                 troca a brisa fraca de TODA grama (gn_GRAMA_*, gn_PRADO_*) por rajadas que varrem o campo + tremor de cada tufo
  vazio_retangular(x,y,rx,ry)  tira a grama de câmera de baixo de uma manta ou tapete
  cobrir(chao, ...)            tufos 3D sobre a malha do terreno, até longe, sem borda reta; abre clareira onde há caminho, objeto ou ator
  plantar(chao, ...)           arbustos, árvores e manchas de flor (malhas que já estão na cena) para quebrar o verde liso visto de cima
Regra: câmera alta olhando para baixo = cobrir() + plantar(). A grama de câmera (grama3d.py) só cobre um leque no nível do chão."""
import bpy, bmesh, math, random
from mathutils import Vector as V, Matrix as M
from mathutils.bvhtree import BVHTree
D = bpy.data


# ---------------------------------------------------------------- vento
def _m(ng, op, a, b=None, c=None):
    n = ng.nodes.new('ShaderNodeMath'); n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if hasattr(v, 'is_output'): ng.links.new(v, n.inputs[i])
        else: n.inputs[i].default_value = v
    return n.outputs[0]


def _rajada(ng):
    """saída de rotação (x, y, 0) por instância: onda de rajada que anda no campo + tremor com fase pela posição"""
    n, l = ng.nodes, ng.links
    T = n.new('GeometryNodeInputSceneTime').outputs['Seconds']; P = n.new('GeometryNodeInputPosition').outputs[0]
    sp = n.new('ShaderNodeSeparateXYZ'); l.new(P, sp.inputs[0]); x, y = sp.outputs[0], sp.outputs[1]
    f = n.new('ShaderNodeValue'); f.name = f.label = 'Forca do vento'; f.outputs[0].default_value = 1.
    cb = n.new('ShaderNodeCombineXYZ'); l.new(_m(ng, 'SUBTRACT', x, _m(ng, 'MULTIPLY', T, 2.6)), cb.inputs[0]); l.new(_m(ng, 'ADD', y, _m(ng, 'MULTIPLY', T, .7)), cb.inputs[1])
    nz = n.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = .17; nz.inputs['Detail'].default_value = 1.; l.new(cb.outputs[0], nz.inputs['Vector']); l.new(_m(ng, 'MULTIPLY', T, .25), nz.inputs['W'])
    g = _m(ng, 'SUBTRACT', next(o for o in nz.outputs if o.type == 'VALUE'), .5)
    fase = _m(ng, 'ADD', _m(ng, 'MULTIPLY', x, 2.3), _m(ng, 'MULTIPLY', y, 1.7))
    tr = _m(ng, 'MULTIPLY', _m(ng, 'SINE', _m(ng, 'ADD', _m(ng, 'MULTIPLY', T, 6.6), fase)), _m(ng, 'ADD', .055, _m(ng, 'MULTIPLY', g, .12)))
    ty = _m(ng, 'MULTIPLY', _m(ng, 'ADD', _m(ng, 'ADD', .12, _m(ng, 'MULTIPLY', g, 1.45)), tr), f.outputs[0])
    tx = _m(ng, 'MULTIPLY', _m(ng, 'MULTIPLY', _m(ng, 'SINE', _m(ng, 'ADD', _m(ng, 'MULTIPLY', T, 4.3), _m(ng, 'SUBTRACT', _m(ng, 'MULTIPLY', y, 2.9), x))), .06), f.outputs[0])
    r = n.new('ShaderNodeCombineXYZ'); l.new(tx, r.inputs[0]); l.new(ty, r.inputs[1]); return r.outputs[0]


def vento(forca=1.):
    """aplica (ou reajusta) a rajada em toda grama instanciada do arquivo. 1 = brisa bem visível, 2 = ventania"""
    k = 0
    for ng in D.node_groups:
        if not ng.name.startswith(('gn_GRAMA', 'gn_PRADO')): continue
        ri = next((q for q in ng.nodes if q.bl_idname == 'GeometryNodeRotateInstances'), None)
        if not ri: continue
        f = ng.nodes.get('Forca do vento')
        if not f:
            s = _rajada(ng); i = ri.inputs['Rotation']
            for L in list(i.links): ng.links.remove(L)
            ng.links.new(s, i); f = ng.nodes['Forca do vento']
        f.outputs[0].default_value = forca; k += 1
    return k


def vazio_retangular(x, y, rx, ry):
    """nenhuma lâmina de NENHUMA grama de câmera (gn_GRAMA_*) dentro do retângulo: manta, tapete, objeto chato no chão"""
    k = 0
    for ng in D.node_groups:
        if not ng.name.startswith('gn_GRAMA'): continue
        sp = ng.nodes.new('ShaderNodeSeparateXYZ'); ng.links.new(ng.nodes.new('GeometryNodeInputPosition').outputs[0], sp.inputs[0])
        u = [_m(ng, 'DIVIDE', _m(ng, 'ABSOLUTE', _m(ng, 'SUBTRACT', sp.outputs[i], c)), r) for i, c, r in ((0, x, rx), (1, y, ry))]; fora = _m(ng, 'GREATER_THAN', _m(ng, 'MAXIMUM', *u), 1.)
        for n in [n for n in ng.nodes if n.bl_idname == 'GeometryNodeInstanceOnPoints']:
            i = n.inputs['Scale']; src = i.links[0].from_socket; ng.links.new(_m(ng, 'MULTIPLY', src, fora), i); k += 1
    return k


# ---------------------------------------------------------------- tufo e cobertura
def tufo(nome='G3D_tufo', laminas=16, raio=.20, h=.27, w=.020, semente=4, mat=None):
    o = D.objects.get(nome)
    if o: return o
    mat = mat or D.objects['G3D_lamina'].active_material; bm = bmesh.new(); uv = bm.loops.layers.uv.new(); rnd = random.Random(semente); seg = 3
    for _ in range(laminas):
        a, r, gz, hh = rnd.random()*math.tau, raio*math.sqrt(rnd.random()), rnd.random()*math.tau, h*rnd.uniform(.65, 1.35); pende = rnd.uniform(.15, .55)*hh
        W = M.Translation((r*math.cos(a), r*math.sin(a), 0)) @ M.Rotation(gz, 4, 'Z'); vs = []
        for i in range(seg+1):
            t = i/seg; ww = w*(1-t)**.8+.0008; vs.append((bm.verts.new(W@V((-ww/2, pende*t*t, hh*t))), bm.verts.new(W@V((ww/2, pende*t*t, hh*t)))))
        for i, (p, q) in enumerate(zip(vs, vs[1:])):
            f = bm.faces.new((p[0], p[1], q[1], q[0]))
            for lp, vv in zip(f.loops, (i/seg, i/seg, (i+1)/seg, (i+1)/seg)): lp[uv].uv = (.5, vv)
    me = D.meshes.new(nome); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = D.objects.new(nome, me); bpy.context.scene.collection.objects.link(o); o.hide_render = o.hide_viewport = True; return o


def _bvh(nomes):
    dg = bpy.context.evaluated_depsgraph_get(); vs = []; fs = []
    for o in bpy.context.scene.objects:
        if o.type == 'MESH' and (o.name in nomes or o.name.split('.')[0] in nomes):
            e = o.evaluated_get(dg); me = e.to_mesh(); b = len(vs); vs += [e.matrix_world@v.co for v in me.vertices]; fs += [[b+i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs) if fs else None


def _bvh_cena(chao, centro, raio, teto=20000):
    """uma árvore só com tudo que cobre o terreno no raio, instâncias inclusive. scene.ray_cast na vila custa 47 ms por raio; aqui, microssegundos. Malha acima de `teto` faces (árvore, personagem) fica fora"""
    import numpy as np
    vs, fs, b = [], [], 0; cache = {}
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        o = i.object
        if o.type != 'MESH' or not o.data or o.name.startswith((chao, 'GRAMA', 'PRADO', 'G3D', 'Nuvem', 'nuvem')) or len(o.data.polygons) > teto or not len(o.data.polygons): continue
        W = i.matrix_world; c = W@V(o.bound_box[0]); d = W@V(o.bound_box[6]); m = (c+d)/2
        if math.hypot(m.x-centro[0], m.y-centro[1]) > raio+(d-c).length/2: continue
        k = o.data.as_pointer()
        if k not in cache:
            me = o.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices)*3, 'f4'); me.vertices.foreach_get('co', v); t = np.empty(len(me.loop_triangles)*3, 'i4'); me.loop_triangles.foreach_get('vertices', t); cache[k] = (v.reshape(-1, 3), t.reshape(-1, 3))
        v, t = cache[k]; w = np.array(W, 'f4'); vs.append(v@w[:3, :3].T+w[:3, 3]); fs.append(t+b); b += len(v)
    return BVHTree.FromPolygons(np.concatenate(vs).tolist(), np.concatenate(fs).tolist(), all_triangles=True) if vs else None


def _clareira(x, y, clareiras):
    """menor escala pedida pelas clareiras (x, y, rx, ry, escala no centro)"""
    e = 1.
    for cx, cy, rx, ry, m in clareiras:
        u = math.hypot((x-cx)/rx, (y-cy)/ry); k = 0 if u <= .8 else 1 if u >= 1.5 else (u-.8)/.7; k = k*k*(3-2*k); e = min(e, m+(1-m)*k)
    return e


def cobrir(chao='Colina', centro=(4., 4.), perto=38., longe=105., dens=9., dens_longe=1.1, evitar=('Terreiro', 'Caminho do vale', 'Margem de barro', 'Poça'), furos=((0., 0., 3.3),), clareiras=(), nome='PRADO_cheio', semente=3):
    """evitar = malhas que furam a grama, ou 'cena' para furar onde houver qualquer coisa por cima (rua, casa); furos = (x, y, raio) sem nada; clareiras = (x, y, rx, ry, escala). Densidade em tufos por m²"""
    s = bpy.context.scene; tufo(); tufo('G3D_tufao', 26, .62, .36, .034, 9); ev = None if evitar == 'cena' else _bvh(set(evitar)); src = D.objects[chao]; W = src.matrix_world; c = V((*centro, 0)); me0 = src.data; co = [W@v.co for v in me0.vertices]
    cena = _bvh_cena(chao, centro, longe) if evitar == 'cena' else None
    def coberto(p): r = cena.ray_cast(V((p.x, p.y, p.z+60)), V((0, 0, -1)), 60.2) if cena else (None,); return r[0] is not None and r[0].z > p.z-.15     # rua, casa ou objeto por cima do terreno
    bate = lambda p: (evitar == 'cena' and coberto(p)) or (ev and ev.ray_cast(V((p.x, p.y, p.z+3)), V((0, 0, -1)), 6)[0] is not None) or any(math.hypot(p.x-x, p.y-y) < r for x, y, r in furos)
    vs, fs, A = [], [], []
    def face(P):
        m = sum(P, V((0, 0, 0)))/len(P); d = (m-c).to_2d().length; b = len(vs); vs.extend(P); fs.append(list(range(b, b+len(P))))
        q = min(1, max(0, (d-perto)/14)); r = min(1, max(0, (longe-d)/25)); e = _clareira(m.x, m.y, clareiras); A.append((dens*(1-q)*min(3., e**-1.1), dens_longe*q*r, e))     # capim mais baixo = mais tufos: clareira não fica pelada
    def corta(P, n):
        if n == 0 or len(P) != 4:
            if not bate(sum(P, V((0, 0, 0)))/len(P)): face(P)
            return
        a, b, d, e = P; ab, bd, de, ea, m = (a+b)/2, (b+d)/2, (d+e)/2, (e+a)/2, (a+b+d+e)/4
        for Q in ((a, ab, m, ea), (ab, b, bd, m), (m, bd, d, de), (ea, m, de, e)): corta(list(Q), n-1)
    for p in me0.polygons:
        P = [co[i] for i in p.vertices]; m = sum(P, V((0, 0, 0)))/len(P); d = (m-c).to_2d().length
        if d > longe: continue
        t = [bate(q) for q in P+[m]]
        if all(t): continue
        corta(P, 2) if any(t) else face(P)
    for x in (D.objects.get(nome),):
        if x: D.objects.remove(x, do_unlink=True)
    me = D.meshes.new(nome); me.from_pydata(vs, [], fs)
    for k, an in enumerate(('d_perto', 'd_longe', 'escala')): me.attributes.new(an, 'FLOAT', 'FACE').data.foreach_set('value', [a[k] for a in A])
    o = D.objects.new(nome, me); s.collection.objects.link(o)
    ng = D.node_groups.new('gn_'+nome, 'GeometryNodeTree'); ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); n, l = ng.nodes, ng.links
    gi, go, jn = n.new('NodeGroupInput'), n.new('NodeGroupOutput'), n.new('GeometryNodeJoinGeometry')
    def attr(a): q = n.new('GeometryNodeInputNamedAttribute'); q.data_type = 'FLOAT'; q.inputs['Name'].default_value = a; return next(i for i in q.outputs if i.type == 'VALUE')
    for an, ob, a, b, sd in (('d_perto', 'G3D_tufo', .75, 1.45, semente), ('d_longe', 'G3D_tufao', 1.0, 2.0, semente+1)):
        dp = n.new('GeometryNodeDistributePointsOnFaces'); dp.inputs['Seed'].default_value = sd; l.new(gi.outputs[0], dp.inputs['Mesh']); l.new(attr(an), dp.inputs['Density'])
        oi = n.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = D.objects[ob]; ip = n.new('GeometryNodeInstanceOnPoints'); rr = n.new('FunctionNodeRandomValue'); rr.data_type = 'FLOAT_VECTOR'; rr.inputs['Min'].default_value = (-.1, -.1, 0); rr.inputs['Max'].default_value = (.1, .1, math.tau)
        rs = n.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'; fl = [x for x in rs.inputs if x.type == 'VALUE' and x.name in ('Min', 'Max')]; fl[0].default_value = a; fl[1].default_value = b
        l.new(dp.outputs['Points'], ip.inputs['Points']); l.new(oi.outputs['Geometry'], ip.inputs['Instance']); l.new(rr.outputs[0], ip.inputs['Rotation']); l.new(_m(ng, 'MULTIPLY', next(x for x in rs.outputs if x.type == 'VALUE'), attr('escala')), ip.inputs['Scale']); l.new(ip.outputs[0], jn.inputs[0])
    ri = n.new('GeometryNodeRotateInstances'); ri.inputs['Local Space'].default_value = False; l.new(jn.outputs[0], ri.inputs['Instances']); l.new(n.new('GeometryNodeInputPosition').outputs[0], ri.inputs['Pivot Point']); l.new(ri.outputs[0], go.inputs[0])
    o.modifiers.new('gn_'+nome, 'NODES').node_group = ng; o['area'] = sum(p.area for p in me.polygons); return o


# ---------------------------------------------------------------- arbustos, árvores e flores
def plantar(chao='Colina', regiao=(4., 4., 8., 70.), arbustos=90, arvores=(), flores=40, por_mancha=14, evitar=('Terreiro', 'Caminho do vale', 'Margem de barro', 'Poça'), fora=(), semente=11, moldes=('Arbusto', 'Flor'), esc_arb=(.8, 1.9), esc_flor=(.32, .6)):
    """regiao = (x, y, raio interno, raio externo); arvores = ((x, y, escala, 'Árvore.001'), ...); fora = (x, y, raio) livres (ação e enquadramento)"""
    s = bpy.context.scene; T = _bvh({chao}); ev = _bvh(set(evitar)); rnd = random.Random(semente); col = D.collections.new('Prado • plantio'); s.collection.children.link(col); L = {m: sorted({o.data for o in s.objects if o.type == 'MESH' and o.name.split('.')[0] == m}, key=lambda d: d.name) for m in moldes}; k = 0
    def z(x, y): r = T.ray_cast(V((x, y, 80)), V((0, 0, -1))); return r[0].z if r[0] else None
    def livre(x, y, m=.5): return not any(math.hypot(x-a, y-b) < r for a, b, r in fora) and math.hypot(x, y) > 3.6 and not (ev and any(ev.ray_cast(V((x+i*m, y+j*m, 80)), V((0, 0, -1)))[0] for i in (-1, 0, 1) for j in (-1, 0, 1)))
    def sorteia():
        for _ in range(60):
            a = rnd.random()*math.tau; r = math.sqrt(regiao[2]**2+rnd.random()*(regiao[3]**2-regiao[2]**2)); x, y = regiao[0]+r*math.cos(a), regiao[1]+r*math.sin(a)
            if livre(x, y, 1.): return x, y
        return None
    def poe(d, x, y, e, n):
        h = z(x, y)
        if h is None: return 0
        o = D.objects.new(n, d); col.objects.link(o); o.location = (x, y, h-.03); o.rotation_euler = (0, 0, rnd.random()*math.tau); o.scale = (e,)*3; return 1
    for i in range(arbustos):   # em touceiras de 1 a 4
        p = sorteia()
        for j in range(rnd.choice((1, 2, 3, 4)) if p else 0):
            x, y = p[0]+rnd.uniform(-1.3, 1.3)*(j > 0), p[1]+rnd.uniform(-1.3, 1.3)*(j > 0)
            if livre(x, y): k += poe(rnd.choice(L[moldes[0]]), x, y, rnd.uniform(*esc_arb)*(1 if j == 0 else .65), 'Arbusto do prado')
    for i in range(flores):
        p = sorteia(); d = rnd.choice(L[moldes[1]])
        for j in range(por_mancha if p else 0):
            x, y = p[0]+rnd.gauss(0, .75), p[1]+rnd.gauss(0, .75)
            if livre(x, y, .2): k += poe(d if rnd.random() < .8 else rnd.choice(L[moldes[1]]), x, y, rnd.uniform(*esc_flor), 'Flor do prado')
    for x, y, e, n in arvores:
        o = D.objects[n].copy(); col.objects.link(o); o.name = 'Árvore do prado'; o.location = (x, y, (z(x, y) or 0)-.1); o.scale = [e*q for q in D.objects[n].scale]; o.rotation_euler.z += x; k += 1
    return k
