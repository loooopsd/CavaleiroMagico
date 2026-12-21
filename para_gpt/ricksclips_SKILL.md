---
name: ricksclips
description: Produz Shorts verticais narrados em PT-BR no estilo Ricks Clips (bonecos 2D de cabeça branca em mundo 3D/2.5D no Blender), do hook ao MP4. Use quando o usuário pedir /ricksclips, um vídeo, cena, frame, personagem, cenário ou roteiro do canal medieval. Não use para edição de footage nem conversa comum.
---

> Cópia gerada. Editar só em `D:\medieval\biblioteca\skill_canal\SKILL.md` e rodar `sincronizar.py`. Para o GPT: onde aparecer `mcp__Blender`, conector, subagente, Opus ou Sonnet, usar a ferramenta equivalente disponível. Caminhos `D:\medieval` valem para todos.

# ricksclips

## 0. Como usar e manter esta skill (vale para qualquer IA e qualquer esforço)
Fonte única: `D:\medieval\biblioteca\skill_canal\`. As cópias em `.claude`, `.codex` e `para_gpt` saem dela.

**Ao começar qualquer vídeo, cena ou correção de animação, sem esperar pedido:**
1. Ler `aprendizados.md` inteiro (gostos do usuário, erros e causas).
2. Ler `receita_video.md` e, ao animar, `animacao.md`.
3. Copiar a cena pronta mais parecida de `videos/04_princesa/completo_v03/roteiros/` e trocar tempos, posições e falas. Esse vídeo é a referência de qualidade aprovada.
4. Usar `ferramentas/papel2d/cena.py` e `gestos.py`, `ferramentas/prado.py` e `skill_canal/modelos/`. Escrever função nova só quando nenhuma serve.

**Ao terminar um vídeo, uma cena ou um retorno do usuário, sem esperar pedido:**
1. Registrar em `aprendizados.md` cada preferência nova, defeito, causa e regra.
2. Passar para `gestos.py`, `cena.py`, `prado.py` ou outra ferramenta o que foi criado e pode servir de novo. Acrescentar uma linha em `animacao.md`.
3. Regra que mudou: corrigir no lugar, sem deixar duas versões.
4. Rodar `python D:/medieval/biblioteca/skill_canal/sincronizar.py`.
5. Registrar em `ESTADO_DO_PROJETO.md` o que mudou.

**Conferência mínima quando o esforço é baixo:** folha de 1 quadro a cada 10, recorte em 100 % de mãos, cintura, contato com móveis e chão, vistas de cima sem chão liso, ninguém surgindo dentro do quadro, emenda entre cenas.

Canal de Shorts medieval/RPG. Projeto em `D:\medieval`. Estado atual: `ESTADO_DO_PROJETO.md`. `FLUXO_CANAL.md` é histórico e medições: leia só o trecho que precisar.

## 1. Travas (nunca violar)
1. Sem imagem de referência (Higgsfield ou Google Flow, conta do usuário), nada é gerado: personagem, cenário ou objeto.
2. Gerador, Blender ou chave ElevenLabs falhou: parar e avisar. Não contornar.
3. Construir no Blender aberto e visível (`mcp__Blender`). Se estiver ocupado em outra produção, usar modelos/fundo.py em instância separada, conforme receita_video.md. Render e medição em segundo plano.
4. Portões de aprovação: hook → roteiro → personagem/cenário novo → still → render.
5. No teste, perguntar qual imagem de referência; na produção, escolher sozinho.
6. Personagens, cenários, músicas e textos originais: copiar estilo, nunca obra.

## 2. Formato
- 1080x1920, 30 fps, H.264, **1:00 a 1:05** (alvo 1:02). **59 s ou menos: nunca, em hipótese nenhuma**; conferir a duração do MP4 final por código.
- Narração PT-BR falando com "você". Herói recorrente sem nome, troca de figurino.
- Fluxo: hook (propor 3) → roteiro → decupagem → referências → narração → animação → prévia → render → montagem → QA.

## 3. Roteiro
Ao escrever ou revisar roteiro, ler `roteiro.md` (estrutura, narrativa, economia, publicação, modelo). Sempre passar pela skill humanizer.
- 210–230 palavras, voz acelerada (~1,25x, sem mudar o tom), voz começa em 0,1 s, **sem pausas e sem respiros** entre falas ou dentro delas. O vídeo acaba 0,1–0,3 s depois da última palavra.
- Só os 3 cenários existentes (cidade, masmorra, torre alta) e assets da biblioteca; nunca anotar isso no roteiro.

## 4. Variedade (o que mais faltou no vídeo 1)
- Buscar **10 ou mais lugares/vistas** e vários personagens ou multidão. No mesmo ambiente, ganhar variedade com o deslocamento da câmera e mudanças de enquadramento dentro da tomada.
- Repertório: zoom-out que revela exército ou cidade gigante; silhueta no pôr do sol; dia e noite no mesmo lugar; rosto através de grade ou galho; vista de cima; POV; corte (por dentro do monstro, subsolo); macro de objeto com reflexo; mesa cheia; ângulo baixo de poder.
- Padrão: maior parte em **gramado ensolarado a céu aberto**; outros cenários conforme o roteiro.
- Na decupagem, cada plano tem: lugar, escala, ângulo, **ação do personagem** e a palavra em que a câmera chega.

## 5. Câmera
- Frame 0 já em movimento. Nunca parada: creep de 2–10 %/s, respiro ≤ 0,4 s.
- Push-in é o padrão e chega no substantivo ou verbo; pull-back revela; arco/pan leva de um sujeito ao outro. Movimentos de 0,6–1,3 s, arranque ~0,3 s, pico a ~40 %, pouso longo.
- Enquanto lugar, tempo e ação forem contínuos, usar uma câmera em movimento na mesma tomada. Aproximar, afastar ou mudar o ângulo para guiar o olhar, chegando ao elemento indicado pela narração. Prolongar a tomada enquanto a ação exigir. Reservar cortes para mudanças de lugar ou tempo e para reações ou punchlines em que o corte tenha função narrativa. Em mudanças de lugar ou tempo, considerar dissolve de 3–6 quadros, whip ou nuvem.
- Câmera se movendo não substitui ação em cena.

## 6. Personagens
- Cabeça grande branca (#FDF9F6), de ovo (nunca círculo perfeito), sem nariz; contorno marrom-escuro (~3 % da cabeça), mais grosso embaixo à direita.
- Sobrancelhas em cunha grossa que carregam a emoção; olhos pretos pequenos; boca pequena e fora do centro; dentes só em pico.
- Corpo em cápsula ou túnica; membros em palito; chapéu grande e torto. Figurante se diferencia por silhueta e cor.
- Herói modular: `HEROI_base` + rig, figurinos `FIG_*` e acessórios `ACC_*` presos a ossos, nunca fundidos.
- Metal com relevo e brilho forte; vidro 3D com líquido que reage; capa com física (`bake_molas`).
- Expressão por shape keys (`set_expressao`), nunca troca de sprite; parte de um neutro; muda quase a cada fala; piscadas e olhar.

## 7. Atuação (erros do vídeo 1 que não se repetem)
- Em todo plano o personagem faz algo: corpo inclina, gesticula, reage.
- **Todo verbo do roteiro aparece na tela** (cair, sentar, ofegar).
- Pernas seguem o sentido do deslocamento; pé não desliza.
- Nenhum trajeto atravessa pilar, objeto ou pilha: checar colisão quadro a quadro.
- Giro de figura 2D nunca como folha virando: inclinar o corpo, mexer a cabeça, ou esconder a troca com poeira.
- Efeito 2D (suor, "Z", linhas, lágrimas, impacto) só preso a alguém ou algo, com reação.

## 8. Luz e cor
- Vibrante e claro. Alvo no still: brilho L* 45–55, pixels em sombra ≤ 25 %, saturação 40–55 %. Cena noturna é azul e legível, nunca preta.
- Uma luz principal quente a ~40°, preenchimento frio; mesma direção na cena; rosto sempre branco e legível; o objeto da história é o mais iluminado e detalhado.
- Paleta própria por lugar (quente × turquesa/azul); mudança de humor = mudança de hora ou clima.
- Céu com nuvens, raios suaves, bloom só no que brilha, vinheta leve, profundidade por névoa de distância e DOF.
- Método: medir → comparar com a referência → corrigir a maior diferença → medir de novo (`biblioteca\ferramentas\medir_video.py`).

### 8.1 Luz padrão do canal e adaptação ao ambiente
- Módulo `biblioteca\ferramentas\luz_real.py`, preset **`dia` v2** (tarde: `tarde` v2). Não usar a luz toon (`toon_lib.luz_modo`) para render final.
- Como ligar num cenário: `LR.preparar('dia')` (materiais PBR com o albedo do kit + céu HDRI Poly Haven 8k + sol `SOL_REAL` alinhado + render + pós); por plano: `LR.vista(cam, rel=25–70)`. `rel` = ângulo do sol a partir da frente da câmera; nunca atrás (> 110).
- Receita (já gravada no preset, não mexer sem medir): exposição 0,82 (Khronos PBR Neutral), céu 0,95, sol 7,5 #FFEBCF, saturação 1,12; quente nas luzes (ganho 1,08/1,0/0,90) e frio nas sombras (lift 0,975/0,99/1,04); curva em S (brilho alto sem lavar o preto); vinheta leve.
- **Brilho que invade a câmera** (marca do Ricks Clips): bloom largo e quente (0,6, limiar 1,0), halo nos reflexos fortes, estrelas de 6 pontas nos especulares de metal/água, ghosts de lente, Sun Beams quando o sol está no quadro e **vazamento de luz quente vindo do lado do sol** mesmo com ele fora do quadro.
- Metas medidas (`medir_luz.py`): L* 60–74, contraste (desvio L*) 18–27, p5 11–31, p95 90–97; sombras com b* < 0 (frias), luzes com b* > 0 (quentes).
- Versão anterior (mais escura) em `luz_real_v1_backup.py`.
- Em interiores fechados, como a masmorra, adaptar o preset às fontes do local. Usar luz principal quente nas tochas e braseiros visíveis, junto às paredes ou nos cantos. Preservar a queda de intensidade com a distância, a direção das sombras, a profundidade e os reflexos coerentes com o material. Conferir se teto, paredes e vãos explicam qualquer contribuição do céu ou do sol. Manter o preenchimento discreto e conter o bloom nas fontes e nos reflexos plausíveis.

**Otimização de render (sem perda visível, padrão):** o `luz_real.vista()` chama `otimizar_render.preparar_camera(cam)`, que faz duas coisas. (1) Árvores Poly Haven cheias só quando têm 140 px ou mais no quadro; as menores e as de fora do quadro (> 25 m) usam o LOD de `lod_arvores.py`, com 26–32 % dos triângulos. (2) A água simulada da fonte só liga quando aparece. Resultado: −30 a −65 % de tempo e imagem idêntica. Em plano de vídeo, chamar antes de renderizar; câmera que anda: `pos=[pontos do trajeto]`. Medição completa: `cenarios\cidade_medieval\relatorio_render.md`. A neblina volumétrica (`vol>0`) dobra o tempo: usar só em fim de tarde ou feixes.

## 9. Estilo visual padrão (cenário da cidade aprovado em 2026-12-13, "por enquanto")
Referência viva: `biblioteca\cenarios\cidade_medieval\cidade_medieval_luz.blend`; vistas em `previews\luz_v2\final\folha_final_v2.jpg`.
- Tudo 3D, **sem PNG de fundo**. Formas estilizadas e cor viva; materiais PBR (albedo do kit + textura Poly Haven como detalhe), não toon chapado.
- Céu HDRI nas vistas externas. Para iluminar exteriores e interiores, seguir a seção 8.1. Render EEVEE.
- **Grama com vento visível em todo exterior, o vídeo inteiro:** `ferramentas/prado.py` (`vento`, `cobrir`, `plantar`, `vazio_retangular`). Câmera alta nunca mostra chão liso.
- Vegetação sempre de modelo Poly Haven; grama 3D perto da câmera; água, bandeirolas, árvores e nuvens animadas.
- Personagens: bonecos 2D de cabeça branca (seção 6). Pendência: os do frame C do slime ainda não usam a luz real.
- Não usar mais os modos antigos (covil em Cycles, fundo PNG 2.5D), salvo pedido do usuário.

Estrutura (cobrada em 2026-12-13): prop comum sempre encostado em parede/barraca/poço/carroça/cerca/fonte e fora da pista; nenhuma rua sem saída (esquina com calçamento); prédio nunca sobre rua; grama 3D por cima da borda dos caminhos; vegetação sempre de modelo Poly Haven (vasos e floreiras: `ph_plantas.py`). Antes de mostrar: `ferramentas\qa_cidade.py` com zero itens + agente Sonnet só verificando as vistas de cima.

Nos dois: props por toda parte, nada de chão vazio; procurar na biblioteca antes de gerar e salvar o que ficou bom (`.blend`, `ref`, `preview.png`, `NOTAS.md`, índice).

## 10. Blender
- Versão 5.2 (`C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`), RTX 3060 12 GB, OptiX.
- Chamadas pequenas pelo conector (preparar, assets, um grupo por vez). Nunca render de animação dentro de uma chamada.
- Ao abrir/reverter arquivo: uma chamada só para isso, o resto em outra.
- Animar em segundos, a partir dos tempos da narração, nunca em quadros fixos.
- Objetos repetidos sempre instanciados; versão leve para o que é pequeno; luzes pequenas por emissão. Esconder coleções pesadas na viewport.
- Render: sequência PNG, adaptive sampling + denoise OptiX, persistent data, retomável (`use_overwrite=False`). Cintilou: subir amostras.
- Pegadinhas 5.2: keyframes em `action.layers/strips/channelbags`; shape key nova nasce com `value=1`; `view_layer.update()` antes de parentar; um único keyframe de visibilidade vale para a timeline toda; superfícies sobrepostas a ≥ 5 mm; metal só em malha em grade (`mk3d`); pose por `matrix_basis = rest^-1 @ alvo`; `image_settings.media_type`.

## 11. Conferir antes de mostrar ou renderizar
Por código sempre que possível; reprovou, não renderiza.
- Colisões, pés no chão, mão no objeto que segura.
- Cabeça não cortada, sujeito não coberto ≥ 5 quadros, câmera fora de geometria, rosto e placas livres da legenda.
- Nada de quadro preto ou congelado; luz e cor nos alvos.
- Still: comparar lado a lado com a referência nesta ordem: composição → luz → materiais → atmosfera → acabamento. Mudar uma coisa por vez.
- Vídeo: prévia a 25–50 % e contact sheet do vídeo inteiro.

## 12. Áudio, legenda, montagem
- Narração ElevenLabs, voz **Liam** (`TX3LPaxmHKxFdv7VOQHJ`), fala por fala com tempos. **Voz acelerada (sped up)**: `montar_narracao.py` corta os respiros e calcula o atempo para fechar em ~62 s (teto 1,35); se não fechar entre 60 e 65 s, ele para e o roteiro é que muda. Ferramentas `el_audio.py`, `montar_narracao.py`; chaves em `.secrets\elevenlabs_keys.json`, rotação por conta.
- Música: Google Flow Music, taverna medieval, uma faixa do início ao fim (biblioteca `musicas\`).
- SFX diegéticos da biblioteca; nunca efeito de meme.
- Manter a música de fundo claramente audível sob a narração e os efeitos, com a voz à frente. Escutar trechos densos da montagem e ajustar o ganho e a redução automática da trilha pelo resultado ouvido. Conferir o master em −14 LUFS e ≤ −1 dBTP.
- Legenda: Pixelify Sans Bold, amarela, CAIXA ALTA, contorno preto, 1 palavra (máx. 3), sem pop, sem pontuação exceto "?", ~100 px, centro em y ≈ 1060, ~0,07 s antes da palavra.
- Entrega em `videos\NN_slug\`, versões numeradas, nunca sobrescrever.

## 13. Economia de tempo e tokens
- Uma sessão por etapa; ao terminar, gravar o estado em `ESTADO_DO_PROJETO.md` e limpar a conversa.
- Scripts que fazem render + contact sheet + checagens numa chamada só; ler uma folha, não quadro a quadro.
- Melhoria entra na biblioteca compartilhada, não só na cópia do vídeo.
- Ler só o trecho necessário de arquivos grandes.
- Subagentes só quando o usuário pedir.
- Medir um quadro antes do render e informar o tempo total.

## Revisão de movimentos e cenários — lições da masmorra, 16/12/2026

- O erro mais frequente foi aceitar passos olhando poses isoladas. Antes de aprovar qualquer caminhada ou corrida, ver ao menos um ciclo de cada personagem em cada sentido, também na curva e na rampa. Medir a direção do joelho em relação ao deslocamento, a sola durante o apoio e o deslizamento. Conferir o desenho renderizado, pois elementos planos com deslocamento em profundidade podem girar para trás ou sumir mesmo com IK correto.
- Segundo erro grave foi deixar céu ou fundo bege em interiores ao ocultar salas. Verificar o enquadramento inteiro, inclusive as bordas, nos dois lados dos cortes e durante o movimento, com as mesmas coleções do render. Conferir teto, fundo e continuidade das paredes.
- Checar cotovelos, punhos e contatos quadro a quadro. As mãos precisam ser visíveis na frente da cabeça e do objeto quando o seguram. Revisar o início, pico e retorno de cada gesto secundário do roteiro. Não substituir a ação por uma pose genérica.
- Rever separadamente a entrada de dentes e língua, flexão e atraso da ponta, objetos engolidos, queda e sustentação do corpo. Conferir música, efeitos e impactos contra a voz na montagem.
- Na decupagem, prever em imagem o contato, a transferência e a reação quando um personagem toma um objeto de outro. Checar quadro a quadro se a mão, o objeto e quem o pega dividem o espaço e se o contato explica a trajetória. Em perseguição, manter a trajetória da ameaça e de cada membro do grupo ao reenquadrar. Mostrar a desaceleração ou a causa da parada antes de trocar para o estado seguinte. Conferir em prévia o trecho inteiro, inclusive a passagem entre corrida, conjuração, acerto e reação.
- Repetir o recurso aprovado dos closes motivados pela narração, como os pés do cavaleiro e o detalhe da porta na masmorra. O movimento de câmera deve levar o olhar ao detalhe quando ele explica a ação.

## Direção de arte compartilhada • 18/12/2026

No Flow, sempre selecionar Nano Banana 2.1 e anexar biblioteca/refs/heroi/heroi_ref.jpg ao gerar imagens de referência. Preferir salvar direto no projeto. Se o navegador usar Downloads, mover somente os arquivos recebidos nessa operação para a pasta do projeto e conferir a origem e o destino. Manter o boneco, pele branca, cabeça e proporções nos personagens humanos, caracterizando por figurino, cabelo, expressão e silhueta. Traçar a arte em peças 2D articuladas e comprimir a profundidade como no herói v03. O esqueleto tem anatomia própria e o filhote recorrente é 2D. Pombo e corvo breves podem ser aves naturais 3D.
O contraste desejado é caricatura 2D em ambiente 3D realista. Todo objeto realista precisa de textura. Usar primeiro a biblioteca, buscar no Poly Haven o que faltar. Evitar montanhas lisas próximas, conferir distância, desfoque e continuidade por várias câmeras. Estofados precisam de volume, costuras e trama. Cortinas precisam de suporte preso à estrutura, dobras, peso e movimento. Ver ESTADO_DO_PROJETO.md de 18/12.

## Elenco 2D e direção • 19/12/2026

Usar `biblioteca/personagens/elenco_2d/elenco_2d_v03.blend` para os moradores da vila, a princesa, o dragãozinho, o esqueleto, os goblins e o cavalo de pau. Eles seguem o cavaleiro v03: traçado sobre a referência do Flow e camadas comprimidas num plano só. Animar com `biblioteca/ferramentas/papel2d/atuar.py`. Criar personagem novo pela mesma linha (`tracar.py` ou `recortar.py`, depois `montar.py`). Ler antes as NOTAS.md de `elenco_2d` e de `papel2d`.
Quem estiver animando o vídeo decide a direção e registra a decupagem na pasta do vídeo. No mesmo cenário não há corte: a câmera viaja com a narração e os personagens continuam no lugar, cada um com a própria ação.
Flores são modelos reais do Poly Haven, como em `biblioteca/objetos/video04/flores_reais_v01.blend`. O dragãozinho abre a boca com `Abrir` e mastiga com `Mastigar`.

## Som, legenda e conferência • 19/12/2026

Efeitos e mixagem: `biblioteca/ferramentas/som/` (NOTAS.md explica a receita). Na faixa da fala a trilha e os efeitos abrem espaço só enquanto há palavra. Medir não substitui a escuta: avisar o usuário quando ninguém ouviu a montagem.
Legenda: escolher a altura bloco a bloco para não cobrir rosto nem o objeto de que a fala trata. Modelo em `videos/04_princesa/completo_v03/legenda.py`, com os rostos medidos por `roteiros/rostos.py`.
Antes de renderizar a cena inteira, conferir se o `.blend` foi salvo depois da última mudança no roteiro em Python. No vídeo 04 duas cenas foram renderizadas com o arquivo antigo.
Em passagem de tempo, procurar salto de brilho no chão de um quadro para o outro: sombra de torre ou prédio fora do quadro pode cobrir a cena de repente.
