"""legendas do canal: blocos de 1 a 3 palavras, altura escolhida para nunca cobrir rosto
python legenda.py PASTA  → grava qa/legendas.json e imprime os blocos que saíram da altura padrão"""
import json,os
from PIL import Image,ImageDraw,ImageFont
import sys
from pathlib import Path
PASTA=Path(sys.argv[1]).resolve() if len(sys.argv)>1 and Path(sys.argv[1]).is_dir() else Path.cwd(); VJ=json.load(open(PASTA/'video.json',encoding='utf8'))
F=ImageFont.truetype('D:/medieval/biblioteca/fontes/PixelifySans-VF.ttf',100); F.set_variation_by_axes([700]); ADI=.07; FPS=30
ALT=(1060,1180,1300,1440,1560,640)           # alturas possíveis, em ordem de preferência
# trechos em que a altura é decidida à mão para não tapar o objeto de que a fala trata (segundos)
MAO=tuple(tuple(m) for m in VJ.get('legenda_a_mao',()))      # (início s, fim s, altura, motivo)
limpa=lambda w: w.upper().replace('.','').replace(',','').replace('!','').replace(':','').replace('…','')
larg=lambda t: F.getlength(t)+16
def blocos():
    J=json.load(open(PASTA/VJ['tempos'],encoding='utf8'))['falas']; B=[]
    for i,f in enumerate(J):
        W=[(limpa(w['w']),w['t0'],w.get('t1',w['t0']+.2)) for w in f['palavras']]
        if i==0 and VJ.get('gancho_palavra_por_palavra'): B+=[[t,a,f['palavras'][k]['w']] for k,(t,a,b) in enumerate(W)]; continue      # hook aprovado: uma palavra por vez
        k=0
        while k<len(W):
            t,a,_=W[k]; pr=lambda j: (W[j+1][1] if j+1<len(W) else W[j][2]+.25); j=k
            # palavra curta demais para ler sozinha gruda na seguinte
            while j+1<len(W) and (pr(j)-a<.17 or (len(W[j][0])<=3 and j==k and pr(j)-a<.30 and not f['palavras'][j]['w'].endswith((',','.',':','!','?')))) and j-k<2 and larg(t+' '+W[j+1][0])<900 and not f['palavras'][j]['w'].endswith(('.',':','!','?')): j+=1; t+=' '+W[j][0]
            B.append([t,a,f['palavras'][j]['w']]); k=j+1
    return B
def rostos():
    R={}
    for c in [c['nome'][:2] for c in VJ['cenas']]:
        a=PASTA/f'qa/rostos_{c}.json'
        if os.path.exists(a): R.update({int(k):v for k,v in json.load(open(a)).items()})
    return R
def choque(R,f0,f1,y,w):
    """pior cobertura de rosto (fração da altura do rosto) entre os quadros"""
    p=0; x0,x1=.5-w/2160,.5+w/2160; y0,y1=(y-52)/1920,(y+52)/1920
    for f in range(f0,f1+1):
        for k,(a,b,c,d,z) in R.get(f,{}).items():
            if b-a<.035: continue                            # figurante minúsculo no fundo
            if min(b,x1)-max(a,x0)>.01 and min(d,y1)-max(c,y0)>0: p=max(p,min(1,(min(d,y1)-max(c,y0))/(d-c))*(min(b,x1)-max(a,x0))/(b-a))
    return p
def monta():
    B=blocos(); R=rostos(); S=[]; ult=1060
    for i,(t,a,o) in enumerate(B):
        ini=a-ADI; fim=B[i+1][1]-ADI if i+1<len(B) else VJ['quadros']/FPS; f0=max(1,int(-(-ini*FPS//1))+1); f1=min(VJ['quadros'],int(-(-fim*FPS//1)))
        if a<VJ.get('gancho_fim',0)-.1: y=1450 if t in VJ.get('gancho_baixas',()) else 1060; S.append(dict(t=t,f0=f0,f1=f1,y=y,c=0)); continue
        m=next((h for p,q,h,_ in MAO if p<=ini<q),0)
        if m: S.append(dict(t=t,f0=f0,f1=f1,y=m,c=round(choque(R,f0,f1,m,larg(t)),2))); ult=1060; continue
        cand=[(choque(R,f0,f1,y,larg(t)),y) for y in ALT]; livres=[y for c,y in cand if c<=.10]
        y=ult if ult in livres and ult!=1060 and 1060 not in livres else (livres[0] if livres else min(cand)[1]); c=dict((b,a) for a,b in cand)[y]; S.append(dict(t=t,f0=f0,f1=f1,y=y,c=round(c,2))); ult=y
    # evita pular de altura por um bloco só
    for k in range(1,len(S)-1):
        a,b,c=S[k-1],S[k],S[k+1]
        if not any(p<=(b['f0']-1)/FPS<q for p,q,h,_ in MAO) and a['y']==c['y']!=b['y'] and choque(R,b['f0'],b['f1'],a['y'],larg(b['t']))<=.18: b['y']=a['y']
    return S
def desenha(im,txt,y):
    d=ImageDraw.Draw(im); d.text((540,y),txt,font=F,anchor='mm',stroke_width=8,stroke_fill='black',fill='#ffde12'); return im
if __name__=='__main__':
    S=monta(); json.dump(S,open(PASTA/'qa/legendas.json','w',encoding='utf8'),ensure_ascii=False,indent=0); print(len(S),'blocos; mais curto',min((s['f1']-s['f0']+1,s['t']) for s in S),'mais largo',max((int(larg(s['t'])),s['t']) for s in S))
    print('FORA DE 1060:',[(s['t'],round((s['f0']-1)/30,2),s['y'],s['c']) for s in S if s['y']!=1060 and s['f0']>150]); print('AINDA COBRE:',[(s['t'],round((s['f0']-1)/30,2),s['y'],s['c']) for s in S if s['c']>.10]); print(' | '.join(s['t'] for s in S))
