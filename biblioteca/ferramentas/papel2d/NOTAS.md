# papel2d • personagens de papel no mundo 3D

Pega uma folha do Flow e devolve um boneco articulado em que todas as camadas ficam num plano só, como o cavaleiro v03.

1. `tracar.py config.py nome` para pessoas, `recortar.py` para criaturas com peças próprias, `avulso.py` para objeto de uma peça. Rodam no Python do sistema. Os exemplos de configuração estão em `personagens/elenco_2d/config*.py`.
2. `montar.py`, dentro do Blender, cria a coleção com ossos, rosto e materiais.
3. `atuar.py` anima. Cada ator e cada câmera é uma função do tempo em segundos, gravada quadro a quadro por `toca()`.
4. `aves.py` traz pombo e corvo 3D com asa aberta para voo.
5. `bl.py` manda um script para o Blender aberto do usuário (porta 9877). Abrir arquivo é sempre uma chamada separada.
6. `cena.py` é a caixa de ferramentas de toda cena (elenco, adereço na mão, luz, lente suja, céu do dia) e carrega `gestos.py` (susto, medo, suor, canto, entrada pela borda). Catálogo em `skill_canal/animacao.md`.
7. `folha.py` junta quadros numa folha de conferência.

## Como dirigir com atuar.py
- `tr(t,(t0,v0),(t1,v1,'sai'),...)` faz passagens, `trilho` faz trajetos contínuos de câmera, `rota` faz trajetos no mundo, `ruido` e `treme` dão vida.
- `A.braco('D',x,y,mao=ângulo)` e `A.perna('E',x,y)` posicionam pela ponta. `A.frente('D',15)` traz o braço para a frente das outras peças.
- `A.no_osso('cabeca',(x,y))` acha um ponto preso ao osso, para a mão acompanhar o rosto.
- `A.mundo(x,y)` leva um ponto do desenho para o mundo, para encaixar objeto na mão.

Exemplos completos, do mais simples ao mais cheio: `videos/04_princesa/completo_v03/roteiros/c02.py` até `c06.py`.
