"""O OLHO: verificação espacial automática das cenas (o que eu não percebo olhando miniaturas).

Mede a geometria REAL do Blender quadro a quadro (amostrado) e devolve um relatório com tempo, objeto e problema.
Verificações automáticas (não precisam de anotação):
  penetracao   malha atravessando malha (personagem x cenário, personagem x personagem, prop x cabeça), com
               profundidade em cm (vértices atrás da superfície do outro objeto)
  cabelo       cabelo atravessando acessório da cabeça (bandagem, máscara, bandana, chapéu) — uma vez por personagem
  apoio        personagem sem chão embaixo (flutuando/afundado) e prop solto sem encostar em nada
  cabeca       cabeça virada demais em relação ao corpo (corpo de costas + cabeça virada)
  rosto        rosto voltado para a câmera, mas tapado por objeto (papel, livro, outro personagem)
  camera       câmera dentro ou rente a uma malha
  espaco       dois personagens colados (cabeças mais perto que a soma dos raios)
  rumo         personagem andando devagar/sem rumo ou em cima de telhado
  escrita      (automática via D.write_on) durante a escrita, nenhuma mão/ferramenta encosta onde a letra nasce
Anotações opcionais nas cenas (lib.olho):
  olha_para(ch, alvo, t0, t1)        o CORPO tem que estar virado para o alvo
  contato(a, b, t0, t1)              a encosta em b (mão no papel, punho no punho)
  rosto_visivel(ch, t0, t1)          checa o rosto mesmo pequeno na tela
  permitir(obj|padrão, 'apoio'|...)  exceção intencional (pedra flutuando de propósito etc.)

Uso: blender -b --factory-startup -P secoes/secXX.py -- <timeline> olho [passo_quadros] [partes]
Saída: renders/olho/secXX.json e secXX.txt (+ vistas PNG dos problemas em renders/olho/vistas/).
"""
import math
import re
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ------------------------------------------------------------------ registro (preenchido pelas libs/cenas)
import os
DEBUG = bool(os.environ.get('OLHO_DEBUG'))
REGISTRY = []      # personagens (Toon) criados nesta parte
EXPECT = []        # anotações: (tipo, args, t0, t1)
ALLOW = []         # (alvo_obj_ou_regex, verificacoes)


def reset():
    REGISTRY.clear()
    EXPECT.clear()
    ALLOW.clear()


def olha_para(ch, alvo, t0, t1, max_ang=55.0):
    EXPECT.append(('olha_para', (ch, alvo, max_ang), t0, t1))


def contato(a, b, t0, t1, max_gap=0.02, nome=''):
    EXPECT.append(('contato', (a, b, max_gap, nome), t0, t1))


def rosto_visivel(ch, t0, t1):
    EXPECT.append(('rosto', (ch,), t0, t1))


def escrita(letras, t0, t1):
    EXPECT.append(('escrita', (letras,), t0, t1))


def permitir(alvo, *checks):
    ALLOW.append((alvo, set(checks) or {'*'}))


# ------------------------------------------------------------------ classificação de objetos
# efeitos VOLÁTEIS (não são chão nem objeto): fumaça, partícula, chuva, brilho... Nada de "mist"/"sky" aqui: o chão
# do cenário da névoa se chama mist_water (v1 do olho achou todo mundo "flutuando no vazio" por isso).
FX_PAT = re.compile(r'(puff|poof|brasa|vagalume|firefl|ember|cinza_|petala|smoke|fumaca|cloud|nuvem|mote|dust|rain|chuva|spark|particle|flash|fade_|glow|halo|'
                    r'ripple|splash|bubble|bolha|_line$|_rod|beam|aura|flame|chama|confetti|petal|streak|speed|'
                    r'drop_|popa|popb|shadow_card|screen)', re.I)
DECAL_PAT = re.compile(r'_(eye|brow|lid|m|fx|whisk|mouth|pupil|cheek|blush|tear|vein|sweat|mark|scar|lip|nose|'
                       r'teeth|tongue|iris|shine|lash)(_|$)', re.I)
HAIR_PAT = re.compile(r'(hair|spike|bang|tail|pony|bun|lock|fringe|mecha)', re.I)
# camadas que COBREM (o cabelo tem que ficar por baixo). Bandana/chapéu não: franja por cima da bandana é do anime.
HEADACC_PAT = re.compile(r'(bandage|mask|tenugui|hood|capuz|helmet)', re.I)
FOOT_PAT = re.compile(r'_(shoe|leg|shin|thigh|foot|boot|sandal)', re.I)
ROOF_PAT = re.compile(r'(roof|telhad|house|casa|tile|rf_stage)', re.I)


def _is_fx_material(o):
    for slot in o.material_slots:
        m = slot.material
        if m and m.use_nodes:
            types = {n.type for n in m.node_tree.nodes}
            if 'EMISSION' in types and not ({'BSDF_DIFFUSE', 'BSDF_PRINCIPLED', 'SHADER_TO_RGB'} & types):
                return True
    return False


def _allowed(o, check):
    for alvo, checks in ALLOW:
        if '*' not in checks and check not in checks:
            continue
        if isinstance(alvo, str):
            if re.search(alvo, o.name, re.I):
                return True
        elif alvo == o or (hasattr(alvo, 'name') and o.name.startswith(alvo.name)):
            return True
    return False


class Geo:
    """Cache por objeto: BVH e vértices em espaço LOCAL (malha crua, sem modificadores = sem casca de contorno)."""
    def __init__(self, o):
        me = o.data
        verts = [v.co.copy() for v in me.vertices]
        polys = [tuple(p.vertices) for p in me.polygons]
        self.ok = len(polys) > 0
        self.bvh = BVHTree.FromPolygons(verts, polys) if self.ok else None
        step = max(1, len(verts) // 220)
        self.sample = verts[::step]
        if verts:
            xs, ys, zs = zip(*[(v.x, v.y, v.z) for v in verts])
            self.lo, self.hi = Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))
        else:
            self.lo = self.hi = Vector()


def _visible(o):
    if o.hide_render or o.hide_viewport:
        return False
    p = o
    while p is not None:
        if p.hide_render:
            return False
        p = p.parent
    return abs(o.matrix_world.determinant()) > 1e-7


def _world_aabb(o, g):
    M = o.matrix_world
    pts = [M @ Vector((x, y, z)) for x in (g.lo.x, g.hi.x) for y in (g.lo.y, g.hi.y) for z in (g.lo.z, g.hi.z)]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def _overlap(a, b, pad=0.0):
    return all(a[0][i] - pad <= b[1][i] and b[0][i] - pad <= a[1][i] for i in range(3))


def _depth_into(oa, ga, ob, gb, max_check=0.35):
    """Maior profundidade (m) de vértices de A atrás da superfície de B (dentro de B)."""
    Mb_inv = ob.matrix_world.inverted()
    Mb = ob.matrix_world
    M = Mb_inv @ oa.matrix_world
    best = 0.0
    grosso = [i for i in range(3) if gb.hi[i] - gb.lo[i] > 1e-4]      # eixo com espessura (plano chato fica livre)
    for v in ga.sample:
        p = M @ v
        # quem está DENTRO de uma malha fechada está dentro da caixa dela. Sem isso, malha com normal virada
        # (franja, cone aberto) acusava 26-35 cm de "atravessa" entre peças que nem se tocavam (v09, 08/12).
        if any(p[i] < gb.lo[i] - 1e-4 or p[i] > gb.hi[i] + 1e-4 for i in grosso):
            continue
        hit = gb.bvh.find_nearest(p)
        if hit[0] is None:
            continue
        loc, nor = hit[0], hit[1]
        d = p - loc
        if d.dot(nor) < 0:
            dw = (Mb @ p - Mb @ loc).length
            if dw < max_check and dw > best:
                best = dw
    return best


def _min_dist(oa, ga, ob, gb):
    Mb_inv = ob.matrix_world.inverted()
    Mb = ob.matrix_world
    M = Mb_inv @ oa.matrix_world
    best = 1e9
    for v in ga.sample:
        p = M @ v
        hit = gb.bvh.find_nearest(p)
        if hit[0] is None:
            continue
        d = (Mb @ p - Mb @ hit[0]).length
        if (p - hit[0]).dot(hit[1]) < 0:
            return 0.0
        best = min(best, d)
    return best


def _fwd(M):
    v = M.to_3x3() @ Vector((0, -1, 0))      # frente dos personagens = -Y local
    v.z = 0
    return v.normalized() if v.length > 1e-6 else Vector((0, -1, 0))


def _ang(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, a.dot(b)))))


# ------------------------------------------------------------------ inspeção de uma parte
class Inspector:
    def __init__(self, sc, t_of_frame):
        self.sc = sc
        self.t = t_of_frame
        self.cam = sc.camera
        self.geo = {}
        self.owner = {}            # obj -> personagem
        self.headset = {}          # personagem -> set(objetos da cabeça)
        self.issues = []
        self.tracks = {}           # personagem -> [(t, Vector)]
        self.ground = {}           # personagem -> [nome do chão embaixo, por amostra]
        objs = [o for o in sc.objects if o.type == 'MESH']
        for ch in REGISTRY:
            if ch.root is None:
                continue
            fam = set(ch.root.children_recursive) | {ch.root}
            for o in sc.objects:
                if o.name.startswith(ch.name + '_'):
                    fam.add(o)
            for o in fam:
                self.owner.setdefault(o, ch)
            hp = getattr(ch, 'head_pivot', None)
            self.headset[ch] = set(hp.children_recursive) if hp else set()
        self.fx = set()            # efeitos voláteis (chuva, fumaça, partícula, cartão de tela): fora de tudo
        for o in objs:
            if o.parent is not None and o.parent.type == 'CAMERA':
                self.fx.add(o)
            elif FX_PAT.search(o.name) or o.get('fx'):      # 'fx': partícula marcada por quem a cria (motes/puff)
                self.fx.add(o)
        self.solid = []            # malhas que valem para colisão
        for o in objs:
            if o in self.fx:
                continue
            ch = self.owner.get(o)
            if ch is not None and DECAL_PAT.search(o.name[len(ch.name):]):
                continue
            g = Geo(o)
            if not g.ok:
                continue
            self.geo[o] = g
            self.solid.append(o)
        # props carregados por personagem (filhos do ROOT/mão sem o prefixo do personagem): tábua, pilha de livros,
        # papel, pincel. Agrupa pela "raiz" do prop (a pilha inteira é um grupo); o grupo tem que encostar em algo.
        self.cprops = []
        for ch in REGISTRY:
            if ch.root is None:
                continue
            pre = ch.name + '_'
            groups = {}
            for o, c in self.owner.items():
                if c is not ch or o not in self.geo or o.name.startswith(pre):
                    continue
                top = o
                while top.parent is not None and top.parent is not ch.root and not top.parent.name.startswith(pre):
                    top = top.parent
                groups.setdefault(top, []).append(o)
            for top, members in groups.items():
                self.cprops.append((ch, top, members))
        self.static = [o for o in self.solid if o not in self.owner and not self._animated(o)]
        self.static_aabb = {}
        self.dynamic = [o for o in self.solid if o not in self.static]
        self.static_support_done = False

    @staticmethod
    def _animated(o):
        p = o
        while p is not None:
            ad = p.animation_data
            if ad and ad.action:
                return True
            p = p.parent
        return False

    def add(self, kind, f, objs, msg, val=0.0, sev=2):
        self.issues.append(dict(kind=kind, frame=f, t=round(self.t(f), 2), objs=[o.name for o in objs],
                                msg=msg, val=round(val, 3), sev=sev))

    # ---------------------------------------------------------------- por quadro
    def frame(self, f):
        sc = self.sc
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        if not self.static_aabb:
            for o in self.static:
                self.static_aabb[o] = _world_aabb(o, self.geo[o])
        vis_dyn = [o for o in self.dynamic if _visible(o)]
        aabb = dict(self.static_aabb)
        for o in vis_dyn:
            aabb[o] = _world_aabb(o, self.geo[o])
        vis_static = [o for o in self.static if _visible(o)]
        chars = [ch for ch in REGISTRY if ch.root is not None and ch.head is not None and _visible(ch.head)]
        self._penetration(f, vis_dyn, vis_static, aabb)
        self._support_chars(f, chars, dg, aabb)
        self._support_props(f, vis_dyn, vis_static, aabb)
        self._carried(f, vis_dyn + vis_static, aabb)
        self._head_body(f, chars)
        self._bracos(f, chars)
        self._faces(f, chars, dg)
        self._camera(f, vis_dyn + vis_static, aabb)
        self._space(f, chars)
        for ch in chars:
            self.tracks.setdefault(ch, []).append((self.t(f), ch.root.matrix_world.translation.copy()))
        self._expect(f, chars, dg, aabb)

    def _penetration(self, f, vis_dyn, vis_static, aabb):
        if DEBUG:
            own = [o for o in vis_dyn if self.owner.get(o) is not None]
            print(f'[olho dbg] f{f} dyn={len(vis_dyn)} owned={len(own)} static={len(vis_static)} chars={len(REGISTRY)}')
        seen = set()
        for a in vis_dyn:
            ca = self.owner.get(a)
            if ca is None:
                continue                                       # prop solto: entra como "b" contra personagens
            for b in vis_dyn + vis_static:
                if b is a or (b, a) in seen:
                    continue
                cb = self.owner.get(b)
                if cb is ca:
                    continue                                   # mesmo personagem: ver _hair_once
                if not _overlap(aabb[a], aabb[b]):
                    continue
                seen.add((a, b))
                if _allowed(a, 'penetracao') or _allowed(b, 'penetracao'):
                    continue
                d = max(_depth_into(a, self.geo[a], b, self.geo[b]), _depth_into(b, self.geo[b], a, self.geo[a]))
                lim = 0.035 if cb is None else 0.02            # pé/assento encostam no cenário; entre personagens, menos
                if 'hand' in a.name or 'hand' in b.name:
                    lim = 0.015                                # mão dentro da mesa aparece com pouca profundidade
                if DEBUG and d > 0.01:
                    print(f'[olho dbg]   {a.name} x {b.name} d={d:.3f}')
                if d > lim:
                    foot = cb is None and (FOOT_PAT.search(a.name) or FOOT_PAT.search(b.name))
                    sev = 1 if foot and d < 0.07 else (3 if d > 0.06 else 2)   # pé uns cm no chão: só informativo
                    self.add('penetracao', f, (a, b), f'{a.name} atravessa {b.name} ({d * 100:.0f} cm)', d, sev=sev)

    def hair_once(self):
        """Cabelo x acessório da cabeça: relação fixa (tudo preso no pivô da cabeça); confere uma vez."""
        for ch, hs in self.headset.items():
            hair = [o for o in hs if o in self.geo and HAIR_PAT.search(o.name[len(ch.name):])]
            acc = [o for o in hs if o in self.geo and HEADACC_PAT.search(o.name[len(ch.name):])
                   and not HAIR_PAT.search(o.name[len(ch.name):])]
            for a in acc:
                for h in hair:
                    if not (_visible(a) and _visible(h)):
                        continue
                    if _overlap(_world_aabb(a, self.geo[a]), _world_aabb(h, self.geo[h])):
                        d = _depth_into(h, self.geo[h], a, self.geo[a], max_check=0.08)
                        out = self._poke_out(h, a)
                        if out > 0.004:
                            self.add('cabelo', self.sc.frame_current, (h, a),
                                     f'{h.name} fura {a.name} (sai {out * 100:.1f} cm por fora)', out, sev=2)

    def _poke_out(self, h, a):
        """Quanto o cabelo sai POR FORA do acessório onde cruza com ele (raio do centro da cabeça)."""
        hp = self.owner[h].head_pivot.matrix_world
        c = hp.translation
        ga, gh = self.geo[a], self.geo[h]
        Ma_inv = a.matrix_world.inverted()
        best = 0.0
        for v in gh.sample:
            p = h.matrix_world @ v
            d = (p - c)
            if d.length < 1e-6:
                continue
            o_l, d_l = Ma_inv @ c, (Ma_inv.to_3x3() @ d.normalized()).normalized()
            hit = ga.bvh.ray_cast(o_l, d_l, 2.0)
            if hit[0] is None:
                continue
            r_acc = (a.matrix_world @ hit[0] - c).length
            if d.length > r_acc:
                best = max(best, d.length - r_acc)
        return best

    def _ray_down(self, origin, own, dg, maxd=6.0):
        o = origin.copy()
        for _ in range(40):
            hit, loc, nor, idx, obj, mat = self.sc.ray_cast(dg, o, Vector((0, 0, -1)), distance=maxd)
            if not hit:
                return None, None
            if obj in own or obj in self.fx or self.owner.get(obj) is not None and self.owner.get(obj) in own:
                o = loc + Vector((0, 0, -0.002))
                continue
            return loc, obj
        return None, None

    def _support_chars(self, f, chars, dg, aabb):
        for ch in chars:
            if ch.root is not None and _allowed(ch.root, 'apoio'):
                continue                                       # flutuar é intenção (olho.permitir)
            own = {o for o, c in self.owner.items() if c is ch}
            parts = [o for o in own if o in self.geo and _visible(o)]
            if not parts:
                continue
            sitting = getattr(ch, 'pose', 'stand') in ('sit', 'sitg')
            lying = ch.torso is not None and (ch.torso.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized().z < 0.6
            if lying:
                sitting = True                                 # deitado: o apoio é o tronco (cabelo no chão não conta)
            if sitting and ch.torso in aabb:
                base = aabb[ch.torso]                          # sentado: o apoio é o assento, não os pés
            else:
                boxes = [aabb[o] for o in parts if o in aabb]
                if not boxes:
                    continue
                base = min(boxes, key=lambda b: b[0].z)
            c = Vector(((base[0].x + base[1].x) / 2, (base[0].y + base[1].y) / 2, base[0].z))
            pz = c.z
            loc, obj = self._ray_down(c + Vector((0, 0, 0.4)), own | {ch}, dg)
            if loc is None:
                self.add('apoio', f, (ch.root,), f'{ch.name}: nada embaixo (flutuando no vazio)', 9.9, sev=3)
                continue
            gap = pz - loc.z
            self.ground.setdefault(ch, []).append(obj.name)
            if gap > 0.045:
                self.add('apoio', f, (ch.root, obj), f'{ch.name} flutua {gap * 100:.0f} cm acima de {obj.name}', gap)
            elif gap < -0.06 and not sitting:
                self.add('apoio', f, (ch.root, obj), f'{ch.name} afundado {-gap * 100:.0f} cm em {obj.name}', -gap)

    def _support_props(self, f, vis_dyn, vis_static, aabb):
        dg = bpy.context.evaluated_depsgraph_get()
        cand = [o for o in vis_dyn if self.owner.get(o) is None]
        if not self.static_support_done:
            cand += [o for o in vis_static]
            self.static_support_done = True
        everyone = vis_dyn + vis_static
        for o in cand:
            lo, hi = aabb[o]
            if (hi - lo).length > 2.5 or _allowed(o, 'apoio'):
                continue
            if o.parent is not None and o.parent in self.geo and _visible(o.parent):
                if _overlap(aabb.get(o.parent, aabb[o]), aabb[o], pad=0.03):
                    continue                                   # preso ao pai e encostado nele
            # apoio de verdade = algo EMBAIXO (raio para baixo) ou preso em algo GRANDE (parede, poste, árvore).
            # Encostar só em outras peças pequenas não segura (fileira de livros flutuando em degrau na v2).
            gap = self._gap_below(o, aabb[o], dg)
            if gap is not None and gap < 0.025:
                continue
            held = False
            for b in everyone:
                if b is o or not _overlap(aabb[o], aabb[b], pad=0.03):
                    continue
                if (aabb[b][1] - aabb[b][0]).length < 2.5:
                    continue
                if _min_dist(o, self.geo[o], b, self.geo[b]) < 0.02 or _min_dist(b, self.geo[b], o, self.geo[o]) < 0.02:
                    held = True
                    break
            if not held:
                where = f'{gap * 100:.0f} cm acima do que tem embaixo' if gap is not None else 'nada embaixo'
                self.add('apoio', f, (o,), f'{o.name} solto no ar ({where})', gap or 9.9, sev=2)

    def _gap_below(self, o, box, dg, skip=()):
        """Menor folga (m) entre a base do objeto e o que está embaixo (5 pontos da base); None = nada embaixo."""
        lo, hi = box
        gaps = []
        mine = {o} | set(o.children_recursive) | set(skip)
        for fx_, fy_ in ((0.5, 0.5), (0.2, 0.2), (0.8, 0.2), (0.2, 0.8), (0.8, 0.8)):
            g = None
            p = Vector((lo.x + (hi.x - lo.x) * fx_, lo.y + (hi.y - lo.y) * fy_, lo.z + 0.03))
            for _ in range(20):
                hit, loc, nor, idx, obj, mat = self.sc.ray_cast(dg, p, Vector((0, 0, -1)), distance=8.0)
                if not hit:
                    break
                if obj in mine or obj in self.fx:
                    p = loc + Vector((0, 0, -0.002))
                    continue
                g = lo.z - loc.z
                break
            gaps.append(g)
        # estável = apoiado embaixo do CENTRO, ou em 3 dos 5 pontos (só a quina encostando = equilibrado no ar)
        ok = [g for g in gaps if g is not None and g < 0.025]
        if (gaps[0] is not None and gaps[0] < 0.025) or len(ok) >= 3:
            return min(ok)
        real = [g for g in gaps if g is not None]
        return max(real) if real else None

    def _carried(self, f, vis, aabb):
        """Prop carregado (filho do personagem) que não encosta em nada: tábua flutuando abaixo do ombro, pilha de
        livros no ar na frente das mãos."""
        dg = bpy.context.evaluated_depsgraph_get()
        for ch, top, members in self.cprops:
            mem = [o for o in members if _visible(o) and o in aabb]
            if not mem or _allowed(top, 'apoio'):
                continue
            ms = set(members)
            # 0) atravessa o corpo de quem carrega? (a tábua do Zabuza passava pela cara dele)
            body = [b for b, c in self.owner.items() if c is ch and b in aabb and b not in ms and _visible(b)
                    and 'hand' not in b.name and not DECAL_PAT.search(b.name[len(ch.name):])]
            for o in mem:
                for b in body:
                    if not _overlap(aabb[o], aabb[b]):
                        continue
                    d = max(_depth_into(o, self.geo[o], b, self.geo[b]), _depth_into(b, self.geo[b], o, self.geo[o]))
                    if d > 0.02:
                        self.add('penetracao', f, (top, b), f'{top.name} (carregado por {ch.name}) atravessa {b.name} '
                                 f'({d * 100:.0f} cm)', d, sev=3)
            # 1) na mão de alguém?
            hands = [b for b in vis if 'hand' in b.name and b in aabb and b not in ms]
            in_hand = any(_overlap(aabb[o], aabb[h], pad=0.03) and
                          min(_min_dist(o, self.geo[o], h, self.geo[h]), _min_dist(h, self.geo[h], o, self.geo[o])) < 0.025
                          for o in mem for h in hands)
            if in_hand:
                continue
            # 2) apoiado POR BAIXO (ombro, colo, mesa)? encostar de lado na barriga não segura nada
            low = min(mem, key=lambda o: aabb[o][0].z)
            lo, hi = aabb[low]
            c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
            gap = None
            o_ = c + Vector((0, 0, 0.05))
            for _ in range(20):
                hit, loc, nor, idx, obj, mat = self.sc.ray_cast(dg, o_, Vector((0, 0, -1)), distance=5.0)
                if not hit:
                    break
                if obj in ms or obj in self.fx:
                    o_ = loc + Vector((0, 0, -0.002))
                    continue
                gap = lo.z - loc.z
                under = obj
                break
            if gap is not None and gap < 0.025:
                continue
            where = f'{gap * 100:.0f} cm acima de {under.name}' if gap is not None else 'sem nada embaixo'
            self.add('apoio', f, (top, ch.root), f'{top.name} (carregado por {ch.name}) não está na mão nem apoiado '
                     f'por baixo ({where}): flutua junto do corpo', gap or 9.9, sev=3)

    def _bracos(self, f, chars):
        """Mais de uma variante de braço visível no mesmo lado = vários braços e luvas brotando do corpo.
        Aconteceu quando a cena ligava a árvore inteira do personagem com D.vis (sec04/06/07 do v06, 29/11):
        esconder personagem é com D.show (escala do root), nunca vis() na árvore."""
        for ch in chars:
            arms = getattr(ch, 'arms', None) or {}
            for side, poses in arms.items():
                vis = [p for p, objs in poses.items() if any(_visible(o) for o in objs)]
                if len(vis) > 1:
                    self.add('bracos', f, (ch.root,), f'{ch.name}: {len(vis)} braços visíveis no lado {side} '
                             f'({", ".join(vis[:4])}): esconder com D.show, nunca D.vis na árvore', len(vis), sev=3)

    def _head_body(self, f, chars):
        for ch in chars:
            hp = getattr(ch, 'head_pivot', None)
            if hp is None:
                continue
            hv = (hp.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
            bv = (ch.torso.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized() if ch.torso else \
                (ch.root.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
            a = _ang(hv, bv)                                   # em 3D (vale para deitado/inclinado também)
            if a > 70:
                self.add('cabeca', f, (ch.root,), f'{ch.name}: cabeça virada {a:.0f}° em relação ao corpo '
                         f'(o corpo devia virar junto)', a)

    def _cam_space(self, p):
        cam = self.cam
        M = cam.matrix_world.inverted()
        q = M @ p
        if q.z >= -0.01:
            return None
        fov = cam.data.angle
        sx = q.x / (-q.z) / math.tan(fov / 2)
        aspect = self.sc.render.resolution_x / self.sc.render.resolution_y
        sy = q.y / (-q.z) / math.tan(fov / 2) * aspect
        return sx, sy, -q.z

    def _faces(self, f, chars, dg, force=()):
        if self.cam is None:
            return
        cpos = self.cam.matrix_world.translation
        for ch in chars:
            hp = ch.head_pivot
            pr = self._cam_space(hp.matrix_world.translation)
            if pr is None or abs(pr[0]) > 1.05 or abs(pr[1]) > 1.05:
                continue
            hf = ch.hf
            size = (hf.c / pr[2]) / math.tan(self.cam.data.angle / 2) if hf else 0
            if size < 0.15 and ch not in force:            # figurante pequeno no fundo da turma: não conta
                continue
            fwd = (hp.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
            to_cam = (cpos - hp.matrix_world.translation).normalized()
            if fwd.dot(to_cam) < 0.25:
                continue                                       # rosto não está voltado para a câmera
            pts = [hf.surface(x, z, 0.004)[0] for x, z in ((-0.1, 0.0), (0.1, 0.0), (0.0, -0.08))] if hf else []
            blocked, who = 0, None
            for lp in pts:
                wp = hp.matrix_world @ lp
                d = (wp - cpos)
                dist = d.length
                o = cpos.copy()
                for _ in range(6):
                    hit, loc, nor, idx, obj, mat = self.sc.ray_cast(dg, o, d.normalized(), distance=dist - (o - cpos).length)
                    if not hit:
                        break
                    if obj in self.fx or obj in self.headset.get(ch, ()) or DECAL_PAT.search(obj.name):
                        o = loc + d.normalized() * 0.002
                        continue
                    if (loc - cpos).length < dist - 0.03:
                        blocked += 1
                        who = obj
                    break
            if DEBUG:
                print(f'[olho dbg] rosto {ch.name} f{f} size={size:.2f} dot={fwd.dot(to_cam):.2f} blocked={blocked} {who.name if who else ""}')
            if blocked >= 1 and not (_allowed(ch.root, 'rosto') or _allowed(who, 'rosto')):                                   # um olho tapado já é erro (Itachi com o papel no olho)
                self.add('rosto', f, (ch.root, who), f'rosto de {ch.name} tapado por {who.name} '
                         f'({blocked} de 3 pontos: olhos e boca)', blocked / 3, sev=3 if blocked >= 2 else 2)

    def _camera(self, f, vis, aabb):
        if self.cam is None:
            return
        p = self.cam.matrix_world.translation
        box = (p - Vector((0.3, 0.3, 0.3)), p + Vector((0.3, 0.3, 0.3)))
        for o in vis:
            if o not in aabb or not _overlap(box, aabb[o]):
                continue
            g = self.geo[o]
            Mi = o.matrix_world.inverted()
            hit = g.bvh.find_nearest(Mi @ p)
            if hit[0] is None:
                continue
            d = (o.matrix_world @ hit[0] - p).length
            inside = (Mi @ p - hit[0]).dot(hit[1]) < 0 and d < 0.3
            if inside:
                self.add('camera', f, (o,), f'câmera DENTRO de {o.name}', d, sev=3)
            elif d < 0.08:
                self.add('camera', f, (o,), f'câmera rente a {o.name} ({d * 100:.0f} cm)', d)

    def _space(self, f, chars):
        for i, a in enumerate(chars):
            for b in chars[i + 1:]:
                pa, pb = a.head_pivot.matrix_world.translation, b.head_pivot.matrix_world.translation
                if abs(pa.z - pb.z) > 0.5 or a.hf is None or b.hf is None:
                    continue
                dxy = (Vector((pa.x, pa.y)) - Vector((pb.x, pb.y))).length
                lim = (a.hf.a * a.head_pivot.matrix_world.to_scale().x + b.hf.a * b.head_pivot.matrix_world.to_scale().x) * 1.12
                if dxy < lim:
                    self.add('espaco', f, (a.root, b.root), f'{a.name} e {b.name} colados ({dxy * 100:.0f} cm entre as '
                             f'cabeças, mínimo {lim * 100:.0f})', lim - dxy)

    # ---------------------------------------------------------------- anotações
    def _expect(self, f, chars, dg, aabb):
        t = self.t(f)
        for kind, args, t0, t1 in EXPECT:
            if not (t0 <= t <= t1):
                continue
            if kind == 'olha_para':
                ch, alvo, mx = args
                tgt = alvo.matrix_world.translation if hasattr(alvo, 'matrix_world') else \
                    (alvo.root.matrix_world.translation if hasattr(alvo, 'root') else Vector(alvo))
                base = ch.root.matrix_world.translation
                want = Vector((tgt.x - base.x, tgt.y - base.y, 0))
                if want.length < 1e-4:
                    continue
                a = _ang(_fwd(ch.root.matrix_world), want.normalized())
                if a > mx:
                    self.add('olha_para', f, (ch.root,), f'{ch.name} está {a:.0f}° fora do alvo (corpo de costas/de lado)', a, 3)
            elif kind == 'contato':
                a, b, gap, nome = args
                if a in self.geo and b in self.geo and _visible(a) and _visible(b):
                    d = min(_min_dist(a, self.geo[a], b, self.geo[b]), _min_dist(b, self.geo[b], a, self.geo[a]))
                    if d > gap:
                        self.add('contato', f, (a, b), f'{nome or a.name} não encosta em {b.name} ({d * 100:.0f} cm)', d, 3)
            elif kind == 'rosto':
                self._faces(f, [args[0]], dg, force=(args[0],))
            elif kind == 'escrita':
                letras = args[0]
                k = max(0, min(len(letras) - 1, int((t - t0) / max(1e-6, t1 - t0) * len(letras))))
                tip = letras[k].matrix_world.translation
                tools = [o for o, c in self.owner.items() if o in self.geo and _visible(o)
                         and ('hand' in o.name or self.owner[o] is not None and o.parent is not None and 'hand' in o.parent.name)]
                if not tools:
                    continue
                d = min((self._closest_point(o, tip) - tip).length for o in tools)
                if d > 0.06:
                    self.add('escrita', f, (letras[k],), f'a letra nasce em {letras[k].name} mas nenhuma mão/ferramenta '
                             f'está lá (a mais perto a {d * 100:.0f} cm)', d, 3)

    def _closest_point(self, o, p):
        g = self.geo[o]
        Mi = o.matrix_world.inverted()
        hit = g.bvh.find_nearest(Mi @ p)
        return o.matrix_world @ hit[0] if hit[0] is not None else o.matrix_world.translation

    # ---------------------------------------------------------------- fim da parte
    def finish(self):
        for ch, tr in self.tracks.items():
            if len(tr) < 3:
                continue
            moving, slow, segs = [], 0, 0
            dirs = []
            for (t0, p0), (t1, p1) in zip(tr, tr[1:]):
                v = Vector((p1.x - p0.x, p1.y - p0.y))
                sp = v.length / max(1e-6, t1 - t0)
                if sp > 0.06:
                    moving.append((t0, sp))
                    dirs.append(v.normalized())
            if len(moving) < 4:
                continue
            avg = sum(s for _, s in moving) / len(moving)
            turns = sum(1 for a, b in zip(dirs, dirs[1:]) if a.dot(b) < 0.0)
            dur = moving[-1][0] - moving[0][0]
            name = ch.name
            if avg < 0.45 and dur > 1.5:
                self.issues.append(dict(kind='rumo', frame=0, t=round(moving[0][0], 2), objs=[name], sev=2, val=round(avg, 2),
                                        msg=f'{name} anda devagar demais ({avg:.2f} m/s) por {dur:.1f} s: sem intenção?'))
            if turns >= 2:
                self.issues.append(dict(kind='rumo', frame=0, t=round(moving[0][0], 2), objs=[name], sev=2, val=turns,
                                        msg=f'{name} muda de direção {turns}x: vai e volta sem rumo'))
            gr = self.ground.get(ch, [])
            roof = [g for g in gr if ROOF_PAT.search(g)]
            if gr and len(roof) > len(gr) / 2:
                self.issues.append(dict(kind='rumo', frame=0, t=round(moving[0][0], 2), objs=[name], sev=2, val=0,
                                        msg=f'{name} anda em cima de telhado ({roof[0]}): por quê? (figurante anda na rua)'))
        return self.issues


def merge(issues, gap=0.45):
    """Junta detecções seguidas do mesmo problema em intervalos [t0, t1]."""
    out = {}
    for it in sorted(issues, key=lambda i: i['t']):
        key = (it['kind'], tuple(sorted(it['objs'])))
        cur = out.get(key)
        if cur and it['t'] - cur[-1]['t1'] <= gap:
            cur[-1]['t1'] = it['t']
            if it['val'] > cur[-1]['val']:
                cur[-1].update(val=it['val'], msg=it['msg'], frame=it['frame'])
            cur[-1]['n'] += 1
        else:
            out.setdefault(key, []).append(dict(it, t0=it['t'], t1=it['t'], n=1))
    res = [x for v in out.values() for x in v]
    # peças repetidas (ink_0_1, ink_0_2... / apt_cup_0_band, apt_cup_1_band...) com o mesmo problema viram UMA linha
    grp = {}
    for it in res:
        stem = re.sub(r'[\d]+', '#', it['objs'][0])
        rest = tuple(it['objs'][1:])
        key = (it['kind'], stem, rest, it['sev'], round(it['t0']), round(it['t1']))
        grp.setdefault(key, []).append(it)
    final = []
    for items in grp.values():
        if len(items) == 1:
            final.append(items[0])
            continue
        it = dict(max(items, key=lambda i: i['val']))
        stem = re.sub(r'[\d]+', '#', it['objs'][0])
        it['msg'] = f"{stem} ({len(items)} peças): " + it['msg'].split(' ', 1)[1]
        it['objs'] = sorted({i['objs'][0] for i in items}) + list(it['objs'][1:])
        it['t0'], it['t1'] = min(i['t0'] for i in items), max(i['t1'] for i in items)
        final.append(it)
    return sorted(final, key=lambda i: (i['t0'], -i['sev']))
