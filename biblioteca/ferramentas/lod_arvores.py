# lod_arvores.py — versao "de longe" das arvores Poly Haven e troca por camera (otimizacao sem perda visivel).
#   As arvores somavam 567 mi de triangulos (70-80 % do tempo de render). O Poly Haven so tem LOD1 (ja usado).
#   criar_lods()        cria KIT_<kit>_lod: folhas/agulhas = 25 % das ilhas, cada uma 2x maior (mesma cobertura);
#                       galhos pequenos rareados; galhos e tronco decimados. Mesmo material e mesmo vento (GN).
#   por_camera(cam)     arvore com >= PX_MIN px de altura no quadro (ou fora do quadro a < FORA_MIN m) = cheia; resto = LOD. Chamar antes de cada render
#                       (luz_real.vista ja chama). Camera que anda: usar a posicao mais proxima do trajeto (pos=lista).
import bpy, bmesh, random, math
from mathutils import Vector

KITS = ('arvore_g', 'arvore_m', 'arvore_p', 'pinheiro_g', 'pinheiro_m')
DIST = 45.0
FOLHA = ('leaves', 'twig')          # material de folha/agulha (cartoes)
GALHO = ('branches', 'bark', 'dead_branches')
MANTER_FOLHA, MANTER_GALHO_PEQ = 0.25, 0.35


def _ilhas(bm):
    bm.faces.ensure_lookup_table(); vist = set(); out = []
    for f in bm.faces:
        if f.index in vist: continue
        pilha = [f]; vist.add(f.index); grupo = []
        while pilha:
            g = pilha.pop(); grupo.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in vist: vist.add(h.index); pilha.append(h)
        out.append(grupo)
    return out


def _lod_malha(me_src, nome, decimar=0.4):
    """folhas: 25 % das ilhas, 2x maiores. galhos/tronco: galhos pequenos rareados + Decimate (so neles)."""
    rnd = random.Random(7)
    mats = [m.name if m else '' for m in me_src.materials]
    def parte(folhas):
        bm = bmesh.new(); bm.from_mesh(me_src); apagar = set(); esc = 1 / math.sqrt(MANTER_FOLHA)
        for ilha in _ilhas(bm):
            mn = mats[ilha[0].material_index]; eh_folha = any(k in mn for k in FOLHA)
            if eh_folha != folhas: apagar.update(ilha); continue
            if folhas:
                if rnd.random() > MANTER_FOLHA: apagar.update(ilha); continue
                vs = {v for f in ilha for v in f.verts}; c = sum((v.co for v in vs), Vector()) / len(vs)
                for v in vs: v.co = c + (v.co - c) * esc
            elif len(ilha) < 24 and rnd.random() > MANTER_GALHO_PEQ:
                apagar.update(ilha)
        bmesh.ops.delete(bm, geom=list(apagar), context='FACES')
        me = bpy.data.meshes.new(nome + ('_f' if folhas else '_g')); bm.to_mesh(me); bm.free()
        for m in me_src.materials: me.materials.append(m)
        return me
    mf, mg = parte(True), parte(False)
    tmp = bpy.data.objects.new('_lod_tmp', mg); bpy.context.scene.collection.objects.link(tmp)
    d = tmp.modifiers.new('LOD', 'DECIMATE'); d.ratio = decimar
    dg = bpy.context.evaluated_depsgraph_get(); mg2 = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp); bpy.data.meshes.remove(mg)
    bm = bmesh.new(); bm.from_mesh(mf); bm.from_mesh(mg2)
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    for m in me_src.materials: me.materials.append(m)
    bpy.data.meshes.remove(mf); bpy.data.meshes.remove(mg2)
    return me


def criar_lods(kits=KITS, decimar=0.4):
    feitos = {}
    for k in kits:
        src = bpy.data.objects.get('KIT_' + k)
        if not src: continue
        col_lod = bpy.data.collections.get('KIT_' + k + '_lod')
        if col_lod:
            for o in list(col_lod.objects): bpy.data.objects.remove(o, do_unlink=True)
        else:
            col_lod = bpy.data.collections.new('KIT_' + k + '_lod')
            pai = next(c for c in bpy.data.collections if src.name in c.objects and c.name == 'KIT_' + k)
            kits_raiz = next((c for c in bpy.data.collections if pai.name in c.children), None)
            (kits_raiz or bpy.context.scene.collection).children.link(col_lod)
            lc = _layer_col(bpy.context.view_layer.layer_collection, col_lod.name)
            if lc: lc.exclude = True
        old = bpy.data.meshes.get('PH_' + k + '_lod')
        if old: bpy.data.meshes.remove(old)
        me2 = _lod_malha(src.data, 'PH_' + k + '_lod', decimar)
        o = bpy.data.objects.new('KIT_' + k + '_lod', me2); col_lod.objects.link(o)
        for md in src.modifiers:   # vento (GN)
            if md.type == 'NODES':
                n = o.modifiers.new(md.name, 'NODES'); n.node_group = md.node_group
                try:
                    for key in md.keys(): n[key] = md[key]
                except TypeError: pass   # Blender 5: entradas do modificador nao sao IDProperties (o vento usa os padroes)
        _copiar_drivers(src, o)
        o.location = src.location; o.rotation_euler = src.rotation_euler; o.scale = src.scale
        col_lod.instance_offset = bpy.data.collections['KIT_' + k].instance_offset
        t0 = sum(len(p.vertices) - 2 for p in src.data.polygons); t1 = sum(len(p.vertices) - 2 for p in me2.polygons)
        feitos[k] = (t0, t1, round(100 * t1 / t0, 1))
    return feitos


def _copiar_drivers(src, dst):
    """o vento das arvores e um driver na entrada do GN (scene['vento']): copia igual."""
    if not src.animation_data: return
    for fc in src.animation_data.drivers:
        try: nf = dst.driver_add(fc.data_path, fc.array_index)
        except TypeError:
            try: nf = dst.driver_add(fc.data_path)   # propriedade simples (nao e vetor)
            except Exception: continue
        nd, od = nf.driver, fc.driver; nd.type = od.type; nd.expression = od.expression
        for v in od.variables:
            nv = nd.variables.new(); nv.name = v.name; nv.type = v.type
            for i, t in enumerate(v.targets):
                nt = nv.targets[i]
                if v.type == 'SINGLE_PROP': nt.id_type = t.id_type
                nt.id = t.id; nt.data_path = t.data_path
                if v.type != 'SINGLE_PROP': nt.transform_type = t.transform_type; nt.transform_space = t.transform_space


def _layer_col(lc, nome):
    if lc.collection.name == nome: return lc
    for c in lc.children:
        r = _layer_col(c, nome)
        if r: return r
    return None


def _instancias():
    nat = bpy.data.collections.get('CIDADE_natureza')
    if not nat: return []
    out = []
    for o in nat.all_objects:
        ic = o.instance_collection
        if o.instance_type != 'COLLECTION' or not ic: continue
        base = ic.name[:-4] if ic.name.endswith('_lod') else ic.name
        if base[4:] in KITS: out.append((o, base))
    return out


PX_MIN = 140      # arvore com menos que isso de altura no quadro (1920 px) vira LOD
FORA_MIN = 25.0   # fora do quadro: ate essa distancia fica cheia (a sombra dela pode cair no quadro)


def _cheia(o, base, cam, sc, f_px, pts):
    from bpy_extras.object_utils import world_to_camera_view
    p = o.matrix_world.translation; h = bpy.data.collections[base].all_objects[0].dimensions.z * o.matrix_world.to_scale().z
    if pts is not None:   # camera que anda: so distancia
        return min((p - q).length for q in pts) < DIST
    centro = p + Vector((0, 0, h / 2)); v = world_to_camera_view(sc, cam, centro)
    raio_tela = 0.5 * h * f_px / max(v.z, 0.01) / sc.render.resolution_y if v.z > 0 else 0
    dentro = v.z > 0 and -raio_tela - 0.05 <= v.x <= 1 + raio_tela + 0.05 and -raio_tela - 0.05 <= v.y <= 1 + raio_tela + 0.05
    if dentro: return h * f_px / v.z >= PX_MIN
    return (p - cam.matrix_world.translation).length < FORA_MIN


def por_camera(cam=None, pos=None, dist=DIST):
    """troca cada arvore entre cheia e LOD pelo tamanho que ela tem na tela (ver PX_MIN / FORA_MIN).
    pos = lista de pontos do trajeto (camera que anda): usa so a distancia (< dist = cheia)."""
    sc = bpy.context.scene; cam = cam or sc.camera
    cd = cam.data; res_y = sc.render.resolution_y; res_x = sc.render.resolution_x
    # focal em pixels no eixo vertical (sensor AUTO usa o lado maior = vertical no Short 1080x1920)
    sensor = cd.sensor_height if cd.sensor_fit == 'VERTICAL' else cd.sensor_width
    lado = res_y if (cd.sensor_fit == 'VERTICAL' or (cd.sensor_fit == 'AUTO' and res_y >= res_x)) else res_x
    f_px = cd.lens / sensor * lado
    pts = [Vector(q) for q in pos] if pos else None
    cheias = lod = 0
    for o, base in _instancias():
        c = _cheia(o, base, cam, sc, f_px, pts)
        alvo = bpy.data.collections[base] if c or not bpy.data.collections.get(base + '_lod') else bpy.data.collections[base + '_lod']
        if o.instance_collection != alvo: o.instance_collection = alvo
        cheias += c; lod += not c
    return dict(cheias=cheias, lod=lod)


def tudo_cheio():
    for o, base in _instancias(): o.instance_collection = bpy.data.collections[base]
