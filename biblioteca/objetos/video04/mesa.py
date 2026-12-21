def anel(nome,x,y,z,r,t,mat):
    return fio(nome,[(x+r*cos(i*tau/16),y+r*sin(i*tau/16),z) for i in range(16)],t,mat,True)
def flores(x,y,z,esc=1):
    cores=[rosa,lilas,laranja,branco]
    for j in range(11):
        a=2.4*j;r=.1*math.sqrt(j/10)*esc
        ponta=(x+r*cos(a),y+r*sin(a),z+(.32+.038*cos(j*1.5))*esc)
        fio('Haste',[(x,y,z),(x+r*cos(a)*.55,y+r*sin(a)*.55,z+.19*esc),ponta],.004*esc,folha)
        for k in range(5):
            b=k*tau/5+j
            pet=bola('Pétala',(ponta[0]+.026*esc*cos(b),ponta[1]+.026*esc*sin(b),ponta[2]+.01*esc),(.028*esc,.018*esc,.02*esc),cores[j%4])
            pet.rotation_euler.z=b
        bola('Miolo',ponta,(.016*esc,)*3,ouro)
grupo('04 • Bule')
torno('Bule azul',(0,0,0),[(0,.08),(.02,.115),(.09,.145),(.16,.14),(.21,.093),(.225,.087)],celeste)
torno('Tampa',(0,0,.224),[(0,.103),(.012,.099),(.029,.072),(.038,.04)],azul)
bola('Pega da tampa',(0,0,.276),(.028,.028,.022),ouro)
fio('Asa do bule',[(.11,0,.18),(.21,0,.207),(.228,0,.13),(.12,0,.069)],.016,azul)
bico=torno('Bico',(0,0,0),[(0,.053),(.055,.043),(.125,.028),(.18,.034),(.184,.023),(.158,.02)],celeste)
bico.location=(-.098,0,.11);bico.rotation_euler.y=-.92
for z,r in [(.039,.128),(.207,.097)]:anel('Filete dourado',0,0,z,r,.004,ouro)
for j in range(12):
    a=j*tau/12
    bola('Pingo de esmalte',(.145*cos(a),.145*sin(a),.116),(.008,.008,.017),azul)
grupo('04 • Xícara')
torno('Pires',(0,0,0),[(0,.075),(.008,.112),(.016,.117),(.019,.105),(.012,.065)],celeste)
torno('Xícara',(0,0,.013),[(0,.042),(.009,.05),(.082,.076),(.09,.078),(.09,.072),(.077,.068),(.017,.038)],branco)
anel('Orla de ouro',0,0,.103,.075,.003,ouro)
torno('Chá âmbar',(0,0,.09),[(0,.071),(.001,.071)],material('Chá','8E431B',.12))
fio('Asa da xícara',[(.067,0,.09),(.114,0,.091),(.118,0,.066),(.055,0,.043)],.009,azul)
grupo('04 • Livro')
for i in [-1,1]:
    capa=caixa('Capa de couro',(i*.122,0,.029),(.25,.32,.025),vinho,.012)
    pg=caixa('Caderno de páginas',(i*.119,0,.047),(.235,.3,.038),pano,.009)
    pg.rotation_euler.y=i*.07
    for j in range(7):
        fio('Tinta no livro',[(i*.025,-.112+j*.033,.074),(i*.10,-.112+j*.033,.069),(i*(.206-.016*(j%3)),-.111+j*.033,.064)],.0018,cabelo)
pg=caixa('Página móvel',(0,0,.077),(.224,.299,.002),pano)
for v in pg.data.vertices:v.co.x+=.112
pg['uso']='Animar rotação Y em torno da lombada.'
grupo('04 • Vaso')
torno('Vaso de faiança',(0,0,0),[(0,.065),(.02,.083),(.1,.1),(.15,.061),(.175,.055),(.18,.065)],azul)
flores(0,0,.12,.88)
grupo('04 • Mesa de chá')
torno('Mesa torneada',(0,0,0),[(0,.29),(.065,.26),(.12,.13),(.27,.063),(.35,.11),(.49,.053),(.64,.12),(.68,.39),(.71,.43),(.745,.41)],madeira)
anel('Marchetaria',0,0,.745,.38,.006,ouro)
for nome,x,y,ang in [('Bule',-.16,.05,-.4),('Xícara',.025,-.22,.25),('Livro',.18,.04,-.6),('Vaso',-.03,.24,0)]:
    inst(nome,colecoes['04 • '+nome],(x,y,.746),ang,.82 if nome=='Livro' else 1)
grupo('04 • Quarto da varanda')
inst('Serviço de chá',colecoes['04 • Mesa de chá'],(-.39,-.83,0))
def assento(x,y):
    for dx in [-.26,.26]:
        for dy in [-.24,.24]:torno('Pé da poltrona',(x+dx,y+dy,0),[(0,.045),(.27,.072)],madeira,16)
    caixa('Assento',(x,y,.35),(.71,.69,.22),rosa,.10)
    caixa('Espaldar',(x,y+.29,.60),(.7,.14,.58),vinho,.06)
    for dx in [-.34,.34]:caixa('Braço da poltrona',(x+dx,y,.51),(.13,.57,.21),rosa,.06)
    alm=caixa('Almofada lavanda',(x,y+.17,.66),(.52,.15,.38),lilas,.065);alm.rotation_euler.x=-.20
assento(.53,-.46)
caixa('Estrado',(1.02,1.04,.29),(1.05,1.68,.35),madeira,.05)
caixa('Colchão',(1.02,1.04,.53),(1.09,1.74,.23),pano,.095)
caixa('Colcha de ameixa',(1.02,.83,.653),(1.11,1.33,.11),vinho,.05)
caixa('Travesseiro',(1.02,1.63,.695),(.81,.36,.14),rosa,.055)
for j in range(4):
    a=.20+j*.36
    parede=caixa('Painel curvo do quarto',(2.42*cos(a),2.42*sin(a),1.31),(.92,.17,2.62),D.materials['Calcário'],.03)
    parede.rotation_euler.z=a+pi/2
for side in [-1,1]:
    v=[];f=[]
    for j in range(19):
        t=j/18
        for i in range(19):
            u=i/18
            x=side*(.94+(u-.5)*(.24+.49*abs(t-.35)))
            v.append((x,1.89+.074*cos(u*tau*4),.09+2.64*t+.037*cos(u*tau*4)*(1-t)))
            if j and i:
                k=j*19+i;f.append((k-20,k-1,k,k-19))
    malha('Cortina plissada',v,f,lilas,liso=True)
    fio('Abraçadeira',[(side*.8,1.81,1.01),(side*.94,1.77,.99),(side*1.09,1.82,1.03)],.018,ouro)
grupo('04 • Manta e cesta')
checker=material('Manta xadrez','B64850')
nt=checker.node_tree
b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
tc=nt.nodes.new('ShaderNodeTexCoord')
sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Object'],sep.inputs[0])
stripes=[]
for axis in ['X','Y']:
    ping=nt.nodes.new('ShaderNodeMath');ping.operation='PINGPONG';ping.inputs[1].default_value=.072
    nt.links.new(sep.outputs[axis],ping.inputs[0])
    step=nt.nodes.new('ShaderNodeMath');step.operation='GREATER_THAN';step.inputs[1].default_value=.036;nt.links.new(ping.outputs[0],step.inputs[0]);stripes.append(step)
add=nt.nodes.new('ShaderNodeMath');add.operation='ADD'
for i,st in enumerate(stripes):nt.links.new(st.outputs[0],add.inputs[i])
mul=nt.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=.5;nt.links.new(add.outputs[0],mul.inputs[0])
mix=nt.nodes.new('ShaderNodeMixRGB');mix.inputs[1].default_value=lr.hexcol('AF3546');mix.inputs[2].default_value=lr.hexcol('FFEAC4');nt.links.new(mul.outputs[0],mix.inputs[0]);nt.links.new(mix.outputs[0],b.inputs[0])
caixa('Manta',(0,0,.009),(1.93,1.37,.018),checker,.008)
for j in range(66):
    y=-.67+j*.0205
    for side in [-1,1]:fio('Franja',[(side*.959,y,.015),(side*.987,y+.001,.018),(side*1.008,y+.007,.012)],.0038,pano)
junco=material('Junco','BF8846');junco2=material('Junco claro','DDA15B')
for j in range(14):
    z=.031+j*.016
    fio('Trama de vime',[(-.51+(.212+z*.12)*cos(a*tau/36),.31+(.145+z*.12)*sin(a*tau/36),z+.003*cos(a*pi)) for a in range(36)],.012,junco if j%2 else junco2,True)
for j in range(30):
    a=j*tau/30
    fio('Montante de vime',[(-.51+(.212+z*.12)*cos(a),.31+(.145+z*.12)*sin(a),z) for z in [.029,.12,.25]],.009,junco)
fio('Alça da cesta',[(-.735,.31,.22),(-.69,.31,.44),(-.51,.31,.54),(-.33,.31,.44),(-.285,.31,.22)],.019,junco)
for x,y,z,r in [(-.60,.30,.23,.079),(-.48,.26,.26,.07),(-.39,.32,.235,.075),(.38,.08,.10,.082)]:
    bola('Maçã',(x,y,z),(r,r,r*.92),material('Casca de maçã','BF3530',.29))
    fio('Talinho',[(x,y,z+r*.71),(x+.009,y,z+r*1.17)],.008,madeira)
bread=bola('Pão dourado',(-.21,-.19,.125),(.20,.11,.12),material('Crosta','D29B55'))
for i in range(4):fio('Talho do pão',[(-.32+i*.055,-.245,.208),(-.33+i*.055,-.19,.235),(-.30+i*.055,-.14,.21)],.006,pano)
malha('Queijo',[(x,y,z) for z in [.018,.134] for x,y in [(.07,-.31),(.34,-.30),(.22,-.09)]],[(2,1,0),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],material('Queijo','EAB750'))
inst('Bule de piquenique',colecoes['04 • Bule'],(.62,.36,.02),-.3)
inst('Xícara',colecoes['04 • Xícara'],(.56,-.19,.022))
