import bpy as b, math as m, bmesh, random
from mathutils import Vector
from pathlib import Path
D=Path('D:/medieval/biblioteca/objetos/video03_v1/')
master='D:/medieval/biblioteca/personagens/heroi/heroi_master.blend'
with b.data.libraries.load(master) as (src,dst):print(src.collections[:20])
print([ob.name for ob in b.data.objects if 'sala_tesouro' in ob.name][:10])
print([p.name for p in Path('D:/medieval/biblioteca/texturas/medieval_wood').glob('*diff*')])
