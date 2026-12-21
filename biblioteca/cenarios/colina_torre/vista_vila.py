"""Luz da vila e seleção de câmeras para a Colina da Torre v06 em diante."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'ferramentas'))
import grama3d
import luz_real as luz


def selecionar(nome, modo=None, amostras=64):
    cena = bpy.context.scene
    camera = cena.objects['CAM_' + nome]
    cena.camera = camera
    modo = modo or ('tarde' if nome == 'despedida' else 'dia')
    luz.ceu(modo)
    luz.render(modo, amostras)
    # Luz rasante na cantaria e no caminho. A varanda recebe luz pelo vão.
    angulos = {'colina': -102, 'aerea': -88, 'varanda': -96, 'entrada': 88,
               'lama': 62, 'vista': 60, 'parede': 86, 'pombo': 82}
    luz.apontar_sol(camera, angulos.get(nome, 65))
    grama3d.so_da_camera(camera.name)
    sol = luz.sol_atual()
    pos = luz.tela(camera.matrix_world.translation + sol * 5000, camera)
    frente = camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    feixes = frente.dot(sol) > 0 and all(-0.25 < v < 1.25 for v in pos)
    # Para luz lateral fora da lente, projetar sua direção no plano da imagem.
    local = camera.matrix_world.to_quaternion().inverted() @ sol
    borda = pos if frente.dot(sol) > 0 else (1.15 if local.x > 0 else -.15, .94)
    luz.comp(modo, pos if feixes else None, borda)
    return camera
