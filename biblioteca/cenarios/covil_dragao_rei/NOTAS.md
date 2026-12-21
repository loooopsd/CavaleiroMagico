# covil_dragao_rei — notas

- Ref: `ref.jpg` (Flow, Nano Banana 3, opção 3 de `refs_flow_v1/`). Aprovada 2026-12-09.
- Gerado por `biblioteca\ferramentas\build_covil.py` → `build(out_blend)`; herói: `com_heroi(expr, frame)`.
- Arquivos: `covil_dragao_rei.blend` (cenário limpo), `covil_still_heroi.blend` (cenário + HEROI), `preview.png`, `still_heroi_eevee.png`.

## Layout (metros, câmera em y=-2.4 olhando +Y)
- `MARCA_heroi` (-0.45, 1.6, 0). Corredor de laje molhada no centro.
- Montes de ouro: esq (-2.3,4.6), dir (2.2,5.4), fundo, e 2 pequenos no primeiro plano. Moedas = instâncias 3D (GN `GN_<monte>`), objeto `moeda` em `_instancias`.
- Colunas em tambores com corrente: esq (-2.1,7), dir (2.7,9.5), fundo (±1.7, ~15.4). Altar em degraus y≈13.6–15; braseiros (-1.5,13.4) e (2.1,13.5); cascata de lava pela direita até a poça (0.55,10.5).
- Teto em arco com fenda em y 6.2–9.6 → `feixe_fenda` (spot frio 60 kW) atravessa o `haze` (volume com fiapos, mais denso embaixo).

## Luzes
feixe_fenda (frio), luz_lava0–4 (pontos laranja com flicker), luz_veios±1 (área vermelha nas paredes), brilho_fundo (área laranja no fundo), preench (quente fraco atrás da câmera), recorte_frio, braseiros (pontos com flicker).

## Materiais reativos (FLUXO 8.1)
rocha_lava (veios emissivos pulsando + escorridos molhados), rocha_seca (pedregulhos), laje_molhada (lajes + poças espelhadas), pedra_coluna/altar, ouro (polido) + ouro_base (fosco escuro), ferro_oxidado (ferrugem + bordas metálicas), osso, madeira_velha, lava (fluxo animado), fogo (4D animado), fumaca.

## Render
EEVEE 1080x1920 128 amostras = ~196 s/frame (lento demais para 2000+ frames → otimizar volumes/amostras antes do vídeo).

## v2 (2026-12-09) — texturas reais, Cycles
- Gerador: `ferramentas\build_covil_v2.py` (importa build_covil v1 para props). Arquivos: `covil_dragao_rei_v2.blend`, `covil_still_heroi_v2.blend`, still `still_heroi_v2_cycles.png`, comparação `lado_ref_v1_v2.jpg`.
- PBR escaneado Poly Haven CC0 (`biblioteca\texturas\`): parede/colunas dark_rock, pedregulhos rock_boulder_cracked, chão monastery_stone_floor (displacement real + poças de água), altar castle_wall_varriation, ferro rust_coarse_01, baú rough_wood.
- Moedas: 3 cascas só de moedas (base escondida), moeda com borda. Fenda: faces removidas por elipsoide com ruído + contorno suavizado + borda extrudada. Lava: fita com volume, crosta em placas.
- Render Cycles GPU 1080x1920, 128 amostras, OptiX denoise: ~60 s/frame.
- Pendências vistas: cascata de lava ainda pálida/fina vs ref; paredes mais amarelas que a ref (ref é cinza-escuro); fenda maior que a da ref.
