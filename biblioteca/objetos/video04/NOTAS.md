# Biblioteca do vídeo 04 • Como conquistar a princesa

Abrir [assets_princesa_v02.blend](assets_princesa_v02.blend). As 26 coleções com prefixo `04 •` podem ser importadas individualmente pelo menu Append → Collection. As câmeras do mostruário usam instâncias das mesmas coleções. [Prints dos assets](prints/resultados.jpg). [Folhas de referência do Flow](../../refs/video04_flow/folha_v01.jpg).

Princesa e esqueleto reaproveitam o contorno da cabeça e os pivôs do rig da coleção HEROI_base da vila v03. Os olhos da princesa têm controles de piscar e olhar de lado, a sobrancelha tem Tédio e a boca tem Bocejo e Sorriso. No filhote, os controles separam cabeça, maxilar, asas, patas, braços e cauda. As aves têm controles de cabeça, asa e patas. O bando usa um corvo principal e doze instâncias leves. Para animar o elenco, importar a coleção editável e orientar a frente local −Y para a câmera da tomada.

A página móvel do livro gira no eixo Y a partir da lombada. Cada corda do alaúde tem a propriedade `vibracao`, que aciona o deslocamento. As duas versões do buquê permitem a troca no contato da mordida. A coleção de respingo contém a coroa e as gotas para animar no momento do impacto. Os sopros são peças para posicionar na boca conforme o plano.

[Feira de flores](feira_flores_v01.blend) vincula piso, casas, muralha e natureza da vila original e ocupa a posição de uma banca existente. [Render na praça](prints/feira.png). Usar o vendedor de elenco.blend na tomada da compra. A varanda mobiliada e a manta já estão montadas na [Colina v09](../../cenarios/colina_torre/colina_torre_v09.blend).

Para a montagem, há seis efeitos sintetizados em `biblioteca/sfx/video04/` (alaúde, corvo, pombo, lama, ossos e bocejo). Moedas e asas estão em `sfx/objetos` e `sfx/movimento`. O filhote pode usar as gravações curtas de `sfx/criaturas` e `sfx/magia`. A música prevista é `Medieval Romance.mp3`, na raiz. A sincronização e a escuta com a voz pertencem à montagem.

## Acréscimos de 19/12/2026
- `flores_reais_v01.blend`: buquê com flores escaneadas do Poly Haven dentro do papel original, versão inteira e versão comida.
- `trono.py`: trono de madeira entalhada, vitrais e passadeira da sala do esqueleto. A sala inteira é montada por `videos/04_princesa/completo_v02/roteiros/sala05.py`.
- `texturas/gravura_dragao.png`: gravura do dragãozinho na página do livro da princesa.
- Cavalo de pau de papel: coleção `CAVALO_PAU` em `personagens/elenco_2d/elenco_2d_v03.blend`.
- Alaúde, livro, louça, cesta, pão, queijo, maçãs e manta continuam vindo de `assets_princesa_v02.blend`.
