from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
D=Path(__file__).resolve().parents[1]/'cenarios'/'masmorra'
L=json.loads((D/'layout.json').read_text());R=L['salas'];T=json.loads((D/'qa'/'topo.json').read_text())
a=Image.new('RGB',(1870,1650),'#0E1824');d=ImageDraw.Draw(a)
def panel(i,ox,oy,s):
 keys=[k for k in R if R[k]['nivel']==i]
 x0=min(R[k]['centro'][0]-R[k]['dim'][0]/2 for k in keys);y0=max(R[k]['centro'][1]+R[k]['dim'][1]/2 for k in keys)
 def xy(x,y):return ox+(x-x0)*s,oy+(y0-y)*s
 d.text((ox,oy-50),f'Nível {i}',font=ImageFont.truetype('arialbd.ttf',28),fill='white')
 for k in keys:
  x,y=R[k]['centro'];w,h,_=R[k]['dim']
  d.rectangle((*xy(x-w/2,y+h/2),*xy(x+w/2,y-h/2)),'#223344','#52657D')
 for k in keys:
  for x,y,w,h,n in T[k]:
   c='#72B9C1' if 'parede' in n else '#6A8899' if n=='piso' else '#BE895F'
   d.rectangle((*xy(x-w,y+h),*xy(x+w,y-h)),outline=c)
 for e in L['portas']:
  if e['de'] in keys or e['para'] in keys:
   x,y=xy(*e['xyz'][:2]);d.ellipse((x-4,y-4,x+4,y+4),'#FCDA6A')
panel(0,40,125,17);panel(1,40,864,8);panel(2,920,125,12)
d.text((40,1560),'QA    /    Limites dos objetos em planta     •     Azul – alvenaria     •     Cobre – peças e acessórios     •     Amarelo – portas previstas',font=ImageFont.truetype('arialbd.ttf',23),fill='#E6C699')
a.save(D/'qa'/'niveis.png');a.thumbnail((800,800));a.save(D/'qa'/'niveis_mini.png')

