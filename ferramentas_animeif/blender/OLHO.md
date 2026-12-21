# O "olho": verificação espacial automática (desde 07/11/2026)

Eu (Claude) não tenho noção de espaço: posiciono tudo por coordenada e conferia olhando miniaturas de um ângulo só.
O olho mede a geometria REAL do Blender e diz, com tempo e objeto, o que está errado. É o par do "ouvido"
(`audio/ouvido/`). **Rodar em toda seção antes do render final** (regra 8b/9b de `pesquisa/03-regras-de-estilo.md`).

## Como rodar
```
blender -b --factory-startup -P blender/secoes/secXX.py -- audio/secXX/timeline.json olho [passo] [partes|vistas]
```
- `passo`: de quantos em quantos quadros medir (padrão 6 = 0,2 s; use 3 para conferência fina de um trecho).
- `partes`: só algumas partes (`A,C`). Acrescente `vistas` para gerar as vistas de cada alerta.
- Saída: `renders/olho/secXX.txt` (RESUMO por problema + DETALHE, com o tempo no vídeo completo) e `secXX.json`.
- Vistas (`vistas`): `renders/olho/vistas/<sec>_<parte>_<t>_<tipo>.png` = câmera do plano + frente + lado + cima,
  objetos do alerta em vermelho. Um ângulo só esconde profundidade; três mostram.

## O que ele mede (automático, sem anotar nada)
| tipo | o que é | como mede |
|---|---|---|
| penetracao | malha atravessando malha (personagem × cenário, × outro personagem, prop × cabeça) | vértices de A atrás da superfície de B (BVH, malha crua sem a casca de contorno); profundidade em cm |
| cabelo | cabelo furando camada que cobre (bandagem, máscara, capuz, tenugui) | quanto o cabelo sai por fora da camada, raio a partir do centro da cabeça |
| apoio | personagem flutuando/afundado; objeto solto no ar | personagem: raio para baixo do ponto mais baixo (sentado/deitado: o tronco). Objeto: apoiado embaixo do CENTRO ou em 3 dos 5 pontos da base, ou preso a algo grande (parede, poste). Encostar só em outras peças pequenas NÃO conta |
| apoio (carregado) | prop filho do personagem (tábua, pilha de livros, papel) | tem que estar NA MÃO ou apoiado por baixo (ombro, colo); e não pode atravessar o corpo de quem carrega |
| cabeca | cabeça virada > 70° em relação ao corpo | frente da cabeça × frente do tronco (3D) |
| rosto | rosto voltado para a câmera e tapado (papel, livro, outro personagem) | raios da câmera até 3 pontos do rosto |
| camera | câmera dentro ou a < 8 cm de uma malha | ponto mais próximo + lado da normal |
| espaco | personagens colados | distância entre as cabeças < soma dos raios × 1,12 |
| rumo | andar devagar demais / ir e voltar sem rumo | trilha do ROOT ao longo da parte |
| escrita | (via `D.write_on`) a letra nasce longe de qualquer mão/ferramenta | distância da letra que está nascendo à mão mais próxima |

Convenções que o olho usa (e que eu errava): **frente do personagem = −Y local**; `facing_deg=0` olha para −Y,
`facing_deg=180` olha para +Y. Peças com nome `<Personagem>_...` ou filhas do ROOT são do personagem.

## Anotações (nas cenas, `from lib import olho`)
- `olho.olha_para(ch, alvo, t0, t1)` — o CORPO tem que estar virado para o alvo (pega "de costas, só gira a cabeça").
- `olho.contato(a, b, t0, t1)` — a encosta em b (punho no punho, mão no papel, pé no degrau).
- `olho.rosto_visivel(ch, t0, t1)` — confere o rosto mesmo pequeno na tela.
- `olho.permitir(obj_ou_regex, 'penetracao'|'apoio'|...)` — exceção INTENCIONAL (cair dentro do cesto, pedra
  flutuando de propósito). `D.floaty` já marca as pedras dele.

## Calibração (07/11, contra os 15 erros visuais do feedback da v2)
Pegou os 15, no tempo certo e com medida: travesseiro (cabelo 20 cm dentro), mão do giz longe da letra (16–52 cm),
corpo de costas para o pergaminho (159° fora do alvo, nas duas cenas), cabelo do Danzo furando a bandagem (2 cm),
clone embaixo do Naruto, mão dentro da mesa (2 cm), tábua do Zabuza atravessando a cara dele, Naruto colado no
Sasuke, papel tapando o rosto do Hiruzen e do Itachi, punho do Naruto a 53 cm do punho do Kurama, Jiraiya flutuando
12 cm, figurantes a 0,14 m/s, pincel do Jiraiya a 20 cm do caderno, livros a 86 cm do chão + pilha atravessando a
barriga. Achou também problemas que ninguém apontou (Asuma colado na Kurenai, Teuchi dentro do balcão, Orochimaru...).
Três desses precisaram de anotação de intenção (olha_para / contato): o olho mede, mas só eu sei o que a cena QUER.

**Lição de convenção (causa raiz do "de costas"):** `facing_deg` gira a frente (−Y) no sentido anti-horário visto
de cima: `facing_deg=+60` vira para +X, `−60` para −X. Eu chutava o sinal. Nunca chutar: usar `D.facing_to(p, alvo)`.

sec01 e sec02 são do pipeline antigo (sem `Runner.run`): o olho ainda não roda nelas.

## Olho do personagem (13/11): a cabeça de cada receita, ANTES da folha de aprovação
```
blender -b --factory-startup -P blender/tools/olho_personagem.py -- D:/animeif/renders/olho/personagens_NN.txt <ids>
```
- **cabelo_por_cima:** o cabelo está mais longe do centro da cabeça que a superfície mais EXTERNA de chapéu,
  cartola, bandana, tenugui, máscara ou bandagem naquela direção. O que fica dentro da copa não conta. A franja na
  frente do rosto é exceção.
- **cranio_exposto:** raios de fora para dentro nas laterais, na nuca e no topo, fora do rosto, da bochecha e da
  orelha. Se o primeiro objeto atingido é a pele, o cabelo tem um buraco ali.
- **Por que existe:** o usuário achou o cabelo do Luffy falhando nas laterais e os cachos do Usopp por cima da
  bandana. O olho das cenas não pegava nenhum dos dois: ele excluía chapéu e bandana, não tinha checagem de buraco e
  não rodava na folha. Calibrado nesses dois erros, achou a mesma careca lateral na Nami, no Sanji, na Vivi e no
  Zoro clássico. O conserto foi o `onepiece.side_hair`.

## Olho de editor (08/11): design e retenção no vídeo EXPORTADO
O olho espacial mede a geometria dentro do Blender. O **olho de editor** olha o mp4 final como um editor de YouTube
e mede as regras de design do SOP que o usuário trouxe (`pesquisa/05-regras-design-youtube.md`):
```
python -I blender/tools/olho_design.py renders/final/<video>.mp4 [capitulos.txt] [--sem-folhas] [--reusar]
```
- Saída: `renders/olho/design/<video>/resumo.txt` (com METAS ✓/✗ comparadas ao piloto), `medidas.json`,
  `por_segundo.csv` e `folhas/folha_XX.jpg` (1 quadro/s, 30 por folha, com tempo e seção).
- Mede: cortes e duração dos planos (corte = salto brusco de diferença; câmera rápida = rampa, não conta), trechos
  parados, borda × centro em movimento (descontando a câmera), saliência (o assunto salta?), famílias de cor
  (60/30/10), se o destaque de cor cai no assunto, borda sem detalhe e barras pretas.
- `--reusar` reaproveita a passada lenta de movimento (~8 min) para recalibrar limiares.
- **Funciona por seção também:** rodar no `renders/final/secXX.mp4` antes de montar.
- **Limites:** "foco" e "borda sem detalhe" são indícios. Fundo colorido baixa o foco; parede lisa conta como
  "borda sem detalhe". Sempre confirmar nas folhas. Teste do mudo, nuca em primeiro plano, texto legível e tema
  nativo só a revisão a olho pega (checklist em 05).

## Motion graphics (APROVADO 08/11): o padrão é o pergaminho do contador de regras
- **Ferramenta:** `blender/tools/motion_naruto.py`. Gera uma camada 2D RGBA, composta por cima do render, e uma
  versão em fundo verde para o Premiere. Para refazer não precisa renderizar a cena. Se um elemento antigo estiver
  queimado no render, re-renderizar só esses quadros com `RENDER_FRAMES="a-b,c-d"`.
- **Aprovado pelo usuário:** fumaça de jutsu → pergaminho (papel creme, faixas vermelhas, rolos vinho com ponteiras
  douradas) que abre do centro → letreiro "RULE n" no estilo do logo NARUTO → kanji 掟 de pincel → carimbos hanko
  一二三 (o atual bate) → enrola e some em fumaça. Com um pop curto na entrada.
- **Reprovado:** o cartão 3D genérico (`D.contador`: quadrado branco, bolinhas, fonte comum), por "cara de IA".
  Quebrava a regra D5 do SOP.
- **Checagem obrigatória antes de mostrar qualquer motion** (o olho não mede isso; é revisão minha):
  1. Pesquisei imagens REAIS do anime (objeto, logo, efeito) e o motion é feito desses elementos?
  2. Se esse elemento aparecesse no meio de um episódio, alguém estranharia? Se o espectador percebe que "um editor
     fez para o YouTube", falhou.
  3. A entrada e a saída são do jeito do anime (fumaça de jutsu, pergaminho, selo), não um pop/slide genérico?
  4. Tem forma genérica (caixa, círculo, fonte de sistema sem tratamento)? Trocar por um objeto do mundo.
  5. É legível no celular e fica só alguns segundos no canto, sem tapar o assunto?
- As regras completas do SOP (D1–D12, metas e checklist) estão em `pesquisa/05-regras-design-youtube.md`.

## Limites conhecidos (não confiar cegamente)
- Recipiente aberto (cesto, banheira): quem está dentro conta como "atravessando" → marcar com `permitir`.
- Mede de 0,2 em 0,2 s: atravessamento de 1 quadro pode escapar (use passo 1–3 no trecho suspeito).
- Não julga composição, expressão nem se a ação "lê" bem: isso continua sendo a tira de quadros + checklist.
- Gesto que não aparece por causa do ângulo (braço atrás do corpo) só é pego com `contato` + `rosto`/vistas.
