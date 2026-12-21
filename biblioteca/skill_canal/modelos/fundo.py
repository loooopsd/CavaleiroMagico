"""refaz uma cena em segundo plano quando o Blender visível está ocupado: blender -b --python fundo.py -- abreNN.py rcNN.py"""
import bpy,sys,traceback
for a in sys.argv[sys.argv.index('--')+1:]:
    g={'__name__':'__cena__'}
    try: exec(compile(open(a,encoding='utf-8').read(),a,'exec'),g); print('@@',a[-9:],g.get('result'),flush=True)
    except Exception: traceback.print_exc(); print('@@ERRO',a,flush=True); sys.exit(1)
