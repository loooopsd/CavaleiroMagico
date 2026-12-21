# Cidade medieval — plano do kit e do cenário completo (2026-12-12)

Objetivo: cenário grande, reutilizável por partes em vários vídeos (primeiro: "o slime te engole"), com área externa
(gramado ensolarado, árvores, estrada) onde o herói começa. Estilo aprovado: **frame C** (3D toon, cor viva, sem PNG,
`toon_env` = degraus + pincelada + perspectiva atmosférica). Escala: herói = 2,0 m com chapéu (porta ≥ 2,4 m, andar 3 m).

## 1. Referências (Flow, Nano Banana; escolho eu, guardo todas em `refs\`)
1. Vista aérea da cidade inteira (composição: muralha, portão, rua principal, praça, castelo no morro, rio, campos).
2. Chegada pelo gramado: herói no prado, estrada de terra até o portão, cidade e castelo atrás (frame de abertura).
3. Rua principal com casas enxaimel, placas, varais, floreiras.
4. Praça do mercado: fonte/poço, barracas com toldo, taverna.
5. Folha de casas modulares (variações de enxaimel, pedra, telhado de telha/palha/ardósia).
6. Folha de props (barril, caixote, carroça, barraca, poste/lanterna, placa, banco, feno, cerca, poço).
7. Muralha + torres + portão (com ponte levadiça/grade) e castelo.
8. Praça à noite com lanternas e janelas acesas (paleta noturna azul legível).
Todas com o frame C enviado como referência de estilo.

## 2. Kit (`ferramentas\kit_cidade.py`, cada peça é coleção instanciável `KIT_*`)
- Base: `toon_env` v2 com nó global `TOON_GLOBAL` (cor/força da névoa, fator noite) para trocar dia/tarde/noite num lugar só; bump opcional.
- Casas (gerador paramétrico `casa()` → ~14 variações): térreo de pedra ou reboco, andar de cima enxaimel em balanço,
  vigas em geometria, janelas com moldura, vidro (acende à noite) e venezianas, porta com batente, telhado com fileiras
  de telha em geometria (ou palha/ardósia), beiral, chaminé, água-furtada, floreira, placa de loja opcional.
- Prédios especiais: taverna (placa, varanda, barris), ferraria (forja acesa, bigorna), igreja/capela com torre do sino,
  castelo (torre de menagem, torres com cone azul, bandeiras), muralha (trecho, torre redonda, portão com grade e ponte).
- Chão: rua de paralelepípedo (geometria por instância nas áreas de câmera + shader no resto), meio-fio, praça, terra batida.
- Props: barril, caixote, saco, carroça, barraca com toldo listrado, poste com lanterna (luz noturna), tocha de parede,
  placa pendurada, banco, varal com roupa, floreira, poço, fonte, feno, cerca, carrinho de mão, bandeirolas.
- Natureza: árvore redonda (3 tamanhos), pinheiro, arbusto, grama/flores por GN com fade, pedras, rio com margem, ponte de
  pedra, moinho de vento, campos cultivados em faixas, colinas e montanhas (como no frame C), nuvens 3D.

## 3. Layout (metros; y = norte, longe da câmera inicial)
- Prado de abertura: y −160…−45, estrada de terra sinuosa até o portão, rio cruzando em y ≈ −90 com ponte, moinho na
  colina a leste, fazendas/campos a oeste, cercas, feno, árvores esparsas, flores.
- Muralha poligonal raio ~75 m centrada em (0, 40); portão sul em (0, −35); 8 torres redondas.
- Rua principal: portão → praça (0, 30) com fonte, barracas, taverna; igreja a leste (35, 40); ferraria numa rua lateral
  oeste; becos e escadas; castelo no morro norte (0, 115), +18 m, visível acima da muralha desde o prado (zoom-out).
- Casas ao longo de 5–6 ruas (~90–120 instâncias); alguns casebres fora da muralha.
- Fundo: colinas, floresta, montanhas, nuvens.

## 4. Luz (`luz_cidade(modo)`)
- dia (sol quente ~40°, céu azul do frame C), tarde dourada, noite (lua azul, janelas e lanternas acesas, névoa azul).

## 5. Pontos de câmera salvos (`CAM_*`) para vídeos
prado_abertura, estrada_portao, portao_dentro, rua_principal, praca_mercado, taverna_porta, ferraria, beco, muralha_cima,
castelo_baixo, aerea_zoomout, noite_praca. Cada um com still de QA (L*, sombra, saturação) e contact sheet.

## 6. Conferência
- Por vista: medir L* 45–70 / sombra ≤ 25 % / sat 40–55 %; comparar com a ref (composição → luz → materiais → atmosfera).
- Peso da cena (`peso_cena.py`) e tempo de render por quadro (EEVEE, 1080x1920) anotados em NOTAS.md.
- Nada flutuando/afundado (raycast das bases no chão), nada atravessando a rua, casas sem sobreposição.

## 7. Entrega
`cenarios\cidade_medieval\`: `cidade_medieval.blend`, `refs\`, `kit\kit_cidade.blend`, `previews\`, `NOTAS.md`; linhas no INDEX.
