# Relatório de custo de render — cidade medieval v3 (2026-12-13)

**Como foi medido.** Rodei `ferramentas\perfil_render.py` em segundo plano, com o .blend salvo, em 1080×1920 a 100 %, EEVEE com 64 amostras, luz_real dia v2 e a água da fonte assada, no quadro 150. Para cada câmera fiz um render de aquecimento e dois de base (tirei a média). Depois desliguei **um recurso por vez** e cronometrei de novo. Dados brutos em `perfil\perfil.json`.
Diferenças de até ±4 % são ruído da medição.

## Tempo por quadro hoje (tudo ligado)

| câmera | tempo por quadro |
|---|---|
| prado (abertura, campo aberto) | **60 s** |
| praça | **39 s** |
| fonte (close) | **31 s** |

Nos renders finais das 9 vistas (`previews\luz_v2\final\`): prado 62 s, praça 44, fonte 31, rua 30, portão de fora 31, **ponte 116** (árvores do rio de perto + grama 3D), igreja 36, beco 23, taverna 27.

Um Short de 60 s tem 1.800 quadros a 30 fps. Nesse ritmo, **um vídeo leva 15 a 30 horas de render**, longe da meta de um vídeo por dia.

## O que pesa (economia ao desligar só aquilo)

| recurso | prado | praça | fonte | comentário |
|---|---|---|---|---|
| **Árvores Poly Haven (2.700)** | **−82 %** | **−81 %** | **−70 %** | É de longe o maior peso. Somam **567 milhões de triângulos**: árvores grandes com 320–520 mil triângulos cada, pinheiros com 55–70 mil. Até as que estão fora do quadro pesam, porque entram no mapa de sombra do sol. |
| **Água simulada da fonte** | −26 % | −24 % | −26 % | Pesa até onde a fonte **não aparece** (prado). A cada quadro a malha de 280 mil vértices é lida do cache (6,5 GB). A espuma e os respingos não pesam quase nada. |
| Amostras 64 → 32 | −42 % | −44 % | −44 % | O tempo é praticamente proporcional às amostras. |
| Amostras 64 → 16 | −70 % | −69 % | −69 % | |
| Neblina volumétrica (`VOL_REAL`) | +42 % | **+126 %** | +12 % | De dia ela fica **desligada**. Só entra no fim de tarde e em cenas com feixes de luz, e aí o tempo chega a dobrar. |
| Raytracing (reflexos) | −2 % | −1 % | −4 % | Quase de graça. |
| GI rápido | 0 | 0 | −2 % | De graça. |
| Sombras mais simples | 0 | 0 | −2 % | De graça. |
| Pós (bloom, halo, estrelas, fantasmas, light leak) | −2 % | 0 | −3 % | De graça: **o lens flare novo não custa nada**. |
| Grama 3D | −1 % | 0 | −2 % | De graça (só existe nas câmeras de fora). |
| Floreiras e vasos Poly Haven | 0 | 0 | −2 % | De graça. |
| Resolução 75 % | −1 % | +1 % | −5 % | **Não adianta.** O peso está na geometria, não nos pixels. |

## O que dá para abrir mão (do mais vantajoso ao menos)

**Sem perda visível (só otimização):**
1. **Árvores leves fora do close (LOD).** Árvore a mais de ~40 m da câmera, ou fora do quadro, troca para uma versão com 5–10 % dos triângulos (Decimate, ou o LOD do próprio Poly Haven). De longe não se vê diferença, e a sombra continua igual. Estimativa: −50 a −70 % no tempo total. **Maior ganho de todos.**
2. **Água só quando a fonte aparece.** Desligar o `FR_dominio` nas câmeras que não veem a fonte: −25 % nessas cenas, sem mudar nada na imagem.
3. **Árvores por câmera** (como já fazemos com a grama 3D). Cada câmera só carrega as árvores do seu cone de visão, mais uma faixa para as sombras.

**Com perda pequena (decidir depois de ver os finais):**
4. **48 amostras em vez de 64**: −25 %. Com 32: −44 %, mas aparece um pouco de granulado nas folhas e na água; dá para compensar com denoise na edição.
5. **Fonte com a água em loop**: assar 4–5 s e repetir, em vez de 10 s. Economiza disco (6,5 GB) e o tempo do bake (49 min); no render não muda nada.

**Não vale a pena cortar** (custam ≈ 0): lens flare e pós, reflexos, GI rápido, grama 3D, floreiras, resolução. A neblina volumétrica já vem desligada de dia.

**Estimativa com os itens 1 e 2:** prado de ~60 → ~15–20 s por quadro; praça de ~39 → ~10–14 s. Com 48 amostras, cai mais ~25 %. Fica em torno de **4–7 h por Short de 60 s**, contra 15–30 h hoje.

## APLICADO (2026-12-13): itens 1 e 2, sem perda visível

- **Árvores LOD** (`ferramentas\lod_arvores.py`): versão "de longe" de cada árvore. As folhas ficam com 25 % das ilhas, cada uma 2× maior (mesma cobertura). Os galhos finos são rareados e os galhos e o tronco decimados. Resultado: 26–32 % dos triângulos, com o mesmo material e o mesmo vento. A regra é por **tamanho na tela**: árvore com 140 px ou mais de altura no quadro fica cheia; menor que isso, ou fora do quadro a mais de 25 m, vira LOD. Na prática ficam só 1–14 árvores cheias por câmera, de 2.531.
- **Água só quando aparece** (`ferramentas\otimizar_render.py`): o `FR_dominio` liga só se a fonte está no quadro e não está escondida atrás de prédio (raycast). Hoje liga em praça, fonte, rua e aérea.
- Os dois rodam sozinhos no `luz_real.vista()` (`otimizar=True`). Para um plano de vídeo, chamar `otimizar_render.preparar_camera(cam)` antes de renderizar. Para câmera que anda, passar `pos=[pontos do trajeto]`.

| vista | antes | depois | diferença na imagem |
|---|---|---|---|
| prado | 62 s | **24 s** (−62 %) | 0,04 % dos pixels (ruído de folha) |
| praça | 44 s | **23 s** (−48 %) | 0 |
| fonte | 31 s | **22 s** (−30 %) | 0 |
| rua | 30 s | **20 s** (−34 %) | 0 |
| portão de fora | 31 s | **17 s** (−47 %) | 0 |
| ponte | 116 s | **40 s** (−65 %) | 0,05 % (ruído de folha) |
| igreja | 36 s | **17 s** (−52 %) | 0 |
| beco | 23 s | **13 s** (−42 %) | 0 |
| taverna | 27 s | **14 s** (−48 %) | 0 |

Total das 9 vistas: **400 s → 190 s (−52 %)**. Comparação lado a lado: `previews\luz_v2\comparar_lod2.jpg`.
A média ficou em ~21 s por quadro, o que dá **~10 h por Short de 60 s**. A estimativa de 4–7 h acima era otimista: o que sobra agora é o custo normal da cidade (casas, props, sombras). O próximo corte possível é o das amostras (64 → 48: −25 %; 64 → 32: −44 %), e esse muda um pouco a imagem.
