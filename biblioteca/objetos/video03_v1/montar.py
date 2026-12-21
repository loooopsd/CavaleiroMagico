for i,u in enumerate([u for u in s.collection.children[4].objects if u.name.startswith('Inst_Adagas')]):
 sub=b.data.collections.new('Adaga_'+str(i))
 sub.instance_offset=s.collection.children[10].instance_offset
 for w in list(s.collection.children[10].objects)[1+i*4:5+i*4]:sub.objects.link(w)
 u.instance_collection=sub
for u in s.collection.children[3].objects:
 if u.name.startswith('ACC_Cajado'):u.rotation_euler.y=.187
for u in s.collection.children[2].objects:
 if u.name.startswith('ACC_Aljava'):u.location.z+=.17
 if u.name.startswith('ACC_Arco'):u.rotation_euler.y=.29
view(0,0,1,4.24,(0,1,0),'equipados')
def inst(scene,q,pos,scale=1,ang=0):
 x=b.data.objects.new('V03_'+q.name,None);scene.collection.objects.link(x);x.instance_type='COLLECTION';x.instance_collection=q;x.location=pos;x.scale=(scale,)*3;x.rotation_euler.z=ang;return x
room=b.data.scenes.new('03 | Salao mimico')
for u in hall.objects:
 if u.name.startswith(('pilha','GAS','INT_salao_tesouro_monticulo','INT_salao_tesouro_detalhes','INT_salao_tesouro_poeira','Facho','Banho')):continue
 o=u.copy();room.collection.objects.link(o);o.location-=Vector((196,0,-11.6))
for i in [-1,1]:
 for x in [-11,1,12]:
  inst(room,s.collection.children[27],(x,i*8,0),1.35,0 if i==1 else m.pi)
print(len(room.objects),[u.name for u in room.objects if u.parent][:3])
print([(u.name,u.type) for u in s.collection.children[10].objects])
