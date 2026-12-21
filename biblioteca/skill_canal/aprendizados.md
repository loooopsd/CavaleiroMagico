# Aprendizados e preferências do usuário

Arquivo vivo. Toda IA que terminar um vídeo, uma cena ou um retorno do usuário acrescenta aqui, sem esperar pedido. Uma linha por item: data, o que aconteceu, causa, regra. Juntar itens repetidos. Regra que mudou substitui a antiga.

## O que o usuário gosta
- Vídeo 04 inteiro é a referência de animação do canal (20/12/2026: "a animação desse vídeo ficou incrível").
- Boneco 2D de papel em mundo 3D realista, tudo com textura.
- Câmera que viaja com a narração, sem corte no mesmo cenário.
- Grama com vento visível durante o vídeo inteiro.
- Quando ele pede uma correção, só aquilo muda. Animação aprovada, mão, moedas e tempos ficam iguais.
- Mesmo resultado com menos esforço e menos tempo: reaproveitar presets.
- A skill é usada e atualizada por conta própria, sem lembrete.
- Roteiro (20/12/2026): sempre passar pela skill humanizer; nada de maneirismo de IA como "[algo negativo] + [frase tranquilizadora engraçada]" ("Calma, ..."). Ritmo agressivo com um re-hook por seção e humor bobinho agradaram.
- Narrativa (20/12/2026): herói desastrado, azarado e confiante (Tom e Jerry), nunca vence e repete o erro; o mundo o atrapalha, nunca é culpa dele. Narrador só diz "você", sem quebrar a quarta parede. Personagens sem voz. Monstros com motivação compreensível. Mundo ciente de ser RPG. Sem anacronismo. Sem escalada obrigatória. Termos de RPG sem explicar. Final abrupto, sem moral. Party (elfa, maga, ladino) existe mas só entra quando o roteiro pedir.
- Economia (20/12/2026): no começo do canal, roteiro só nos 3 cenários que existem (cidade, masmorra, torre alta). Ser criativo no local dentro deles e em variações simples (noite, sem a fonte, objeto do tema). Preferir objetos da biblioteca; figurante sem papel no roteiro é sempre do `elenco_2d_v03`. Asset novo só se o roteiro exigir, e vai para a biblioteca. Nunca anotar essas escolhas no roteiro.

- 20/12/2026 • No Flow sempre usar Nano Banana 2.1. Salvar no projeto e deixar Downloads sem resíduos. Na Missão dos ratos, o usuário pediu especificamente rato e queijo realistas com textura, mantendo humanos do elenco 2D.

## Erros e causas
| data | defeito | causa | regra |
|---|---|---|---|
| 20/12/2026 | Ninho e caixas encobriram o rato e o barril | A câmera baixa cruzou o volume dos adereços | Ver a trajetória rasante em sequência e iniciar o primeiro plano com a lente apontando para outro lado. |
| 20/12/2026 | Punho se adiantou à guarda da espada | O objeto imóvel no mundo e a mão do papel usavam relógios diferentes | Aplicar no_plano ao ponto de pega até o último instante de apoio. Conferir a distância projetada em pixels. |
| 20/12/2026 | Memória esgotada ao carregar instâncias do Blender | Dois testes simultâneos além do render do Claude | Enfileirar os renders do vídeo atual. |
| 20/12/2026 | rosto e corpo atravessam a bancada | câmera alta inclina o papel para cima do balcão | `na_frente_de()`; conferir todo plano com móvel na frente |
| 20/12/2026 | gota de suor com a ponta gorda para o herói | ângulo invertido | `suor()` já sai certo; ponta fina aponta para a cabeça |
| 20/12/2026 | chão liso visto de cima | a grama de câmera cobre só um leque no chão | câmera alta ou aérea exige `prado.cobrir` e `prado.plantar` |
| 20/12/2026 | personagem aparece do nada | visibilidade ligada com ele dentro do quadro | `entra_pela_borda()` enquanto a câmera fecha em outro assunto |
| 20/12/2026 | sala do trono vazia | props só perto da porta | encher fundo e laterais na vista mais aberta: ouro, baús, estantes, tochas, estandartes |
| 20/12/2026 | degrau reto no vestido sentado | a forma sentada começava mais estreita que o quadril | deformação começa na largura real da peça; conferir a silhueta em 100 % |
| 20/12/2026 | grama atravessando toalha e queijo | grama de câmera por baixo da manta | `prado.vazio_retangular()` |
| 20/12/2026 | nuvens borradas diferente entre prévia e final | desfoque do compositor em pixels | comparar emenda só na mesma resolução |
| 20/12/2026 | grama da vila levaria mais de uma hora | `scene.ray_cast` custa 47 ms por raio em cena com muitas instâncias | juntar as malhas numa árvore só (`prado._bvh_cena`): 26 s |
| 20/12/2026 | céu 4x mais nítido a 100 % do que na prévia | desfoque do compositor é em pixels e foi montado a 25 % | `render.py` agora escala todo desfoque pela porcentagem; comparar 1 quadro a 100 % com a prévia antes da fila longa |
| 20/12/2026 | salto de sobrancelha e clarão na emenda entre arquivos | cada cena tinha seu rosto e seu reflexo de lente | começar a cena nova no valor da anterior e trocar em 0,2 a 0,5 s (`emenda_sobrancelha`, `vaza_chave` em `c02.py`) |
| 20/12/2026 | queda de energia deixou 1 quadro cortado que existia na pasta | o PNG estava sendo gravado | `montar.py` recusa quadro sem o fim do arquivo; tirar o cortado e rodar `produzir.py PASTA render`, que só refaz o que falta |
| 20/12/2026 | abrir um quadro levava 12 s | D: é HD mecânico e havia várias leituras ao mesmo tempo | uma leitura pesada por vez em D:, sem threads; Claude e GPT não conferem pastas inteiras ao mesmo tempo |
| 20/12/2026 | Blender visível preso por muito tempo | laço pesado mandado pela ponte, sem como interromper | medir 50 repetições antes de mandar; com ele ocupado, usar `modelos/fundo.py` |
| 20/12/2026 | objeto que devia ficar atrás das moedas passou para a frente | o ator foi aproximado da lente e levou a bolsa junto | recuar o objeto pela mesma linha do olhar (bolsa em `c03.py`) |
| 19/12/2026 | duas cenas renderizadas com arquivo antigo | `.blend` não salvo após mudar o roteiro | `produzir.py render` recusa |
| 19/12/2026 | salto de brilho na passagem do dia | sombra de torre fora do quadro | tirar do render o que só projeta sombra |
| 16/12/2026 | passos errados aprovados por pose parada | conferência em quadros isolados | ver um ciclo inteiro de cada personagem |
Anteriores: seções "Atuação" e "Revisão de movimentos" do `SKILL.md`.

## O que fica sempre a cargo do usuário
- Dar a palavra final sobre o som. Informar quais trechos foram realmente ouvidos e quando houve apenas medição.
- Aprovar gancho, roteiro, personagem ou cenário novo e prévia, salvo dispensa expressa para a produção em questão.
- 20/12/2026 • Em retomada após interrupção, nove PNGs da Missão dos ratos tinham tamanho normal, mas estavam incompletos. Verificar IEND e decodificação antes de pular arquivos existentes. Exemplo em videos/05_missao_ratos/producao/qa/validar.py.

## Missão dos ratos • 20/12/2026
- O usuário quer pelinhos com profundidade, olhos expressivos e flexão das patas em repouso. Usar mechas de geometria afilada com variação de largura e direção. Alternar o apoio das patas. Conferir o contato dos filhotes com a curvatura da palha antes e depois da entrada da espada.
- Ao roubar uma arma, a iniciativa precisa ser visível. Mostrar o salto inteiro, a mordida e só depois a soltura e o recuo. Ao comer, sincronizar farelos em arco com as mordidas.
- Pergaminho realista deve abrir na mão. Aplicar a referência do Flow na folha flexível com UV e deformar as duas pontas em espiral.
- Destacar avisos do jogo com entrada animada e som. Rastrear a cabeça para a barra de vida, abrir espaço acima do capacete e animar cada perda com partículas.
- Música da prévia considerada baixa. Em Missão dos ratos o usuário escolheu Tavern Jig2.mp3. Ponto de partida da revisão, 4,9 LU abaixo da voz depois de abrir espaço na fala. Conferir pela escuta.
- Prévia com travadas relatadas mesmo com PTS regular e sem repetição teve pico de 28,1 Mb/s em 1 s. Controlar o bitrate e fornecer cópia leve. No Blender em lote, usar caminho absoluto para cada prefixo de render.
