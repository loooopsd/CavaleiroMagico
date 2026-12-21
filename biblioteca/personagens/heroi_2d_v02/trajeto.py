from bpy_extras.object_utils import world_to_camera_view
pivot.location.z=.1202
sc.objects['FR_dominio'].hide_render=True
order=[1,4,0,2,3]
traj=[tuple(shots[i][1:])+(() if len(shots[i])==7 else (.975,-.098)) for i in order]
def build():
 cam.animation_data_clear()
 cam.data.animation_data_clear()
 sc.timeline_markers.clear()
 for i,k in enumerate(order):sc.timeline_markers.new(shots[k][0],frame=1+i*30)
 for step in range(121):
  t=step/30
  i=min(3,int(t))
  u=t-i
  u=u*u*(3-2*u)
  setcam(*[a+(b-a)*u for a,b in zip(traj[i],traj[i+1])])
  frame=1+round(t*sc.render.fps)
  for attr in ['location','rotation_euler']:cam.keyframe_insert(data_path=attr,frame=frame)
  for attr in ['lens','dof.focus_distance']:cam.data.keyframe_insert(data_path=attr,frame=frame)
 sc.frame_set(61)
build()
def qa():
 for fr in [1,31,61,91,121]:
  sc.frame_set(fr)
  bpy.context.view_layer.update()
  dg=bpy.context.evaluated_depsgraph_get()
  pts=[world_to_camera_view(sc,cam,o.matrix_world@Vector(c)) for o in col.all_objects if not o.hide_render and o.type in ('CURVE','MESH') for c in o.bound_box]
  print(fr,[(round(min(p[i] for p in pts),5),round(max(p[i] for p in pts),5)) for i in range(3)],'pés',[(o.name,round(min((o.matrix_world@Vector(c)).z for c in o.bound_box),4)) for o in col.all_objects if o.name.startswith('Pé.')])
  for tar in [(.1,0),(-.25,.4),(.35,.5),(-.25,1.45),(.25,1.4),(0,1.86)]:
   d=rot.matrix_world@Vector((*tar,0))-cam.location
   r=sc.ray_cast(dg,cam.location,d.normalized(),distance=d.length-.035)
   if r[0]:print('obstáculo',r[4].name)
 sc.frame_set(61)
qa()
