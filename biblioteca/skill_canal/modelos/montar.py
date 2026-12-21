"""monta qualquer vídeo do canal: quadros + legenda + mix → mp4 1080x1920. Lê video.json da pasta de produção
python montar.py PASTA saida.mp4 [mix.wav]      monta e confere (duração, quadros pretos ou repetidos, volume e pico)
python montar.py PASTA --folha saida.jpg a b passo [colunas]      só uma folha de quadros já com legenda"""
import sys,json,os,subprocess as sp
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw
AQUI=Path(sys.argv.pop(1)).resolve() if len(sys.argv)>1 and Path(sys.argv[1]).is_dir() else Path.cwd(); import legenda as L; J=json.load(open(AQUI/'video.json',encoding='utf8'))
FF='D:/ffmpeg/ffmpeg-8.0-full_build/bin/'; N=J['quadros']; W,H=1080,1920
def arq(f):
    c=next(c for c in J['cenas'] if c['q0']<=f<=c['q1']); return AQUI/'quadros'/f"{c['nome'][:2]}_{f-c.get('desl',0):04d}.png"
def quadro(f):
    d=arq(f).read_bytes(); assert d[-8:-4]==b'IEND',('quadro cortado (queda de energia?), apagar e renderizar de novo',arq(f)); im=cv2.imdecode(np.frombuffer(d,np.uint8),cv2.IMREAD_COLOR); assert im is not None,arq(f)
    if im.shape[:2]!=(H,W): im=cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC)
    return cv2.cvtColor(im,cv2.COLOR_BGR2RGB)
CAM={}
def camada(txt):
    if txt not in CAM:
        im=Image.new('RGBA',(W,200),(0,0,0,0)); ImageDraw.Draw(im).text((540,100),txt,font=L.F,anchor='mm',stroke_width=8,stroke_fill='black',fill='#ffde12'); a=np.asarray(im).astype(np.float32); CAM[txt]=(a[...,:3],a[...,3:]/255)
    return CAM[txt]
def legenda(im,f,S):
    for s in S:
        if s['f0']<=f<=s['f1']:
            c,a=camada(s['t']); y=s['y']-100; r=im[y:y+200].astype(np.float32); im[y:y+200]=(r*(1-a)+c*a+.5).astype(np.uint8); break
    return im
def folha(saida,a,b,passo,col=12,w=160):
    S=L.monta(); h=w*16//9; Q=list(range(a,b+1,passo)); lin=-(-len(Q)//col); F_=np.zeros((lin*(h+16),col*w,3),np.uint8)
    for k,f in enumerate(Q):
        im=cv2.resize(legenda(quadro(f),f,S),(w,h),interpolation=cv2.INTER_AREA); y,x=(k//col)*(h+16),(k%col)*w; F_[y+16:y+16+h,x:x+w]=im; cv2.putText(F_,f'{f} {(f-1)/30:.2f}s',(x+3,y+12),0,.38,(255,255,0),1,cv2.LINE_AA)
    cv2.imwrite(saida,cv2.cvtColor(F_,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,90])
def confere(mp4):
    i=json.loads(sp.check_output([FF+'ffprobe','-v','error','-show_entries','stream=codec_type,codec_name,width,height,r_frame_rate,duration,nb_frames,sample_rate,channels','-show_entries','format=duration,size','-of','json',str(mp4)])); v,a=i['streams'][0],i['streams'][1]
    e=sp.run([FF+'ffmpeg','-hide_banner','-nostats','-i',str(mp4),'-af','ebur128=peak=true','-vn','-f','null','-'],capture_output=True,text=True,encoding='utf8',errors='replace').stderr; r=e[e.rfind('Summary'):]
    g=lambda k,u: float(r[r.find(k)+len(k):].split(u)[0].strip()); print('VÍDEO',v['codec_name'],v['width'],v['height'],v['r_frame_rate'],v['nb_frames'],'quadros |',a['codec_name'],a['sample_rate'],'| duração',i['format']['duration'],'s |',round(int(i['format']['size'])/1e6,1),'MB | volume',g('I:','LUFS'),'LUFS | pico',g('Peak:','dBFS'),'dBTP')
    assert int(v['nb_frames'])==N and 60<=float(i['format']['duration'])<=65
def main(saida,mix):
    saida=AQUI/saida; assert not saida.exists(),f'{saida} já existe: usar outro número'; S=L.monta(); falta=[f for f in range(1,N+1) if not arq(f).exists()]; assert not falta,('faltam',falta[:9],len(falta)); saida.parent.mkdir(exist_ok=True)
    p=sp.Popen([FF+'ffmpeg','-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','pipe:0','-i',str(mix),'-map','0:v','-map','1:a','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','256k','-movflags','+faststart',str(saida)],stdin=sp.PIPE)
    ant=None; M=[]; DL=[]
    for f in range(1,N+1):
        im=quadro(f); g=cv2.resize(cv2.cvtColor(im,cv2.COLOR_RGB2GRAY),(135,240),interpolation=cv2.INTER_AREA).astype(np.float32); M.append(g.mean()); DL.append(99 if ant is None else np.abs(g-ant).mean()); ant=g; p.stdin.write(legenda(im,f,S).tobytes())
    p.stdin.close(); assert p.wait()==0
    print('PRETOS',[i+1 for i,m in enumerate(M) if m<8],'| REPETIDOS',[i+1 for i,d in enumerate(DL) if d<.02],'| SALTOS (cortes)',[(i+1,round(float(d),0)) for i,d in enumerate(DL) if 38<d<99]); confere(saida)
if __name__=='__main__':
    if sys.argv[1]=='--folha': folha(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]),*(int(x) for x in sys.argv[6:8]))
    elif sys.argv[1]=='--confere': confere(sys.argv[2])
    else: main(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else AQUI/J['mix'])
