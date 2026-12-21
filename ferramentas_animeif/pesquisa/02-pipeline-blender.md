# Pipeline de produção: Blender animado pelo Claude

## Máquina (verificada em 04/11/2026)

| Item | Situação |
|---|---|
| GPU | RTX 3060 ✅ (ótima para Eevee) |
| CPU / RAM | Ryzen 7 5700 / 32 GB ✅ |
| ffmpeg | `D:\ffmpeg\ffmpeg-8.0-full_build\bin\ffmpeg.exe` ✅ |
| Python | 3.13 ✅ |
| **Blender** | ✅ **5.2.3 LTS** em `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe` |
| **Formato** | **1920×1080, 30 fps**, Eevee, view transform "Standard" |
| **Render medido** | ~0,8 s/frame no cenário noturno completo, ou seja ~3,5 h para 9 min |
| Espaço livre | D: 232 GB ✅ / C: 37 GB |

## Como o Claude anima: scripts Python, sem precisar de plugin

O Blender roda em modo "sem janela" pela linha de comando:

```
blender.exe -b -P script.py
```

O Claude escreve os scripts (API `bpy`) que montam cenários, personagens, luzes e câmeras, criam a animação por keyframes e renderizam os frames. Depois **o Claude abre os frames renderizados**, avalia e ajusta. É o mesmo ciclo de tentativa e erro que estamos fazendo com o roteiro.

Vantagens:
- Tudo fica em código, versionável e reaproveitável.
- **Esse código vira parte da skill no final.**

### Biblioteca a construir (`blender/lib/`)

| Módulo | O que faz |
|---|---|
| `look.py` | Toon shader de 2 tons (Shader to RGB + ColorRamp), contorno preto (Line Art / inverted hull), presets de luz (lanterna, lua, pôr do sol, chakra), grading |
| `characters.py` | Construtor de personagem "cabeça-ovo": cabeça, membros-palito, mãos de luva, cabelo em blocos e roupa. Olhos de ponto com variantes (Sharingan, Byakugan...). Boca com formas para lip-flap. Um arquivo de parâmetros por personagem |
| `sets.py` | Cenários: Ichiraku, apartamento do Naruto, esgoto + jaula, píer ao pôr do sol, cratera do Pain, academia |
| `anim.py` | Piscar, respiração, gestos, caminhada simples, lip-flap pelo volume do áudio, movimentos de câmera (push-in, over-the-shoulder, plano geral) |
| `shots/` | Uma lista de planos (JSON) gerada a partir do roteiro, renderizada em lote |

### Pós-produção (ffmpeg)

- Junta os planos e mixa narração, vozes, trilha e SFX.
- **Legenda karaokê palavra por palavra:** usa o tempo de cada palavra da narração para gerar a legenda e queimar no vídeo.

### Áudio

- Narração e personagens com vozes de TTS **originais**, por exemplo ElevenLabs Voice Design. Clones de pessoas reais ficam de fora.
- O TTS devolve o tempo de cada palavra, e isso alimenta a legenda e a duração dos planos.

### Estimativa de render

- Eevee em 1080p no estilo toon, numa RTX 3060: ~0,5 a 2 s por frame.
- 9 min a 24 fps são ~13 mil frames, então **2 a 7 horas por vídeo**, rodando sozinho.

## Estado atual da biblioteca (look-dev 02)

- **`characters.py`:**
  - Rig de expressões por substituição: `set_expression(ch, 'grin', frame=...)`. As 13 expressões são neutral, grin, smug, shock, angry, sad, laugh, nervous, ouch, bored, scowl, shout e blush.
  - Personagens prontos: Naruto criança, Naruto Hokage, Sasuke criança, Kakashi e Jiraiya.
  - Poses de braço: down, wave, book, hip, rest, cup. Pose 'sit' para sentar.
- **`sets.py`:** Ichiraku (noite), campo de treino 3 (dia), paisagem mental com a jaula do Kurama, píer ao pôr do sol.
- **Céu:** gradiente pela elevação do olhar, então acompanha a câmera em movimento.
- **Scripts:** `lookdev/lookdev_02.py` (expr | sheet X | scene X) e `tools/make_sheets.py` (monta as folhas com rótulos).

## Limitações honestas

- Personagens modelados por código ficam **simples**, mas isso combina com o estilo Toon Pop.
- A animação será limitada (poses, gestos, piscadas, boca), como no IFOLOGY, que corta a cada 3 a 6 s.
- **Kurama de corpo inteiro é o mais difícil.** Plano: mostrar quase sempre só **olhos, dentes, pata e silhueta no escuro**, o que é barato e combina com "luz e sombra".
- O primeiro vídeo vai levar várias iterações. Os seguintes reaproveitam a biblioteca.

## Ordem de trabalho

1. ~~Instalar o Blender~~ ✅ (5.0.0). **Começa só depois que o roteiro for aprovado.**
2. **Look-dev:** 1 personagem (Naruto criança) + 1 cenário (Ichiraku à noite com lanternas). 1 still + 5 s girando. Você aprova ou pede ajustes.
3. Elenco do piloto: Naruto (bebê, criança, adulto), Kurama, Sasuke criança, Kushina, Minato, Hinata, Kakashi, Haku, Pain.
4. Lista de planos a partir do roteiro aprovado.
5. Áudio (TTS) → tempos → render → montagem.

## (Opcional, fase 2) Blender MCP: controle ao vivo

Serve para você ver o Claude mexendo no Blender aberto, em tempo real. Não é necessário para o pipeline acima.

Requisitos:
- o `uv` instalado;
- o addon `blender-mcp` (github.com/ahujasid/blender-mcp) ativado no Blender;
- um arquivo `.mcp.json` na pasta do projeto.

Decidimos isso depois do look-dev.
