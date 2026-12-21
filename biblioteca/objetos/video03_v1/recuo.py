for u in room.objects:
 if u.name.startswith('V03_'):u.location.y*=1.5
floor.data=floor.data.copy()
bm=bmesh.new();bm.from_mesh(floor.data)
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z>15],context='VERTS')
bm.to_mesh(floor.data);bm.free()
room.render.filepath=str(D/'salao.png')
room.display.shading.color_type='MATERIAL'
view(0,0,0,52,(0,.01,-1),'salao')
print([(u.name,round(u.location.y,1)) for u in room.objects if u.name.startswith('pilar')])
