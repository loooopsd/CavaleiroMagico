# FLUXO DO CANAL — Medieval 2.5D (estilo Ricks Clips)

> **2026-12-12: as regras operativas passaram para a skill `.claude\skills\ricksclips\SKILL.md`.** Este arquivo fica como histórico, estudos e log; ler só sob demanda.
>
> Documento vivo. **Todo feedback do usuário entra no "Log de feedback" (fim do arquivo) e, se mudar uma regra, a regra é editada na seção dela.** Antes de qualquer trabalho no canal: ler a skill `.claude\skills\ricksclips\SKILL.md`.
> Última atualização: 2026-12-09 (criação do molde).

---

## 1. Identidade
- **Formato**: Shorts verticais 1080x1920, 30 fps, **1:00 a 1:05** (nunca 59 s ou menos), voz acelerada e sem pausas (2026-12-13). Ritmo rápido.
- **Visual**: 2.5D dinâmico, muito fiel ao Ricks Clips. Bonecos palito 2D com feições simples dentro de um cenário 3D rico, complexo e muito detalhado. Luz e sombra reais interagem com os bonecos: sombra projetada, luz colorida do ambiente, profundidade e reflexo.
- **Tema**: majoritariamente medieval-RPG-fantasia (situações curiosas que poderiam acontecer nesses mundos) e às vezes medieval real (curiosidades históricas).
- **Narração**: PT-BR, narrador expressivo e animado de explainer, falando **com o espectador ("você")** para ele se colocar no lugar do personagem.
- **Personagem principal**: recorrente e sem nome. Troca roupa e acessórios conforme o contexto de cada vídeo.

## 2. Regras de bloqueio (nunca violar)
1. **Sem imagem de referência, nada é gerado.** Personagem, cenário e objeto 3D nascem sempre de uma referência gerada no Higgsfield ou no Google Flow (conta do usuário).
2. **Parar e avisar o usuário** quando:
   - o gerador de imagem falhar ou der erro de autenticação;
   - o Blender não estiver aberto;
   - algo falhar dentro do Blender;
   - a chave ElevenLabs falhar (todas as contas).
   Nunca contornar sozinho.
3. **Blender sempre aberto e visível** no PC do usuário (conector `mcp__Blender`). A construção é feita no Blender aberto; só o render final pode rodar em segundo plano.
4. **Sempre seguir a skill ricksclips** (`.claude\skills\ricksclips\SKILL.md`; substitui a finn-x-blender-mcp): referência primeiro, depois brief, build, 1 still e render.
5. **Portões de aprovação**: hook → roteiro → (personagem/cenário novos) → still → teste/render final.
6. **Escolha entre variações de imagem**: só pergunto ao usuário na fase de teste/molde. Na produção normal eu escolho a melhor variação sozinho e sigo.

## 3. Fluxo de produção de um vídeo
1. **Hook/tema** primeiro. O hook é o título e o tema central. Proponho 3 e o usuário escolhe ⛔.
2. **Roteiro humanizado** a partir do hook ⛔ (seção 4).
3. **Decupagem**: um plano de câmera por frase, deixas de SFX e cenário(s) da biblioteca. Se faltar cenário: imagem de referência ⛔, build e salvar na biblioteca.
4. **Narração** ElevenLabs, fala por fala, com timestamps (seção 9).
5. **Animação no Blender** cronometrada pelos timestamps (tudo em segundos, nunca em frames fixos). Still do momento-herói ⛔.
6. **Render**: prévia a 50 %, revisada por mim em contact sheet, depois 100 %.
7. **Montagem**: trilha + SFX + legendas, QA e entrega `videos\NN_slug\final_vN.mp4` (nunca sobrescrever versões).

## 4. Roteiro (fórmula)
- **Hook (0–3 s)**: uma frase, direto ao ponto, já com o assunto. Modelos que funcionam:
  - condicional: *"Se você é fraco demais pra enfrentar o Dragão Rei, não se desespere!"*;
  - situação de crise: *"Um slime nível 30 te engoliu! E agora?"*;
  - provocação + lista: *"Você continua só conjurando bola de fogo? Aqui estão 5 magias..."*;
  - pergunta curiosa: *"Por que algumas espadas medievais são tão pequenas?"*.
- **Estrutura explainer**:
  1. problema ou situação curiosa;
  2. "primeiro... depois... por fim..." em passos concretos (ou a explicação da curiosidade);
  3. virada/consequência;
  4. punchline final.
- **Detalhes**:
  - números pequenos e exatos ("3 segundos", "a 2 metros");
  - coisas em trios;
  - mostrar o resultado primeiro e depois o porquê, com uma analogia do dia a dia.
- **Final**: a última fala é twist, piada ou callback, e o vídeo acaba 0,1–0,5 s depois da última palavra. Sem "se inscreva", sem despedida.
- **Tamanho**: 190–240 palavras para 60–80 s. Ver ritmo medido na seção 5.6.
- **Mood por fala**: cada fala leva uma emoção (animado, sussurro tenso, ironia, pânico, triunfo...), usada nas tags do ElevenLabs.
- **Pausas**: silêncios < 1 s marcados no roteiro (`[pausa 0.3]`) antes de reviravoltas.

## 5. Estudo das referências (medido em 2026-12-09)
Fonte: `D:\medieval\ricksclipsreference\` (3 vídeos 360x640, 30 fps):
- V1 "How Mine Salting Worked", 61 s;
- V2 "The Instinct That Makes You Crash", 59 s (formato "If you...", o mais próximo do nosso explainer);
- V3 "sa", 65 s (tinta rosa na prisão).

Método: contact sheets a cada 0,5 s (todos os frames vistos), mais medição por código (fluxo óptico Farneback, histograma, LAB/HSV) e ebur128.

### 5.1 Números
| medida | V1 mina | V2 estrada | V3 prisão | regra para nós |
|---|---|---|---|---|
| loudness | −14,0 LUFS | −14,0 | −14,2 | master −14 LUFS, ≤ −1 dBTP |
| LRA | 2,7 LU | 2,5 | 2,2 | mix muito comprimido, voz sempre na frente |
| brilho médio (L*) | 41 | 47 | 56 | 40–55; cena escura ≈ 40, nunca < 35 |
| % do quadro em sombra (L<25) | 27 % | 25 % | 8 % | 20–28 % (sombras projetadas cruzando o quadro) |
| saturação média | 52 % | 28 % | 37 % | 35–50 %, cor forte mas sem queimar |
| câmera com drift > 2 %/s | 81 % | 79 % | 78 % | **≥ 80 % do tempo algo se move na câmera** |
| câmera movendo > 10 %/s | 49 % | 39 % | 30 % | 35–50 % |
| movimentos rápidos > 60 %/s | 11 % | 10 % | 8 % | ~10 % (whips, push-ins rápidos) |
| plano médio entre edições | 3,8 s | 3,1 s | 4,4 s | 3–4,5 s por tomada, com 2–3 movimentos dentro |
| movimento no 1º segundo | 48 %/s | 27 %/s | 1 %/s (o boneco pinta) | **frame 0 já em movimento** (câmera OU personagem) |

### 5.2 Ritmo de câmera e edição (visto frame a frame)
- **Abertura relâmpago**: em V1 os primeiros 3 s têm 6 enquadramentos (MS do herói sob spot de luz, CU do rosto, macro do objeto-chave, CU piscando, disparo, impacto na parede). Depois o ritmo assenta em tomadas de 3–5 s.
- **Planos de inserto (macro)** do objeto-herói a cada ~5–10 s (pepita, prato de ouro, nota de 100, lata de tinta, cronômetro, dinamite). São fotorrealistas, com DOF raso, e são o momento "uau" de detalhe 3D.
- **Câmera colada no rosto**: closes em que a cabeça ocupa 70–100 % da largura. A lente é grande-angular perto do personagem (perspectiva exagerada), em ângulo baixo nos momentos de poder.
- **Transições**:
  - micro-dissolve de 3–6 frames em troca de lugar/tempo;
  - corte seco no punchline ou na reação;
  - whip pan;
  - **nuvem de poeira/explosão que enche a tela** (V1 55,5 s);
  - onda de choque (V2 32 s).
- **POV** (de dentro do carro, V2) e **plano aéreo/mapa** (V3 39–41 s) para mudar de escala.
- **O texto do conceito aparece dentro do mundo**: placa de estrada "TARGET FIXATION", jornal "MILLIONAIRE DUE TOMORROW", contador "DAYS SINCE LAST CRASH 7 → 0", post-it com receita, anotação a giz "10 FT ↑".
- **FX 2D sobre o mundo 3D**: rachaduras/aura vermelha de raiva, olhos em espiral, linhas de impacto, notas de dinheiro voando, faíscas.

### 5.3 Personagens (medido nos frames)
- **Cabeça**: grande, branca (#FCF7F4), redonda a ovo, ~1,1–1,3× a largura do corpo. Contorno marrom-escuro grosso (~3–5 % da largura da cabeça), sem nariz.
- **Rosto**:
  - olhos de ponto ou oval preto; com branco e pupila na surpresa/pânico;
  - sobrancelhas em cunha grossa que carregam a emoção;
  - boca pequena, descentralizada; dentes em grade só nos picos de emoção.
- **Corpo**: cápsula/feijão colorido com textura simples de roupa (listras, botões, gravata, colete). Fica levemente mais escuro do lado da sombra.
- **Membros**: palitos pretos finos. Pernas longas (≈ 1,2–1,6 alturas de cabeça). Mãos em bolinha/luva preta, pés em cunha pequena.
- **Identidade**: chapéu/cabelo + roupa. Chapéus são grandes e tortos.
- **Luz do ambiente pinta o boneco**: laranja de vela na mina, azul na prisão, rebote rosa na cela rosa, brilho do painel no rosto à noite.
- **Sombras**: o boneco projeta sombra nítida no chão e na parede (sol pela janela, spot no teto). Ao atravessar uma faixa de sol, fica metade iluminado.
- **Atuação**: poses fortes e legíveis (braço erguido, apontar, sentar, correr), expressão muda a cada fala, piscadas, olhar para a câmera em momentos-chave.

### 5.4 Cenários
> **Correção 2026-12-12**: a leitura "quase fotorrealista" abaixo estava errada. O Ricks usa 3D estilizado e camadas ilustradas, claras e vibrantes (ver 5.7). Os itens seguem como registro até o teste de frame do slime.

- **Ambientes quase fotorrealistas** (PBR estilizado) que contrastam com o boneco 2D:
  - texturas ricas (rocha, madeira, grama, tinta, metal);
  - feixes volumétricos, poeira no ar;
  - reflexos reais (água, ouro, vidro);
  - DOF raso nos insertos, motion blur nos movimentos rápidos.
- **Luz motivada**: velas, lanternas, sol por janela, spot no teto, neon. Uma cor dominante por cenário (mina laranja, estrada verde/azul, prisão azul ↔ rosa).
- **Mudança de humor = mudança de luz/clima** no mesmo cenário: V2 passa de dia ensolarado a noite com chuva.
- Props por toda parte (barris, caixas, ferramentas, lampiões, placas): nada de chão vazio.

### 5.5 Legenda (referência × nosso canal)
- **Referência**: branca, minúscula, com pontuação, 1–2 palavras, centro em ~70 % da altura, ~3 % da altura do quadro.
- **Nosso canal (decisão do usuário)**:
  - amarela, ALL CAPS, fonte pixel bold, stroke preto sólido;
  - sem pop, sem pontuação exceto "?";
  - 1 palavra por vez (máximo 3);
  - **levemente abaixo do centro** (centro em y ≈ 1060/1920).

### 5.6 Narração (medido com WhisperX, palavra a palavra)
| | V1 | V2 | V3 |
|---|---|---|---|
| palavras | 231 | 217 | 237 |
| palavras/s | 3,80 | 3,67 | 3,64 |
| 1ª palavra entra em | 0,11 s | 0,11 s | 0,11 s |
| intervalo mediano entre palavras | 0,06 s | 0,06 s | 0,06 s |
| pausas > 0,25 s | 1 (0,26) | 0 | 1 (0,32) |
| fim do vídeo após a última palavra | 0,09 s | 0,25 s | 0,07 s |

**Regras**:
- A voz começa em ~0,1 s (nada de respiro inicial).
- Fala quase contínua. Em PT-BR mirar **3,1–3,5 palavras/s** (palavras mais longas), ou seja, **200–250 palavras** para 65–75 s.
- Pausas: no máximo 3–5 por vídeo, de 0,2–0,6 s, só antes de virada/punchline (é o "silêncio que faz diferença").
- O vídeo termina 0,1–0,3 s depois da última palavra.
- Os hooks medidos são uma frase com a ação estranha ou a condicional: *"If you plant a tree beside an empty road, cars will steer right into it."*, *"He loaded the shotgun with gold and fired it into the walls of the mine."*, *"They painted the jail cell pink."*
- Depois do hook vem imediatamente o "You see," / "So...", que abre a explicação.
- O final é uma frase curta de virada (*"...even when it's just a stump."*, *"...it does the exact opposite."*).

### 5.7 Estudo do V4 (Short VS1Z_Q-Klt8, 64,8 s) e comparação com o nosso vídeo 1 (2026-12-12)
Fonte: `ricksclipsreference\v4_VS1Z\` (contact sheets a 3 fps). Medição: `biblioteca\ferramentas\medir_video.py <videos...>`.

| medida | V4 | nosso vídeo 1 (25 %) |
|---|---|---|
| brilho médio L* | 46 | 38 |
| pixels em sombra (L<25) | 19 % | 35 % |
| saturação média | 42 % | 39 % |
| câmera com movimento > 2 %/s | 80 % | 94 % |
| lugares/vistas distintos | ~15 | 1 caverna |
| personagens | ~10+ e um exército | 2 |

**Conclusão**: a falta de dinamismo não é falta de câmera; é falta de variedade (lugar, escala, ângulo) e de ação dos personagens.

**Planos vistos**: zoom-out da sacada até exército, cidade e montanhas; silhueta subindo a colina no pôr do sol; acampamento de dia e de noite; rosto através de grade; vista de cima girando dentro do jarro (mecanismo); corte geológico do subsolo; macro de taça com reflexo; mesa de banquete; palácio desabando visto de longe.

**Cenários**: ilustrados/estilizados, fundos em camadas com parallax (parece pintura), céu aberto, multidões repetidas, poucos props 3D caprichados; paleta própria por lugar; bloom, vinheta, DOF no fundo.

**Personagens**: mesmo boneco com identidade por chapéu e roupa; túnica que esconde as pernas em muitos planos; expressão nova quase a cada fala; corpo inclina; FX presos ao personagem.

**Regras novas (do feedback do vídeo 1)**:
- Próximo vídeo: maior parte em gramado ensolarado a céu aberto; cores saturadas, luz clara.
- Todo trajeto passa por checagem de colisão; pernas seguem o sentido do deslocamento.
- Todo verbo do roteiro aparece na tela (sentar, ofegar, cair).
- Giro 2D nunca como folha virando: inclinar o corpo, mexer a cabeça.
- FX só presos a algo do mundo, com reação do personagem.
- Em cada plano o personagem atua; a câmera só apoia.

## 6. Câmera (regras aplicadas)
- O frame 0 já está em movimento: push-in rápido, whip ou personagem em ação.
- O push-in é o movimento padrão e chega no substantivo da fala. O pull-back serve como revelação. Arco/pan liga um sujeito ao próximo.
- Ease: arranque de ~0,3 s, pico de velocidade a ~40 % do movimento e assentamento mais longo. Nunca linear, nunca parada seca.
- Hold puro dura ≤ 0,4 s. Mesmo parado, a câmera "respira" (creep de 2–10 %/s).
- Inserto macro do objeto-chave a cada 5–10 s.
- Corte seco só em punchline/reação. Troca de lugar ou tempo: micro-dissolve (3–6 frames), whip ou nuvem de poeira/fumaça.

## 7. Personagem principal (biblioteca)
- Master: `biblioteca\personagens\heroi\heroi_master.blend` _(a construir; passo 3 do molde)_.
- Referência aprovada: `biblioteca\refs\heroi\heroi_ref.png` (Flow, opção A modificada pelo usuário: elmo pontudo, peitoral, túnica azul-petróleo, capa vermelha, poções no cinto, escudo redondo, espada). **Construir apenas a partir dessa imagem.**
- **Boneco modular (regra do usuário)**: o master tem o **"boneco nu"** (cabeça, rosto/expressões, corpo-sack neutro, membros, mãos, pés, rig) numa coleção `HEROI_base`, e **cada roupa/acessório em coleção separada** (`FIG_<figurino>`: elmo, peitoral, túnica, capa, cinto+poções; `ACC_<item>`: escudo, espada). Peças de figurino são parentadas aos ossos do rig da base (nunca fundidas na malha do corpo), para trocar roupa/acessório por vídeo só ligando/desligando ou fazendo append de outra coleção. O boneco nu tem que ficar apresentável sozinho.
- **Regras de assets de personagem (valem para TODO vídeo, regra do usuário 2026-12-09)**:
  1. **Armaduras e metais**: modelados em 3D com relevo real (placas abauladas, frisos, rebites), textura realista de metal (martelado, riscos, variação de rugosidade, coat) e **brilho/reflexo muito mais deslumbrante** que o resto do corpo e das roupas.
  2. **Poções, frascos, vidros**: modelados inteiramente em 3D (torno), vidro realista com refração e **líquido 3D convincente que reage ao movimento** (nível balança e se mantém na horizontal).
  3. **Qualquer roupa/acessório novo** segue a mesma lógica: relevo e textura realista do material (tecido com trama, couro com poros/rachaduras, metal etc.), nunca cor chapada.
  4. **Capas, tecidos soltos, cabelos longos, alças**: reagem ao movimento (ossos-mola com simulação assada por `heroi_anim.bake_molas`).
  5. **Expressão facial nunca por troca de sprite**: olhos, sobrancelhas e boca são peças com shape keys que se movem e se deformam dinamicamente até a expressão alvo (`heroi_anim.set_expressao`, com piscadas e olhar). Toda expressão parte de/volta para um **neutro** definido.
  6. As peças 2D do boneco (cabeça, corpo, membros) continuam planas; o "uau" 3D fica nos materiais e objetos.
- Técnica 2.5D:
  - geometria plana real (projeta sombra e aparece em reflexos), cabeça em disco-ovo com normais esféricas;
  - tinta (contorno) atrás de cada peça, mais grossa embaixo à direita;
  - membros em curvas com bevel presas à armature com IK;
  - Locked Track para a câmera e cartão-sombra virado para a luz principal;
  - figurinos como acessórios plugáveis.
- Materiais compatíveis com EEVEE e Cycles (sem ShaderToRGB).

## 8. Cenários (biblioteca, um por vibe)
Cada cenário em `biblioteca\cenarios\<nome>\`: `.blend`, `ref.png` (imagem de referência), `preview.png`, `NOTAS.md` (luzes, marcas de câmera, onde o herói fica).
| cenário | vibe | status |
|---|---|---|
| covil_dragao_rei | covil na montanha, brasas, ouro, luz quente + haze | ref aprovada (`ref.jpg` = opção 3 do Flow); build em andamento |
| _próximos_ | prado verdejante ao meio-dia, masmorra escura, castelo enorme, taverna, floresta à noite | — |

### 8.1 Regras de materiais de cenário (mesma lógica das roupas)
- Nada de cor chapada: toda superfície tem relevo real (displacement/bump) + variação de rugosidade + sujeira/poeira.
- Superfícies que **reagem à luz**: ouro polido (reflete fogo e feixe frio), poças e rocha molhada (roughness baixo em máscara), metal oxidado com bordas gastas brilhando, lava emissiva que ilumina o entorno.
- Luz motivada pelas fontes do cenário (lava, braseiros, feixe do teto) + haze volumétrico, para o herói ficar tingido de laranja de um lado e azul do outro.
- Ouro/moedas são objetos 3D de verdade (instâncias), não textura pintada.
- **Textura de objeto real (regra do usuário 2026-12-09)**: todo material "realista" tem cara de foto do material real (preferir PBR escaneado CC0: cor + normal + rugosidade + displacement), com profundidade geométrica de verdade. Procedural genérico só como apoio.
- Montes de moedas: só moedas empilhadas em camadas sobrepostas; a base nunca aparece.
- Chão de lajes: cada laje com geometria (bisel, desnível), rejunte afundado de verdade.
- Rochas: relevo em várias escalas + textura de rocha real; nada de facetas low-poly.
- Aberturas/rachaduras: contorno orgânico, nunca recorte em grade de malha.
- Lava/líquidos: curso irregular, espessura, bordas, crosta e queda que se espalha.
- Feixes de luz: nascem visivelmente na fonte; volumetria sem padrão quadriculado (Cycles ou volume de alta resolução).

## 9. Som
- **Narração**: ElevenLabs PT-BR, modelo expressivo mais novo (`eleven_v4` ou o que `/v1/models` listar), tags de emoção por fala.
  - Gerada fala por fala com timestamps por caractere, para legenda e animação.
  - Pausas controladas de 0,15–0,6 s entre falas.
  - Voz escolhida: **Liam** (`TX3LPaxmHKxFdv7VOQHJ`, aprovada em 2026-12-09), acelerada com atempo (teto 1,18).
  - Ferramentas: `biblioteca\ferramentas\el_audio.py` (tts) + `montar_narracao.py` (ritmo, pausas, tempos por palavra).
  - Chaves: `D:\medieval\.secrets\elevenlabs_keys.json`, com rotação automática por conta. Se todas falharem: parar e pedir chave nova.
- **Trilha**: feita no **Google Flow Music** (`flowmusic.app`, no Chrome do usuário; a API ElevenLabs Music não existe no plano grátis). 5 faixas autorais no estilo taverna medieval animada (D&D/Skyrim), mesma vibe mas diferentes entre si, em `biblioteca\musicas\`. **Uma faixa do início ao fim** de cada vídeo.
- **SFX**: atmosféricos e diegéticos, acompanhando ação e movimento (clash de espadas, conjuração de bola de fogo, passos em madeira/pedra, encantamento, rugido, moedas).
  - **Nunca** efeito sintético de edição nem meme.
  - Gerados uma vez e salvos em `biblioteca\sfx\<categoria>\` com índice.
- **Mix** (herdado do animeif):
  - voz em −14 LUFS;
  - trilha com sidechain sob a voz;
  - SFX ~2,5 dB abaixo da voz, só para o que aparece na tela;
  - limiter, master −14 LUFS / ≤ −1 dBTP.

## 10. Legendas
- Fonte pixel bold com acentos PT-BR (Pixelify Sans Bold, OFL) em `biblioteca\fontes\`.
- Amarelo com stroke preto sólido, sem sombra, sem pop, estáticas.
- ALL CAPS, sem pontuação exceto "?".
- 1 palavra por vez é o ideal; no máximo 3 (junta palavras curtas: "E O", "DE UM").
- Entram ~0,07 s antes da palavra.
- Centro em y ≈ 1060/1920 (alguns pixels abaixo do centro), longe dos botões do Shorts.

## 11. Técnico
- 1080x1920, 30 fps, H.264. Frames em PNG, encodados no fim.
- **Blender 5.2.3 LTS** (`C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`). Pegadinhas:
  - keyframes em `action.layers/strips/channelbags`;
  - shape key nova nasce com `value = 1` (zerar ao criar);
  - `matrix_world` fica velha após setar `.location` → `view_layer.update()` antes de parentar;
  - metal espelhado em malha "leque" (triângulos para um centro) mostra estrela no reflexo → relevo sempre em grade uniforme (`mk3d`);
  - `image_settings.media_type`;
  - sockets de mix por identificador;
  - um único keyframe de visibilidade esconde o objeto na timeline toda;
  - superfícies sobrepostas a ≥ 5 mm (flicker).
- **Motor**: _decidir após o teste_ (EEVEE vs Cycles lado a lado). Máquina com RTX 3060 12 GB.
- QA antes de entregar:
  - duração 60–80 s;
  - −14 LUFS, ≤ −1 dBTP;
  - flicker;
  - frames pretos ou congelados;
  - sincronia das legendas ±1 frame;
  - contact sheet revisada.

## 12. Biblioteca (`D:\medieval\biblioteca\`)
`INDEX.md` (arquivo | o que é | uso | origem) · `personagens\` · `cenarios\` · `props\` · `musicas\` · `sfx\<categoria>\` · `fontes\` · `refs\` · `ferramentas\` (scripts reutilizáveis).
Regra: **procurar na biblioteca antes de gerar**. O que ficou bom é salvo e indexado.

## 13. Conexões (status)
| serviço | status 2026-12-09 |
|---|---|
| Blender MCP (`mcp__Blender`) | conectado; Blender 5.2.3 aberto |
| Higgsfield | 0,52 créditos (grátis): não gera; usar quando recarregar |
| Google Flow | **extensão Chrome funciona** (selecionar "Browser 1" em list_connected_browsers; "Browser 2" é a instância antiga com erro de grupo de abas). Chrome logado na conta do animeif; o projeto do herói ficou na outra conta (browser embutido). Download: Chrome perfil Default está com "perguntar onde salvar" ligado → precisa desligar para salvar direto. |
| ElevenLabs | aguardando chaves |

## 14. Log de feedback
| data | feedback do usuário | o que mudou |
|---|---|---|
| 2026-12-09 | Briefing inicial do canal (estilo, roteiro, som, legendas, biblioteca, regras de bloqueio) | Criação deste documento |
| 2026-12-09 | Imagens: Higgsfield + Flow; músicas: ElevenLabs Music; tema do teste: Dragão Rei; motor: decidir após teste nos dois | Seções 9, 11, 13 |
| 2026-12-09 | Armadura 3D metal realista e mais brilhante; poções 3D de vidro com líquido que reage; mesma lógica p/ toda roupa; expressões por movimento de olhos/sobrancelhas/boca (nunca sprite) + neutro; capa reage ao movimento; ombreiras devem ficar por cima dos braços | Seção 7 (regras de assets) |
| 2026-12-09 | Roteiro v1 aprovado; ref do herói = opção A modificada (com espada); roupas e acessórios em camada separada do boneco nu, reutilizável | Seção 7 |
| 2026-12-09 | Hook escolhido: opção 1 ("Se você é fraco demais pra enfrentar o Dragão Rei..."); 3 chaves ElevenLabs enviadas; Flow via janela de login no chat | ESTADO_DO_PROJETO.md, seção 13 |
| 2026-12-09 | Ref do covil: opção 3. No teste continuar perguntando qual imagem; na produção normal não perguntar por cada imagem. Cenário com a mesma lógica de texturas reativas das roupas | Seções 2, 8 e 8.1 |
| 2026-12-09 | Covil v1: texturas de tudo precisam ser de objetos reais; moedas = bolota com adesivos; chão sem profundidade; rochas low-poly; fenda quadriculada; lava reta; luz central quadriculada e sem vir de cima | Seção 8.1 |
| 2026-12-09 | Voz da narração = A (Liam); música pelo Google Flow Music | Seção 9 |
| 2026-12-12 | Vídeo 1 não será postado (era teste). Erros: pernas ao contrário, FX solto, colisões, giro "de papel", dragão não senta e é pouco expressivo. Quer sol, cor vibrante, muito mais variedade de planos; meta de 1 vídeo/dia; próximo teste = frame estático do slime, do jeito atual | Seções 5.4 e 5.7; memória |
| 2026-12-13 | Cenário da cidade aprovado como estilo padrão; vídeos de 1:00 a 1:05, sem pausas, voz acelerada; roteiro com direção por fala | Seção 1; skill; montar_narracao.py |
