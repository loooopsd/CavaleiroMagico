# Receita de um vídeo, passo a passo

Segue o vídeo 04 ("Como conquistar a princesa", aprovado em 20/12/2026 com o comentário "ficou incrível"). Cada passo diz o que reaproveitar. Um modelo com pouco esforço deve copiar e trocar números, sem reinventar.

## Pasta de produção
```
videos/NN_slug/producao/
  video.json        cenas, quadros, mix, tempos da voz (modelo em videos/04_princesa/completo_v03/video.json)
  decupagem.md      tabela tempo | cenário | ação de cada um | câmera
  roteiros/         abreNN.py (só abre o cenário), cNN.py (cena), rcNN.py (monta, grava e salva)
  NN_nome.blend     um por cenário contínuo
  quadros/ teste/ qa/ som/ previa/
```
`desl` no `video.json` é o número de quadros descontados quando a cena começa do quadro 1 por causa de simulação (a feira do vídeo 04 usa 310 por causa da água da fonte).

## Passos
1. **Texto e voz.** Roteiro pela estrutura de `roteiro.md` (humanizer, só os 3 cenários), de 210 a 230 palavras, narração pronta com tempos por palavra (`narracao_tempos.json`). Tudo o que vem depois usa esses segundos.
2. **Decupagem.** Uma linha por trecho contínuo. Colunas: tempo, cenário, ação de CADA personagem (também os de fundo), câmera com a palavra em que chega. Cenário igual = uma tomada só. Troca de cenário = transição motivada por algo da cena (ver `animacao.md`).
3. **Elenco e objetos.** Procurar em `biblioteca/INDEX.md`. Personagem em `personagens/elenco_2d/elenco_2d_v03.blend`. Falta alguém: folha no Flow com `refs/heroi/heroi_ref.jpg` anexada, depois `papel2d/tracar.py` e `montar.py`.
4. **Cena em Python.** Copiar `videos/04_princesa/completo_v03/roteiros/cNN.py` mais parecido:
   - `c02.py` personagem parado que atua, bando de aves, mergulho de câmera
   - `c03.py` caminhada lateral com vários figurantes, balcão, objetos passando de mão em mão
   - `c04.py` escalada, pombo, queda com impacto
   - `c05.py` interior, corrida, dois personagens disputando um objeto
   - `c06.py` + `c06_monta.py` + `c06_props.py` tomada longa com oito atores, passagem do dia
   Começo de todo arquivo: `SAI='D:/medieval/videos/NN_slug/producao/'` e `exec(open('D:/medieval/biblioteca/ferramentas/papel2d/cena.py',encoding='utf-8').read())`.
5. **Grama e campo.** Em todo exterior: `prado.cobrir(...)`, `prado.plantar(...)`, `prado.vento(1.)`. Interior com jardim ou vaso: nada.
6. **Gravar no Blender visível.** `python produzir.py PASTA refaz 04`. Se ele estiver ocupado: `blender -b --python modelos/fundo.py -- roteiros/abre04.py roteiros/rc04.py`.
7. **Teste.** `python produzir.py PASTA teste 04 10 50` e olhar a folha. Depois recortes em 100 % de mãos, cintura, contato e chão. Muitos defeitos só aparecem em 100 %.
8. **Prévia em 25 %** para o usuário, com som e legenda. Corrigir e só então render final.
9. **Render final.** `python produzir.py PASTA render`. Retomável. Recusa `.blend` mais velho que o roteiro.
10. **Legenda, som, montagem.** `produzir.py PASTA rostos`, `legenda.py PASTA`, efeitos em `som/efeitos.py` (copiar o do vídeo 04), `mixar.py`, `montar.py PASTA previa/arquivo.mp4`.
11. **Conferir o MP4.** 60 a 65 s, sem quadro preto ou repetido, saltos só onde há troca planejada, −14 LUFS. Ver a folha do vídeo inteiro.
12. **Atualizar a skill** (rotina no começo do `SKILL.md`).

Todos os comandos `.py` desta página estão em `biblioteca/skill_canal/modelos/`.

## Números do vídeo 04
- 1860 quadros, 30 q/s. Amostras EEVEE: gancho 24, demais 16.
- RTX 3060 em 100 %: cerca de 6 s por quadro em exterior com campo cheio. Planejar perto de 3 horas para o vídeo inteiro.
- `render(animation=True)` mantém o motor vivo. Quadros soltos custam 10 a 14 s no primeiro.
- O desfoque do compositor é em pixels. `escala_comp(pct)` e `render.py` corrigem por resolução. Sem isso a prévia e o final ficam diferentes.
