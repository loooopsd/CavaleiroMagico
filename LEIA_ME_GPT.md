# LEIA-ME PARA O GPT (Astra) — Canal medieval "Ricks Clips"

Você está trabalhando no projeto `D:\medieval`: um canal de Shorts verticais narrados em PT-BR, feitos em 3D no Blender 5.2, no estilo do canal Ricks Clips (bonecos 2D de cabeça branca dentro de um mundo 3D). Este arquivo diz o que ler, em que ordem, e o que ignorar. A pasta é enorme (mais de 16 mil arquivos, 8,9 GB só na biblioteca): **não varra tudo, não liste a pasta inteira recursivamente**. Siga a ordem abaixo.

Seu foco agora: **fazer cenários** (cidade, interiores, novos lugares) para os vídeos.

---

## 0. Comece aqui (20/12/2026)

A skill do canal agora é uma só, para Claude e GPT: `biblioteca\skill_canal\LEIA_ME.md`. Leia `SKILL.md`, `aprendizados.md` e, para produzir, `receita_video.md` e `animacao.md`. Use em todo vídeo e atualize ao terminar, sem o usuário pedir. O vídeo `videos\04_princesa\completo_v03` é o modelo de qualidade aprovado.

---

## 1. Ordem de leitura (nesta ordem, nada além do necessário)

1. **`para_gpt\ricksclips_SKILL.md`** — as regras do canal (formato, câmera, personagens, luz, Blender, QA). É a fonte principal. Leia inteira. (É a mesma skill que está em `.claude\skills\ricksclips\SKILL.md`.)
2. **`ESTADO_DO_PROJETO.md`** — diário do projeto, em ordem cronológica. As seções do topo são histórico antigo (vídeo 1, dragão). **Leia só a partir de `>>> SESSAO NOVA: COMECAR AQUI (2026-12-12) <<<` até o fim**, principalmente:
   - "CIDADE MEDIEVAL DA BIBLIOTECA: FEITA" (+ v2, Luz e sombra, v3)
   - "Estilo padrão + duração"
   - "COMEÇAR AQUI (2026-12-13, assets do vídeo slime FEITOS)"
   - "COMEÇAR AQUI (2026-12-14 ...)" — as duas últimas seções são o estado atual.
3. **`biblioteca\cenarios\cidade_medieval\NOTAS.md`** — como a cidade foi construída, câmeras `CAM_*`, kit de peças, como regenerar, limites conhecidos. É o melhor exemplo de "cenário aprovado".
4. **`biblioteca\cenarios\interiores\<sala>\NOTAS.md`** (gabinete, taverna, cozinha, mercearia, porão) — como os interiores foram feitos. Ver também `biblioteca\cenarios\interiores\_contato_interiores.jpg`.
5. **`biblioteca\cenarios\cidade_medieval\relatorio_render.md`** — custo de render e otimizações.
6. Só sob demanda: `FLUXO_CANAL.md` (histórico, medições do estilo, log de feedback do usuário). Não leia inteiro; use como consulta (seções 5 "estudo das referências" e 14 "log de feedback").

> `biblioteca\INDEX.md` está desatualizado (só lista herói e covil v1). Para saber o que existe, use as pastas e os `NOTAS.md`.

## 2. Imagens para olhar (para entender o visual alvo)
- `biblioteca\cenarios\cidade_medieval\previews\luz_v2\final\folha_final_v2.jpg` — as vistas aprovadas da cidade (luz final).
- `biblioteca\cenarios\cidade_medieval\preview.png`
- `biblioteca\cenarios\interiores\_contato_interiores.jpg`
- `videos\02_slime\assets_video02.jpg` e `videos\02_slime\slime_100pct_v1_folha.jpg` — folhas de contato do vídeo 2 (slime), o vídeo que usa a cidade.
- `ricksclipsreference\` — vídeos de referência do canal original (só para comparar estilo; não copiar obra, copiar estilo).

## 3. Mapa da pasta

| caminho | o que é |
|---|---|
| `.claude\skills\ricksclips\SKILL.md` | skill original (feita para o Claude Code). Cópia para você: `para_gpt\ricksclips_SKILL.md` |
| `ESTADO_DO_PROJETO.md` | diário/estado atual |
| `FLUXO_CANAL.md` | histórico e estudos (só consulta) |
| `biblioteca\cenarios\` | **cenários prontos**: `cidade_medieval\`, `interiores\<sala>\`, `covil_dragao_rei\` (v1, estilo antigo, não usar) |
| `biblioteca\ferramentas\` | **scripts Python do canal** (rodam dentro do Blender, `import bpy`). Principais p/ cenário: `kit_cidade.py`, `kit_pecas.py`, `build_cidade.py`, `kit_interior.py`, `luz_real.py` (luz padrão), `otimizar_render.py`, `lod_arvores.py`, `grama3d.py`, `ph_baixar.py` / `ph_plantas.py` / `ph_veg.py` (Poly Haven), `qa_cidade.py`, `nav_cidade.py`, `medir_luz.py`, `medir_video.py`, `peso_cena.py` |
| `biblioteca\personagens\` | herói (`heroi\`), elenco (`elenco\`), slime (`slime\`), dragão (`dragao_rei\`) |
| `biblioteca\objetos\video02\` | folha de 28 objetos de interior |
| `biblioteca\modelos\polyhaven\` | modelos CC0 baixados (árvores, plantas, rochas) |
| `biblioteca\texturas\` | texturas PBR CC0 |
| `biblioteca\hdri\` | céus HDRI 8k |
| `biblioteca\refs\` | imagens de referência geradas (Flow/Higgsfield) |
| `biblioteca\sfx\`, `musicas\`, `fontes\` | áudio e fonte das legendas |
| `videos\00_teste_dragao`, `01_dragao_rei` (arquivado), `02_slime` (atual) | vídeos |
| `videos\02_slime\cenas\` | scripts dos planos `pNN.py` e `lib02.py` — bons exemplos de uso dos cenários |
| `arquivo\`, `castle-siege-cutaway\`, `finn-x-blender-mcp.md`, `blender-3d-prompts.pdf` | **IGNORAR** (arquivo morto) |
| `.secrets\` | **NÃO LER, NÃO IMPRIMIR, NÃO COPIAR.** Contém chaves de API. |

## 4. Como se faz um cenário novo (método do canal)
1. **Procurar na biblioteca antes de gerar** (cenários, kit `KIT_*` da cidade, objetos, texturas, modelos Poly Haven).
2. **Imagem de referência primeiro.** Sem referência aprovada, nada é construído. A referência é gerada no Google Flow (Nano Banana) ou Higgsfield, na conta do usuário. Se o gerador falhar: parar e avisar, não contornar.
3. **Referências → kit → montagem → QA.** Primeiro as peças (kit), depois montar o cenário, depois checar por código.
4. **Estilo padrão** (skill seção 9): tudo 3D, sem PNG de fundo; formas estilizadas, cor viva; materiais PBR (albedo do kit + textura Poly Haven de detalhe); vegetação sempre de modelo Poly Haven; props por toda parte; nada estático (água, bandeiras, árvores, nuvens animadas).
5. **Luz padrão** (skill seção 8.1): `luz_real.py`, preset `dia` v2 — `LR.preparar('dia')`, depois `LR.vista(cam, rel=25–70)`. Não usar a luz toon para render final.
6. **Estrutura** (cobrada pelo usuário): prop comum sempre encostado em parede/barraca/poço/carroça/cerca/fonte e fora da pista; nenhuma rua sem saída; prédio nunca sobre rua; grama 3D sobre a borda dos caminhos.
7. **QA por código antes de mostrar** (`qa_cidade.py` com zero itens, `medir_luz.py` nas metas da skill) e depois olhar as vistas de cima.
8. **Salvar na biblioteca**: `.blend`, `ref`, `preview.png`, `NOTAS.md`. Melhoria entra na biblioteca compartilhada, nunca só na cópia do vídeo. Nunca sobrescrever aprovado: criar versão numerada.
9. **Portões de aprovação:** hook → roteiro → personagem/cenário novo → still → render. Cenário novo = mostrar ref e still ao usuário antes de seguir.

## 5. O que o usuário não perdoa (aprendido na prática)
- Textura de objeto tem que parecer objeto real (não chapado, não "bolota").
- Cenário orgânico: traçado lógico, chão misto, textura em tudo, nada estático, nada vazio.
- Luz vibrante e clara; noite é azul e legível, nunca preta.
- Nada flutuando, nada atravessando; props encostados.
- Variedade: 10 ou mais lugares/vistas por vídeo.
- Vídeos de 1:00 a 1:05, nunca 59 s ou menos.

## 6. Regras de trabalho
- Antes de mexer num arquivo `.blend` da biblioteca, **faça cópia** ou crie versão nova. Os `.blend1` são backups automáticos; não apague.
- Scripts do canal assumem Python do Blender 5.2 (`bpy`). Blender: `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`. PC do usuário: RTX 3060 12 GB, Windows.
- Chamadas pequenas ao Blender; nunca render de animação dentro de uma chamada interativa; render em segundo plano, retomável.
- Se algo falhar (Blender fechado, gerador, chave de voz): **pare e avise**.
- Registre o que fez no fim de `ESTADO_DO_PROJETO.md` (uma seção curta datada, com "COMEÇAR AQUI").
- Ao terminar uma etapa, informe: o que ficou pronto, onde está o arquivo, tempo de render medido, o que ficou pendente.
- Idioma de conversa: português do Brasil.
