from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,sys,statistics,shutil
import numpy as np
import medir_luz
D=Path(__file__).resolve().parents[1]/'cenarios'/'masmorra';p=D/'previews'/'final_v2'
qa=D/'qa';report=json.loads((qa/'qa_relatorio.json').read_text())
order=[x.strip().split()[0] for x in (p/'tempos.txt').read_text().splitlines()];secs={x.split()[0]:float(x.split()[1]) for x in (p/'tempos.txt').read_text().splitlines()}
names=[k for k in order if k.startswith('v3_')];print(len(names),len(order))
assert len(set(order))==len(order)
def sheet(rows,cols,w,dest,title):
 h=round(w*16/9);im=Image.new('RGB',(cols*(w+16)+16,92+len(rows)*(h+52)),'#0F1928');draw=ImageDraw.Draw(im)
 def label(x,y,text,size,color='#F2DFBD'):draw.text((x,y),text,font=ImageFont.truetype('arialbd.ttf',size),fill=color)
 label(17,20,title,32);label(17,60,'GALERIAS DA COROA     /     BLENDER 5.2     •     EEVEE     •     30 FPS',14,'#72C9C8')
 for j,row in enumerate(rows):
  for i,key in enumerate(row):
   x=16+(w+16)*i;y=91+j*(h+52)
   a=Image.open(p/('CAM_'+key+'.png')).convert('RGB').resize((w,h),Image.Resampling.LANCZOS);im.paste(a,(x,y))
   label(x,y+h+7,key.removeprefix('v3_').replace('_',' ').capitalize(),max(13,int(w*.069)))
 im.save(dest,quality=93)
stats={};errors=[]
for k in order:
 path=p/('CAM_'+k+'.png');m=medir_luz.medir(path,False)
 a=Image.open(path).convert('RGB')
 if k.startswith('v3_'):assert a.size==(1080,1920)
 a=a.resize((360,640));l=medir_luz.lab(np.asarray(a).astype(float))[0];d=(l<25).mean()*100;s=np.asarray(a.convert('HSV'))[:,:,1].mean()/2.55
 lo,hi=(60,74) if k in ['entrada','v3_saida'] else (45,55)
 stats[k]=[round(float(v),2) for v in (m['L'],s,d)]
 if not (lo<=m['L']<=hi and 40<=s<=55 and d<=25):errors.append((k,stats[k]))
print('fora',errors)
if len(names)==13:
 print('rota',sum(secs[k] for k in names),statistics.median(secs[k] for k in names[1:]))
 sheet([names[:5],names[5:10],names[10:]+['entrada'] if 'entrada' in order else names[10:]],5,260,D/'previews'/'rota.jpg','Rota do tesouro')
if len(order)==38:
 assert set(report['cameras'])=={'CAM_'+k for k in order}
 sheet([order[j:j+8] for j in range(0,len(order),8)],8,236,D/'previews'/'cameras.jpg','Masmorra   /   38 câmeras')
 report['luz']={'colunas':['L*','saturacao_pct','L_menor_25_pct'],'medicoes':stats,'fora_das_metas':errors}
 report['tempo_s']=round(sum(secs.values()),2)
 (qa/'qa_relatorio.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
 print('total',report['tempo_s'])
 if not errors:
  for k in names:shutil.copyfile(p/('CAM_'+k+'.png'),D/'previews'/('CAM_'+k+'.png'))
  shutil.copyfile(p/'CAM_v3_corredor_tochas.png',D/'preview.png')

