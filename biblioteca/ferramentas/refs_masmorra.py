import sys,zipfile,io
from pathlib import Path
from PIL import Image,ImageDraw
D=Path(__file__).resolve().parents[1]/'refs'/'masmorra_flow_v1'
def arch(k,name):
 p=Path.home()/'Downloads'/('download'+(f' ({k})' if k else '')+'.zip')
 with zipfile.ZipFile(p) as z:
  assert len(z.namelist())==4
  for i,j in enumerate(z.namelist()):
   v=z.read(j);im=Image.open(io.BytesIO(v));im.verify()
   out=D/'bruto'/f'{name}_{i+1}.jpg'
   if out.exists():assert out.read_bytes()==v
   else:out.write_bytes(v)
 print(k,name,j[:28],im.size)
def sheet(names,out):
 im=Image.new('RGB',(960,len(names)*229),'#131720');d=ImageDraw.Draw(im)
 for y,name in enumerate(names):
  for i in range(4):
   a=Image.open(D/'bruto'/f'{name}_{i+1}.jpg');a.thumbnail((238,208));im.paste(a,(i*240+(240-a.width)//2,229*y));d.text((i*240+8,229*y+209),f'{i+1}  {name}',fill='white')
 im.save(D/out,quality=90)
if __name__=='__main__':
 names=sys.argv[2:]
 for i,name in enumerate(names):arch(int(sys.argv[1])+i,name)
 sheet(names,'opcoes_'+sys.argv[1]+'.jpg')
