import bpy,math
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene
p=Path('D:/medieval/biblioteca/cenarios/colina_torre')
agua=s.objects['Água corrente'].data.materials[0]
nt=agua.node_tree
bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
angulo=nt.nodes.new('ShaderNodeLayerWeight')
rampa=nt.nodes.new('ShaderNodeValToRGB')
rampa.color_ramp.elements[0].color=(.31,.31,.31,1)
rampa.color_ramp.elements[1].color=(.79,.79,.79,1)
nt.links.new(angulo.outputs['Fresnel'],rampa.inputs[0])
nt.links.new(rampa.outputs[0],bs.inputs['Alpha'])
leito=s.objects['Leito de cascalho']
for v in leito.data.vertices:
    x,y,z=v.co
    if z < -8.79:
        fundo=-8.96+.056*math.sin(7*y+x*.62+.43*math.sin(x*1.7))
        v.co.z=max(z,fundo)
pedra=leito.data.materials[0]
mix=next(n for n in pedra.node_tree.nodes if n.type=='MIX_RGB' and n.blend_type=='MIX')
mix.inputs[0].default_value=.36
mix.inputs[2].default_value=(.69,.51,.31,1)
for o in s.objects:
    if o.name.startswith('Seixo submerso'):
        x,y,z=o.location
        o.location.z=max(z,-8.95+.056*math.sin(7*y+x*.62+.43*math.sin(x*1.7)))
cam=s.objects['CAM_leito'];cam.location=(-5.05,-43.16,-6.79)
cam.rotation_euler=(Vector((-4.48,-45.04,-8.92))-cam.location).to_track_quat('-Z','Y').to_euler()
s.name='Colina da Torre • v09'
bpy.data.libraries.write(str(p/'colina_torre_v09.blend'),{s},fake_user=True,compress=True)
