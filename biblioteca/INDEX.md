# Biblioteca: índice

Procure aqui antes de gerar algo novo. Toda entrada nova ganha uma linha.

| arquivo | o que é | uso | origem |
|---|---|---|---|
| `refs\heroi\heroi_ref.jpg` | folha do herói (frente/lado/costas + 4 expressões), opção A modificada | base única do herói | Google Flow, Nano Banana 3 |
| `personagens\heroi\heroi_master.blend` | herói 2.5D v3 (aguardando aprovação), limpo (pose de descanso, rosto neutro): rig IK + ossos-mola da capa; `HEROI_base` (boneco nu plano + `HEROI_rosto`: olho.R/L, sobrancelha.R/L, boca com shape keys); `FIG_aventureiro` (armadura 3D metal, túnica/capa tecido, cinto/bolsa couro, 3 poções 3D vidro+líquido); `ACC_escudo` (espelho convexo), `ACC_espada` | append de `HEROI_base` + figurino/acessórios do vídeo | `ferramentas\build_heroi.py` |
| `personagens\heroi\heroi_preview.blend` / `preview_v3.png` | herói na pose da ref + cena de estúdio com rebatedores | conferir materiais | render EEVEE |
| `personagens\heroi\heroi_teste_mov.blend` / `teste_movimento_v2.mp4` | teste 2,8 s: capa/líquidos reagindo, expressões dinâmicas | conferir atuação | `ferramentas\teste_mov_heroi.py` |
| `ferramentas\build_heroi.py` | gera o herói do zero; materiais `metal_mat`, `fabric_mat`, `leather_mat`, `glass_mat`, `liquid_mat`; `mk3d` (relevo 3D em grade lisa), `lathe` (torno), `face_part` (shape keys) | reconstruir o herói / criar novos figurinos com a mesma qualidade | escrito no canal |
| `ferramentas\heroi_anim.py` | `set_expressao`, `piscar`, `olhar`, `piscadas_auto`, `bake_molas` (capa + líquidos) | animar o herói em todo vídeo | escrito no canal |
| `cenarios\covil_dragao_rei\` | covil do Dragão Rei (WIP): `.blend` limpo + `covil_still_heroi.blend`, ref, NOTAS | cenário do vídeo 1 | `ferramentas\build_covil.py` |
| `ferramentas\build_covil.py` | gera o covil; materiais de cenário reativos (`rock_mat`, `floor_mat`, `gold_mat`, `rust_iron_mat`, `lava_mat`, `fire_mat`, `haze_mat`), moedas 3D por GN (`add_scatter`), `chain`, `brazier`, `com_heroi` | base para os próximos cenários | escrito no canal |

## Pastas
- `personagens\`: masters dos bonecos (.blend + ref + lineup)
- `cenarios\<nome>\`: .blend + ref.png + preview.png + NOTAS.md
- `props\`: objetos avulsos (espadas, poções, baús, moedas...)
- `musicas\`: 5 trilhas de taverna + prompts.json
- `sfx\<categoria>\`: combate, magia, passos, criaturas, ambiente, movimento, objetos
- `fontes\`: fonte das legendas
- `refs\`: imagens de referência geradas (Higgsfield/Flow)
- `ferramentas\`: scripts reutilizáveis (tts, sfx, música, legendas, montagem, QA)

- `personagens\dragao_rei\` — Dragão Rei 2.5D (ref Flow opção 3, build_dragao.py, covil_com_dragao.blend, NOTAS.md)
- `ferramentas\build_dragao.py` — gerador do Dragão Rei (peças 2.5D, escamas, expressões, respirar)
- `ferramentas\build_covil_v2.py` — covil v2 com texturas reais, crânio anatômico
- `texturas\` — PBR escaneado CC0 Poly Haven 2K (dark_rock, rock_boulder_cracked, monastery_stone_floor, castle_wall_varriation, rust_coarse_01, rough_wood)
- `sfx\<categoria>\` — 26 efeitos do vídeo 1 (ElevenLabs, plano grátis; prompt em cada `.mp3.json`; aprovados em 2026-12-09)
- `ferramentas\el_audio.py` — narração com tempos por palavra, SFX e música ElevenLabs, com rotação de contas
- `musicas\taverna_01_completa.wav` — "Tavern at the Edge" (3:02, 48 kHz), taverna medieval instrumental, Google Flow Music, plano grátis (uso comercial não verificado)
- `ferramentas\montar_narracao.py` — monta a narração (ritmo, pausas, -14 LUFS, tempos por palavra)
- `refs\slime\` — slime_ref_op3_2k.jpg (ref aprovada do slime + herói de chapéu), fundo_limpo_2k.jpg (gramado/vila sem personagens), opcoes_flow_v1.png
- `ferramentas\build_slime_frame.py` — teste de frame do slime: `base()` (herói + ACC_chapeu + slime gelatina com rosto), `modo_A()` Cycles/PBR, `modo_B()` 2.5D (pintura projetada da câmera, grama 3D com a cor da pintura, slime toon com contorno), `hull_mat` (contorno que funciona em Cycles e EEVEE)
- `cenarios\cidade_medieval\` — cidade murada completa + prado/estrada/riacho/campos/moinho, estilo frame C (3D toon). v2: ruas radiais a partir da fonte com casas em fileira, texturas e árvores Poly Haven, água/bandeirolas/bandeiras/nuvens/grama/luzes animadas; 13 câmeras `CAM_*`, luz dia/tarde/noite, layout.json, NOTAS.md (2026-12-12)
- `cenarios\cidade_medieval\refs\flow_v1\` — 32 refs Google Flow (Nano Banana 2.1) da cidade: aérea, prado, rua, praça, noite, casas, props, muralha
- `ferramentas\toon_lib.py` — materiais toon v2 (com `tex=` textura Poly Haven como detalhe, `img=` foto do modelo com alfa, água animada transparente `agua_toon`/`agua_queda`, tremor `_tremor`) com grupo global `TOON_GLOBAL` (dia/tarde/noite), padrões procedurais (pedra, tijolo, paralelepípedo, telha, madeira, palha, reboco, listras, grama, lâmina), `Builder` (primitivas numa malha só), céu/sol/lua por modo
- `ferramentas\kit_cidade.py` — paleta do kit (`mats()`) e gerador paramétrico de casas (13 variantes enxaimel/pedra/palha/loja)
- `ferramentas\kit_pecas.py` — props, natureza, taverna, ferraria, igreja, muralha, torres, portão, castelo, moinho, pontes, nuvens (`gerar_tudo()`)
- `ferramentas\build_cidade.py` — monta a cidade a partir do kit (`montar()`), câmeras, `render_vista()`, `grama_cameras()`, layout.json
- `ferramentas\grama3d.py` — grama e flores 3D só na frente de uma câmera, acompanhando o relevo, com fade (serve para qualquer cenário com gramado)
- `ferramentas\nav_cidade.py` — QA de colisão/caminhada a partir do layout.json (prédios sobrepostos, câmeras livres, trajetos BFS, mapa PNG)
- `ferramentas\vento.py` — vento procedural por Geometry Nodes + tempo da cena: `cordao` (bandeirolas), `bandeira` (bandeira de mastro), `arvore` (copa); força global `scene['vento']`
- `ferramentas\ph_veg.py` — troca árvores/arbustos/rochas do kit por modelos Poly Haven (LOD leves, materiais convertidos para toon, com vento)
- `texturas\` — 22 texturas Poly Haven 1k novas (CC0) para a cidade + `_medias.json` (cor média linear de cada uma, usada pelo `tex=`)
- `modelos\polyhaven\` — modelos Poly Haven (CC0) blend 1k: island_tree_01/02/03, tree_small_02, fir_tree_01, shrub_01–04, fern_02, boulder_01, rock_moss_set_01 (599 MB)

## Vídeo 02 (slime) — 2026-12-13
- `refs\video02_flow\` — refs do Google Flow (5 interiores, 2 folhas de elenco, 2 de objetos, slime); ESCOLHAS.md
- `ferramentas\elenco.py` + `personagens\elenco\` — 11 personagens (sábio, guarda, vendedor, cozinheira, taverneiro, pai, mãe, filho, ferreiro, aldeão, velha)
- `ferramentas\slime_real.py` + `personagens\slime\` — slime de gelatina 3D com rosto
- `ferramentas\kit_interior.py` + `cenarios\interiores\` — móveis/objetos e as 5 salas (`montar('gabinete'|'taverna'|'cozinha'|'mercearia'|'porao')`)

- [Cachorro caramelo A v1](personagens/cachorro/NOTAS.md) — modelo 3D em avaliação.

- [Masmorra · Galerias da Coroa v1](cenarios/masmorra/NOTAS.md) — três níveis, 24 áreas, 26 conexões e 38 câmeras. [Blender](cenarios/masmorra/masmorra.blend) · [vistas](cenarios/masmorra/previews/cameras.jpg) · [mapa](cenarios/masmorra/mapa_masmorra.png)
- [Galerias da Coroa v2](cenarios/masmorra/masmorra_v2.blend) — revisão de geometria, materiais, água e gás OpenVDB. [Testes e prévias](cenarios/masmorra/v2/NOTAS.md)

- [Baú-mímico v01, vídeo 03](props/mimico_v01/NOTAS.md) — em revisão.
- [Vídeo 03 — quarteto, objetos, armadilhas e mímicos v02](objetos/video03_v1/NOTAS.md)
- [Herói 2D v01 • estudo frontal independente](personagens/heroi_2d_v01/NOTAS.md) · [render](personagens/heroi_2d_v01/preview.png) · [Blender](personagens/heroi_2d_v01/Heroi_2D_v01.blend)
- [Cavaleiro na vila v03 • orientação pela câmera, aço e vidro](personagens/heroi_2d_v02/NOTAS.md) · [galeria](personagens/heroi_2d_v02/galeria.html) · [Blender](personagens/heroi_2d_v02/Heroi_na_Vila_v03.blend)
- [Colina da Torre • vídeo 04, exterior reutilizável](cenarios/colina_torre/NOTAS.md) · [Blender v05](cenarios/colina_torre/colina_torre_v05.blend) · [vistas](cenarios/colina_torre/folha.jpg)
- [Colina da Torre v09 com riacho translúcido, varanda e piquenique](cenarios/colina_torre/colina_torre_v09.blend) · [Elenco, objetos e feira do vídeo 04](objetos/video04/NOTAS.md)
- [Elenco 2D v03, padrão do cavaleiro](personagens/elenco_2d/NOTAS.md) · 18 personagens de papel e o cavalo de pau, com rosto animável. Substitui os bonecos de `personagens/elenco/`
- [papel2d](ferramentas/papel2d/NOTAS.md) · traçar, montar e animar personagem de papel a partir de uma folha do Flow
- [Som](ferramentas/som/NOTAS.md) · efeitos sintetizados e mesa de mixagem, sem serviço externo
- [Flores reais, trono, gravura](objetos/video04/NOTAS.md) · acréscimos do vídeo 04
- [Skill do canal, fonte única para qualquer IA](skill_canal/LEIA_ME.md) · regras, receita de produção, catálogo de animação, aprendizados e programas prontos
- [Presets de cena](ferramentas/papel2d/cena.py) e [gestos](ferramentas/papel2d/gestos.py) · tirados do vídeo 04
- [prado.py](ferramentas/prado.py) · campo cheio visto de cima, vento em toda a grama, plantio e clareiras

- 20/12/2026 • Rato castanho articulado e queijo Emmental com cavidades e casca em objetos/missao_ratos/rato_queijo_v02.blend. Referência, medidas e uso em objetos/missao_ratos/NOTAS.md. Animação em ferramentas/papel2d/ratos.py.
