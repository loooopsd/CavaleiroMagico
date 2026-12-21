import json,itertools,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parents[1]/'cenarios'/'masmorra'
R={}; E=[]
def room(id,name,n,x,y,w,h,H,z=-8,end=None):
 R[id]=dict(nome=name,nivel=n,centro=[x,y],dim=[w,h,H],z=z,z_final=z if end is None else end)
room('entrada','Portal da encosta',0,-36,0,16,16,8,0)
room('vestibulo','Vestíbulo',0,-22,0,12,16,6,0)
room('escada_1','Descida da guarda',0,-8,0,16,4,5,0,-8)
room('corredor_tochas','Galeria das tochas',1,16,0,32,3.2,3.8)
room('sala_bau','Câmara do baú',1,40,0,16,16,7)
room('corredor_fuga','Passagem de fuga',1,60,0,24,3.2,3.8)
room('sala_piso_falso','Piso falso',1,78,0,12,12,8)
room('corredor_pedra','Rampa da pedra',1,110,0,52,4.4,5,-8,-11.6)
room('sala_fecha','Câmara das runas',1,140,0,8,8,5,-11.6)
room('corredor_dardos','Galeria dos dardos',1,160,0,32,2.4,3.4,-11.6)
room('salao_tesouro','Grande tesouro',1,196,0,40,40,25,-11.6)
room('hub_central','Rotunda',1,40,16,16,16,8)
room('celas','Celas',1,20,16,24,16,5)
room('biblioteca_arquivo','Arquivo',1,56,16,16,16,7)
room('refeitorio_goblin','Refeitório goblin',1,40,32,16,16,6)
room('forja_anao','Forja anã',1,56,32,16,16,7)
room('escada_2','Degraus da cripta',1,40,52,4,24,5,-8,-20)
room('escada_espiral','Espiral do arquivo',1,72,16,16,16,6,-8,-20)
room('cripta','Cripta',2,40,72,16,16,7,-20)
room('sala_ritual','Altar ritual',2,56,72,16,16,7,-20)
room('cisterna','Cisterna',2,72,72,16,16,8,-20)
room('esgoto_gruta','Gruta do esgoto',2,72,44,16,40,7,-20)
room('trono_chefao','Trono',2,96,72,32,24,14,-20)
room('armazem_tesouro_menor','Depósito',2,56,56,16,16,6,-20)
ids=list(R)
def box(i):
 a=R[ids[i]];x,y=a['centro'];w,h,_=a['dim'];return x-w/2,y-h/2,x+w/2,y+h/2
for i,j in itertools.combinations(range(len(R)),2):
 a,b,c,d=box(i);e,f,g,h=box(j)
 assert min(c,g)<=max(a,e) or min(d,h)<=max(b,f)
def link(i,j,x,y,z):
 i-=1;j-=1
 for k in (i,j):
  a,b,c,d=box(k); assert a<=x<=c and b<=y<=d and (x in (a,c) or y in (b,d))
  assert z in [R[ids[k]]['z'],R[ids[k]]['z_final']]
 assert x%4==y%4==0
 E.append(dict(de=ids[i],para=ids[j],xyz=[x,y,z],vao=[3.2 if i<8 else 2.4,3.4]))
for i,x in enumerate([-28,-16,0,32,48,72,84,136,144,176],1):link(i,i+1,x,0,0 if i<3 else -8 if i<8 else -11.6)
E[7]['vao'][0]=3.2
for i,j,x,y in [(5,12,40,8),(12,13,32,16),(12,14,48,16),(12,15,40,24),(15,16,48,32),(14,16,56,24),(15,17,40,40),(14,18,64,16),(17,19,40,64),(18,22,72,24),(19,20,48,72),(20,21,64,72),(21,22,72,64),(21,23,80,72),(20,24,56,64),(24,22,64,56)]:link(i,j,x,y,-8 if i<17 else -20)
seen={ids[0]}
for _ in R:
 for e in E:
  if seen.intersection((e['de'],e['para'])):seen.update((e['de'],e['para']))
assert len(seen)==len(R)
(D/'layout.json').write_text(json.dumps(dict(grade_m=4,salas=R,portas=E,rota=ids[:11],retorno=ids[10::-1]),ensure_ascii=False,indent=2),encoding='utf8')
im=Image.new('RGB',(2160,1450),'#101b2a');d=ImageDraw.Draw(im)
def label(x,y,s,size=24,color='#f3ebd7',anchor='lm'):
 d.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',size),fill=color,anchor=anchor)
label(60,65,'MASMORRA    /    As galerias da coroa',48)
label(2090,65,'PLANTA   •   4 m por quadrícula    /    N ↑',24,'#8ed9cd','rm')
def panel(title,sel,ox,oy,s,color):
 label(ox,oy,title,28,color)
 X=min(box(k-1)[0] for k in sel);Y=max(box(k-1)[3] for k in sel)
 def xy(x,y):return ox+(x-X)*s,oy+56+(Y-y)*s
 for k in sel:
  a,b,c,h=box(k-1);u,v=xy(a,h);w,t=xy(c,b)
  d.rectangle((u,v,w,t),'#294155',color,3)
  for x in range(math.ceil(a/4)*4,int(c),4):d.line((*xy(x,b),*xy(x,h)),'#38546a')
  for y in range(math.ceil(b/4)*4,int(h),4):d.line((*xy(a,y),*xy(c,y)),'#38546a')
  cx,cy=(u+w)/2,(v+t)/2
  d.ellipse((cx-15,cy-15,cx+15,cy+15),'#0b1725')
  label(cx,cy,str(k).zfill(2),17,color,'mm')
 for e in E:
  if any(ids.index(e[p])+1 in sel for p in ['de','para']):
   x,y,_=e['xyz'];u,v=xy(x,y);d.rectangle((u-6,v-6,u+6,v+6),'#ffbf59')
panel('00    /    Encosta',[1,2,3],60,165,12,'#b3d798')
panel('01    /    Galerias e oficinas',list(range(4,19)),60,490,9,'#ffd189')
panel('02    /    Subsolo',list(range(19,25)),1190,145,8,'#78e0dc')
for k,key in enumerate(ids):
 x=625+255*(k//8) if k<16 else 1870;y=205+34*(k%8)
 if k>=16:y=170+39*(k%8)
 label(x,y,f'{k+1:02}   '+R[key]['nome'],20)
label(60,1380,'■  Vãos e escadas      •      Ida  01 → 11      /      Volta pelo mesmo caminho      •      Ligações inferiores  17 → 19   e   18 → 22',24,'#ffbf59')
im.save(D/'mapa_masmorra.png')
print(len(seen),len(E))


