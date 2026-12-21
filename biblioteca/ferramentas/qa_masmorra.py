import bpy,json,itertools,math
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parents[1]/'cenarios'/'masmorra'
L=json.loads((D/'layout.json').read_text(encoding='utf8'));R=L['salas']
def run(partial=False):
 sc=bpy.context.scene;bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 errors=[];cams=[];g={n:set() for n in R}
 for e in L['portas']:
  a,b=e['de'],e['para'];g[a].add(b);g[b].add(a)
 for a,b in itertools.combinations(R,2):
  if all(abs(R[a]['centro'][i]-R[b]['centro'][i])<(R[a]['dim'][i]+R[b]['dim'][i])/2 for i in [0,1]):errors.append(['sobreposicao',a,b])
 for a in g:
  if a.startswith('corredor') and len(g[a])<2:errors.append(['beco',a])
  if not partial and not any(c.get('id')==a for c in sc.collection.children['MASMORRA'].children):errors.append(['ausente',a])
 for o in sc.objects:
  if o.type!='CAMERA':continue
  cams.append(o.name);r=R[o['sala']];x,y,z=o.location;w,d,h=r['dim'];cx,cy=r['centro']
  if abs(x-cx)>=w/2 or abs(y-cy)>=d/2 or z>r['z']+h or z<r['z_final']-(2.5 if 'macro' in o.name else 0):errors.append(['limites',o.name])
  for i in range(3):
   v=Vector((0,0,0));v[i]=1
   for s in (-1,1):
    hit,p,n,idx,ob,m=sc.ray_cast(dg,o.location,v*s,distance=.06)
    if hit:errors.append(['camera',o.name,ob.name])
 checks=0
 for x in [i/4 for i in range(1,704)]:
  if 32<x<48 or 136<x<144:continue
  z=-8-max(0,min(52,x-84))*3.6/52
  cy=.46*(1+math.cos(math.pi*(x-60)/12)) if 48<x<72 else 0
  for dy in (-1,0,1):
   y=cy+dy*(1.04 if x>=144 else 1.48)
   for v,dist in [((0,0,-1),1.22),((0,0,1),.91)]:
    ok,p,n,i,o,m=sc.ray_cast(dg,Vector((x,y,z+1.12)),Vector(v),distance=dist)
    if (v[2]<0 and (not ok or abs(p.z-z)>.075)) or (v[2]>0 and ok):errors.append(['pista',x,round(y,2),o.name if o else 'vazio'])
    checks+=1
 for j in range(198):
  x=85.25+j*.25;z=-8-(x-84)*3.6/52
  for v in [(0,1,0),(0,-1,0),(0,0,1)]:
   hit,p,_,_,o,_=sc.ray_cast(dg,Vector((x,0,z+1.706)),Vector(v),distance=2.099)
   if hit:errors.append(['esfera',x,o.name])
 result=dict(parcial=partial,areas=len(g),portas=len(L['portas']),cameras=cams,raios_pista=checks,erros=errors)
 (D/'qa').mkdir(exist_ok=True);(D/'qa'/('parcial.json' if partial else 'qa_relatorio.json')).write_text(json.dumps(result,indent=2),encoding='utf8')
 print(len(cams),len(errors),errors[:8]);return result

def extra():
 sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
 result=run();errs=result['erros'];n=0;np=0;coins=0
 collection=sc.collection.children['MASMORRA']
 for c in collection.children:
  key=c['id'];r=R[key]
  floor=next((o for o in c.objects if o.name.endswith('piso_e_cobertura')),None)
  if not floor:continue
  for o in c.objects:
   if not o.instance_collection:continue
   k=o.instance_collection.name.removeprefix('KIT_masmorra_')
   if k not in ['pilha','caixa','barril','vaso','sarcofago','ossos','caldeirao','estante','cela','cristal','pilar']:continue
   if o.location.z>r['z']+.02 or o.location.z<r['z']-.02:continue
   n+=1;inv=floor.matrix_world.inverted()
   pt=inv@o.location
   def ok(x,y):
    hit,p,no,ix=floor.ray_cast((x,y,.15),(0,0,-1),distance=.21)
    return hit and abs(p.z)<.05
   if not any(ok(pt.x+x,pt.y+y) for x,y in [(0,0),(.05,.05),(-.05,-.05)]):errs.append(['apoio',key,o.name])
   if k=='pilha':
    np+=1
    ob=o.instance_collection.objects[0];mat=inv@o.matrix_world@ob.matrix_basis
    for f in ob.data.polygons:
     if f.normal.z<-.99 and abs(f.center.z)<.0005:
      coins+=1;p=mat@f.center
      if not any(ok(p.x+x,p.y+y) for x,y in [(0,0),(.011,.01),(-.011,-.01)]):errs.append(['moeda',key,o.name])
 result.update(apoios_no_piso=n,pilhas=np,moedas_base=coins)
 for i in range(41):
  sc['fecho']=float(i/40);sc.update_tag();bpy.context.view_layer.update()
  walls=[sc.objects[f'INT_sala_fecha_parede_{j}'] for j in range(1,5)]
  ceiling=sc.objects['INT_sala_fecha_teto'];bottom=ceiling.location.z-.12
  if any(abs(o.location.z+11.6)>.001 or abs(o.location.z+o.dimensions.z-bottom)>.01 for o in walls):errs.append(['curso_vertical',i])
  if abs((walls[3].location.x-walls[1].location.x)-(7.78-6.36*i/40))>.001:errs.append(['curso_horizontal',i])
 result['abertura_entre_blocos_m']=round(walls[3].location.x-walls[1].location.x-.19,3);result['posicoes_fecho']=41
 sc['fecho']=0.;sc.update_tag();bpy.context.view_layer.update()
 result['furos']=sum('dardos_furo_' in o.name for o in sc.objects);result['encaixes']=sum('falso_encaixe_' in o.name for o in sc.objects)
 if result['furos']!=12 or result['encaixes']!=7:errs.append(['contagens'])
 print(n,np,coins,len(errs),errs[:8])
 (D/'qa'/'qa_relatorio.json').write_text(json.dumps(result,indent=2),encoding='utf8')
 return result
def topo():
 # Projeção em planta da geometria avaliada. Ignore cobertura e piso.
 sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
 regions={};owner={}
 for c in sc.collection.children['MASMORRA'].children:
  regions[c['id']]=[]
  for o in c.objects:owner[o.name]=c['id']
 for it in dg.object_instances:
  ob=it.object
  if ob.type!='MESH':continue
  key=owner.get(it.parent.name if it.is_instance and it.parent else ob.name)
  if not key:continue
  r=R[key];pts=[it.matrix_world@Vector(p) for p in ob.bound_box]
  if max(v.z for v in pts)<r['z_final']+.05 or min(v.z for v in pts)>r['z']+2.8:continue
  if 'piso_e_cobertura' in ob.name or 'galeria' in ob.name:
   for f in ob.data.polygons:
    if abs(f.normal.z)<.9:continue
    p=it.matrix_world@f.center
    if abs(p.z-r['z'])>.14:continue
    regions[key].append([round(p.x,2),round(p.y,2),.024,.024,'piso'])
   continue
  x,y,z=[(min(p[i] for p in pts),max(p[i] for p in pts)) for i in range(3)]
  if x[1]-x[0]>5 and y[1]-y[0]>5:continue
  regions[key].append([round(sum(x)/2,2),round(sum(y)/2,2),round((x[1]-x[0])/2,2),round((y[1]-y[0])/2,2),ob.name])
 (D/'qa'/'topo.json').write_text(json.dumps(regions),encoding='utf8')
 print(sum(map(len,regions.values())))
def camera_livre():
 sc=bpy.context.scene;g=bpy.context.evaluated_depsgraph_get()
 itens=[]
 for o in sc.objects:
  if o.type!='CAMERA':continue
  ok,p,n,_,ob,_=sc.ray_cast(g,o.location,o.rotation_euler.to_matrix()@Vector((0,0,-1)),distance=.26)
  if ok:itens.append((o.name,ob.name))
 print('obstrução frontal',itens)
 return itens
def portas():
 sc=bpy.context.scene;g=bpy.context.evaluated_depsgraph_get();itens=[]
 for e in L['portas']:
  a,b=e['de'],e['para'];x,y,z=e['xyz']
  if a=='sala_fecha' and b=='corredor_dardos':continue
  cx,cy=R[a]['centro'];horizontal=abs(x-cx)==R[a]['dim'][0]/2
  for h in [.45,1.83,2.38]:
   for u in [0,.44,-.44]:
    orig=(x-.82,y+u*e['vao'][0],z+h) if horizontal else (x+u*e['vao'][0],y-.82,z+h)
    ok,p,n,_,ob,_=sc.ray_cast(g,orig,(1,0,0) if horizontal else (0,1,0),distance=1.64)
    if ok:itens.append([a,b,h,u,ob.name])
 print('portas',len(itens),itens[:8]);return itens

def completo():
 sc=bpy.context.scene;result=extra();result['erros'].extend(portas()+camera_livre())
 door=sc.objects['INT_sala_fecha_porta'];ped=sc.objects['INT_sala_bau_pedestal'];g=bpy.context.evaluated_depsgraph_get()
 def blocked():
  return sum(sc.ray_cast(g,(143.19,y,-10.25),(1,0,0),distance=1.65)[0] for y in (-.95,0,.95))
 closed=blocked()
 try:
  door.rotation_euler.z=math.pi/2;ped.location.z-=.58;bpy.context.view_layer.update();opened=blocked()
  for i in range(64):
   for y in (-1.47,0,1.47):
    hit,p,n,idx,ob,mat=sc.ray_cast(g,(32.125+i*.25,y,-7.87),(0,0,1),distance=1.87)
    if hit:result['erros'].append(['rota_bau',i,y,ob.name])
 finally:
  door.rotation_euler.z=0;ped.location.z=-8;bpy.context.view_layer.update()
 if closed!=3 or opened:result['erros'].append(['porta',closed,opened])
 result['porta']={'bloqueios_fechada':closed,'bloqueios_aberta':opened}
 result['raios_portas']=225;result['raios_bau_pedestal_recolhido']=192
 print('final',len(result['erros']),result['erros'][:6]);topo()
 (D/'qa'/'qa_relatorio.json').write_text(json.dumps(result,indent=2),encoding='utf8')
 return result

