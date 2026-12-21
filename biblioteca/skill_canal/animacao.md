# Catálogo de animação

Tirado da análise de todas as cenas do vídeo 04. Os números são os que funcionaram. Funções em `biblioteca/ferramentas/papel2d/` (`atuar.py`, `cena.py`, `gestos.py`, `aves.py`).

## Como pensar uma ação
1. Cada ator é uma função do tempo em segundos. Nada de quadro fixo.
2. Três camadas somadas: `vivo()` (respiro, sempre ligado), gesto principal, reação do rosto.
3. Todo gesto tem antecipação de 0,08 a 0,15 s, pico com easing `sai` ou `pulo` e retorno mais lento que a ida.
4. Cabeça, tronco e capa não chegam juntos. A capa atrasa e passa do ponto.
5. Rosto muda a cada fala: sobrancelha primeiro, olhar junto, boca depois. Piscar fora de ritmo com `pisca(t,...)`.
6. Figurante faz uma tarefa em laço (martelar 1,9 Hz, mexer o caldeirão 0,85 Hz, lustrar caneca 2,2 Hz) e reage uma vez ao acontecimento central.

## Gestos prontos (`gestos.py`)
| função | uso | números |
|---|---|---|
| `parado` | pé no chão, vivo | |
| `susto` | percebe algo | sobe em 0,08 s, some em 0,9 s |
| `medo` + `suor` | treme e sua | 9 Hz nos joelhos, 11 Hz no corpo |
| `respira_fundo` | antes de cantar ou falar | peito +13 % largura, +7,5 % altura |
| `canta` + notas | cantoria | boca 2,6 Hz, corpo 0,85 Hz |
| `boca_fala` | conversa | 3,05 Hz com variação |
| `cansa` | tédio, desânimo | Tedio .78, Reta .6 |
| `escorrega_e_para` + `poeira` | entra derrapando | 3,4 m em 0,46 s |
| `corre_frente` (cena.py) | corre para a câmera | 3 a 3,3 passos/s, altura .17 a .20 |
| `A.andar` | anda de lado | passada .92, altura .10 |
| `entra_pela_borda` | entrada discreta | 0,74 s enquanto a câmera fecha em outro |
| `na_frente_de` | corpo não fura balcão | aproxima pela linha do olhar |
| `z_do_sono`, `brilho_em`, `olhos_no_escuro` | efeitos presos | |
| `formas_sentar` + `senta` (cena.py) | vestido senta na poltrona ou no chão | |

Mão em objeto do mundo: `no_plano(A, ponto)` converte o ponto para o desenho e `A.braco(...)` leva o punho até lá. Objeto na mão: `na_mao`. Objeto que troca de dono: interpolar entre os dois pontos de pega por 0,3 a 0,4 s com um arco pequeno, com os dois personagens reagindo.

## Câmera
`camera(t)` devolve posição, alvo, lente e giro. Posição, alvo e lente em `trilho`, que não para nas chaves e não passa do ponto. Somar `ruido` de 1,2 cm e 0,35° e `treme` em impacto.

| movimento | receita | onde |
|---|---|---|
| sobe a torre | 55 m em 0,9 s, lente 17 → 36, guinada e inclinação por `olha()` | c02, 5,0 a 5,9 s |
| mergulho | 55 m → 1,4 m em 0,7 s, chega no herói na palavra | c02, 6,4 a 7,0 s |
| acompanha andando | paralela a 3 m, lente 27 a 29 | c03, 12,2 a 14,3 s |
| fecha no detalhe | lente 33 → 41, câmera alta, 0,4 s | c03, moedas em "vinte moedas" |
| fica na altura do pequeno | desce para 0,8 m | c03, dragãozinho |
| queda | câmera cai junto, 18 m em 0,5 s, `treme` .07 no impacto | c04 |
| recua revelando salão | recua na frente do personagem e sobe, lente 29 → 20 | c05, 29,9 a 31,5 s |
| fecha na coroa | lente 32 → 50, pousa na palavra | c05, "coroa de ouro" |
| passeio por assuntos | vai ao objeto citado e volta para o rosto de quem reage | c06, 47 a 54 s |
| passagem do dia | arco lento com sol, nuvens e cor mudando por `hora()` | c06, 54 a 59 s |

## Passagem de um cenário para outro
Sempre causada por algo da cena. As duas pontas precisam bater no mesmo quadro.
| transição | função | regra |
|---|---|---|
| asa do corvo cobre a lente | `asa_lente`, `asa_passa` | cobre 100 % nos 3 últimos quadros; a cena seguinte abre com a mesma asa |
| objeto sai voando para o céu | `no_papel` + câmera inclina | a cena seguinte começa no céu e desce |
| lama na lente, luva limpa | `lama_lente`, `lama_bate` | mesma semente nas duas cenas |
| clarão da saída | `estouro`, `estouro_chave` | exposição 0 → 5,5 em 0,4 s |
Enquanto algo escuro cobre a lente, `vaza_chave` apaga o vazamento de luz.

## Ação por cena, para copiar
- **Serenata (c02):** derrapa, dedilha, enche o peito, canta, corvo pousa no elmo e o corpo cede, bando chega em fila com 0,1 s entre pousos.
- **Feira (c03):** buquê vai do balcão ao vendedor, ao herói e à boca do dragãozinho. Vinte moedas caem a cada 0,043 s, quicam e empilham.
- **Escalada (c04):** quatro apoios alternados presos à pedra (62 % do ciclo parados), arranque a cada puxada, pé escapa, pernas correm no ar, olha para baixo, sorri amarelo.
- **Empurrão e queda (c04):** pombo encara, empurra em dois tempos, pausa no ar de 0,3 s, queda de cabeça, pernas tremem para cima.
- **Masmorra (c05):** limpa a lente em três passadas, saca espada com brilho, treme, corre olhando dos lados, pares de olhos acendem enquanto a luz baixa.
- **Roubo da coroa (c05):** câmera fecha na coroa, mãos entram pela borda, tremem com ela, herói festeja, esqueleto apalpa a cabeça, brasa nos olhos, os dois correm.
- **Piquenique (c06):** manta sacode e assenta, objetos caem no lugar um a um, princesa desce pelas mãos do dragãozinho e senta, cada façanha do herói tem objeto próprio e a princesa murcha um pouco a cada volta.
- **Final (c06):** abre um olho, depois o outro, revira, sai de mãos dadas; o herói continua falando atrás. Acaba no sorriso.

### Ratos e objetos soltos • 20/12/2026
- Em papel2d/ratos.py, clona cria uma hierarquia articulada com malhas compartilhadas. bicho anima cabeça, cauda, respiração e pares diagonais das patas. Para a carga seguir a curva, aplicar a mesma rotação ao deslocamento entre o focinho e o centro do queijo. Ver objetos.py em videos/05_missao_ratos/producao/roteiros.
- Espada presa na tábua, mão no papel. Travar a posição do cabo em coordenadas do mundo, resolver o punho com no_plano e liberar o objeto no mesmo instante em que o punho começa a subir. Medir a separação pela câmera com qa/geometria.py do mesmo vídeo.

### Revisão da Missão dos ratos • 20/12/2026
- Usar ferramentas/papel2d/ratos_v03.py para mechas em duas seções, apoio alternado, flexão no salto e repouso. Exemplos em videos/05_missao_ratos/producao/final_v03/roteiros/. detalhes.py contém as expressões e os farelos. folha.py desenrola velino com UV fixo por 19 quadros. placar.py na pasta final_v03 calcula posição e escala da HUD a partir de qa/rostos_02.json.
