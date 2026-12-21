# Cavaleiro Mágico — motor de vídeos

Motor e fórmula do canal **Cavaleiro Mágico**: Shorts verticais narrados em PT-BR, com bonecos 2D de cabeça branca dentro de um mundo 3D feito no Blender (estilo Ricks Clips). Qualquer pessoa pode clonar este repositório e produzir vídeos no mesmo estilo, com Claude Code, GPT/Codex ou à mão.

## Comece por aqui
1. `biblioteca/skill_canal/LEIA_ME.md` — fonte única da skill `ricksclips`: regras do canal, receita de produção, catálogo de animação e aprendizados.
2. `biblioteca/skill_canal/roteiro.md` — estrutura de roteiro aprovada (hook, re-hook por seção, herói nunca vence, 3 cenários).
3. `biblioteca/skill_canal/receita_video.md` e `animacao.md` — passo a passo de produção e animação.
4. `biblioteca/skill_canal/modelos/` — programas prontos (montar, render, legenda, rostos, produzir).
5. `biblioteca/personagens/heroi_2d_v02/` — cavaleiro aprovado (`Heroi_na_Vila_v03.blend`, coleção `HEROI_base`) e `NOTAS.md`. Todo personagem novo parte dele.
6. `CLAUDE.md` e `AGENTS.md` — instruções permanentes para Claude Code e GPT/Codex (luz, água, continuidade entre sessões).
7. `LEIA_ME_GPT.md`, `para_gpt/` — como o GPT trabalha em paralelo com o Claude.
8. `ferramentas_animeif/` — motor Blender herdado (rig de olhos, mocap, regras de câmera, colisão e pisca).
9. `biblioteca/cenarios/`, `biblioteca/ferramentas/` — scripts de cenário (cidade, masmorra, torre), luz "dia v2" e QA.

## Como reproduzir
1. Instale Blender (5.x), Python 3 e, opcionalmente, Claude Code ou Codex.
2. Clone o repositório e use a raiz como pasta de trabalho. Alguns scripts e documentos citam `D:\medieval`; ajuste para o seu caminho.
3. Peça ao agente: "faça um vídeo do Cavaleiro Mágico sobre ..." e deixe-o ler `CLAUDE.md`, `AGENTS.md` e a skill.
4. Ao terminar, atualize a skill com os aprendizados e rode `python biblioteca/skill_canal/sincronizar.py` (ajuste os caminhos de destino).

## O que não está aqui
Chaves e contas (`.secrets`), vídeos renderizados, músicas e texturas/HDRIs/modelos de terceiros (baixe de Poly Haven e afins), `.blend` pesados de cenário e o histórico de produção. O repositório traz só o método, os scripts, o cavaleiro aprovado e as referências de estilo.

## Licença
Código e documentação sob MIT (veja `LICENSE`). Ativos de terceiros mantêm suas próprias licenças.
