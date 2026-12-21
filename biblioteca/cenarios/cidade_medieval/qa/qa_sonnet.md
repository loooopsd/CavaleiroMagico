# QA cidade medieval (verificador Sonnet) - 2026-12-13

Arquivo: cidade_medieval_luz.blend (aberto so em background, nada salvo). QA automatico + 22 tiles + 13 renders extras meus (rua/prado nao cobertos pelos tiles, grama 3D ligada, zooms). Extras em `C:\Users\user\AppData\Local\Temp\claude\s\761551428020\scratchpad\ex\`.

## Resultado do script (qa_relatorio.json)
rua_sem_saida 0, prop_na_rua 0, props_sobrepostos 0, prop_dentro_de_casa 0, flutuando 0, prop_solto 2 (bancos), casa_na_rua 1 (igreja). Todos conferidos abaixo.

## Os 4 erros reclamados
1. Props comuns na rua/praca: nao encontrei prop bloqueando pista. Barris/vasos/caixotes da praca estao junto de barraca/poco/carroca. OK (restam so os bancos, item 6).
2. Barris empilhados soltos no gramado: nao encontrei nos tiles (barris de layout todos a <=1.3 m de parede de casa ou ancora). OK, com a ressalva do caixote em (85,25) abaixo.
3. Ruas sem saida: o script deu 0, mas ha 2 pontas visuais suspeitas no norte (itens 3 e 4 da tabela).
4. Grama 3D ate a borda da estrada: NAO resolvido. A grama 3D so existe em 3 retalhos de ~15x15 m (GRAMA_portao_fora x -4..10,y -112..-97; GRAMA_ponte x 1..15,y -141..-131; GRAMA_prado x -1..14,y -189..-174). O resto da estrada tem so o chao verde liso. Nos retalhos: borda dura/retilinea e faixa de chao liso entre estrada e grama (item 1 da tabela). Obs.: o script de tiles esconde GRAMA_*, entao ele nunca enxerga isso.

## Problemas

| # | Tipo | Coord. mundo (X,Y) | Tile | Descricao | Gravidade |
|---|------|-------------------|------|-----------|-----------|
| 1 | grama/estrada | ponte (8,-136); prado (6,-181) | extra p1/p2 (tile 0,-125 / 0,-175) | Grama 3D da ponte e um trapezio com borda reta e termina antes da beira da estrada (faixa lisa verde entre estrada e grama, lado oeste e sul); no retalho do prado o lado oeste da estrada fica sem grama e o leste so a cobre parcialmente, com bordas retas | alta |
| 2 | grama/estrada | toda a estrada (0,-100) ate (3,-195) | tiles (0,-125),(0,-175) | Fora dos 3 retalhos (ex.: (3,-145), (0,-165)) as duas margens da estrada sao so chao liso, sem grama 3D | alta |
| 3 | rua sem saida | (-39,75) | (-50,75) / extra neL | Rua de pedra do anel norte (casas dos dois lados) termina em borda irregular e emenda numa estrada de terra cujo topo e cortado reto no gramado; nada liga ao castelo (muralha a ~15 m) | media |
| 4 | rua sem saida | (40,74) | (50,75) / extra neR | Ponta nordeste do mesmo anel de pedra: acaba abruptamente no gramado, sem ligar a nada (simetrica ao item 3) | media |
| 5 | casa x rua | (33.8,4) igreja | (50,25) e (0,25) / extra ig | Canto SE da igreja encosta/entra ~1-2 m na calcada de pedra/estrada de terra (flag do script confirmado, leve) | baixa |
| 6 | prop solto | (-5.5,9.5) e (5.5,10) | (0,25) | Dois bancos no meio da praca, 5-6 m do poco/carroca, sem encostar em nada (pela regra do usuario deveriam ficar junto de parede/barraca/poco/fonte). Nao bloqueiam a passagem | baixa |
| 7 | prop solto | (85,25) | (100,25) | Cluster caixote+barris entre casa e muralha, a 2.1 m da parede (nao encostado); o script nao pegou | baixa |
| 8 | feno solto | (-4,-146), (-7,-150), (19,-131), (-70,-158) | (0,-125),(0,-175), extra f2/farmL | Fardos de feno isolados no prado, longe de casa/carroca (os do (-78,-192) e (-104,-160) estao junto de casa/carroca e ok). Sao gerados em build_cidade.py L591-592 e o QA nao os checa (so le layout.props) | media |
| 9 | casas sobrepostas | (-58,26) | (-50,25) | Casa laranja e casa vermelha grande com telhados se interpenetrando | media |
| 10 | casas sobrepostas | (71,-23) | (50,-25) | Duas casas laranja/vermelha com telhados sobrepostos na borda direita do tile | baixa |
| 11 | margem do rio | (-20..-4,-122), (20..25,-118), (-25..-20,-135) | (0,-125) | Faixas retangulares de terra ao longo das margens com degraus retos (retangulos soltos), margem norte/sul de espessura desigual; pequena fresta verde junto da cabeceira da ponte (-2,-114) | baixa |
| 12 | casa x estrada | (0.4,-110) e (5,-107) | (0,-125) | Duas casas coladas nas bordas da estrada de terra, ladeando um trecho de pedra; encostam na pista, sem recuo | baixa |
| 13 | casa x estrada | (7,-96) | (0,-75) | Casa com a quina a ~0 m da borda da estrada de terra logo ao sul do portao | baixa |
| 14 | borda de via | (49,-8) | (50,-25) | Meio-fio da rua de terra com degraus serrilhados (transicao pedra/terra) | baixa |
| 15 | carroca | (-104,-160) | extra f1 | Carroca de feno parada no meio do prado, longe de qualquer caminho (provavel ok, atras da fazenda) | baixa |

Nao encontrei: arvore no meio da rua, cerca atravessando caminho, vasos sem planta/floreiras vazias visiveis (nao da para julgar vaso a 20 px/m em vista de cima), calcada solta isolada, pilha de barris no gramado.

## Tiles conferidos e OK (alem dos itens acima)
- (0,75) castelo: muralha, torres e portao ligados a rua norte da praca. OK.
- (100,25), (-100,25), (100,75), (-100,75), (100,-25), (100,-75), (-100,-25), (-100,-75): muralha, torres, arvores e pedras no prado; sem props indevidos (so item 7 e arvores). OK.
- (50,75) e (-50,75): so o item 3/4 (pontas do anel norte). Resto OK.
- (0,25) praca: barracas, poco, fonte, carroca, barris/vasos junto de ancoras, ruas saindo da praca; sem bloqueio de pista. OK exceto item 6.
- (-50,-25), (0,-25), (50,-25), (-50,-75), (50,-75), (0,-75): ruas ligando praca, portao e aneis; portao (0,-83) liga a estrada de terra. OK exceto itens 10, 13, 14.
- (-100,25) e (-50,25): casas ao longo de ruas, sem prop na pista. OK exceto item 9.

## Observacoes de metodo
- Os tiles de 50 m escondem GRAMA_* e nao cobrem y < -100 fora de x=0 (fazenda a oeste/leste em x -125..-60 e 40..70, y -150..-195); renderizei essas areas a parte.
- Imagem dos tiles muito lavada (superexposta), o que dificulta ver props pequenos; nao apliquei correcao.
