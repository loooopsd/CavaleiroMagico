# Galerias da Coroa v2

Abra [masmorra_v2.blend](../masmorra_v2.blend) e use o modo Renderizado do EEVEE. Mantenha a pasta gas com os 64 arquivos OpenVDB e os caminhos locais da biblioteca. As outras cenas da sessão estão preservadas na cópia antes_da_revisao.blend. A v1 continua disponível.

A comparação com a v1 revelou uma transformação em grupo com escala negativa em 2.345 objetos. A revisão restaurou as transformações e corrigiu a posição da decoração. [Comparação](alteracoes.json) · [Antes](antes.json) · [Depois](final.json) · [Testes](qa/qa_relatorio.json)

Foram testados 593 objetos e grupos de detalhes contra paredes, arcos, pilares e vigas das respectivas áreas. Dos 337 pares iniciais, restam sete junções da alvenaria da cisterna com arcos. A verificação não cobre todas as combinações entre objetos decorativos.

[54 materiais com mapas locais](texturas.json). Parte deles usa a imagem no relevo e mantém a cor original. Água com transparência por ângulo de visão e ondulações animadas. Gás simulado em sequência cíclica de 64 quadros, compartilhada em três fases. Em planos muito próximos pode aparecer a grade volumétrica do EEVEE.

[Placa e canto](fim/placa.png) · [Tocha](fim/tocha.png) · [Vela](fim/vela.png) · [Cisterna](agua2/agua.png) · [Cascata](agua2/esgoto_gruta.png)
