# Cidade medieval (biblioteca de cenários) — 2026-12-12 (v2: traçado radial, texturas Poly Haven, animações)

Cidade murada completa com o lado de fora (prado, estrada, riacho com ponte, campos, moinho, florestas, montanhas), no estilo do **frame C** (3D toon, sem PNG).
Feita para o vídeo do slime (abertura no prado), mas serve para qualquer vídeo medieval.

![preview](preview.png)

## Arquivos
| arquivo | o que é |
|---|---|
| `cidade_medieval.blend` | cena pronta: coleção `CIDADE` (chão, muralha, casas, props, natureza, grama, céu, luzes), `KIT` (peças originais, excluída do view layer), `CAMERAS` (13 `CAM_*`) |
| `layout.json` | pegadas dos prédios, props, ruas, estrada, rio, muralha e câmeras (para planejar trajetos) |
| `refs\flow_v1\` | 32 refs do Google Flow (Nano Banana 2.1): aérea, prado, rua, praça, noite, casas, props, muralha + folhas `_sheet_*` |
| `previews\` | **v2 (atual): `vista_<camera>_<modo>_v3.png`, folhas `_aprov_dia_1/2.jpg`, `_aprov_noite.jpg`, clipe `clipe_praca_vento.mp4` (3 s, rajada de vento)**; `mapa_navegacao.png`; v1 antiga: `vista_*_dia.png`, `_final_*.jpg`, teste com herói `vista_prado_*_heroi.png` |
| `PLANO_KIT.md` | plano original (refs escolhidas, lista do kit, QA) |

Refs usadas: aerea_1 (planta), prado_1 (abertura), rua_2, praca_1, noite_1, casas_2, props_2, muralha_2.

## Traçado (v2)
A fonte (centro da praça, raio 18 m) fica no centro da muralha. Dela saem 6 ruas radiais: principal (sul, até o portão, 7 m), castelo (norte, 6 m), leste, nordeste, noroeste e sudoeste (6 m). Há um anel médio (raio 44 m, 5 m de largura) e um anel junto à muralha (raio 74 m, 4,5 m); os dois pulam o morro do castelo. 6 becos estreitos (3,2 m) ligam os anéis.
As casas ficam em **fileira contínua dos dois lados de cada rua, com a frente para a rua** (`casas_na_rua`): primeiro um anel de casas em volta da praça (de frente para a fonte), depois as radiais, os becos e os anéis. Igreja (leste) e taverna (noroeste) ficam de frente para a praça; a ferraria fica na rua sudoeste.
Chão: pedra só nas ruas, na praça e nas calçadas (com meio-fio); miolo dos quarteirões = grama com quintais (árvores, arbustos, feno, barris).

## Texturas (Poly Haven, CC0)
22 texturas 1k em `biblioteca\texturas\<id>\` (diffuse + displacement); a cor média de cada uma fica em `_medias.json`. O mapa material → textura é `kit_cidade.TEXMAP`. A textura entra como **detalhe** sobre a cor da paleta toon (`toon_lib.toon(..., tex=dict(id, escala, forca, croma, bump))`): projeção em caixa, relevo por bump, e os degraus de luz e a névoa continuam iguais. Só a água, o vidro e as nuvens são procedurais.

## Vegetação (Poly Haven, CC0)
Modelos em `biblioteca\modelos\polyhaven\<id>\` (blend 1k). `ferramentas\ph_veg.py` troca as peças `KIT_arvore_g/m/p`, `pinheiro_g/m`, `arbusto_a/b` e `rocha_a/b` usando os LOD leves:
- árvores: island_tree_01 e 02, tree_small_02;
- pinheiros: fir_tree_01 (LOD2);
- arbustos: shrub_02;
- rochas: rock_moss_set_01, boulder_01.

Os materiais PBR viram toon com a própria foto, realçada (`toon(..., img=...)`, folhas recortadas pelo alfa). São 2400 árvores fora da muralha; as distantes ficam até 1,9× maiores (copa mais rala que a antiga).

## Movimento (nada que se move fica parado)
Tudo anima pelo tempo da cena (sem keyframes nem bake); funciona em qualquer quadro.
- **Vento global**: `scene['vento']` (1 = brisa, 3 = ventania), que dá para animar com keyframes para uma rajada. Ele move bandeirolas, bandeiras das torres, árvores, arbustos e a grama 3D (`ferramentas\vento.py` + `grama3d`).
- **Bandeirolas**: nas ruas, presas em suportes de ferro nas fachadas (achados por raycast); na praça, em 6 mastros de madeira com argola. A catenária é contínua e presa exatamente nas pontas; as bandeirinhas tremulam abaixo do cordão.
- **Água**: transparente, com reflexo real do céu por Fresnel, faixas que andam (o rio corre em +X) e brilhos de sol. A cortina, o jato e as bicas da fonte usam `agua_queda` (filetes que descem).
- **Nuvens**: derivam com o vento (drivers de posição, 1,5 a 4,5 m/s).
- **Luzes noturnas**: as luzes pontuais tremem (driver na energia, lido de `obj['energia']`); as lanternas e o fogo tremem no shader (`_tremor`).

## Como regenerar (tudo por código, ~15 s)
```python
import sys, importlib; sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import toon_lib as T, kit_cidade as K, kit_pecas as P, build_cidade as BC
for m in (T, K, P, BC): importlib.reload(m)
# kit do zero (só se mudou material ou peça):  K.mats(force=True); K.gerar_casas(); P.gerar_tudo()   # gerar_tudo já chama ph_veg.aplicar()
BC.montar()                         # cidade inteira a partir do kit (~20 s), semente fixa (42) = mesma cidade
BC.render_vista('prado', 'dia', 100, 16)   # -> previews\vista_prado_dia.png
```
- `K.mats()` sem `force` religa os materiais que já estão no arquivo (mapa em `scene['kit_mats']`, paleta com fake user). **Nunca** chamar `K.mats(force=True)` sem regenerar o kit logo em seguida: recriar apaga os materiais antigos e as peças ficam sem material.
- Sempre `importlib.reload` dos módulos: a semente aleatória é do módulo; sem reload a cidade sai diferente.

## Câmeras (9:16, sensor vertical 36 mm)
Câmeras de chão (z < 4) ficam na altura dada **acima do terreno**. "Herói" = ponto 4 m à frente, conferido livre por `nav_cidade.py`.
| câmera | o que mostra |
|---|---|
| `prado` | **abertura**: prado com grama 3D, estrada em S, cercas, feno, árvores Poly Haven, muralha/portão e castelo ao fundo |
| `portao_fora` | portão com torres de telhado azul e estandartes, estrada de terra |
| `ponte` | ponte de madeira sobre o riacho, grama 3D |
| `rua` | rua principal: fileiras de enxaimel dos dois lados, bandeirolas nas fachadas, castelo ao fundo (como a ref) |
| `praca` | praça a 4 m: fonte, barracas, poço, mastros com bandeirolas, castelo atrás |
| `fonte` | **detalhe**: fonte com água animada (cortina, bicas, bacia) |
| `taverna` | taverna de frente para a praça |
| `castelo` | subida calçada até o portão do castelo |
| `igreja` | fachada da igreja de frente para a praça |
| `beco` | **beco apertado** (3,2 m) entre fileiras, bandeirola entre as fachadas |
| `muralha` | vista de cima da muralha sobre os telhados |
| `aerea` / `zoomout` | cidade inteira, rio, campos, moinho, florestas |

Câmera nova: crie `CAM_<nome>`, inclua em `BC.CAMS`; se for no gramado de fora, `BC.grama_cameras(('nome',))` cria a grama 3D só na frente dela.

## Luz
`BC.luz('dia' | 'tarde' | 'noite')` (via `toon_lib.luz_modo`): troca o grupo global `TOON_GLOBAL`, céu, sol/lua. À noite acendem lanternas, tochas do portão, taverna, forja e janelas aleatórias; aparece a lua (só na noite, ao norte, na frente de prado e rua).
Medidas (L* médio / sombra < 25 % / saturação): dia L* 49–62, sombra ≤ 7 %, sat 34–60 %; noite L* 20–29, azul e legível; tarde L* 51.

## QA feito (v2)
- **Colisão** (`ferramentas\nav_cidade.py`): 0 pares de prédios sobrepostos (3,5 m² de células de borda); todas as câmeras fora de prédios. Trajetos andáveis: prado→praça 179 m, praça→castelo 78 m, praça→taverna 47 m, praça→beco 88 m. O ponto do herói fica 100 % livre nas câmeras de abertura; no `beco` dá 56 % (é estreito) e na `fonte` 60 % (objeto perto), as duas são de detalhe e não de herói.
- **Movimento**: entre os quadros 1 e 30 mudam 6,5 % dos pixels da praça; no clipe, 7–9 % (bandeirolas, sombras delas, nuvens, bandeira, água).
- **Tempo de render** 1080×1920, EEVEE 16 amostras: 4–7 s por quadro na cidade, 10–20 s no prado, na ponte e nas aéreas (árvores Poly Haven + grama 3D). O clipe de 72 quadros a 50 % levou 3,2 min.
- A checagem de casas flutuando por raycast **não foi refeita na v2**; o limite de desnível sob as casas continua 1,5 m (`coloca`).

## Kit (coleções `KIT_*`)
Casas (13): casa_enx_2a, casa_enx_3a, casa_enx_2b, casa_enx_1a, casa_palha, casa_loja, casa_loja_2, casa_estreita, casa_pedra, casa_canto, casinha_a/b/c.
Especiais: taverna, ferraria, igreja, castelo, torre, portão, muralha (trechos por comprimento), moinho, ponte (madeira, da estrada), ponte_madeira (pequena).
Props: barril(is), caixotes, saco, carrinho de mão, carroça com feno, barracas (vermelha/azul), poste com lanterna, tocha, banco, poço, fonte, feno, cerca, placa de direção, bigorna, cocho, vasos.
Natureza: árvores g/m/p, pinheiros g/m, arbustos a/b, rochas a/b (modelos Poly Haven, ver acima), nuvens a/b/c. Grama/flores 3D: `ferramentas\grama3d.py`. As bandeiras das torres são objetos próprios dentro da coleção do kit (`KIT_<peca>_bandeira<i>`), com vento.

## Limites conhecidos / próximos passos
- Personagens do frame C usam materiais próprios (não seguem `TOON_GLOBAL`): à noite o slime fica claro demais. Para cenas noturnas, ajustar os materiais do herói/slime (ou passá-los para `toon_lib.toon`).
- Interior da taverna não existe (só fachada e varanda). Se o roteiro entrar nela, é outro cenário da biblioteca.
- À noite a água da fonte fica clara demais (pouco azul).
- O `.blend` usa imagens e modelos de `biblioteca\texturas` e `biblioteca\modelos\polyhaven` por caminho absoluto: para levar a outra máquina, use File > External Data > Pack.
- Para um vídeo: abrir uma cópia deste .blend (ou linkar a coleção `CIDADE`), escolher as `CAM_*`, `BC.luz(modo)`, colocar personagens no ponto do herói.

## Luz real (2026-12-13) — teste de luz e sombra
Arquivo: `cidade_medieval_luz.blend` (cópia; o `cidade_medieval.blend` original continua toon). Módulo: `ferramentas\luz_real.py`. Renders: `previews\luz\` (`*_final.png`, folhas `antes_depois_1..4.jpg`, `fim_de_tarde.jpg`).
- **Por que estava chapado**: o `toon_lib` desenha tudo como emissão em 3 degraus (sem reflexo, especular, sombra de contato nem rebatimento) e o céu era um degradê azul. Medido (`ferramentas\medir_luz.py`): contraste L* 11–16 (Ricks 19–31), preto p5 30–50 (Ricks ~15).
- **O que mudou**: `converter_materiais()` dá a cada `k_*` um Principled com o mesmo albedo/textura/bump + rugosidade/metal/verniz por tipo (tabela `TIPOS`; `voltar_toon()` desfaz). Céu = HDRI Poly Haven 8k (`biblioteca\hdri\`): dia `kloofendal_48d_partly_cloudy_puresky` (azul com cúmulos), tarde `kloppenheim_06_puresky`. A câmera vê o HDRI inteiro; a luz ambiente usa o HDRI sem o sol (cortado em 8) e o sol é a lâmpada `SOL_REAL`, alinhada ao sol do HDRI (1,4° = sombra suave). Névoa atmosférica no shader com a cor do horizonte do próprio HDRI. Khronos PBR Neutral, GI rápido, reflexo por raytracing, filtro 1,0. Pós (`COMP_REAL`): bloom quente, sombras frias / luzes quentes, vinheta, nitidez leve, Sun Beams quando o sol está no quadro.
- **Uso**: `LR.preparar('dia')` uma vez; depois `LR.vista('praca', rel=60)`. `rel` = ângulo do sol a partir da frente da câmera (0 = contraluz total, 90 = lateral, 180 = atrás, chapado). Usar 25–70 de dia.
- **Medidas finais (dia)**: L* 49–63, contraste 23–31, p5 4–16, p95 82–93: na faixa do Ricks. Render 1080×1920, 64 amostras: 16–40 s/quadro (fim de tarde com neblina: 70–85 s).
- **Pegadinhas**: volume no **mundo** apaga a luz do céu no EEVEE 5 (usar `volume()` = cubo local); a lâmina da grama se chama `k_lamina` (não é metal); feixes visíveis só com sol baixo (tarde) + `volume(0.008)`.
- **Falta**: cortina de água da fonte ainda tem cara de desenho; gramado plano (`k_grama`) sem variação; personagens do frame C ainda não usam a luz real; noite não foi convertida (`voltar_toon()` + `BC.luz('noite')`).

## v3 (2026-12-13): luz v2 padrão, correções estruturais, plantas reais, fonte rochosa com água simulada
- **Luz v2 = PADRÃO do canal** (`luz_real.py`, preset `dia`; backup `luz_real_v1_backup.py`): mais brilho (expo 0,82, sol 7,5, céu 0,95), curva em S, e o pacote de brilho que invade a câmera: bloom + halo (Fog Glow) + estrelas (Streaks) + fantasmas de lente (Ghosts, mais fortes com o sol no quadro) + Sun Beams + light leak quente na posição do sol. Sombras frias, luzes quentes. Ver skill seção 8.1.
- **Estrutura** (`build_cidade.py`, backups `_v2_backup`/`_v3a_backup`): anéis terminam nos becos (sem rua sem saída); props comuns só encostados em fachada/barraca/poço/carroça, nunca na pista; feno atrás de cerca e longe do rio; bancos ao lado da fonte; igreja reduzida para o anel não passar por baixo; grama 3D invade a borda da estrada de terra; estrada sobe com o terreno.
- **QA automático**: `ferramentas\qa_cidade.py` (background) → `qa\qa_relatorio.json`; última rodada: tudo 0. Verificação visual por agente Sonnet: `qa\qa_sonnet.md`.
- **Plantas**: vasos e floreiras com plantas Poly Haven (`ferramentas\ph_plantas.py`; vaso de barro escaneado + periwinkle/celandine/sorrel/gazania), floreiras por Geometry Nodes (`<casa>_flores`).
- **Fonte rochosa** (`ferramentas\fonte_rochosa.py`, ref `refs\fonte_rochosa\ref_flow_op1.png`): núcleo de pedra revestido com rochas Poly Haven (rock_moss_set_02 etc.), bacia de 46 pedras, samambaias. Água = simulação Mantaflow FLIP (res 220, 300 quadros a 30 fps, espuma e respingos), assada em background por `ferramentas\bake_fonte.py` → `fonte_rochosa\cache\`; `FR.ligar_cache()` troca o domínio pelo assado. A cena agora roda a **30 fps**.
- **Água refeita** (o 1º bake fazia uma lâmina grossa colada na pedra, parecendo um boneco): 5 bicas finas (raio 3 cm), 7 cm fora da pedra, 0,85 m/s; batem nas pedras de baixo e espumam. Material: limpo na bacia e leitoso nos filetes (acima do nível). Rochas da fonte clareadas para cinza com musgo (`FR.ajustar_rochas`). Bake de 49 min, 6,5 GB. O modo ALL lê o cache direto, sem precisar das flags de "assado".
- **Renders finais v2** em `previews\luz_v2\final\` (folha `folha_final_v2.jpg`); L* 43–69, sombras frias (b* −7 a −26 na cidade), brilhos quentes.
- **Custo de render**: `relatorio_render.md` (árvores = 70–80 % do tempo: 567 milhões de triângulos; água −25 % mesmo fora do quadro; o lens flare não custa nada).
- **Otimização aplicada** (sem perda visível): árvores LOD por tamanho na tela (`lod_arvores.py`, coleções `KIT_<arvore>_lod`) + água só quando a fonte aparece (`otimizar_render.py`), as duas automáticas no `LR.vista()`. 9 vistas: 400 s → 190 s. Ver `relatorio_render.md`.
