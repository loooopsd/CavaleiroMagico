# Colina da Torre • Cavaleiro Mágico

17/12/2026 • Blender 5.2 • EEVEE • metros • 30 fps

[Referências do Flow](ref/folha_v02.jpg) · [Seleção por área](ref/ESCOLHAS.md) · [Câmeras de teste](folha.jpg)

## Uso

A cena foi exportada por bpy.data.libraries.write. O aviso de abertura de biblioteca é esperado. Para um vídeo, usar Append da cena inteira ou salvar uma cópia. Manter D:/medieval/biblioteca/ disponível para as texturas, modelos e HDRI. Original do herói preservado.

A porta está voltada para -Y. A origem fica no eixo da torre. O fuste mede 5,50 m de diâmetro. A ponta do mastro fica a 65 m e a varanda a 54,30 m. As janelas são elementos de fachada com fundo escuro. O peitoril do terceiro andar está a 18 m e a poça fica em (3,55, -2,57). A saída da queda deve passar além da borda do apoio. O piquenique fica a leste, perto de (15, -3).

|Câmeras CAM_|Função|
|---|---|
|colina, aerea, planta|Apresentação e orientação|
|entrada, serenata, trilha|Terreiro, ação e contraplano do caminho|
|parede, pombo, lama|Escalada, apoio e impacto|
|varanda, vista|Coroamento e olhar sobre o vale|
|piquenique, despedida|Gramado e saída|
|clareira, mirante, riacho|Locações independentes para outros episódios|

Coleções 04 e 05 contêm a torre. Ao ocultá-la, desativar também a 11 de trepadeiras e, conforme o plano, o terreiro e a lama da 01. As árvores usam LOD1 do Poly Haven. A bandeira, a copa, a grama e a superfície da água têm movimento. A vegetação de parede usa folhagem de sorrel para representar a trepadeira. A etapa 2 acrescenta o quarto e a mobília da varanda. O respingo de impacto depende do tempo de queda e entra na animação.

## Materiais

Mapas locais do Poly Haven com projeção por objeto. Calcário e molduras usam castle_brick_01, muro old_stone_wall, telhas roof_slates_02, madeira medieval_wood, ferragens rusty_metal_02 e bandeira rough_linen. Terreno com leafy_grass, stony_dirt_path e mossy_rock. [Brown Mud 03](https://polyhaven.com/a/brown_mud_03) tem quatro mapas JPG em 2K validados. A poça usa cor e relevo com rugosidade baixa. O normal GL também está disponível.

## Conferência

qa_colina.py mede a distância ao terreno real, as fiadas do muro, câmeras, árvores e passagem. test.py verifica arquivos, materiais, projeção da torre e alinhamento da queda antes de renderizar. O qa_cidade.py original usa o layout e as ruas fixas da vila, por isso a checagem específica da colina é a relevante aqui. Não confundir teste de cenário vazio com validação de contatos dos atores.

Os scripts numerados são o registro da construção na sessão visível, em sequência no mesmo dicionário Python. Não é preciso executá-los para abrir o cenário.

## Abrir a versão de trabalho

[Colina da Torre v05](colina_torre_v05.blend) · [QA geométrico](qa.json) · [Contatos](contatos.json)

No console do Blender, com a cena da torre ativa, executar o trecho abaixo. Trocar o nome para navegar pelas demais câmeras. Isso ajusta luz e grama sem renderizar. Para uma tomada contínua, manter a direção de luz fixa no mundo e recalcular a cobertura de grama para a trajetória.

~~~python
import sys
sys.path.insert(0,'D:/medieval/biblioteca/cenarios/colina_torre')
import vista_colina as vc
vc.selecionar('piquenique','dia')
# Para a última fala
vc.selecionar('despedida','tarde')
~~~

A coleção 15 complementa as bordas, a 16 faz o preenchimento difuso do vale e a 17 contém volumes de nuvens com deslocamento animado. O modo sólido mostra os volumes como caixas de arame. Usar a vista renderizada para avaliar a luz. As prévias em previews/ são testes sem elenco, a 25% e 10 amostras, exceto o plano geral a 50% e 24 amostras. A planta é uma câmera técnica.


## Resultado de 17/12

O arquivo v05 foi reaberto em processo independente. QA de contatos e estrutura sem ocorrências nos testes definidos. São 3.643 objetos e 16 câmeras. Lote de prévias em 84,1 s, incluindo 35,5 s do plano geral. [Medições](luz_v05.txt) e [tempos](teste5.log). Plano geral com L* 65,3 e desvio 18,2. Realces frios no céu. Aérea, varanda e vista do alto ficaram abaixo de L* 60. Rever contraste da trilha e dos detalhes de fachada na composição com atores. O teste não cobre movimento nem o contato de personagens.

## Versão de produção de 17/12/2026

Abrir [colina_torre_v09.blend](colina_torre_v09.blend). Usar `vista_vila.selecionar('colina')` no lugar do seletor da v05, com o mesmo diretório no sys.path. A seleção restaura HDRI, sol, grama e compositor. A varanda tem quarto e serviço de chá. As câmeras cha, livro e manta cobrem os adereços. O riacho tem cascalho, seixos e água com transmissão, Fresnel e normal animada. Ver as câmeras riacho e leito.

Na v05, o plano geral ocultava a grama e a textura da cantaria perdia definição pela mistura com uma cor uniforme. O seletor de câmeras e o teste de render aplicavam o compositor por caminhos diferentes. A revisão recuperou grama, albedo e relevo, reduziu o preenchimento e recompôs o flare por câmera. A medição do plano geral passou de L* 65,3 e desvio 18,2 para L* 65,7 e desvio 20,9. Em um recorte fixo da fachada (x 238–298, y 260–639 na imagem redimensionada para 540×960), o desvio subiu de 15,7 para 24,9. A fachada original já tinha realces quentes. A diferença mais forte estava na separação em relação às sombras. O enquadramento de detalhe cantaria é sombreado. A câmera entrada mostra a luz direta na alvenaria.

[Prévias finais](previews_v09/) · [Biblioteca do episódio](../../objetos/video04/NOTAS.md)

## 18/12/2026 · revisão do fundo e do chá

Abrir colina_torre_v12.blend. Usar vista_v10.selecionar('cha') ou o nome da câmera sem CAM_ para reinstalar compositor, luz e grama. Para tomada contínua fixar o sol e atualizar o flare com a câmera em movimento. O seletor prepara cada plano individual. Manter o passe Mist ativo. Desfoque com máscara de distância normalizada começa a 78 m e atinge força total a 156 m, incluindo o céu. Afastamento geométrico progressivo a partir de 65 m. Não houve edição da água. Ver previews_v10/folha.jpg para o teste da serra. Os testes reduzidos usam raio calculado antes de reduzir a resolução, portanto a suavidade aparente varia com a resolução. Conferir na câmera final.

Quarto da varanda é instância de 04 • Quarto da varanda. Na v12 trabalhar na coleção local, preservar a instância. Linho Poly Haven rough_linen local, mapas de albedo, rugosidade e relevo. Caimento e brisa por shape key cíclica com pontos presos no topo e faixa de amarração. Movimento artístico, sem simulação de tecido. A nova poltrona altera o nível do assento, testar a pose da princesa antes de animar. Arquivo base de objetos v02 continua com a varanda antiga. Não substituir a coleção da v12 pela antiga.
