# som • efeitos sintetizados e mesa de mixagem

`foley.py` cria os efeitos sem serviço externo e sem gastar crédito: passos na grama, na pedra e na madeira, pancadas, pedra, espada, armadura, louça, asa, pássaros, grilos, vento, corda, papel, mordida, mastigação, arroto, formigas. Corvo, pombo, alaúde, lama, ossos e bocejo vêm de `biblioteca/sfx/video04`. `le('video04/corvo')` lê um som da biblioteca `biblioteca/sfx`.

`Mesa(duração).poe(nome,t,som,db,pan,bus,pico)` coloca o som no tempo. `db` é o volume percebido em 100 ms. Com `pico=True` o ponto mais forte do som cai em `t`.

Exemplo de uso no vídeo 04: `videos/04_princesa/completo_v02/som/efeitos.py` (396 sons) e `mixar.py` (voz, trilha e efeitos).

## Receita de mixagem que funcionou nas medições
- Trilha 8 LU abaixo da voz, com uma mão no volume que levanta os trechos baixos da própria faixa.
- Na faixa da fala (250 a 5000 Hz) a trilha e os efeitos cedem só o necessário enquanto há palavra. Grave e brilho ficam inteiros. A voz fica 7 dB à frente na mediana.
- Final em −14 LUFS e pico de −1,6 dBTP antes do AAC.
- O Claude mede, mas não escuta. Falta sempre a escuta humana.
