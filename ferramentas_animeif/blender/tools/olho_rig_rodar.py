"""Roda o olho do rig num .blend salvo.  blender -b <arquivo.blend> -P blender/tools/olho_rig_rodar.py -- <saida.txt> [f0 f1]"""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')))
from lib import olho_rig as O
a = sys.argv[sys.argv.index('--') + 1:]
f0, f1 = (int(a[1]), int(a[2])) if len(a) > 2 else (None, None)
ch = O.personagens_da_cena()
print('[olho_rig] personagens:', [c.name for c in ch], '| obstáculos:', len(O.obstaculos_padrao()))
n = O.relatorio(O.verificar(ch, O.obstaculos_padrao(), f0, f1), a[0])
print('[olho_rig] sev3 =', n)
