"""Pluma térmica 3D. Velocidade em voxels por passo, malha euleriana. 2 passos por quadro."""
from pathlib import Path
import numpy as np,openvdb as v,math,time
D=Path(__file__).resolve().parents[1]/'cenarios'/'masmorra'/'v2'/'gas';D.mkdir(exist_ok=True,parents=True)
N=32;H=64
x,y,z=np.indices((N,N,H),dtype='f');X=x-15.5;Y=y-15.5
U=np.zeros((4,N,N,H),'f');rng=np.random.default_rng(748)
def step(t):
 global U
 a,b,c,q=U
 # Fonte de calor na base, entrada de ar, arrasto e empuxo
 h=t*.19;r=(X-1.15*math.sin(h))**2+(Y-.94*math.cos(.7*h))**2
 src=np.exp(-r/(27+5*math.sin(h*1.3))-(z-3)**2/11)
 q[:]=np.maximum(q,src*(1+.09*math.sin(1.8*h)))
 c+=.57*q;c*=.965
 a+=.067*q*math.sin(h)+.07*np.sin(.32*z-h)*q
 b+=.09*q*math.cos(.93*h)
 for f in [a,b,c]:f+=.185*q*rng.standard_normal(q.shape,dtype='f')
 a*=.96;b*=.96
 # Projeção aproximada de pressão, bordas abertas
 def grad(f,i):return (np.roll(f,-1,i)-np.roll(f,1,i))*.5
 div=grad(a,0)+grad(b,1)+grad(c,2);p=np.zeros_like(div)
 for _ in range(10):
  p[1:-1,1:-1,1:-1]=(p[2:,1:-1,1:-1]+p[:-2,1:-1,1:-1]+p[1:-1,2:,1:-1]+p[1:-1,:-2,1:-1]+p[1:-1,1:-1,2:]+p[1:-1,1:-1,:-2]-div[1:-1,1:-1,1:-1])/6
 for i in range(3):U[i]-=grad(p,i)
 coords=[np.clip(k-U[i],0,k.shape[i]-1.001) for i,k in enumerate((x,y,z))]
 I,J,K=[v.astype('i') for v in coords];idx=(I*N+J)*H+K
 A,B,C=[d-l for d,l in zip(coords,[I,J,K])]
 A=A.astype('f');B=B.astype('f');C=C.astype('f')
 V=U.reshape(4,-1)
 def lerp(u):return V[:,u]*(1-C)+V[:,u+1]*C
 def face(u):return lerp(u)*(1-B)+lerp(u+H)*B
 U=face(idx)*(1-A)+face(idx+N*H)*A
 U[3]=np.maximum(0,U[3]*.949-.004)
 U[3,:,:,0]=0
def sim():
 hist=[];start=time.time()
 for i in range(100):
  step(i*2);step(2*i+1)
  if i>=20:hist.append(U[3].copy())
 for i in range(64):
  q=hist[16+i]
  if i>=48:
   w=.5-.5*math.cos(math.pi*(i-48)/16);q=(1-w)*q+w*hist[i-48]
  q=q*np.clip((63-z)/10,0,1)
  q=np.clip((q-.064)*1.42,0,1).astype('f')
  g=v.FloatGrid();g.name='density';g.gridClass=v.GridClass.FOG_VOLUME
  tr=v.createLinearTransform(voxelSize=.012);tr.postTranslate((-.186,-.186,-.03));g.transform=tr
  g.copyFromArray(np.ascontiguousarray(q));v.write(str(D/f'pluma_{i+1:04d}.vdb'),grids=[g])
 print('VDB',len(list(D.glob('*.vdb'))),g.evalActiveVoxelBoundingBox(),tr.indexToWorld((16,16,3)),time.time()-start)

