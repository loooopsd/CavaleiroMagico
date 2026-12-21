import json
from mathutils import Euler
from bpy_extras.object_utils import world_to_camera_view
def curves(o):
 return {(c.data_path,c.array_index):c for layer in o.animation_data.action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves}
cf=curves(cam)
df=curves(cam.data)
def projected():
 im=rot.matrix_world.inverted()
 points=[im@o.matrix_world@Vector(c) for o in col.all_objects if o.type in ['MESH','CURVE'] and not o.hide_render for c in o.bound_box]
 extent=max(p.z for p in points)-min(p.z for p in points)
 samples=[]
 for f in range(1,122):
  def value(path):return tuple(cf[(path,i)].evaluate(f) for i in range(3))
  inv=Euler(value('rotation_euler')).to_matrix().transposed()
  p=inv@(pivot.location-Vector(value('location')))
  lens=df[('lens',0)].evaluate(f)
  focal=sc.render.resolution_y*lens/cam.data.sensor_width
  xs=[(pt.x+p.x)*focal/(-pt.z-p.z) for pt in points]
  ys=[(pt.y+p.y)*focal/(-pt.z-p.z) for pt in points]
  error=max(math.hypot(x,y)*abs(pt.z/p.z) for x,y,pt in zip(xs,ys,points))
  samples.append(dict(frame=f,az=round(math.degrees(value('rotation_euler')[2]),3),alt=round(90-math.degrees(value('rotation_euler')[0]),3),erro_px=round(error,5),borda_px=round(min(sc.render.resolution_x/2-max(map(abs,xs)),sc.render.resolution_y/2-max(map(abs,ys))),2)))
 print('espessura',extent,'pior erro px',max(a['erro_px'] for a in samples),'margem mínima',min(a['borda_px'] for a in samples))
 print(samples[::30])
 (out/'qa'/'trajeto.json').write_text(json.dumps(samples,indent=1))
projected()
