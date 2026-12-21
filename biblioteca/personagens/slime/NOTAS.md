# Slime (luz real) — 2026-12-13
- Script: `ferramentas\slime_real.py`; arquivo: `slime_real.blend` (um slime normal, 1,9 m). Ref: `refs\video02_flow\slime_folha.png`.
- `criar(nome, altura, loc, coll)`: mini 0,28 (pote), normal 1,9 (engole o herói), dividido 2 x ~1,0, gigante 9.
- Rosto = sistema do elenco: `heroi_anim.set_expressao(expr, f, pref='<nome>_')` (olhos pretos com brilho, sobrancelhas e boca com shape keys).
- Forma: `deformar(ob, f, amassar=, esticar=)` (escala, volume constante); shape keys `inflar`, `murcho` (sal: vira poça, rosto deita, bolhas descem — use `set_forma(ob, f, murcho=v)`), `boca_aberta` (engolir).
- `tremer_bolhas(ob, f0, f1)`: bolhas balançam e sobem.
- Material `slime_gelatina`: transmissão + refração por raytracing (EEVEE), absorção verde no volume, verniz espelhado → pega estrelas/halo do pós da luz real.
- Prévias na cidade com a luz padrão: `preview_cidade.png` (normal, gigante, bravo, maroto, mini), `preview_murcho.png`. Render 1920x1080 ~26 s com a cidade inteira.
- Atenção: ao fazer prévia dentro da cidade, NÃO salvar `cidade_medieval_luz.blend`.
