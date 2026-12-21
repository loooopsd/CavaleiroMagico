def view(x,y,z,d,angle=(0,1,0),file=''):
 area=next(a for a in b.context.screen.areas if a.type=='VIEW_3D')
 sp=area.spaces.active;sp.shading.color_type='MATERIAL';sp.shading.show_cavity=True;sp.overlay.show_overlays=False
 rv=sp.region_3d;rv.view_location=(x,y,z);rv.view_distance=d;rv.view_rotation=Vector(angle).to_track_quat('-Z','Y');rv.view_perspective='ORTHO'
 s.display.shading.color_type='MATERIAL';s.display.shading.show_cavity=True
 s.render.resolution_x=1500;s.render.resolution_y=840;s.render.resolution_percentage=100
 b.context.view_layer.update()
 if file:
  s.render.filepath=str(D/(file+'.png'))
  with b.context.temp_override(area=area,region=next(a for a in area.regions if a.type=='WINDOW')):b.ops.render.opengl(write_still=True)
view(0,0,1,3.4)
