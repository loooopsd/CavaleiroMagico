# qa_cidade.py — QA estrutural da cidade medieval (roda em segundo plano, nao altera o .blend).
#   blender -b <arquivo.blend> --python qa_cidade.py -- <pasta_saida> [tiles]
# Gera <pasta_saida>\qa_relatorio.json e, com 'tiles', vistas de cima (ortograficas) em <pasta_saida>\tiles\*.png
# Checa (regras do usuario, 2026-12-13):
#   1. rua sem saida: toda ponta de rua liga em outra rua, na praca, no portao ou no castelo
#   2. prop comum (barril, vaso, caixote, carrinho, banco, feno) na pista de rua/estrada
#   3. prop comum solto: longe de parede de casa (> 0.8 m) e de ancora (barraca, poco, carroca, mastro, fonte)
#   4. props sobrepostos entre si; prop dentro de casa
#   5. casa invadindo a pista de rua
#   6. objeto flutuando ou enterrado (instancia longe do terreno)
import bpy, sys, os, json, math
from mathutils import Vector
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import build_cidade as BC

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = args[0] if args else os.path.join(BC.DIR, 'qa')
TILES = 'tiles' in args
os.makedirs(OUT, exist_ok=True)
L = json.load(open(os.path.join(BC.DIR, 'layout.json'), encoding='utf-8'))
predios = L['predios']
ANCORAS = ('barraca_verm', 'barraca_azul', 'poco', 'carroca_feno', 'fonte', 'fonte_rochosa', 'mastro', 'bigorna', 'cocho')
rel = {'rua_sem_saida': [], 'prop_na_rua': [], 'prop_solto': [], 'props_sobrepostos': [], 'prop_dentro_de_casa': [],
       'casa_na_rua': [], 'flutuando_ou_enterrado': []}

# 1 ruas sem saida
port = Vector((0.0, 12.0 - 95.0))
for nm, (pts, lg) in BC.RUAS.items():
    for idx in (0, -1):
        p = Vector(pts[idx])
        ok = (p - BC.PRACA).length < BC.R_PRACA + 1 or (p - port).length < 10 or (p - BC.CASTELO).length < 30
        ok = ok or any(BC.poly_dist(p, op) < ol / 2 + 1.0 for on, (op, ol) in BC.RUAS.items() if on != nm)
        if not ok: rel['rua_sem_saida'].append({'rua': nm, 'ponta': 'inicio' if idx == 0 else 'fim', 'xy': [round(p.x, 1), round(p.y, 1)]})

# instancias reais da cena (o que vai para o render)
inst = []
for c in ('CIDADE_props', 'CIDADE_natureza', 'CIDADE_casas', 'CIDADE_muralha'):
    col = bpy.data.collections.get(c)
    if not col: continue
    for o in col.objects:
        if o.instance_type == 'COLLECTION' and o.instance_collection:
            inst.append((o.name, o.instance_collection.name[4:], Vector(o.location), o.scale[0]))
ancoras = [(k, Vector(loc[:2]), 0.0) for (_, k, loc, _) in inst if k in ANCORAS] + \
          [(p_['kit'], Vector((p_['x'], p_['y'])), p_.get('r', 0.0)) for p_ in L['props'] if p_['kit'] in ANCORAS]
comuns = [(n, k, loc, s) for (n, k, loc, s) in inst if k in BC.PROPS_COMUNS]
for (n, k, loc, s) in comuns:
    r = BC.raio_kit(k) * s; p = loc.to_2d()
    if BC.na_rua(p, r * 0.85): rel['prop_na_rua'].append({'obj': n, 'kit': k, 'xy': [round(p.x, 1), round(p.y, 1)]})
    dp = BC.dist_predio(p, predios)
    if dp == 0.0: rel['prop_dentro_de_casa'].append({'obj': n, 'kit': k, 'xy': [round(p.x, 1), round(p.y, 1)]})
    da = min([(p - a).length - ra for _, a, ra in ancoras] or [99])
    fora = (p - BC.C).length > BC.R_MUR + 4
    if not fora and dp > r + 0.8 and da > r + 2.6:
        rel['prop_solto'].append({'obj': n, 'kit': k, 'xy': [round(p.x, 1), round(p.y, 1)], 'dist_parede': round(dp, 2), 'dist_ancora': round(da, 2)})
for i in range(len(comuns)):
    for j in range(i + 1, len(comuns)):
        a, b = comuns[i], comuns[j]
        d = (a[2].to_2d() - b[2].to_2d()).length; ra, rb = BC.raio_kit(a[1]) * a[3], BC.raio_kit(b[1]) * b[3]
        if d < 0.7 * (ra + rb): rel['props_sobrepostos'].append({'a': a[0], 'b': b[0], 'dist': round(d, 2)})

# 5 casa na pista
for b_ in predios:
    if b_['kit'] in ('castelo',): continue
    cs, sn = math.cos(b_['yaw']), math.sin(b_['yaw'])
    for u in (-0.5, 0, 0.5):
        for v in (-0.5, 0, 0.5):
            x = b_['x'] + u * b_['w'] * cs - v * b_['d'] * sn; y = b_['y'] + u * b_['w'] * sn + v * b_['d'] * cs
            if BC.na_rua((x, y), -0.3):
                rel['casa_na_rua'].append({'kit': b_['kit'], 'xy': [b_['x'], b_['y']]}); break
        else: continue
        break

# 6 flutuando/enterrado: z da instancia x altura do terreno
for (n, k, loc, s) in inst:
    if k.startswith(('nuvem', 'muralha', 'torre', 'portao', 'castelo', 'ponte')): continue
    h = BC.H(loc.x, loc.y)
    if loc.z - h > 0.35 or h - loc.z > 1.2:
        rel['flutuando_ou_enterrado'].append({'obj': n, 'kit': k, 'xy': [round(loc.x, 1), round(loc.y, 1)], 'z': round(loc.z, 2), 'terreno': round(h, 2)})

rel['resumo'] = {k: len(v) for k, v in rel.items() if isinstance(v, list)}
json.dump(rel, open(os.path.join(OUT, 'qa_relatorio.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('QA', rel['resumo'])

# vistas de cima (ortograficas) para o olho humano/agente: 9 x 4 tiles de 50 m cobrindo a muralha + o prado
if TILES:
    sc = bpy.context.scene; os.makedirs(os.path.join(OUT, 'tiles'), exist_ok=True)
    cd = bpy.data.cameras.new('QA_CAM'); cd.type = 'ORTHO'; cd.ortho_scale = 50.0; cd.clip_end = 2000
    cam = bpy.data.objects.new('QA_CAM', cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.rotation_euler = (0, 0, 0)
    sc.render.resolution_x = sc.render.resolution_y = 1024; sc.render.resolution_percentage = 100
    sc.eevee.taa_render_samples = 8; sc.render.image_settings.file_format = 'JPEG'
    try: sc.render.use_compositing = False
    except Exception: pass
    for ob in bpy.data.objects:
        if ob.name.startswith('GRAMA_') or ob.name == 'VOL_REAL': ob.hide_render = True
    centros = [(x, y) for y in range(-75, 106, 50) for x in range(-100, 101, 50)] + [(0, -125), (0, -175)]
    for (x, y) in centros:
        cam.location = (x, y, 120)
        sc.render.filepath = os.path.join(OUT, 'tiles', f'tile_x{x:+04d}_y{y:+04d}.jpg')
        bpy.ops.render.render(write_still=True)
    print('tiles', len(centros))
