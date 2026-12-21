# render_final_cidade.py — vistas finais da cidade em 100 % (1080x1920, 64 amostras, luz_real dia v2, fonte com agua assada).
#   blender -b cidade_medieval_luz.blend --python render_final_cidade.py -- <pasta_saida> [quadro]
import bpy, sys, os, json
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import luz_real as LR
import fonte_rochosa as FR

args = sys.argv[sys.argv.index('--') + 1:]
LR.DIR_PREV = args[0]
QUADRO = int(args[1]) if len(args) > 1 else 150
VISTAS = [('prado', 40), ('praca', 60), ('fonte', 55), ('rua', 50), ('portao_fora', 45),
          ('ponte', 50), ('igreja', 60), ('beco', 55), ('taverna', 60)]
FR.ligar_cache()
bpy.context.scene.frame_set(QUADRO)
tempos = {}
for nome, rel in VISTAS:
    r = LR.vista(nome, rel=rel, pct=100, amostras=64, sufixo='_v2')
    tempos[nome] = r['s']; print('VISTA', nome, r, flush=True)
    json.dump(tempos, open(os.path.join(args[0], 'tempos.json'), 'w'), indent=1)
print('FIM', tempos)
