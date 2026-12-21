from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
D=Path(__file__).resolve().parents[1]/'refs'/'masmorra_flow_v1'
def save(key,n,reason):
 src=D/'bruto'/f'{key}_{n}.jpg'
 a=Image.open(src).convert('RGB')
 a.save(D/(key+'.png'))
 if key not in (D/'ESCOLHAS.md').read_text(encoding='utf8'):
  with (D/'ESCOLHAS.md').open('a',encoding='utf8') as f:f.write(f'\n- **{key}** · Nano Banana 2.1 · opção {n}. {reason}\n')
save('sala_fecha_heroi',4,'A diagonal organiza as runas, a alavanca e o arco sem obstruir a passagem.')
save('corredor_dardos_heroi',3,'Os medalhões de bronze se destacam na pedra. A faixa central permanece livre.')
save('salao_tesouro_heroi',1,'O óculo enquadra o ouro e amplia a diferença de escala com o boneco.')
save('dupla_tochas_bau',4,'A sequência de arcos conduz o olhar e o vermelho das bandeiras distingue a chegada.')
save('kit',3,'Cantos gastos nos blocos, frisos no pilar e silhuetas de metal legíveis nas três fileiras.')
save('conjunto_a',2,'A entrada tem um vão limpo. A rotunda circular com quatro arcos e o arquivo quente diferenciam as alas.')
save('conjunto_b',2,'A cripta ciano contrasta com o ritual violeta e há leitura clara da cascata e da passarela.')
def contato():
 names=list(sorted(D.glob('*_heroi.png')))+[D/(s+'.png') for s in ['dupla_tochas_bau','kit','conjunto_a','conjunto_b','dupla_fuga_piso','dupla_pedra_runas','dupla_dardos_ouro'] if (D/(s+'.png')).exists()]
 im=Image.new('RGB',(1600,475+((len(names)-7)//2)*473),'#101b2a');d=ImageDraw.Draw(im)
 for i,p in enumerate(names):
  a=Image.open(p);x,y,w,h=(i*200,50,194,350) if i<8 else ((i%2)*800,470+(i-8)//2*473,790,436)
  a.thumbnail((w,h));im.paste(a,(x,y));d.text((x,y+h+2),p.stem.replace('_heroi','').replace('_',' ').upper(),fill='#ffcf85',font=ImageFont.truetype('arialbd.ttf',15))
 im.save(D/'_contato_v2.jpg',quality=93)
contato()
save('dupla_fuga_piso',2,'A curva de pedra azul contrasta com o padrão quadrado da sala alta.')
save('dupla_pedra_runas',3,'O corte central deixa clara a posição da abertura e a distribuição dos painéis.')
save('dupla_dardos_ouro',4,'A galeria axial termina na mudança de escala e de cor do tesouro.')
contato()
save('cortes_a',3,'A planta da rotunda e as entradas dos cômodos estão bem separadas.')
save('cortes_b',4,'A espiral e o trecho molhado ficam legíveis, com distinção de cores entre as salas.')
save('escala_a',2,'Corredor com escala legível e estudo de mobiliário iluminado pela lateral.')
save('escala_b',3,'As proporções do trono e da caverna são claras e o fundo é visível.')
def split(key,names,suffix,cols,rows):
 a=Image.open(D/(key+'.png'));w,h=a.size
 for i,name in enumerate(names.split()):
  if name=='-':continue
  x,y=i%cols,i//cols
  a.crop((round(x*w/cols),round(y*h/rows),round((x+1)*w/cols),round((y+1)*h/rows))).save(D/(name+suffix+'.png'))
for k,p in [('tochas_bau','corredor_tochas sala_bau'),('fuga_piso','corredor_fuga sala_piso_falso'),('pedra_runas','corredor_pedra sala_fecha'),('dardos_ouro','corredor_dardos salao_tesouro')]:
 split('dupla_'+k,' '.join(n+t for t in ['_corte','_3q'] for n in p.split()),'',2,2)
split('kit','kit_arquitetura kit_props kit_tesouro','',1,3)
a='entrada vestibulo escada_1 hub_central celas biblioteca_arquivo refeitorio_goblin forja_anao escada_2'
b='escada_espiral cripta sala_ritual cisterna esgoto_gruta trono_chefao armazem_tesouro_menor - -'
for k,t in [('escala','_heroi'),('cortes','_corte')]:
 split(k+'_a',a,t,3,3);split(k+'_b',b,t,3,3)
split('conjunto_a','mapa_geral entrada_aerea vestibulo_3q escada_1_3q hub_central_3q celas_3q biblioteca_arquivo_3q refeitorio_goblin_3q forja_anao_3q','',3,3)
split('conjunto_b','escada_espiral escada_2 cripta sala_ritual cisterna esgoto_gruta trono_chefao armazem_tesouro_menor entrada','_3q',3,3)
import json
ids=list(json.loads((D.parents[1]/'cenarios'/'masmorra'/'layout.json').read_text(encoding='utf8'))['salas'])
im=Image.new('RGB',(1920,12*211+236),'#111F2B');d=ImageDraw.Draw(im)
for i,key in enumerate(ids):
 x=(i%2)*960;y=i//2*211
 for j,t in enumerate(['heroi','corte','3q']):
  a=Image.open(D/(key+'_'+t+'.png'));a.thumbnail((145 if j==0 else 384,180));im.paste(a,(x+[12,171,565][j],y+28))
 d.text((x+12,y+3),('%02d   '%(i+1))+key.upper().replace('_',' '),fill='#FFD58A',font=ImageFont.truetype('arialbd.ttf',16))
for i,key in enumerate(['mapa_geral','entrada_aerea','kit_arquitetura','kit_props','kit_tesouro']):
 a=Image.open(D/(key+'.png'));a.thumbnail((376,201));im.paste(a,(384*i,12*211+27));d.text((384*i,12*211+4),key,fill='#FFD58A',font=ImageFont.truetype('arialbd.ttf',16))
im.save(D/'_contato_completo.jpg',quality=94)

