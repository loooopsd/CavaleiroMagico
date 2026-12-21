"""Fila da GPU: só UM Blender renderiza por vez (vários agentes no mesmo PC). Espera a vez, roda o comando e libera.

Uso: python -I blender/tools/gpu_fila.py <quem> -- <comando...>
Ex.: python -I blender/tools/gpu_fila.py fableA -- "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b
     --factory-startup -P blender/secoes/sec03.py -- D:/animeif/audio/sec03/timeline.json render 100

A trava é a pasta renders/.gpu_lock (criar pasta é atômico). Se um processo morrer segurando a trava por mais de
3 horas, ela é considerada abandonada e removida.
"""
import os
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
LOCK = os.path.join(ROOT, 'renders', '.gpu_lock')
quem = sys.argv[1]
cmd = sys.argv[sys.argv.index('--') + 1:]
os.makedirs(os.path.dirname(LOCK), exist_ok=True)
t0 = time.time()
while True:
    try:
        os.mkdir(LOCK)
        break
    except FileExistsError:
        try:
            dono = open(os.path.join(LOCK, 'dono.txt'), encoding='utf-8').read()
            idade = time.time() - os.path.getmtime(LOCK)
        except OSError:
            dono, idade = '?', 0
        if idade > 3 * 3600:
            print(f'[gpu_fila] trava abandonada ({dono}, {idade / 3600:.1f} h): removendo', flush=True)
            for f in os.listdir(LOCK):
                os.remove(os.path.join(LOCK, f))
            os.rmdir(LOCK)
            continue
        if int(time.time() - t0) % 300 < 15:
            print(f'[gpu_fila] {quem} esperando (GPU com: {dono})', flush=True)
        time.sleep(15)
open(os.path.join(LOCK, 'dono.txt'), 'w', encoding='utf-8').write(f'{quem}: {" ".join(cmd)[-160:]}')
print(f'[gpu_fila] {quem} pegou a GPU depois de {time.time() - t0:.0f}s', flush=True)
try:
    r = subprocess.run(cmd)
finally:
    for f in os.listdir(LOCK):
        os.remove(os.path.join(LOCK, f))
    os.rmdir(LOCK)
    print(f'[gpu_fila] {quem} liberou a GPU', flush=True)
sys.exit(r.returncode)
