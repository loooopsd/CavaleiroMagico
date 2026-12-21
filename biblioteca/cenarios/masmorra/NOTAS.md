# Galerias da Coroa

Biblioteca modular de masmorra v1 • Blender 5.2 • 15 de dezembro de 2026

## Abrir e filmar

Abra [masmorra.blend](masmorra.blend) e use a cena Galerias da Coroa. A biblioteca foi exportada com bpy.data.libraries.write para preservar as outras cenas abertas. Ao abrir, o Blender pode escrever "Library file, loading empty scene" no log. O teste em outro processo encontrou a cena correta com 2.405 objetos. Os modelos e texturas são locais. Mantenha o diretório D:\medieval\biblioteca nos caminhos originais.

- [Planta dos três níveis](mapa_masmorra.png) e [grafo em metros](layout.json)
- [Rota do vídeo](previews/rota.jpg) e [todas as câmeras](previews/cameras.jpg)
- [Vistas de referência](../../refs/masmorra_flow_v1/_contato_completo.jpg) e [seleção](../../refs/masmorra_flow_v1/ESCOLHAS.md)
- [Verificação da cena](qa/qa_relatorio.json), [peso](qa/arquivo.json) e [projeção em planta](qa/niveis.png)

Para o vídeo, faça uma cópia da biblioteca ou use Append da cena completa para preservar os controles, a luz e o compositor. A coleção MASMORRA reúne 24 áreas. KIT contém 57 coleções de peças e fica excluída da camada de visualização. CAMERAS contém 38 vistas. ENTRADA inclui gramado próprio e pode ser reposicionada no prado da cidade durante a composição. O terreno ultrapassa a área do portal indicada no mapa.

O arquivo inclui o texto Vistas e fechamento.py. Para reproduzir a compensação de exposição, gama e saturação da prévia ao trocar de câmera, use o módulo abaixo no console do Blender. A troca manual da câmera por si só conserva os valores da vista anterior.

~~~python
import sys
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import vista_masmorra as vm
vm.selecionar('v3_tesouro_zoomout')
vm.fechar(0.0)
~~~

## Percurso e atuação

A rota principal segue +X. O piso começa em Z = 0, passa a −8 m e desce até −11,6 m ao longo de 52 m. A cripta fica em −20 m. O retorno percorre a mesma rota em ordem inversa. Use a escala de 2 m do herói. Os vãos de corrida foram ampliados para 3,2 m. Na galeria estreita o grupo precisa se alinhar.

- Sala do baú — INT_sala_bau_pedestal em (43,6 / 0 / −8). Para liberar a linha central de fuga, abaixe 0,58 m na cópia de animação. O pedestal tem três degraus.
- Piso falso — INT_sala_piso_falso_laje em (79 / 1 / −8,093), separada das outras 35. O fosso de 2,5 m tem sete encaixes numerados. A vista macro está dentro do fosso.
- Rampa — INT_corredor_pedra_botao e INT_corredor_pedra_alcapao são peças independentes. O alçapão ocupa o trecho de 24 a 28 m. A esfera deve parar antes do vão final.
- Câmara de runas — a propriedade de cena fecho varia de 0 a 1 e controla a posição e a escala dos painéis e teto. O vão final entre blocos é 1,23 m. A porta abre com rotação Z de 90° com fecho em zero. A trava gira em X e a alavanca em Y. A posição do rosto deve ser acertada no plano com o personagem presente.
- Galeria estreita — 12 recessos decorativos numerados e dois pontos de fio. Salão — a pilha central INT_salao_tesouro_monticulo pode ser substituída pelo mímico.
- As vistas são estáticas para planejamento. Tochas, poeira, teias, runas, água e gotas usam drivers. Personagens, baú-mímico e demais peças de ação do vídeo pertencem à etapa de assets.

## Imagem e desempenho

EEVEE com a base dia v2 de luz_real, HDRI, exposição por câmera e iluminação local. A contribuição difusa do céu foi reduzida para 0,25. O reservatório de sombras usa 2048 MB e escala de 0,78 para evitar falta de páginas em Full HD. A biblioteca usa 48 amostras. As prévias em previews/final_v2 usam 24 amostras, com 1080 × 1920 nas 13 câmeras do vídeo e 486 × 864 nas demais. O primeiro quadro levou 38 s. As 13 vistas somaram 88,53 s. A mediana após o primeiro foi 3,89 s. O tempo de animação completa depende dos personagens e efeitos.

## Regeneração

Use um arquivo novo no Blender visível. O mapa é gerado por mapa_masmorra.py. Mantenha os dados de calibração de previews/avaliacao2 e previews/avaliacao3. Execute por grupos pelo conector. As chamadas abaixo indicam a ordem. O arquivo de destino precisa ser novo.

~~~python
import sys, importlib
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import kit_masmorra as K
importlib.reload(K)
K.setup()
import build_masmorra as M
importlib.reload(M)
M.build_all()
M.exportar('masmorra_v2.blend')
~~~

## Limites do teste

A validação combina o grafo, limites horizontais do layout, raios em portas, corredores e pontos de apoio, contagem das peças, 41 posições de fechamento e conferência visual de stills. A projeção superior mostra volumes aproximados dos objetos. A verificação de moedas cobre a camada de base. A animação do grupo e as colisões por quadro com personagens e acessórios ainda precisam de teste no arquivo do vídeo. As prévias de trabalho em avaliacao*, luz5 e final_v1 servem para diagnóstico.
