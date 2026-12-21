# ph_plantas.py — plantas de vaso e de floreira com modelos Poly Haven (CC0), no lugar das bolinhas geometricas.
#   flores_janela()          colecao KIT_FLOR_JANELA (periwinkle + celandine, ~0.25-0.32 m) usada pelas floreiras
#   floreiras(col, ob)       no kit da casa: um objeto de pontos (ob['floreiras']) com GN que instancia as plantas
#   k_vasos()                KIT_vasos = 3 vasos de barro escaneados (planter_pot_clay) com planta de verdade dentro
# Materiais: viram toon pela mesma regra do ph_veg (foto realcada) e depois PBR pelo luz_real.converter_materiais().
import bpy, os, glob, math, random, importlib, sys
from mathutils import Vector, Matrix
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import kit_cidade as K
import ph_veg

BASE = r'D:\medieval\biblioteca\modelos\polyhaven'
# (asset, objeto, altura final m)
JANELA = [('periwinkle_plant', 'periwinkle_plant_01_LOD3', 0.40), ('periwinkle_plant', 'periwinkle_plant_02_LOD3', 0.38),
          ('periwinkle_plant', 'periwinkle_plant_03_LOD3', 0.34), ('celandine_01', 'celandine_01_a_LOD1', 0.30),
          ('celandine_01', 'celandine_01_c_LOD1', 0.30), ('celandine_01', 'celandine_01_b_LOD1', 0.26)]
VASO = ('planter_pot_clay', 'planter_pot_clay')
VASO_PLANTAS = [('periwinkle_plant', 'periwinkle_plant_01_LOD2'), ('periwinkle_plant', 'periwinkle_plant_02_LOD2'), ('celandine_01', 'celandine_01_b_LOD1')]


def malha(asset, nome_obj, alt=None, base_centro=True, realce=None):
    """carrega um objeto do blend do Poly Haven e devolve uma malha normalizada (pe no z=0, centro do pe na origem,
    altura alt). Cache em PHP_<nome_obj>."""
    chave = 'PHP_' + nome_obj + (f'_h{int(round(alt * 100))}' if alt else '')
    me = bpy.data.meshes.get(chave)
    if me: return me
    f = glob.glob(os.path.join(BASE, asset, '*.blend'))[0]
    with bpy.data.libraries.load(f, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n == nome_obj]
    o = dst.objects[0]; me = o.data.copy(); me.transform(o.matrix_world)
    for c in list(o.children_recursive): bpy.data.objects.remove(c)
    bpy.data.objects.remove(o)
    vs = [v.co for v in me.vertices]; zmin = min(v.z for v in vs); zmax = max(v.z for v in vs)
    base = [v for v in vs if v.z < zmin + 0.2 * (zmax - zmin)] or vs
    cx = sum(v.x for v in base) / len(base); cy = sum(v.y for v in base) / len(base)
    s = (alt / max(zmax - zmin, 1e-4)) if alt else 1.0
    me.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-cx, -cy, -zmin)))
    for i, mt in enumerate(me.materials): me.materials[i] = ph_veg._toon_de(mt, realce or {})
    me.name = chave; me.use_fake_user = True
    return me


def flores_janela():
    c = bpy.data.collections.get('KIT_FLOR_JANELA')
    if c and len(c.objects) == len(JANELA): return c
    if not c: c = bpy.data.collections.new('KIT_FLOR_JANELA'); K.kit_root().children.link(c)
    for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
    for asset, nm, alt in JANELA:
        o = bpy.data.objects.new('FJ_' + nm, malha(asset, nm, alt)); c.objects.link(o)
    return c


def _gn_floreira():
    ng = bpy.data.node_groups.get('gn_floreira')
    if ng: return ng
    ng = bpy.data.node_groups.new('gn_floreira', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n, l = ng.nodes, ng.links
    gi = n.new('NodeGroupInput'); go = n.new('NodeGroupOutput')
    m2p = n.new('GeometryNodeMeshToPoints'); l.new(gi.outputs[0], m2p.inputs['Mesh'])
    ci = n.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = flores_janela()
    ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    iop = n.new('GeometryNodeInstanceOnPoints'); iop.inputs['Pick Instance'].default_value = True
    l.new(m2p.outputs[0], iop.inputs['Points']); l.new(ci.outputs[0], iop.inputs['Instance'])
    ri = n.new('FunctionNodeRandomValue'); ri.data_type = 'INT'
    ri.inputs['Min'].default_value = 0; ri.inputs['Max'].default_value = len(JANELA) - 1
    l.new([o for o in ri.outputs if o.type == 'INT'][0], iop.inputs['Instance Index'])
    rr = n.new('FunctionNodeRandomValue'); rr.data_type = 'FLOAT_VECTOR'
    rr.inputs['Min'].default_value = (-0.12, -0.12, 0); rr.inputs['Max'].default_value = (0.12, 0.12, 6.283)
    rr.inputs['Seed'].default_value = 3; l.new(rr.outputs[0], iop.inputs['Rotation'])
    rs = n.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'
    fl = [x for x in rs.inputs if x.type == 'VALUE' and x.name in ('Min', 'Max')]; fl[0].default_value = 1.0; fl[1].default_value = 1.45
    rs.inputs['Seed'].default_value = 5
    l.new([o for o in rs.outputs if o.type == 'VALUE'][0], iop.inputs['Scale'])
    l.new(iop.outputs[0], go.inputs[0])
    return ng


def floreiras(col, ob):
    """pontos das floreiras (ob['floreiras'] = x,y,z,...) viram plantas Poly Haven instanciadas na colecao do kit."""
    pts = list(ob.get('floreiras', []))
    if not pts: return None
    nome = ob.name + '_flores'
    me = bpy.data.meshes.get(nome)
    if me: bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(nome); me.from_pydata([tuple(pts[i:i + 3]) for i in range(0, len(pts), 3)], [], [])
    o = bpy.data.objects.new(nome, me); col.objects.link(o)
    md = o.modifiers.new('floreira', 'NODES'); md.node_group = _gn_floreira()
    return o


def k_vasos():
    """3 vasos de barro escaneados de tamanhos diferentes, cada um CHEIO: 3 plantas Poly Haven com flor (periwinkle
    violeta + celandine amarela) cobrindo a boca do vaso e caindo um pouco pela borda."""
    rnd = random.Random(4); pot = malha(*VASO, alt=None, realce={'sat': 0.8, 'val': 1.1})
    tufos = [('periwinkle_plant', 'periwinkle_plant_02_LOD3'), ('periwinkle_plant', 'periwinkle_plant_03_LOD3'),
             ('celandine_01', 'celandine_01_b_LOD1'), ('celandine_01', 'celandine_01_a_LOD1'), ('periwinkle_plant', 'periwinkle_plant_04_LOD3')]
    objs = []
    for i, ((x, y), esc) in enumerate((((0, 0), 1.75), ((0.5, 0.16), 1.35), ((0.24, 0.47), 1.15))):
        o = bpy.data.objects.new(f'KIT_vasos_pot{i}', pot); o.location = (x, y, 0); o.scale = (esc,) * 3; o.rotation_euler.z = rnd.uniform(0, 6.28)
        objs.append(o)
        boca = 0.12 * esc; topo = 0.2 * esc
        for j in range(3):
            a_, nm = tufos[(i * 2 + j) % len(tufos)]; pm = malha(a_, nm, alt=None)
            wp = max(max(abs(v.co.x), abs(v.co.y)) for v in pm.vertices); hp = max(v.co.z for v in pm.vertices)
            s = min(boca * 1.25 / max(wp, 1e-4), 0.34 * esc / max(hp, 1e-4))
            ang = 2 * math.pi * j / 3 + rnd.uniform(-0.4, 0.4); rr = boca * 0.45
            p = bpy.data.objects.new(f'KIT_vasos_planta{i}_{j}', pm)
            p.location = (x + rr * math.cos(ang), y + rr * math.sin(ang), topo - 0.03 * esc); p.scale = (s,) * 3
            p.rotation_euler = (rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25), rnd.uniform(0, 6.28)); objs.append(p)
    me = bpy.data.meshes.get('KIT_vasos_base') or bpy.data.meshes.new('KIT_vasos_base')
    base = bpy.data.objects.new('KIT_vasos', me); bpy.context.scene.collection.objects.link(base)
    base['pegada'] = (0.95, 0.85); base['raio'] = 0.5
    col = K.para_colecao(base, 'vasos'); base.data = me
    for o in objs: col.objects.link(o)
    return base
