group('Fosso',-3,14)
for i in range(7):
 x=(i-3)*.225
 box('Base',x,0,.045,.19,.19,.09,dark)
 rod('Espeto',(x,0,.09),(x,0,.64),.071,iron,.049,k=7)
 rod('Agulha',(x,0,.64),(x,0,.99),.049,iron,.002,k=7)
group('Piso_falso',-1.28,14)
for i in range(-1,2):
 for j in range(-1,2):box('Piso_movel' if i==j==0 else 'Laje',i*.475,j*.475,.08,.47,.47,.16,pale if i==j==0 else stone,w=.034)
group('Botao',.06,14)
box('Pedestal',0,0,.08,.81,.81,.16,stone,w=.06)
for z,R,M in [(.16,.31,dark),(.21,.255,gold),(.26,.21,wood)]:rod('Botao',(0,0,z),(0,0,z+.063),R,M,k=12)
group('Alavanca',1,14)
box('Placa',0,0,.49,.36,.13,.82,wood,w=.055)
disc('Eixo',0,-.11,.43,.16,gold,.18)
ctrl=obj('CTRL_Alavanca',None,(0,-.22,.43),r)
rod('Braco',(0,0,0),(-.24,0,.44),.042,iron,a=ctrl)
ball('Punho',(-.24,0,.44),(.092,)*3,wood,a=ctrl)
group('Trava',1.94,14)
for i in [-1,1]:
 box('Placa',i*.16,0,.49,.31,.09,.48,wood,w=.04)
 box('Anel',i*.16,-.09,.49,.09,.13,.22,gold)
rod('Ferrolho',(-.34,-.16,.49),(.34,-.16,.49),.053,iron)
group('Fio',3.13,14)
for i in [-1,1]:
 rod('Poste',(i*.61,0,0),(i*.61,0,.45),.079,wood)
 for z in [0,.31,.41]:rod('Anel',(i*.61,0,z),(i*.61,0,z+.041),.092,gold)
line('Fio',[(-.61,0,.32),(.61,0,.32)],.006,pale)
group('Dardos',-3,18)
for i in range(12):
 x=(i%6-2.5)*.23;z=i//6*.53
 a=obj('Dardo_%02d'%(i+1),None,(x,0,z),r)
 rod('Haste',(0,0,.04),(0,0,.36),.015,wood,a=a)
 rod('Bico',(0,0,.32),(0,0,.46),.043,iron,.001,a,k=6)
 for j in [-1,1]:ball('Pluma',(j*.024,0,.082),(.023,.012,.079),red,a=a)
group('Sala_runica',.16,18)
for i in [-1,1,0]:
 a=obj(['Teto','Parede_D','Parede_E'][i],None,(i*1.15,0,1 if i else 2.15),r)
 box('Bloco',0,0,0,1.06 if i else 3.4,.23 if i else 1.3,1.92 if i else .17,stone,a,.06)
 if i:
  for j in [-1,1,0]:
   for k in [-1,1]:
    x=j*.31;z=k*.42
    line('Runa',[(x,-.126,z-.21),(x,-.126,z+.21),(x+.125,-.126,z+.07),(x-.102,-.126,z-.08),(x+.09,-.126,z-.17)],.015,aqua,a)
 else:
  for j in [-1,1]:line('Sigilo',[(-.51,j*.32,-.095),(0,0,-.095),(.51,j*.32,-.095)],.022,aqua,a)
group('Peitoral_furado',2.7,18)
plate=next(o for o in s.collection.children[1].objects if o.name.startswith('peitoral.'))
o=plate.copy();o.data=plate.data.copy();c.objects.link(o);o.parent=r;o.parent_type='OBJECT';o.matrix_parent_inverse.identity();o.location=(0,0,0)
cut=rod('Recorte',(.106,-.32,.967),(.106,.05,.967),.035,black,k=12)
cut.hide_render=True;cut.display_type='WIRE';cut.hide_set(True)
mod=o.modifiers.new('Abertura','BOOLEAN');mod.operation='DIFFERENCE';mod.object=cut
ring((.106,-.146,.967),.038,.006,iron)
disc('Sombra',.106,-.06,.967,.036,black,.008)
print(len(s.objects))
