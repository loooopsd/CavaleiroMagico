import sys,glob,os,re
from PIL import Image,ImageDraw,ImageFont
from concurrent.futures import ThreadPoolExecutor
def folha(files,out,cols=8,w=240,rot=True,q=85):
    files=[f for f in files if os.path.exists(f)]
    def ld(f):
        im=Image.open(f).convert('RGB')
        h=round(im.height*w/im.width)
        return im.resize((w,h),Image.LANCZOS)
    with ThreadPoolExecutor(8) as ex: ims=list(ex.map(ld,files))
    h=max(i.height for i in ims)
    rows=-(-len(ims)//cols)
    S=Image.new('RGB',(cols*w,rows*(h+18)),(20,20,20));d=ImageDraw.Draw(S)
    for k,(f,i) in enumerate(zip(files,ims)):
        x=(k%cols)*w;y=(k//cols)*(h+18)
        S.paste(i,(x,y+18));m=re.findall(r'(\d+)\.(?:png|jpg)$',f)
        n=int(m[0]) if m else k
        d.text((x+4,y+3),f'{n}  {(n-1)/30:.2f}s',fill=(255,255,0))
    S.save(out,quality=q);print(out,S.size)
if __name__=='__main__':
    pat,a,b,st,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
    cols=int(sys.argv[6]) if len(sys.argv)>6 else 8
    w=int(sys.argv[7]) if len(sys.argv)>7 else 240
    folha([pat%i for i in range(a,b+1,st)],out,cols,w)
