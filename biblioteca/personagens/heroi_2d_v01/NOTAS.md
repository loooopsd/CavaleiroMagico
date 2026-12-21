# Herói 2D v01 • 16/12/2026

Estudo frontal de corpo inteiro criado no Blender 5.2.3 a partir da [folha original](../../refs/heroi/heroi_ref.jpg). A referência foi usada para medir e desenhar. O arquivo é independente e não usa imagens como textura.

- [Modelo editável](Heroi_2D_v01.blend) · [Render](preview.png) · [Captura do Blender](Blender_v01.png) · [Teste de pose](estudos/teste_pose.png)
- Em `HEROI • Controles`, abra as propriedades personalizadas do objeto para ajustar Piscar, Sorrir e Surpresa de 0 a 1 e Olhar X e Y de −1 a 1. O valor zero em tudo recupera a expressão da folha.
- Para posar, ative as sobreposições da viewport, selecione o esqueleto e entre em Modo de Pose. Use R na vista da câmera. Os 17 ossos controlam 239 peças de curvas. As coleções FIG e ACC separam figurino e acessórios. O lado D é o direito do personagem.
- A coleção Estúdio guarda câmera e papel com sombra fixa para essa pose. Para usar só o personagem, importe a coleção HEROI_base. A arte foi feita para vista ortográfica frontal. Os reflexos são desenhados. A capa tem controle de pose manual. Não há simulação ou vistas de perfil e costas nesta versão.
- Testados o contato dos dois pés com o chão, as margens, os controles faciais e uma pose com rotação de cabeça e antebraço. EEVEE em 1440 × 1800, 64 amostras, 1,01 s. A interseção sobre união das silhuetas preenchidas ficou em 95,7% na comparação com o recorte frontal, com limiar de cinza 140. Essa medida avalia só o contorno externo.
- Os scripts de construção estão em `scripts`, na ordem base, silhueta, peito, cabeca, escudo, acabamento e pose. Foram executados no Blender visível em um espaço de nomes compartilhado. Para editar, basta abrir o .blend.
