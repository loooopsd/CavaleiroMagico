from PIL import Image, ImageDraw,ImageFont
from pathlib import Path
import shutil
root=Path(__file__).parent
names='colina aerea entrada serenata trilha parede pombo lama varanda vista piquenique despedida mirante clareira riacho planta'.split()
labels='Colina|Aérea|Entrada|Serenata|Trilha|Escalada|Peitoril|Lama|Varanda|Vista do alto|Piquenique|Fim de tarde|Mirante|Clareira|Riacho|Planta'.split('|')
sheet=Image.new('RGB',(1140,2148),'#14202a')
draw=ImageDraw.Draw(sheet)
font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',19)
for i,n in enumerate(names):
 f=next((root/'previews').glob(n+'_*.png'))
 im=Image.open(f)
 x=12+282*(i%4);y=12+532*(i//4)
 sheet.paste(im.resize((270,480),Image.Resampling.LANCZOS),(x,y))
 draw.text((x+4,y+489),labels[i],fill='#fff0d6',font=font)
sheet.save(root/'folha.jpg',quality=95)
sheet.thumbnail((660,1244));sheet.save(root/'mini.jpg',quality=93)
shutil.copyfile(root/'previews/colina_dia.png',root/'preview.png')
