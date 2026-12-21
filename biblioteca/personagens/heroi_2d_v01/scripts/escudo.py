group(esc,'mao.E',.114)
E('Escudo • espessura','74777a/5c5d61/35353c',429,368,53.2,69.6,2.9,'1c1514',-2)
E('Escudo • aro',steel,434,367.6,50.7,68.3,2.1,'241d19',-2)
P('Aro • luz','f8faf6/dce3e3/b8bdc0','M384 361 C385 316 423 279 462 312 Q474 325 477 338 Q450 306 429 312 Q399 319 384 361')
P('Aro • reflexo frio','686d74/55555d','M384 365 Q390 421 425 429 Q455 435 478 397 C459 458 382 445 384 365')
P('Aro • filete',glow,'M385 364 C386 320 413 296 439 301 C409 301 390 332 385 364')
E('Escudo • sulco','545358/2f3035',435,367,43.5,60.4,1.7,'251b18',-2.5)
E('Escudo • disco','dde5e6/b5c0c5/919da4/72777c',435.8,366.7,41.7,58.4,ang=-2.5)
P('Disco • sombra','90999f/72767d/61636d','M400 395 Q452 390 476 352 C486 414 429 455 400 395')
P('Disco • meia-luz','a9b5bc/95a1a8','M395 380 Q445 376 474 344 L476 352 Q450 391 401 396')
P('Disco • brilho','f3f8f9/d2dfe3/becbd2','M395 371 C391 341 414 303 440 309 Q453 311 462 324 Q437 358 395 371')
P('Disco • janela',glow,'M400 353 Q403 330 424 317 L419 327 L430 321 Q427 333 412 342 L409 349')
E('Disco • ponto de luz','fffefa',414,334,9,3.4,ang=-49)
E('Disco • faísca','fafefe',427,321,3.6,1.6,ang=-29)
P('Disco • bordo',glow,'M399 392 Q413 425 436 424 Q471 421 477 372 Q474 423 437 426 Q410 426 399 392')
nick(453,365,5,8)
nick(447,373,3,4)
nick(413,378,2,4)
nick(463,333,3,5)
group(studio,None,-.65)
back=P('Papel','f6f1e6/eae5d8/ded9cb','M40 -20 L610 -20 L610 612 L40 612')
def shadow(x,y,w,h,level,name):
 global z
 mm=bpy.data.materials.new(name)
 mm.use_nodes=True
 nt=mm.node_tree
 nt.nodes.clear()
 def nd(k,x,y):
  n=nt.nodes.new('ShaderNode'+k)
  n.location=x,y
  return n
 link=nt.links.new
 tc=nd('TexCoord',-820,50)
 dist=nd('VectorMath',-600,50)
 dist.operation='DISTANCE'
 dist.inputs[1].default_value=(.5,.5,0)
 link(tc.outputs['Generated'],dist.inputs[0])
 ramp=nd('ValToRGB',-370,50)
 cr=ramp.color_ramp
 cr.elements[0].color=(level,level,level,1)
 cr.elements[1].color=(0,0,0,1)
 cr.elements[1].position=.5
 cr.interpolation='EASE'
 link(dist.outputs[1],ramp.inputs[0])
 mix=nd('MixShader',80,20)
 link(ramp.outputs[0],mix.inputs[0])
 link(nd('BsdfTransparent',-150,-150).outputs[0],mix.inputs[1])
 em=nd('Emission',-150,-300)
 em.inputs[0].default_value=rgb('584337')
 link(em.outputs[0],mix.inputs[2])
 link(mix.outputs[0],nd('OutputMaterial',320,20).inputs[0])
 o=E(name,'e1dccf',x,y,w,h)
 o.data.materials[0]=mm
shadow(351,533,118,12,.23,'Sombra • difusa')
shadow(309,532.5,31,5,.5,'Contato.D')
shadow(395,532.5,31,5,.5,'Contato.E')
sc.eevee.taa_render_samples=8
sc.render.resolution_percentage=50
bpy.context.view_layer.update()
for a in bpy.context.screen.areas:
 if a.type=='VIEW_3D':
  v=a.spaces.active
  v.overlay.show_overlays=False
  v.region_3d.view_perspective='CAMERA'
  v.region_3d.view_camera_zoom=1
  v.shading.light='FLAT'
  v.shading.color_type='MATERIAL'
print(len(mats), min(o.location.z+v[1]*o.dimensions.y/2 for o,b in parts for v in [(-1,-1)]))
