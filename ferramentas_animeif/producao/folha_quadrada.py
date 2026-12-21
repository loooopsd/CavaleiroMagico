from PIL import Image, ImageDraw
import glob, os, sys
fs = sorted(glob.glob(sys.argv[1]))
s = 480
P = Image.new('RGB', (s*4, (s+30)*((len(fs)+3)//4)), 'white'); d = ImageDraw.Draw(P)
for i, f in enumerate(fs):
    im = Image.open(f).convert('RGB').resize((s, s)); x, y = (i%4)*s, (i//4)*(s+30)
    P.paste(im, (x, y+30)); d.text((x+6, y+2), os.path.basename(f)[:-5], fill='black', font_size=24)
P.save(sys.argv[2], quality=88)
