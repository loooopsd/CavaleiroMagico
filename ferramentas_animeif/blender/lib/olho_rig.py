"""Olho do RIG (desde 18/11/2026): verificação espacial quadro a quadro para cenas com esqueleto (blender/lib/rig.py),
que não passam pelo Runner/olho clássico. Regra do usuário: olho e ouvido em TODO vídeo e teste, sem exceção.

Acusa, por personagem e por quadro (agrupado em intervalos):
  sev3 mao_na_cabeca   mão (ponta do osso da mão) dentro da cabeça
  sev3 joelho_tras     joelho dobrando para trás (atrás da linha quadril->tornozelo)
  sev3 pe_no_chao      pé abaixo do chão
  sev3 membro_no_corpo mão/antebraço/cotovelo dentro do tronco (elipse medida na malha do corpo)
  sev3 dentro_de       quadril/peito/cabeça/joelho/mão dentro de QUALQUER malha sólida do cenário (BVH, desde 20/11)
  sev3 pe_no_chao      (também) sola dentro do chão/sofá/cadeira de verdade, não só abaixo de z=0
  sev2 colado          dois personagens a menos de 0,35 m (quadril a quadril)
  sev3 objeto_atravessa objeto NA MÃO dentro do corpo/cabeça de alguém, inclusive do dono (na_mao, desde 22/11)
  sev3 flicker         raiz/quadril/cabeça/objeto que salta > 15 cm em 1 quadro e volta (saltos, desde 22/11)
  sev2 flutua          ponto mais baixo do corpo > 12 cm acima do chão (raio para baixo) por ≥ 0,4 s seguidos
                       (desde 25/11: Zabuza flutuando deitado depois do golpe no v05; pulo curto não conta;
                       quem voa de propósito, como o Pain, fica no relatório e o autor confere)
Uso (dentro do Blender, depois de animar): rel = olho_rig.verificar([ch1, ch2], obstaculos=[obj...], f0, f1);
olho_rig.relatorio(rel, caminho_txt) -> devolve o nº de sev3.
"""
import math
import bpy
from mathutils import Vector


def _aabb(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs))), \
        Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))


def _dentro(p, caixa, folga=0.0):
    a, b = caixa
    return all(a[i] - folga <= p[i] <= b[i] + folga for i in range(3))


def _tronco(rig):
    """Formato do tronco (elipse que varia com a altura) medido na malha do corpo, no espaço da armature em repouso:
    (zmin, zmax, (rx, ry_frente, ry_tras) embaixo, (rx, ry_frente, ry_tras) em cima)."""
    corpo = bpy.data.objects.get(rig.name[:-4] + '_body')
    if corpo is None:
        return None
    inv = rig.matrix_world.inverted() @ corpo.matrix_world
    vs = [inv @ v.co for v in corpo.data.vertices]
    zs = sorted(v.z for v in vs)
    zmin, zmax = zs[int(len(zs) * 0.02)], zs[int(len(zs) * 0.98)]

    def faixa(z):
        b = [v for v in vs if abs(v.z - z) < 0.04 and abs(v.x) < 0.45]
        return (max(abs(v.x) for v in b), -min(v.y for v in b), max(v.y for v in b)) if b else (0.2, 0.17, 0.17)
    baixo, cima = faixa(zmin + 0.03), faixa(zmax - 0.03)
    if cima[0] > baixo[0] * 1.3:      # 29/11: gola/estola (penas do Doflamingo, nuvem do Gear 5) inflava o tronco e
        cima = tuple(x * 0.87 for x in baixo)        # todo braço perto do peito virava sev3; a gola vem fundida na
        #                                              malha do corpo (anel inteiro), então o topo vira a base afinada
    return zmin, zmax, baixo, cima


def _dentro_tronco(p, T, folga):
    zmin, zmax, a, b = T
    if not (zmin - folga <= p.z <= zmax + folga):
        return False
    u = max(0.0, min(1.0, (p.z - zmin) / max(1e-6, zmax - zmin)))
    rx = a[0] + (b[0] - a[0]) * u + folga
    ry = (a[1] + (b[1] - a[1]) * u if p.y < 0 else a[2] + (b[2] - a[2]) * u) + folga
    return (p.x / rx) ** 2 + (p.y / ry) ** 2 < 1.0


def _em_quadro(sc, arm, margem=0.15):
    """Quadril ou cabeça dentro do enquadramento da câmera (com margem) e na frente dela."""
    from bpy_extras.object_utils import world_to_camera_view
    pb, W = arm.pose.bones, arm.matrix_world
    for p in (W @ pb['pelvis'].head, W @ pb['head'].tail):
        v = world_to_camera_view(sc, sc.camera, p)
        if v.z > 0 and -margem <= v.x <= 1 + margem and -margem <= v.y <= 1 + margem:
            return True
    return False


def verificar(chars, obstaculos=(), f0=None, f1=None, passo=1, chao=0.0):
    sc = bpy.context.scene
    f0 = f0 or sc.frame_start
    f1 = f1 or sc.frame_end
    solidos = []
    for o in obstaculos:
        k = (o.name, tuple(round(x, 4) for r in o.matrix_world for x in r), len(o.data.vertices))
        if k not in _CACHE:
            _CACHE[k] = _Solido(o)
        solidos.append(_CACHE[k])
    achados = []
    meus = set()                                      # malhas dos personagens: o raio do chão passa por elas
    for ch in chars:
        meus.add(ch.root)
        meus.update(ch.root.children_recursive)
    altura = {}                                       # nome -> [(f, folga)]
    for f in range(f0, f1 + 1, passo):
        sc.frame_set(f)
        quad = {}
        for ch in chars:
            arm = ch.rig
            if all(abs(s) < 1e-3 for s in ch.root.matrix_world.to_scale()):
                continue
            if solidos and sc.camera and not _em_quadro(sc, arm):     # ator estacionado fora de cena: não conta
                continue
            pb = arm.pose.bones
            W = arm.matrix_world
            cab = W @ (pb['head'].head + (pb['head'].tail - pb['head'].head) * 0.55)
            r_cab = 0.30 * W.to_scale().x
            frente = (W.to_3x3() @ pb['pelvis'].matrix.to_3x3() @ Vector((0, 0, 1))).normalized()   # Z do osso = frente
            T = _tronco(arm)
            volta = arm.data.bones['chest'].matrix_local @ pb['chest'].matrix.inverted()     # pose -> repouso do peito
            for s in ('L', 'R'):
                if T is not None:                           # braço/mão dentro do tronco (feedback 18/11: braço cruzado)
                    for parte, p_arm, raio in (('mao', pb[f'hand.{s}'].head * 0.5 + pb[f'hand.{s}'].tail * 0.5, 0.04),
                                               ('antebraco', (pb[f'forearm.{s}'].head + pb[f'forearm.{s}'].tail) / 2, 0.025),
                                               ('cotovelo', pb[f'forearm.{s}'].head, 0.025)):
                        if _dentro_tronco(volta @ p_arm, T, raio * 0.6):
                            achados.append((3, 'membro_no_corpo', ch.name, f'{parte}.{s}', f))
                            import os as _os
                            if _os.environ.get('OLHO_DIAG'):
                                _q = volta @ p_arm
                                print(f'DIAG {ch.name} {parte}.{s} f{f} p=({_q.x:.3f},{_q.y:.3f},{_q.z:.3f}) T=({T[0]:.2f},{T[1]:.2f},{tuple(round(x,2) for x in T[2])},{tuple(round(x,2) for x in T[3])}) mao=' + str(tuple(round(x, 3) for x in pb[f"hand.{s}"].tail)))
                mao = W @ pb[f'hand.{s}'].tail
                if (mao - cab).length < r_cab * 0.85:
                    achados.append((3, 'mao_na_cabeca', ch.name, s, f))
                quadril, joelho, tornozelo = W @ pb[f'thigh.{s}'].head, W @ pb[f'shin.{s}'].head, W @ pb[f'shin.{s}'].tail
                if (joelho - (quadril + tornozelo) / 2).dot(frente) < -0.012:
                    achados.append((3, 'joelho_tras', ch.name, s, f))
                if (W @ pb[f'foot.{s}'].tail).z < min(chao, ch.rig.matrix_world.translation.z) - 0.02:  # chão = raiz se ela está abaixo (ponte que afunda)
                    achados.append((3, 'pe_no_chao', ch.name, s, f))
            pts = {'quadril': W @ pb['pelvis'].head, 'peito': W @ pb['chest'].head, 'cabeca': cab}
            corpo = [('quadril', pts['quadril']), ('peito', pts['peito']), ('cabeca', cab)]
            for s in ('L', 'R'):
                corpo += [('joelho', W @ pb[f'shin.{s}'].head), ('pe', W @ pb[f'foot.{s}'].tail),
                          ('pe', W @ pb[f'foot.{s}'].head), ('mao', W @ pb[f'hand.{s}'].tail)]
            esc = W.to_scale().x
            for so in solidos:
                for parte, p in corpo:
                    if not _dentro(p, so.caixa, folga=0.15):
                        continue
                    d, nw = so.dist(p)
                    lim = dict(_PONTOS)[parte] * (esc if parte in ('quadril', 'peito', 'cabeca') else 1.0)
                    if so.fino:                                 # plano: só conta como chão (normal p/ cima) p/ o pé
                        if parte != 'pe' or nw is None or nw.z < 0.7 or d > -0.025:
                            continue
                    elif d >= lim:
                        continue
                    tipo = 'pe_no_chao' if parte == 'pe' else 'dentro_de'
                    achados.append((3, tipo, ch.name, f'{parte} em {so.nome}', f))
                    import os as _os
                    if _os.environ.get('OLHO_DIAG'):
                        print(f'DIAG {ch.name} {parte} em {so.nome} f{f} p=({p.x:.3f},{p.y:.3f},{p.z:.3f}) d={d:.3f} L=' + str(tuple(round(x, 3) for x in W @ pb['hand.L'].tail)) + ' R=' + str(tuple(round(x, 3) for x in W @ pb['hand.R'].tail)))
            quad[ch.name] = pts['quadril']
            if not ch.root.hide_render:
                baixo = min((p for _, p in corpo), key=lambda v: v.z)
                folga = _ate_o_chao(sc, baixo, meus)
                if folga is not None:
                    altura.setdefault(ch.name, []).append((f, folga))
        nomes = list(quad)
        for i in range(len(nomes)):
            for j in range(i + 1, len(nomes)):
                a, b = quad[nomes[i]], quad[nomes[j]]
                if (Vector((a.x, a.y, 0)) - Vector((b.x, b.y, 0))).length < 0.35:
                    achados.append((2, 'colado', nomes[i], nomes[j], f))
    fps = sc.render.fps / sc.render.fps_base
    for nome, serie in altura.items():
        corrida = []
        for f, folga in serie + [(None, 0.0)]:
            if folga > 0.12:
                corrida.append((f, folga))
                continue
            if len(corrida) * passo >= 0.4 * fps:
                for f_, g in corrida:
                    achados.append((2, 'flutua', nome, 'acima do chão', f_))
            corrida = []
    return achados


def _ate_o_chao(sc, p, ignorar):
    """Distância de p até a primeira superfície sólida abaixo (pula personagens e o que não sai no render)."""
    dg = bpy.context.evaluated_depsgraph_get()
    o = p + Vector((0, 0, 0.01))
    for _ in range(10):
        hit, loc, _n, _i, obj, _m = sc.ray_cast(dg, o, Vector((0, 0, -1)), distance=60.0)
        if not hit:
            return None
        if obj in ignorar or obj.hide_render or obj.name.startswith(('nevoa', 'fog', 'poeira', 'nuvem')):
            o = loc - Vector((0, 0, 0.002))
            continue
        return p.z - loc.z
    return None


def armas(pares, f0, f1, passo=1):
    """sev3 arma_atravessa: pontos da malha de uma ARMA/PROP (lâmina, bastão) dentro da cabeça ou do tronco de OUTRO
    personagem. pares = [(objeto_prop, dono_ch, [outros_ch])]. (Desde 18/11: a lâmina do Toji atravessou o rosto
    do Gojo e o olho só olhava corpos.)"""
    sc = bpy.context.scene
    achados = []
    for f in range(f0, f1 + 1, passo):
        sc.frame_set(f)
        for prop, dono, outros in pares:
            objs = [prop] + [o for o in prop.children_recursive if o.type == 'MESH']
            pts = []
            for o in objs:
                if o.type != 'MESH' or o.hide_render:
                    continue
                vs = o.data.vertices
                passo_v = max(1, len(vs) // 12)
                pts += [o.matrix_world @ vs[k].co for k in range(0, len(vs), passo_v)]
            for ch in outros:
                arm = ch.rig
                if all(abs(s_) < 1e-3 for s_ in ch.root.matrix_world.to_scale()) or ch.root.hide_render:
                    continue
                pb = arm.pose.bones
                W = arm.matrix_world
                cab = W @ (pb['head'].head + (pb['head'].tail - pb['head'].head) * 0.55)
                r_cab = 0.30 * W.to_scale().x
                T = _tronco(arm)
                volta = (W @ arm.data.bones['chest'].matrix_local @ pb['chest'].matrix.inverted()).inverted()
                for p in pts:
                    if (p - cab).length < r_cab * 0.9:
                        achados.append((3, 'arma_atravessa', prop.name, f'cabeça de {ch.name}', f))
                        break
                    if T is not None and _dentro_tronco(arm.data.bones['chest'].matrix_local @ pb['chest'].matrix.inverted() @ (W.inverted() @ p), T, 0.0):
                        achados.append((3, 'arma_atravessa', prop.name, f'corpo de {ch.name}', f))
                        break
    return achados


def na_mao(pares, f0, f1, passo=1, folga=0.0):
    """sev3 objeto_atravessa (desde 22/11, 2º 'atravessa' com objeto na mão: tigela de lámen entrou no corpo do
    Tsukasa que a carregava). O objeto segurado vira OBSTÁCULO para TODOS, inclusive o DONO:
      - pontos da malha do objeto dentro do tronco/cabeça de qualquer personagem (o dono incluído);
      - quadril/peito/cabeça de qualquer personagem dentro da malha do objeto (BVH no quadro).
    pares = [(objeto, dono_ch, [todos_os_ch])]. A mão que segura pode encostar (não conta)."""
    sc = bpy.context.scene
    achados = []
    for f in range(f0, f1 + 1, passo):
        sc.frame_set(f)
        for prop, dono, todos in pares:
            objs = [o for o in [prop] + list(prop.children_recursive) if o.type == 'MESH' and not o.hide_render
                    and o.data.vertices]
            if not objs or all(abs(s_) < 1e-3 for s_ in prop.matrix_world.to_scale()):
                continue
            pts = []
            for o in objs:
                vs = o.data.vertices
                pv = max(1, len(vs) // 24)
                pts += [o.matrix_world @ vs[k].co for k in range(0, len(vs), pv)]
            for ch in todos:
                arm = ch.rig
                if all(abs(s_) < 1e-3 for s_ in ch.root.matrix_world.to_scale()) or ch.root.hide_render:
                    continue
                pb, W = arm.pose.bones, arm.matrix_world
                cab = W @ (pb['head'].head + (pb['head'].tail - pb['head'].head) * 0.55)
                r_cab = 0.30 * W.to_scale().x
                T = _tronco(arm)
                volta = arm.data.bones['chest'].matrix_local @ pb['chest'].matrix.inverted()
                Wi = W.inverted()
                quem = 'dono ' + ch.name if ch is dono else ch.name
                for p in pts:
                    if (p - cab).length < r_cab * 0.9:
                        achados.append((3, 'objeto_atravessa', prop.name, f'cabeça de {quem}', f))
                        break
                    if T is not None and _dentro_tronco(volta @ (Wi @ p), T, folga):
                        achados.append((3, 'objeto_atravessa', prop.name, f'corpo de {quem}', f))
                        break
                for o in objs:                               # corpo dentro do objeto (objeto grande: placa, caixa)
                    if min(o.dimensions) < 0.02:
                        continue
                    so = _Solido(o)
                    for parte, p in (('quadril', W @ pb['pelvis'].head), ('peito', W @ pb['chest'].head), ('cabeca', cab)):
                        if _dentro(p, so.caixa) and so.dist(p)[0] < 0:
                            achados.append((3, 'objeto_atravessa', prop.name, f'{parte} de {quem} dentro', f))
    return achados


def saltos(chars, objs=(), f0=1, f1=None, lim=0.15, volta=6, quadros=None):
    """sev3 flicker (desde 22/11, ponte do v04: Senku e Tsukasa trocavam de posição por 1 quadro e voltavam).
    Raiz, quadril e cabeça de cada personagem e a posição de cada objeto animado: salto > lim (m) entre DOIS quadros
    seguidos que VOLTA para perto de onde estava (< lim/2) em até `volta` quadros = reprova. Teleporte de verdade
    (sai de cena e não volta logo) não conta. Objeto/ator de escala ~0 (escondido) é ignorado no quadro.
    quadros = conjunto opcional de quadros que valem (janela da parte)."""
    import os
    lim = float(os.environ.get('FLICKER_LIM', lim))        # diagnóstico: FLICKER_LIM=0.06 acha saltos menores
    sc = bpy.context.scene
    f1 = f1 or sc.frame_end
    trilhas = {}

    def guarda(chave, f, p):
        trilhas.setdefault(chave, {})[f] = p
    for f in range(f0, f1 + 1):
        if quadros is not None and f not in quadros:
            continue
        sc.frame_set(f)
        for ch in chars:
            arm = ch.rig
            if all(abs(s_) < 1e-3 for s_ in ch.root.matrix_world.to_scale()):
                continue
            pb, W = arm.pose.bones, arm.matrix_world
            guarda((ch.name, 'raiz'), f, ch.root.matrix_world.translation.copy())
            guarda((ch.name, 'quadril'), f, W @ pb['pelvis'].head)
            guarda((ch.name, 'cabeca'), f, W @ pb['head'].tail)
        for o in objs:
            if o.hide_render or all(abs(s_) < 1e-3 for s_ in o.matrix_world.to_scale()):
                continue
            guarda((o.name, 'objeto'), f, o.matrix_world.translation.copy())
    achados = []
    for (nome, parte), tr in trilhas.items():
        fs = sorted(tr)
        lim_ = min(lim, 0.08) if parte in ('cabeca', 'quadril') else lim   # 22/11: o flicker visto tinha ~10 cm
        for i in range(len(fs) - 1):
            fa, fb = fs[i], fs[i + 1]
            if fb != fa + 1 or (tr[fb] - tr[fa]).length <= lim_:
                continue
            for fc in range(fb + 1, fb + volta + 1):
                if fc in tr and (tr[fc] - tr[fa]).length < lim_ * 0.5:
                    for fx in range(fb, fc):
                        achados.append((3, 'flicker', nome, f'{parte} salta {(tr[fb] - tr[fa]).length * 100:.0f} cm', fx))
                    break
    return achados


def objetos_animados():
    """Objetos de cena animados (props carregados, efeitos que andam), fora malha de personagem e câmera."""
    out = []
    for o in bpy.data.objects:
        if o.type not in ('MESH', 'EMPTY', 'CURVE', 'FONT') or _de_personagem(o) or o.hide_render:
            continue
        if o.animation_data and o.animation_data.action:
            out.append(o)
    return out


def relatorio(achados, caminho=None, fps=30):
    """Agrupa quadros seguidos do mesmo problema em intervalos (m:ss) e grava/imprime. Devolve o nº de sev3."""
    grupos = {}
    for sev, tipo, a, b, f in achados:
        grupos.setdefault((sev, tipo, a, b), []).append(f)
    linhas = []
    for (sev, tipo, a, b), fs in sorted(grupos.items(), key=lambda kv: (-kv[0][0], kv[1][0])):
        fs.sort()
        ini = ant = fs[0]
        for f in fs[1:] + [None]:
            if f is not None and f - ant <= 3:          # 23/11: câmera mede a cada 3 quadros
                ant = f
                continue
            t0, t1 = (ini - 1) / fps, (ant - 1) / fps
            linhas.append(f'sev{sev} {tipo:14s} {a} {b}  {int(t0 // 60)}:{t0 % 60:05.2f}–{int(t1 // 60)}:{t1 % 60:05.2f}')
            if f is not None:
                ini = ant = f
    txt = '\n'.join(linhas) if linhas else 'olho_rig: nada encontrado'
    print('[olho_rig]\n' + txt)
    if caminho:
        open(caminho, 'w', encoding='utf-8').write(txt + '\n')
    return sum(1 for s, *_ in achados if s == 3)


class _Ch:
    def __init__(self, rig):
        self.rig = rig
        self.name = rig.name[:-4]
        self.root = rig.parent or rig


def personagens_da_cena():
    """Todos os personagens com rig de um .blend salvo (objetos <nome>_RIG)."""
    return [_Ch(o) for o in bpy.data.objects if o.type == 'ARMATURE' and o.name.endswith('_RIG')]


def _de_personagem(o):
    p = o
    while p is not None:
        if p.type == 'ARMATURE' or p.name.endswith('_RIG'):
            return True
        p = p.parent
    return False


def _animado(o):
    p = o
    while p is not None:
        if p.animation_data and p.animation_data.action:
            return True
        p = p.parent
    return False


def obstaculos_padrao():
    """TODO o cenário sólido da cena (20/11, v03 v1: cadeira, sofá, pedra, parede e caixa de correio atravessados não
    eram medidos porque só valiam nomes coluna_/parede_/banco_...). Fica de fora: malha de personagem (filha de rig),
    efeito (fumaça, chuva, brilho, emissão pura), escondido no render, objeto animado (prop carregado) e casca gigante
    (céu/domo/sala inteira: as 3 medidas > 25 m)."""
    from .olho import FX_PAT, DECAL_PAT, _visible       # sem _is_fx_material: o cenário do canal é todo emissão chapada
    out = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.data.polygons or not _visible(o) or _de_personagem(o) or _animado(o):
            continue
        if FX_PAT.search(o.name) or DECAL_PAT.search(o.name):
            continue
        if min(o.dimensions) > 25.0:
            continue
        out.append(o)
    return out


class _Solido:
    """Obstáculo com BVH no espaço local; dist() = distância COM SINAL (negativa = ponto dentro/atrás da superfície)."""
    def __init__(self, o):
        from mathutils.bvhtree import BVHTree
        me = o.data
        self.nome = o.name
        self.M = o.matrix_world.copy()
        self.Mi = self.M.inverted()
        self.N = self.Mi.transposed().to_3x3()
        self.bvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
        self.caixa = _aabb(o)
        d = o.dimensions
        self.fino = min(d) < 0.02                              # plano (chão de 1 face, cartaz, fundo)

    def dist(self, p):
        loc, nor, _, _ = self.bvh.find_nearest(self.Mi @ p)
        if loc is None:
            return 9.0, None
        lw = self.M @ loc
        nw = (self.N @ nor).normalized()
        d = (p - lw).length
        return (d if (p - lw).dot(nw) >= 0 else -d), nw


_CACHE = {}

# ponto do corpo -> quanto pode encostar (m). Negativo = tolera entrar até isso (sola/mão encostam na superfície).
_PONTOS = (('quadril', 0.03), ('peito', 0.06), ('cabeca', 0.08), ('joelho', 0.0), ('pe', -0.025), ('mao', -0.03))


# ================================================================== CÂMERA (23/11, feedback do v04 completo: −11 só de nuca)
# Antes o olho só media os personagens; câmera dentro de casa, parede na frente do rosto, nuca e personagem surgindo do
# nada só apareciam depois do render 100% (3 re-renders da sec05). Agora roda no olho, sem render:
#   sev3 camera_dentro   câmera dentro de malha sólida do cenário (parede, casa, pedra)
#   sev3 camera_no_corpo câmera dentro do corpo de um personagem (quadro preto; 03/12)
#   sev3 rosto_tapado    cenário entre a câmera e o rosto do personagem PRINCIPAL do plano (o mais perto do centro)
#   sev3 so_nuca         nenhum personagem do quadro mostra o rosto (todos de costas para a câmera)
#   sev3 surge_do_nada   personagem que salta > 1 m dentro do quadro no meio do plano (sem corte)
#   sev2 nuca            personagem principal de costas (> 110° da câmera) e perto (< 3,5 m)
#   sev2 tapa_outro      outro personagem entre a câmera e o rosto do principal
#   sev2 colada          câmera a < 0,9 m do rosto de alguém em quadro
def _cabeca_w(arm):
    pb = arm.pose.bones['head']
    return arm.matrix_world @ pb.head.lerp(pb.tail, 0.5)


def _frente_w(arm):
    """Para onde o rosto aponta: -Y local do osso da cabeça no mundo (rig do canal olha para -Y), achatado em XY."""
    pb = arm.pose.bones['head']
    m = (arm.matrix_world @ pb.matrix).to_3x3()
    v = m @ Vector((0, 0, 1))                               # eixo Z do osso = para a frente no rig do canal
    v2 = (arm.matrix_world.to_3x3() @ Vector((0, -1, 0)))   # fallback: frente do corpo
    v = v if abs(v.z) < 0.9 else v2
    v.z = 0
    return v.normalized() if v.length > 1e-4 else Vector((0, -1, 0))


def _dono(o):
    p = o
    while p is not None:
        if p.type == 'ARMATURE':
            return p
        p = p.parent
    return None


def _raio(sc, dg, a, b):
    """Primeiro objeto VISÍVEL NO RENDER entre a e b (pula escondidos e efeitos). Devolve o objeto ou None."""
    from .olho import FX_PAT, DECAL_PAT
    d = b - a
    L = d.length
    if L < 1e-4:
        return None
    d.normalize()
    o, feito = a.copy(), 0.0
    for _ in range(8):
        hit, loc, _n, _i, ob, _m = sc.ray_cast(dg, o, d, distance=L - feito - 0.05)
        if not hit:
            return None
        ob = getattr(ob, 'original', ob)
        if ob.hide_render or FX_PAT.search(ob.name) or DECAL_PAT.search(ob.name) or min(ob.dimensions) > 25.0:
            feito += (loc - o).length + 0.01
            o = loc + d * 0.01
            continue
        return ob
    return None


def camera(chars, solidos, f0, f1, passo=3, cortes=(), quadros=None):
    """Checagens da câmera (ver bloco acima). chars = _Ch; solidos = obstaculos_padrao(); cortes = quadros onde começa
    um plano (o salto de personagem num corte é normal). Devolve achados no formato do relatorio()."""
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    sol = []
    for o in solidos:
        k = ('sol', o.name)
        if k not in _CACHE:
            try:
                _CACHE[k] = _Solido(o)
            except Exception:  # noqa: BLE001
                _CACHE[k] = None
        if _CACHE[k] is not None and not _CACHE[k].fino:
            sol.append(_CACHE[k])
    cortes = set(cortes)
    achados, ant = [], {}
    fr = [f for f in range(f0, f1 + 1, passo) if quadros is None or f in quadros]
    for f in fr:
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        cam = sc.camera
        c = cam.matrix_world.translation.copy()
        for s in sol:                                       # câmera dentro de parede/casa
            if _dentro(c, s.caixa, 0.0):
                dd, _ = s.dist(c)
                if dd < -0.02:
                    achados.append((3, 'camera_dentro', s.nome, '', f))
                    break
        vis = []
        for ch in chars:
            arm = ch.rig
            if 'head' not in arm.pose.bones:
                continue
            h = _cabeca_w(arm)
            # 03/12 (v07 corrida): câmera DENTRO do corpo de um personagem = quadro preto (pisca). Segmento pé->cabeça.
            pe = arm.matrix_world.translation.copy()
            seg = h - pe
            u = max(0.0, min(1.0, (c - pe).dot(seg) / max(seg.length_squared, 1e-6)))
            if (c - (pe + seg * u)).length < 0.3:       # 0,42 acusou a Nezuko sentada (falso)
                achados.append((3, 'camera_no_corpo', ch.name, '', f))
            v = world_to_camera_view(sc, cam, h)
            dentro = v.z > 0 and -0.02 <= v.x <= 1.02 and -0.02 <= v.y <= 1.02
            raiz = arm.matrix_world.translation.copy()
            corte = any(f - passo < k <= f for k in cortes)
            if ch.name in ant and dentro and not corte and (raiz - ant[ch.name]).length > 1.0:
                achados.append((3, 'surge_do_nada', ch.name, '', f))
            ant[ch.name] = raiz
            dist = (h - c).length
            if not dentro or dist > 30.0:                   # guardado longe (V4.LONGE) não está no plano
                continue
            deitado = (arm.matrix_world.to_3x3() @ Vector((0, 0, 1))).z < 0.7
            if dist < 0.9:
                achados.append((2, 'colada', ch.name, '', f))
            olhar = (c - h)
            olhar.z = 0
            ang = math.degrees(_frente_w(arm).angle(olhar.normalized())) if olhar.length > 1e-3 else 0.0
            vis.append((abs(v.x - 0.5) + abs(v.y - 0.5) * 0.5 + dist * 0.05, ch, h, dist, 0.0 if deitado else ang))
        if not vis:
            continue
        vis.sort(key=lambda x: x[0])
        if all(a > 110 for *_, a in vis):
            achados.append((3, 'so_nuca', ','.join(x[1].name for x in vis), '', f))
        for _, chx, _, dx, ax in vis[1:]:                   # 03/12 (colina v07): nuca GRANDE em primeiro plano tapando
            if ax > 110 and dx < 1.8:                         # metade da tela, mesmo não sendo o principal
                achados.append((2, 'nuca_grande', chx.name, '', f))
        _, ch, h, dist, ang = vis[0]
        if ang > 110 and dist < 3.5 and len(vis) > 0 and not all(a > 110 for *_, a in vis):
            achados.append((2, 'nuca', ch.name, '', f))
        ob = _raio(sc, dg, c, h)
        if ob is not None:
            dono = _dono(ob)
            if dono is None:
                achados.append((3, 'rosto_tapado', ch.name, ob.name, f))
            elif dono != ch.rig:
                achados.append((2, 'tapa_outro', ch.name, dono.name[:-4], f))
    return achados
