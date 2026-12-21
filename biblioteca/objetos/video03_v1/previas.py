def show(lo,hi,*args):
 for i,q in enumerate(s.collection.children):q.hide_viewport=not lo<=i<=hi
 view(*args)
for u in s.collection.children[11].objects:
 if u.name.startswith('Volta'):
  for p in u.data.splines[0].points:p.co.z*=.16
show(1,4,0,0,1,3.8,(0,1,0),'elenco')
show(5,12,-.26,7,.76,4.75,(.05,1,-.25),'acessorios')
show(13,18,0,14,.41,5.45,(-.15,1,-.54),'piso')
show(19,21,0,18,1.1,4.8,(0,1,-.15),'sala')
show(22,25,0,24,1.42,6.38,(0,1,-.52),'pedra')
show(26,26,0,32,.75,1.94,(-.53,1,-.32),'bau')
show(27,27,0,40,1,6.5,(-.26,1,-.4),'tesouro')
print([(i,q.name) for i,q in enumerate(s.collection.children) if i>20])
