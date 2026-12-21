# Roteiro do canal Cavaleiro Mágico

Ler inteiro ao escrever ou revisar qualquer roteiro. Aprovado pelo usuário em 20/12/2026. O tema vem sempre do usuário; a estrutura abaixo é a mesma em todo vídeo.

## 1. Alvo
- TikTok é o foco, YouTube Shorts é bônus. Meta: 10 mil seguidores, além de views.
- Público de 16 a 30 anos, conhece medieval e RPG sem ser jogador assíduo. Conteúdo fácil de digerir e family friendly. O visual simpático segura o scroll, o roteiro direto leva até o fim.
- Formatos: "o que acontece se..." e lista numerada, misturados. Majoritariamente RPG fantasioso, pouco de curiosidade medieval real.
- Concorrentes para comparar: ricksclips, miloq (@heymiloq), BaamcitoBR, Mostly Animated, Zack D. Films (referência do futuro estilo explainer). Pesquisa de tendência com vidIQ só quando o usuário pedir.

## 2. Estrutura (1:00 a 1:05, 210 a 230 palavras)
| Bloco | Tempo | Palavras | Função |
|---|---|---|---|
| Hook | 0 a 3 s | ~12 | O herói já está numa situação que poderia acontecer de verdade no mundo de RPG, ou uma pergunta aberta. Sem apresentação. |
| Seção 1 | 3 a 15 s | ~45 | Primeira tentativa ou primeiro item. |
| Seção 2 | 15 a 27 s | ~45 | Abre com re-hook. |
| Seção 3 | 27 a 39 s | ~45 | Re-hook e provocação de comentário dentro da fala. |
| Seção 4 | 39 a 51 s | ~45 | Re-hook. |
| Fechamento | 51 a 62 s | ~28 | Última tentativa e última frase em loop com o hook. |
O `montar_narracao.py` confere o tempo final. Contar as palavras por código antes de mostrar.

- **Hook:** situação relacionável e possível de acontecer naturalmente no universo (pegar uma missão, entrar numa taverna, abrir um baú). Nada que caia do céu sem motivo. Quem joga RPG precisa pensar "isso poderia acontecer comigo".
- **Re-hook:** cada seção abre com uma frase curta que renova a curiosidade ("Você tenta de novo", "Você desce outra vez"). Ritmo agressivo, sem pausa.
- **Provocação de comentário:** uma opinião plantada na fala, uma vez por vídeo. Não vira pergunta ao público.
- **Loop:** a última palavra dita leva ao começo do hook, quando o tema permitir.
- **Final:** pode ser abrupto, sem moral e sem piada que resume o vídeo. Uma piada solta basta. Sem "se inscreva".

## 3. Narrativa
- O herói é desastrado, azarado e confiante, no tom de Tom e Jerry: repete a mesma coisa e se dá mal de novo. **Nunca vence.** O mundo sempre o atrapalha, nunca é culpa dele.
- O narrador diz sempre "você", nunca o nome do herói, e nunca há quebra da quarta parede.
- Personagens não têm voz: sem fala citada, só ação, expressão e narrador.
- Monstros e figurantes não são vilões. A motivação deles é compreensível (a mãe protege os filhotes, o grupo está de mudança).
- Os personagens sabem que o mundo é um RPG: vida, missão, nível e inventário podem aparecer. Um só universo, sem enfatizar.
- Dano de desenho animado liberado: engolido, esmagado, virar sapo. Family friendly.
- Sem anacronismo (nada de boleto ou wifi). Sem escalada obrigatória: cada tentativa pode ser igualmente ruim. Termos de RPG (party, loot, boss) entram sem explicação.
- Humor bobinho: consequência literal, anticlímax, reação dos figurantes.
- Sem série fixa. O herói e a fórmula são a identidade. Secundários sem papel fixo.

## 4. Economia (vale para Claude e GPT)
- Só os 3 cenários existentes: cidade medieval, masmorra e torre alta (`biblioteca/cenarios/colina_torre`). Ser criativo no local dentro deles e em variações simples (noite, sem a fonte, objeto do tema).
- Objetos da biblioteca primeiro. Figurante sem papel no roteiro é sempre do `elenco_2d_v03`. NPC específico que o roteiro exige pode ser criado e salvo na biblioteca.
- A party (elfa, maga, ladino; refs em `biblioteca/refs/video03_flow/`) só entra se o roteiro pedir, e depois de achatada no padrão v03.
- **Nunca anotar** escolha de asset, figurante ou cenário dentro do roteiro. Isso fica no raciocínio.

## 5. Escrita
- Passar todo roteiro pela skill humanizer antes de mostrar.
- Evitar: "[algo negativo] + frase tranquilizadora engraçada" ("Calma, ..."), "não é X, é Y", fecho com moral, trio forçado, travessão.
- PT-BR falado, frases curtas, números pequenos e exatos.

## 6. Publicação
- Título curto só com o tema, sem pergunta. Serve de descrição no TikTok.
- Descrição do YouTube: 3 a 4 hashtags, as mesmas do TikTok (`#rpg #medieval #fantasia #cavaleiromagico`).

## 7. Antes de mostrar
Hook relacionável. Um re-hook por seção. Herói não vence. Só os 3 cenários. Humanizer aplicado. Palavras entre 210 e 230. Nenhuma anotação de produção no texto.

## Modelo: "Missão dos ratos" (cidade, taverna)
**Hook:** Você acabou de aceitar a primeira missão: matar dez ratos no porão da taverna!

**Seção 1:** Você desce a escada de espada em punho, sem medo. O primeiro rato está comendo queijo. Você ataca, a espada entra na tábua do chão e não sai mais. O rato pega o queijo e vai embora com calma. A missão marca zero de dez.

**Seção 2:** Você arranca a espada e tenta de novo. O segundo rato dorme dentro de uma bota velha. Você chega na ponta dos pés, mas um barril solto desde ontem rola pelo porão e leva você escada acima. O rato nem acorda. Continua zero de dez.

**Seção 3:** Você desce outra vez. O terceiro rato é uma mãe com sete filhotes num ninho de palha. Você hesita um segundo, e ela leva a sua espada para o ninho, que agora tem cama nova. Esse é o rato mais perigoso, e quem discordar nunca enfrentou uma mãe.

**Seção 4:** Sem espada, você vai de frigideira. Os ratos formam uma fila e carregam queijo para o fundo, porque a taverna entra em reforma amanhã e eles precisam se mudar. Você entra no meio da mudança, e uma caixa de queijos despenca na sua cabeça. Sua vida desce para três.

**Fechamento:** Você sobe a escada arrastando a frigideira. O taverneiro olha o contador, zero de dez, e te entrega a próxima missão: matar dez ratos no sótão. Você aceita.

(Volta ao hook sem emenda.) Título: Missão dos ratos na taverna. Hashtags: #rpg #medieval #fantasia #cavaleiromagico
