# 13 — Coreografia de ação: estudo das 16 referências (18/11/2026)

Fonte: 16 lutas de anime pedidas pelo usuário (JJK Yuji×Choso, Toji×Dagon, Yuji/Todo×Hanami; Naruto/Sasuke×Momoshiki,
Lee×Gaara (2 versões, uma em stick figure), Kakashi×Obito, Sasuke×Bee; DBS Goku×Jiren (2); MHA Deku×Todoroki;
HxH Gon×Hisoka; Kimetsu Tanjiro/Uzui×Gyutaro; One Piece Luffy×Lucci; Kengan Agito×Sen; Mob Psycho Shimazaki).
Vídeos em `D:\animeif-refs\acao` (fora do repo); folhas de quadros (12 fps) em `D:\animeif-refs\acao\folhas`;
ferramenta: `blender/tools/analisar_acao.py` (cortes + movimento + folhas dos trechos de pico).

## 1. Ritmo de corte (medido)

| medida | faixa nas 16 | mediana |
|---|---|---|
| cortes por minuto | 17 (stick fight) – 64 (Yuji×Choso) | ~42 |
| duração mediana do plano | 0,58 – 2,25 s | **~0,8 s** |
| planos com menos de 0,5 s | 15 – 44 % | **~33 %** |

Regra: numa luta de 15 s, **14–18 planos**. Um terço deles são "flashes" de 2–6 quadros (impact frame, quadro
abstrato de energia, close de olho). Os planos longos (1,2–2 s) são só três tipos: **o respiro antes** (tensão),
**a troca contínua de golpes** num plano médio e **o plano-assinatura** (orbital, travelling atrás do raio).

## 2. Coreografia (o que se repete em todas)

1. **Antecipação → explosão → reação.** Todo golpe forte tem 0,3–0,6 s de carga (close no punho/olho, câmera parada
   ou push lento), um impacto de 2–4 quadros e a reação em outro plano (corpo voando, cara deformada).
2. **Troca contínua num plano médio** (Naruto×Momoshiki, Gon×Hisoka): 1,2–1,5 s sem corte, os dois de perfil,
   golpe/bloqueio/esquiva alternando a cada 3–5 quadros, câmera acompanhando de lado. É o que dá "coreografia".
3. **Plano/contraplano de olhos** antes do golpe decisivo (Yuji×Choso, Tanjiro, Kakashi): ECU 0,3–0,6 s cada.
4. **Insert de detalhe** antes da ação (mão na corrente do Toji, dedos do Todoroki, kunai do Obito): 0,3–0,5 s.
5. **Distância muda o tempo todo:** colados → afastam (salto para trás) → avançam de novo. Nunca parados.
6. **O golpe final ganha silêncio:** branco/preto chapado 0,5–1,5 s antes do resultado (Black Flash, Kengan).

## 3. Câmera

- **Ângulos extremos**: contra-plongée e plano holandês (inclinado 15–30°) em quase todo golpe; câmera reta só no
  respiro.
- **Push-in rápido / crash zoom** no impacto; **whip pan** para ligar dois planos de ação.
- **Travelling acompanhando** o personagem que corre (Sasuke subindo a escada, Deku voando): o fundo vira linhas.
- **Plano orbital** curto (1,5–2 s) só no clímax.
- **Tremor** só no impacto (3–6 quadros), nunca contínuo.

## 4. Efeitos especiais (catálogo para a edit em Python)

| efeito | onde | como fazemos |
|---|---|---|
| **impact frame invertido** (preto/branco + 1 cor) | Black Flash, Gear 5, Deku | Python: limiar + inverter + tingir, 2–4 quadros |
| **flash chapado** (tela inteira de 1 cor, 1–2 quadros) | Yuji×Choso (ciano), Gyutaro (magenta) | Python |
| **quadro abstrato de energia** (riscos no preto) | Yuji×Choso, Uzui | Python: traços de energia sobre preto |
| **smear / multi-exposição** (punhos fantasma) | Goku×Jiren, Frieza | Python: sobrepor 3–4 quadros deslocados |
| **linhas de velocidade / fundo abstrato** | Lee stick fight, Goku, Kengan (radial) | Python (já temos linhas de foco) |
| **rastro de luz em zigue-zague** (personagem rápido) | Uzui | Python: polilinha brilhante com bloom |
| **aura tremulando** (2–3 desenhos em ciclo) | Goku | Python: chama/aura do kit motion |
| **raios** | Kakashi, Bee, Goku | Python |
| **fagulhas e detritos** | todos | partículas do Blender + Python |
| **poeira/fumaça que cobre a tela** | Gaara, Lee, Toji | **Flow** (fumaça em fundo verde, 0 crédito em imagem) |
| **rim light colorido** (cor do poder no contorno) | Yuji×Choso, Gojo | Blender: luz de recorte na cor do poder |
| **gradação de 1 cor** no momento de perigo | Gyutaro (magenta), Toji | Python: tingir o quadro |

## 5. Cenário

- Fundo simples e chapado aguenta a luta (stick fight: placas de cor + linhas); o detalhe vai nos personagens/FX.
- No ar ou na troca rápida, o fundo vira **placa abstrata** (cor + linhas de velocidade): barato e mais legível.
- Destruição do cenário acompanha a escala do golpe (chão rachado → muro → prédio).

## 6. Regras para as lutas do canal (desde 18/11)

1. Storyboard antes do Blender, com tempo de cada plano; 14–18 planos por 15 s.
2. Cada golpe forte: antecipação (0,3–0,6 s) → impacto (2–4 quadros com impact frame) → reação em outro plano.
3. Pelo menos uma troca contínua de golpes num plano médio (1,2–1,5 s) com mocap da Mixamo + mãos/pés no IK.
4. Câmera nunca reta durante a ação; um plano-assinatura (orbital ou travelling) no clímax.
5. Silêncio + branco/preto chapado antes do resultado do golpe final.
6. Olho do rig + olho_design + ouvido em todos os planos (regra geral do canal).

## 7. Primeira luta feita com este método (AÇÃO 8, vídeo 03, 18/11/2026)

Storyboard aprovado → `blender/secoes/acao8.py` (rig + Mixamo + rosto) → `blender/tools/acao8_edit.py` (efeitos por
plano) → `producao/acao8_audio.py` (som). olho_rig 0, olho_design 10/10 metas. Lições de pipeline:
- Planos que só existem na edit (sinais de mão, colisão, branco): esconder cenário/personagens por plano e renderizar
  com fundo transparente; a edit põe céu, galáxia, templo. **Toda chave de visibilidade precisa de uma chave inicial
  "visível" no quadro 1** (sem ela o personagem some desde o começo).
- Depois de cada trecho de mocap, chave NEUTRA (pelve/coluna/peito/cabeça) logo DEPOIS do fim da transição: senão a
  última inclinação do clipe (corrida = tronco para a frente) fica presa nos planos seguintes.
- Corrida/soco no chibi: abrir os cotovelos com o polo (pole_arm ±0,38) — o olho do rig pegou cotovelo no tronco.
- Close de um personagem: apagar a luz de recorte do OUTRO (o vermelho do Sukuna deixou o cabelo do Gojo rosa).
- Impact frame alternado: inverter em PRETO E BRANCO (limiar), nunca 1−cor (roxo/laranja viram verde/azul).
- Cortes de prédio: o topo tem que escorregar ≥ 15% da altura e inclinar ~17° para ler de longe.
- Sinais de mão: PNG real das mãos (o usuário manda) com halo na cor do poder sobre o fundo do Flow, nunca no rig.
- Templo/domínio: usar o VÍDEO (movimento sutil), não a imagem parada.
- (18/11) Pose de corpo inteiro da biblioteca (deitado, rolar, cair): desligar o limite de 25–30° do tronco do mocap
  (mocap.LIMITE/EXAGERO) senão a pose fica pela metade; depois MEDIR a malha deformada e subir a raiz até o chão
  (corpo chibi é mais grosso que o da biblioteca). Comer = 'q:Consume' com o objeto preso no osso da mão.
- Peças "extras" do elenco (braços de baixo do Sukuna Heian) viram parte da malha ao montar o rig: não dá para animar
  separado sem refazer o personagem.
- (19/11) Seções normais com o motor `blender/lib/secao.py`: NUNCA escalar o personagem (root.scale) — a cabeça-bola
  e o rosto não escalam juntos e aparece uma cabeça duplicada; bebê = criança dentro de um berço. Todo ator ganha chave
  inicial no quadro 1 (senão aparece na 1ª posição marcada antes da hora). Janela da ação = pausa ANTES da fala
  (vem de producao/secXX.json; a timeline não guarda a pausa). Câmera 'rosto' pelo centro da cabeça-bola (meio do osso
  head), distância ≥ 1,8 m; planos de dupla/ombro calculados batem em cabeças/paredes: preferir 'geral' com posições.
