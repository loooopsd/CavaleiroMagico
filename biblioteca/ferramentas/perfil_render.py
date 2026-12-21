# perfil_render.py — mede quanto cada recurso pesa no render (1080x1920, luz_real dia v2), desligando um por vez.
#   blender -b <cidade.blend> --python perfil_render.py -- <saida.json> <cam1> [<cam2> ...]
# Para cada camera: aquece (compila shaders), mede a base 2x, depois cada variante 1x (tempo de parede do render).
import bpy, sys, os, json, time, importlib
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import luz_real as LR
import fonte_rochosa as FR

args = sys.argv[sys.argv.index('--') + 1:]
SAIDA, CAMS = args[0], args[1:]
sc = bpy.context.scene; ee = sc.eevee
REL = {'praca': 55, 'prado': 45, 'rua': 50, 'fonte': 55, 'ponte': 50}


def render(tag):
    sc.render.filepath = os.path.join(os.path.dirname(SAIDA), 'perfil', tag + '.png')
    t = time.time(); bpy.ops.render.render(write_still=True); return round(time.time() - t, 2)


ESTADO = []   # objetos que a variante escondeu: so eles voltam (nao liga o que ja estava desligado, ex. VOL_REAL)


def esconder(pred):
    for o in bpy.data.objects:
        if pred(o) and not o.hide_render: o.hide_render = True; ESTADO.append(o)


def voltar():
    for o in ESTADO: o.hide_render = False
    ESTADO.clear()


VARIANTES = [   # nome: (liga, desliga)
    ('amostras_32', lambda: setattr(ee, 'taa_render_samples', 32), lambda: setattr(ee, 'taa_render_samples', 64)),
    ('amostras_16', lambda: setattr(ee, 'taa_render_samples', 16), lambda: setattr(ee, 'taa_render_samples', 64)),
    ('sem_raytracing', lambda: setattr(ee, 'use_raytracing', False), lambda: setattr(ee, 'use_raytracing', True)),
    ('sem_gi_rapido', lambda: setattr(ee, 'use_fast_gi', False), lambda: setattr(ee, 'use_fast_gi', True)),
    ('sombra_1raio_6passos', lambda: (setattr(ee, 'shadow_ray_count', 1), setattr(ee, 'shadow_step_count', 6)),
     lambda: (setattr(ee, 'shadow_ray_count', 2), setattr(ee, 'shadow_step_count', 10))),
    ('sem_pos_processo', lambda: setattr(sc.render, 'use_compositing', False), lambda: setattr(sc.render, 'use_compositing', True)),
    ('sem_grama3d', lambda: esconder(lambda o: o.name.startswith('GRAMA_')), voltar),
    ('sem_arvores', lambda: esconder(lambda o: any(c.name == 'CIDADE_natureza' for c in o.users_collection)), voltar),
    ('sem_agua_simulada', lambda: esconder(lambda o: o.name == 'FR_dominio'), voltar),
    ('so_sem_espuma_respingos', lambda: [setattr(ps.settings, 'render_type', 'NONE') for ps in bpy.data.objects['FR_dominio'].particle_systems],
     lambda: [setattr(ps.settings, 'render_type', 'NONE' if 'liquid' in (ps.settings.name + ps.name).lower() else 'OBJECT') for ps in bpy.data.objects['FR_dominio'].particle_systems]),
    ('sem_floreiras_vasos', lambda: esconder(lambda o: o.name.endswith('_flores')), voltar),
    ('resolucao_75pct', lambda: setattr(sc.render, 'resolution_percentage', 75), lambda: setattr(sc.render, 'resolution_percentage', 100)),
    ('COM_neblina_volumetrica', lambda: (setattr(bpy.data.objects['VOL_REAL'], 'hide_render', False)), lambda: setattr(bpy.data.objects['VOL_REAL'], 'hide_render', True)),
]

FR.ligar_cache()
res = {}
for cam in CAMS:
    LR.vista.__globals__['DIR_PREV'] = os.path.join(os.path.dirname(SAIDA), 'perfil')
    c = bpy.data.objects['CAM_' + cam]; sc.camera = c
    bpy.data.objects['VOL_REAL'].hide_render = True   # de dia a neblina volumetrica fica desligada (vista(vol=0))
    for ob in bpy.data.objects:
        if ob.name.startswith('GRAMA_') and 'camera' in ob: ob.hide_render = ob['camera'] != c.name
    LR.apontar_sol(c, REL.get(cam, 50)); LR.comp('dia', None, None)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
    ee.taa_render_samples = 64; sc.frame_set(150)
    aq = render(f'{cam}_aquece'); b1 = render(f'{cam}_base'); b2 = render(f'{cam}_base2'); base = round((b1 + b2) / 2, 2)
    r = {'primeiro_render_com_shaders': aq, 'base_64_amostras': base}
    for nome, liga, desliga in VARIANTES:
        for ob in bpy.data.objects:
            if ob.name.startswith('GRAMA_') and 'camera' in ob: ob.hide_render = ob['camera'] != c.name
        liga(); t = render(f'{cam}_{nome}'); desliga()
        r[nome] = {'s': t, 'economia_pct': round(100 * (base - t) / base, 1)}
        print(cam, nome, t, flush=True)
    res[cam] = r
    json.dump(res, open(SAIDA, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('FIM', SAIDA)
