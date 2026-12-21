from PIL import Image,ImageDraw,ImageFont
import sys,math,json,numpy as np
import medir_luz
from pathlib import Path
D=Path(__file__).resolve().parents[1]/'cenarios'/'masmorra'
p=D/'previews'/sys.argv[1];files=sorted(p.glob('CAM*.png'));w=int(sys.argv[2]);h=int(w*16/9);cols=int(sys.argv[3])
im=Image.new('RGB',(w*cols,(h+27)*math.ceil(len(files)/cols)),'#0E1824');d=ImageDraw.Draw(im)
stats={}
for i,path in enumerate(files):
 a=Image.open(path).convert('RGB');name=path.stem[4:];x=i%cols*w;y=i//cols*(h+27)
 a.thumbnail((w-2,h));im.paste(a,(x,y));v=medir_luz.medir(path,False)
 l=medir_luz.lab(np.array(a).astype(float))[0];dark=(l<25).mean()*100;s=np.array(a.convert('HSV'))[:,:,1].mean()/2.55
 m=[round(float(t),2) for t in (v['L'],s,dark)];stats[name]=m
 d.text((x+2,y+h),name+'\n'+' / '.join(map(str,m)),font=ImageFont.truetype('arial.ttf',11),fill='#FFE9B6')
im.save(p/'folha.jpg',quality=90);(p/'luz.json').write_text(json.dumps(stats,indent=1));print(len(files))

