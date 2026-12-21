"""Renderizar as vistas solicitadas da versão aberta."""
import sys
from pathlib import Path
import bpy

pasta = Path(bpy.data.filepath).parent
sys.path.insert(0, str(pasta))
from vista_vila import selecionar

cena = bpy.context.scene
destino = pasta / 'previews_v06'
destino.mkdir(exist_ok=True)
for nome in sys.argv[sys.argv.index('--') + 1:]:
    principal = nome in {'colina', 'entrada', 'varanda', 'piquenique'}
    selecionar(nome, amostras=48 if principal else 20)
    cena.render.resolution_percentage = 100 if principal else 50
    cena.render.filepath = str(destino / (nome + '.png'))
    bpy.ops.render.render(write_still=True)
