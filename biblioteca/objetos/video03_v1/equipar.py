def equip(j,k,boneName,pos,angle=0,scale=1,shift=(0,0,0)):
 q=s.collection.children[j];rig=q.objects[0]
 ref=s.collection.children[k]
 anchor=b.data.objects.new('ACC_'+ref.name,None);q.objects.link(anchor)
 anchor.parent=rig;anchor.parent_type='BONE';anchor.parent_bone=boneName
 from mathutils import Matrix
 anchor.matrix_parent_inverse=(rig.pose.bones[boneName].matrix @ Matrix.Translation((0,rig.pose.bones[boneName].length,0))).inverted()
 anchor.location=pos;anchor.rotation_euler.y=angle;anchor.scale=(scale,)*3
 u=b.data.objects.new('Inst_'+ref.name,None);q.objects.link(u);u.instance_type='COLLECTION';u.instance_collection=ref;u.parent=anchor;u.location=shift
 return anchor
equip(1,5,'hand.R',(-.33,-.31,.605),0,.79)
equip(2,8,'hand.L',(.316,-.303,.60),-.19,.8,(0,0,-.67))
equip(2,9,'spine',(-.11,.145,.48),-.42,.82)
equip(3,7,'hand.L',(.343,-.34,.606),.09,1.04,(-.04,0,-.53))
for side,sign in [('L',1),('R',-1)]:equip(4,10,'hand.'+side,(sign*.316,-.33,.60),sign*-.21,.66,(-sign*.136,0,-.66))
show(1,4,0,0,1,4.24,(0,1,0),'equipados')
print([(u.name,u.instance_offset[:]) for u in list(s.collection.children)[5:8]])
