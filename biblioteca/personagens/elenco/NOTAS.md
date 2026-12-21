# Elenco (figurantes) — 2026-12-13
- Script: `ferramentas\elenco.py` (`build()`, `folhas_preview(dir)`); arquivo: `elenco.blend` (11 personagens lado a lado, coleção ELENCO).
- Refs: `refs\video02_flow\elenco_A.png` e `elenco_B_familia.png` (Flow, escolhidas por mim).
- Base idêntica ao HEROI_base (mesmo rig, corpo, rosto com shape keys); nomes com prefixo: `sabio_rig`, `sabio_olho.R`...
- Expressões: `heroi_anim.set_expressao(nome, frame, pref='sabio_')` (também `piscar`, `olhar`, `piscadas_auto` com `pref`).
- Coleções por personagem: `<NOME>` > `<nome>_base` (+`_rosto`), `FIG_<nome>`, `ACC_<nome>_<objeto>` (vareta, lanca, saco_sal, concha, caneca, garfo, martelo, cesto, bengala).
- Escala do rig dá a silhueta (vendedor baixo e largo, taverneiro e ferreiro largos, filho 0,62 com cabeça 1,22 pelo osso head).
- Em cena com perspectiva: Locked Track do rig para a câmera (como o herói). Na prévia ortográfica, sem Locked Track (o giro desalinha as camadas).
- Prévias: `preview_A.png`, `preview_B.png`, `preview_elenco.jpg`.
| nome | figurino | expressão base |
|---|---|---|
| sabio | manto azul, chapéu roxo torto, barba e cabelo brancos, vareta | feliz |
| guarda | cota de malha, tabardo vermelho/amarelo, chapéu de ferro, lança | cansado |
| vendedor | túnica marrom, avental verde, gorro, saco de sal nas costas | maroto |
| cozinheira | vestido laranja, mangas bufantes, avental, lenço com nó, concha | feliz |
| taverneiro | camisa, colete escuro, bigode, careca, caneca com espuma | bravo |
| pai | capuz mostarda, túnica rasgada, garfo | triste |
| mae | vestido verde-azulado, coque ruivo | feliz |
| filho | túnica, gorro verde caído | surpreso |
| ferreiro | camisa cinza, avental de couro, bandana, fuligem, martelo | determinado |
| aldeao | camisa azul remendada, chapéu de palha, cesto de maçãs | neutro |
| velha | xale roxo, saia cinza, rugas, bengala | cansado |
