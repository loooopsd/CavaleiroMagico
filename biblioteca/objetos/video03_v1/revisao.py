p=s.collection.children[21].objects[1];p.matrix_basis.identity()
jaw.children[-2].data.materials[0]=gold
for u in s.collection.children[27].objects:
 if u.type=='CURVE':u.data.use_fill_caps=True
for i,q in enumerate(s.collection.children):
 for u in q.objects:
  if u.parent==None:
   q.instance_offset=u.location
   break
for i in range(1,5):
 q=s.collection.children[i]
 for u in q.objects:
  if u.name.startswith('mao.') and u.parent:
   print(u.name,u.parent_bone)
def reveal(f):
 for u in s.collection.children[27].objects:
  if u.name.startswith('CTRL_Guela'):u.scale=(f,)*3
reveal(0)
show(27,27,0,40,1,7.6,(-.15,1,-.45),'ouro')
reveal(1)
show(27,27,0,40,1,7.6,(-.15,1,-.45),'tesouro')
show(26,26,0,32,.77,2.34,(-.53,1,-.32),'bau')
h.rotation_euler.x=0
view(0,32,.77,2.34,(-.53,1,-.32),'bau_fechado')
h.rotation_euler.x=-1.05
show(19,21,-.43,18,1.05,5.22,(0,1,-.15),'sala')
show(22,25,0,24,1.42,7.54,(0,1,-.52),'pedra')
show(13,18,.02,14,.41,6.18,(-.15,1,-.54),'piso')
show(1,4,0,0,1,3.92,(0,1,0),'elenco')
print('ok')
