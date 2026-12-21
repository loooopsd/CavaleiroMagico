"""produzir.py • fila de produção de qualquer vídeo do canal. Lê video.json. Tudo em segundo plano, retomável.
python produzir.py PASTA refaz 04            abre o cenário, monta, grava e salva a cena 04 no Blender VISÍVEL (porta 9877)
python produzir.py PASTA teste 04 10 50      1 quadro a cada 10 a 50 % + folha teste/folha_04.jpg
python produzir.py PASTA render [02 04] [--pct 100]      render final, pula quadro pronto (recusa .blend mais velho que o roteiro)
python produzir.py PASTA rostos [03]         mede os rostos para a legenda
python produzir.py PASTA falta               o que ainda falta renderizar"""
import sys,json,subprocess as sp,time
from pathlib import Path
EU=Path(__file__).parent; P=Path(sys.argv[1]).resolve(); J=json.load(open(P/'video.json',encoding='utf8')); BL='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'; PONTE=Path('D:/medieval/biblioteca/ferramentas/papel2d/bl.py')
modo=sys.argv[2]; A=sys.argv[3:]; pct=100
if '--pct' in A: i=A.index('--pct'); pct=int(A[i+1]); del A[i:i+2]
cid=lambda c:c['nome'][:2]; cena=lambda n: next(c for c in J['cenas'] if cid(c)==n); arq=lambda c,f: P/'quadros'/f"{cid(c)}_{f-c.get('desl',0):04d}.png"; pronto=lambda p: p.exists() and p.stat().st_size>2000
def velho(c):
    b=P/(c['nome']+'.blend'); R=[q for q in (P/'roteiros').glob(f"*{c.get('roteiro',cid(c))}*.py") if not q.name.startswith('abre')]; return [q.name for q in R if q.stat().st_mtime>b.stat().st_mtime]
def blender(c,pre,qs,pct,am,*x):
    T=time.time(); r=sp.run([BL,'-b',str(P/(c['nome']+'.blend')),'--python',str(EU/'render.py'),'--',str(pre),qs,str(pct),str(am),*x],capture_output=True,text=True,encoding='utf8',errors='replace'); L=[l for l in r.stdout.splitlines()+r.stderr.splitlines() if l.startswith('TOTAL') or 'Error' in l or 'Traceback' in l]; print(c['nome'],L[-3:],round(time.time()-T),'s',flush=True)
if modo=='refaz':
    for n in A:
        for x in ('abre','rc'): r=sp.run([sys.executable,str(PONTE),str(P/f'roteiros/{x}{n}.py'),'1800']); assert r.returncode==0
elif modo=='teste':
    c=cena(A[0]); st=int(A[1]) if len(A)>1 else 12; k=int(A[2]) if len(A)>2 else 50; d=c.get('desl',0); pre=P/f'teste/t{cid(c)}'; (P/'teste').mkdir(exist_ok=True); blender(c,pre,f"{c['q0']-d}-{c['q1']-d}:{st}",k,c.get('amostras',16))
    sp.run([sys.executable,str(EU/'folha.py'),str(P/f'teste/folha_{cid(c)}.jpg'),'8','240',*sorted(str(q) for q in (P/'teste').glob(f't{cid(c)}_*.png'))]); print(P/f'teste/folha_{cid(c)}.jpg')
elif modo=='render':
    for c in [cena(n) for n in A] or J['cenas']:
        v=velho(c); assert not v,f"{c['nome']}.blend é mais velho que {v}: rode refaz"
        d=c.get('desl',0); Q=[f for f in range(c['q0'],c['q1']+1) if not pronto(arq(c,f))]
        for a in range(0,len(Q),10**6):
            if Q: blender(c,P/'quadros'/cid(c),f'{Q[0]-d}-{Q[-1]-d}',pct,c.get('amostras',16),'pular')
elif modo=='rostos':
    for c in [cena(n) for n in A] or J['cenas']: sp.run([BL,'-b',str(P/(c['nome']+'.blend')),'--python',str(EU/'rostos.py'),'--',str(P).replace('\\','/'),cid(c),str(c['q0']-c.get('desl',0)),str(c['q1']-c.get('desl',0)),str(c.get('desl',0))],stdout=sp.DEVNULL)
if modo in('falta','render'):
    for c in J['cenas']: F=[f for f in range(c['q0'],c['q1']+1) if not pronto(arq(c,f))]; print(c['nome'],'faltam',len(F),F[:3])
