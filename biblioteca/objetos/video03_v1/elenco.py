base=hero.children['HEROI_base'];fig=hero.children['FIG_aventureiro']
rig=next(o for o in base.all_objects if o.type=='ARMATURE')
ink=mat('Contorno','301C20');hair=mat('Cobre','AA5229');lining=mat('Forro','274065')
def patch(n,P,y,M,a,edge=.013):
 def piece(Q,Y,col):
  o=mesh(n,[(x,Y,z) for x,z in Q],[list(range(len(Q)))],col,r,0)
  o.parent_type='BONE';o.parent_bone=a;o.matrix_parent_inverse=(r.matrix_world @ r.pose.bones[a].matrix @ __import__('mathutils').Matrix.Translation((0,r.pose.bones[a].length,0))).inverted() @ r.matrix_world
 if edge:
  x=sum(p[0] for p in P)/len(P);z=sum(p[1] for p in P)/len(P)
  piece([(u+edge*(u-x)/max(.04,abs(u-x),abs(v-z)),v+edge*(v-z)/max(.04,abs(u-x),abs(v-z))) for u,v in P],y+.003,ink)
 piece(P,y,M)
def oval(x,z,w,h):return [(x+w*m.cos(i*m.pi/16),z+h*m.sin(i*m.pi/16)) for i in range(32)]
s.collection.children.unlink(hero)
for j,(name,col,col2) in enumerate([('Cavaleiro','206474','A62D37'),('Elfa','719848','395831'),('Maga','533879','34477E'),('Ladino','785944','4D3C33')]):
 group('FIG03_'+name,(j-1.5)*1.35)
 old=r;c.objects.unlink(old);r=rig.copy();r.data=rig.data.copy();r.name='Rig_'+name;c.objects.link(r);r.location=old.location;r.animation_data_clear()
 for pb in r.pose.bones:pb.matrix_basis.identity()
 b.context.view_layer.update()
 cloth=mat(name+'_tecido',col);cape=mat(name+'_manto',col2)
 for u in list(base.all_objects)+list(fig.objects):
  if u==rig:continue
  if u in list(fig.objects):
   if u.name.startswith(('pocao','rolha')):continue
   if j and not u.name.startswith(('tunica','cinto','fivela','bolsa')):continue
  o=u.copy();c.objects.link(o)
  if u.parent==rig:o.parent=r
  elif not u.parent:o.location.x+=old.location.x
  for mod in o.modifiers:
   if mod.type=='ARMATURE':mod.object=r
  if o.type=='MESH':
   o.data=u.data.copy()
   for slot in o.material_slots:
    ma=slot.material
    if not ma:continue
    if ma.name.startswith('fig_tunica'):slot.material=cloth
    elif ma.name.startswith('fig_capa'):slot.material=cape
    elif ma.name.startswith('fig_aco'):slot.material=iron if 'escuro' in ma.name else tex(mat('Aco polido','BECADC',.64),'rusty_metal_02',.18)
    elif ma.name.startswith('fig_fivela'):slot.material=gold
 if not j:continue
 H='head';T='spine'
 patch('Gola',[(-.245,1.13),(.245,1.13),(.29,1.0),(.045,.87),(-.28,1.02)],-.175,cape,T)
 patch('Dobra',[(-.24,1.045),(.03,.93),(.265,1.06),(.035,.9)],-.183,cloth,T,0)
 if j!=2:
  sign=1 if j==3 else -1
  patch('Capuz',[(sign*x,z) for x,z in [(-.28,1.15),(-.33,1.33),(-.29,1.56),(-.17,1.7),(.01,1.75),(.19,1.71),(.38,1.55),(.28,1.56),(.33,1.31),(.24,1.1),(0,1.04)]],-.207,cape,H)
  patch('Borda',[(-.29,1.24),(-.315,1.41),(-.22,1.61),(-.06,1.72),(.12,1.69),(.28,1.53),(.3,1.27),(.20,1.46),(.06,1.535),(0,1.49),(-.125,1.56),(-.22,1.46)],-.319,cloth,H)
 if j==1:
  for i in [-1,1]:
   patch('Orelha',[(i*x,z) for x,z in [(.22,1.37),(.425,1.45),(.365,1.32),(.235,1.26)]],-.34,mat('Marfim elfa','FFE0BF'),H)
   patch('Franja',[(i*x,z) for x,z in [(.01,1.55),(.16,1.55),(.25,1.42),(.205,1.24),(.185,1.41)]],-.33,hair,H,.006)
  patch('Tranca',[(-.23,1.37),(-.38,1.2),(-.36,.97),(-.46,.78),(-.28,.83),(-.2,1.02)],.03,hair,H)
  patch('Correia',[(-.24,1.07),(-.19,1.1),(.23,.7),(.18,.655)],-.196,ink,T,0)
 if j==2:
  patch('Capa',[(-.24,1.11),(.24,1.11),(.46,.29),(.13,.21),(-.41,.25)],.06,cape,T)
  patch('Chapeu',[(-.295,1.55),(-.17,1.91),(-.08,2.02),(.09,2.04),(.295,1.88),(.26,1.79),(.12,1.88),(.26,1.56)],-.33,cloth,H)
  patch('Faixa',[(-.27,1.55),(-.21,1.69),(.208,1.65),(.255,1.53)],-.35,cape,H)
  patch('Aba',[(x,z+.145*x) for x,z in oval(0,1.56,.55,.069)],-.37,cloth,H)
  patch('Cristal',[(-.04,1.605),(0,1.68),(.04,1.605),(0,1.55)],-.39,aqua,H,.006)
 if j==3:
  patch('Sobrepeliz',[(-.3,1.08),(0,1.02),(.3,1.08),(.34,.91),(.17,.86),(0,.79),(-.32,.93)],-.189,cloth,T)
  patch('Bolso',oval(-.21,.59,.083,.095),-.18,cape,T)
print([(q.name,len(q.objects)) for q in s.collection.children])
