# Elenco 2D • padrão do cavaleiro v03 • atualizado em 19/12/2026

Arquivo atual: `elenco_2d_v03.blend`. Prévia: `preview_v03.jpg`. As versões v01 e v02 ficam como histórico.
Referências em `ref/`, todas geradas no Flow com `biblioteca/refs/heroi/heroi_ref.jpg` anexado.

| Grupo | Coleções |
|---|---|
| Principais | HEROI_2D, PRINCESA_2D, DRAGAO_2D, ESQUELETO_2D |
| Vila | VENDEDOR_2D, FERREIRO_2D, TAVERNEIRO_2D, VELHA_2D, COZINHEIRA_2D |
| Vila, novos na v03 | SABIO_2D, GUARDA_2D, PAI_2D, MAE_2D, FILHO_2D, ALDEAO_2D |
| Goblins | GOBLIN1_2D, GOBLIN2_2D, GOBLIN3_2D |
| Objeto de papel | CAVALO_PAU |

Os seis novos, os goblins e o cavalo de pau saíram do Flow com o Nano Banana 2.1, porque o Nano Banana 3 estava no limite de uso naquele momento. Se o usuário quiser trocar algum, basta gerar a folha de novo e rodar `tracar.py` e `montar.py`.

## Esqueleto de controle
- Hierarquia: `POSIÇÃO` (pés no chão), `FRENTE • câmera` (paralelo à imagem), `PLANO • espessura` (camadas comprimidas num plano só), ossos.
- `D` é o lado direito do personagem, ou seja, a esquerda da imagem.
- Ossos: raiz, quadril, torax, cabeca, rosto, capa, braco, antebraco, mao, coxa, canela, pe. O dragão tem cauda, asa.D e asa.E, e braço numa peça só. O esqueleto tem `mandibula`.

## Rosto
- Olhos: Piscar, Tedio, Surpresa, Feliz, OlharX, OlharY.
- Sobrancelhas: Surpresa, Reta, Bravo, Triste.
- Boca: Sorrir, Triste, Reta, Fala, Surpresa, Bocejo, Cantar.
- Dragão: também Abrir, Mastigar e Bochecha.
- Uma parte só: `sobr_Surpresa`, `olho_Surpresa`, `boca_Surpresa`. Um lado só: `olhoD_Piscar`, `sobrE_Triste`.
- Cavaleiro sorrindo como no gancho: `Sorrir=1.7` com `sobr_Surpresa=1` e `sobr_Triste=.5`. Com `sobr_Surpresa=.9` sozinha a sobrancelha fica decidida.
- A piscada desliga Tedio, Feliz e Surpresa do mesmo olho enquanto fecha, então não deforma.

## Cuidados que já custaram render
- Mão perto do rosto: centro da mão em x ±0,15 e altura 1,18 na princesa. Em cima do contorno da cabeça parece que está atrás dela.
- Gesto de fala: mão no centro só abaixo do queixo (y < 1,0). Acima disso, por fora do elmo (|x| > 0,50). Antebraço cruzando a boca parece um cachimbo.
- Alcance do braço do cavaleiro: 0,55 m a partir do ombro (±0,20, 1,04), já esticado.
