# Clipes da Mixamo (mocap) — presets baixados

Download: mixamo.com no navegador embutido (o usuário faz o login), **FBX Binary, Without Skin, 30 fps, keyframe
reduction none**. O arquivo chega em `Downloads` (às vezes como .tmp) → renomear para cá. **Desde 02/12 o navegador embutido não salva
nada**: depois de clicar Download, ler a resposta de `GET .../characters/<id>/monitor` (read_network_requests) e baixar o
`job_result` (link do S3, vale 5 min) com `curl -o` direto para esta pasta. Uso: `blender/lib/mocap.py`
(`carregar` + `aplicar` com faixas `(t0, t1, clipe, ini_s, velocidade[, espelhar])`).

| arquivo | nome na Mixamo (busca) | duração | momento-chave (medido) | usado em |
|---|---|---|---|---|
| bored.fbx | Bored | — | tédio parado | teste Megumi |
| looking_around.fbx | Looking Around | — | olha para os lados (espelhar p/ virar à câmera) | teste Megumi |
| yawn.fbx | Yawn | — | boca abre ~5,0 s do clipe | teste Megumi |
| fast_run.fbx | Fast Run | 0,57 s (1 ciclo) | quadril anda −3 m em Y: aplicar SEM 'quadril' e mover a raiz | AÇÃO 8 |
| cross_punch.fbx | Punching ("Cross Punch") | 0,9 s | mão direita esticada no quadro 12 (0,4 s) | AÇÃO 8 |
| high_kick.fbx | Mma Kick ("Mma High Kick") | 2,03 s | pé direito mais alto no quadro 19 (0,63 s) | AÇÃO 8 (só tronco/cabeça; pé à mão) |
| jump_back.fbx | Dodging Back ("Jumping Backwards Dodge") | 2,7 s | decola no q16, pico q25; quadril vai +2,3 m em Y | AÇÃO 8 |
| goofy_run.fbx | Scared Run ("Goofy Running", feminino cartunesco) | 0,63 s (1 ciclo, 20 q) | quadril anda −1,13 m em Y por ciclo: aplicar SEM 'quadril' e mover a raiz; braços sacudindo = fuga desajeitada | v07 acao_colina (Muzan fugindo do sol) |
| power_slash.fbx | Great Sword Slash ("Great Sword Power Slash") | 1,8 s (55 q) | quadril avança −1,15 m em Y | v07 (golpe de katana com as duas mãos) |
| jump_attack.fbx | Great Sword Jump Attack ("From Run") | 2,17 s (66 q) | quadril avança −3,25 m em Y (pulo + golpe) | v07 (Hashira saltando das flores) |
| flying_kick.fbx | Flying Kick ("Flying Sidekick From A Run") | 1,5 s (46 q) | quadril sobe 0,65 m no q11; avança −2,19 m em Y (corre + voadora) | v08 Toji em Shibuya |
| victory.fbx | Victory ("Celebrating After A Win") | 8,53 s (257 q) | comemoração de pé, sem deslocamento | v08 corrida dos pais |
| spin_kick.fbx | Hurricane Kick | 55 q (1,8 s) | a medir | v09 luta (SSJ3) |
| kamehameha.fbx | Standing 2H Magic Attack 01 | a medir | a medir (mãos empurrando à frente) | v09 luta (Blue) |
| roar.fbx | Mutant Roaring | 142 q | a medir (grito curvado) | v09 luta (transformação) |
| floating.fbx | Floating | 108 q | pairar no ar | v09 luta (Blue/Instinto) |
| punch_combo.fbx | Punch Combo | 60 q | a medir | v09 luta (Kaioken/Instinto) |
| dodge_side.fbx | Standing Dodge Right | a medir | esquiva para o lado (espelhar p/ o outro) | v09 luta (Instinto) |
