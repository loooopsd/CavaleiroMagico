from PIL import Image, ImageDraw
import glob, os, sys
fs = sorted(glob.glob(sys.argv[1]))
P = Image.new('RGB', (1280, 360 * ((len(fs) + 1) // 2)), 'white'); d = ImageDraw.Draw(P)
for i, f in enumerate(fs):
    im = Image.open(f).convert('RGB'); im = im.resize((640, int(640 * im.height / im.width)))
    x, y = (i % 2) * 640, (i // 2) * 360
    P.paste(im, (x, y)); nm = os.path.basename(f)[:-4].replace('_ficha', ''); d.rectangle((x, y, x + 12 + int(d.textlength(nm, font_size=22)), y + 28), fill='black'); d.text((x + 4, y + 2), nm, fill='yellow', font_size=22)
P.save(sys.argv[2], quality=88)
