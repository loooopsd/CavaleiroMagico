# Instruções permanentes do projeto medieval

## Luz da vila e água em exteriores • 17/12/2026

Comparar o still do cenário com `biblioteca/cenarios/cidade_medieval/previews/luz_v2/final_otim/rua_dia_v2.png` e `final_otim2/prado_dia_v2.png` sob o mesmo diretório de prévias. Usar o preset dia v2 e conferir a imagem pela câmera de entrega. O sol deve revelar a textura e o relevo da pedra, as bordas devem receber luz quente e as sombras devem receber preenchimento frio. Posicionar bloom, halo, estrelas e reflexos de lente de acordo com o sol e as superfícies brilhantes. Conferir a grama 3D no primeiro plano e a perda de saturação ao longe.

Comparar áreas iluminadas e sombreadas do mesmo material em escala equivalente. Medir também o quadro inteiro. Céu, nuvens e gramado podem dominar essa média. Conferir se trocar a câmera restaura o compositor, a posição do flare e a cobertura da grama. Preservar a direção do sol durante cada tomada contínua.

Água rasa deve mostrar o leito através das ondulações, conservar o reflexo do céu em ângulo rasante e revelar pedras parcialmente submersas. Construir superfície e leito separados, com rugosidade baixa, transmissão e IOR próximo de 1,33. Conferir um plano oblíquo e um de cima. Ajustar a turbidez conforme a quantidade de barro.

## Modelo aprovado para o canal em 16/12/2026
Todos os personagens novos devem partir do boneco e do estilo da coleção `HEROI_base` de `biblioteca/personagens/heroi_2d_v02/Heroi_na_Vila_v03.blend`. Preservar o original e consultar as NOTAS.md dessa pasta. Manter o alinhamento com a câmera, os materiais de aço e vidro e a iluminação integrada ao ambiente.

## Quando usar ricksclips
Carregue a skill ricksclips somente quando a tarefa envolver criar ou revisar a produção artística do canal medieval, como roteiro, decupagem, modelagem, montagem de cenários no Blender, personagens, animação, iluminação, render ou feedback e correções dessas etapas. Um pedido explícito de /ricksclips também a ativa.

Não carregue a skill para conversa comum, perguntas sem relação com essa produção, navegação ou acesso ao Google Flow por si só, login, configuração de ferramentas ou consultas administrativas. Se uma tarefa artística exigir gerar referências no Flow, aplique apenas as regras pertinentes à etapa artística em andamento.

Quando a skill for pertinente, consulte LEIA_ME_GPT.md e `D:\medieval\biblioteca\skill_canal\LEIA_ME.md`, que é a fonte única (há cópia em C:\Users\user\.codex\skills\ricksclips\SKILL.md). Não use o ZIP antigo. Aplique apenas as regras pertinentes à tarefa solicitada.

## Continuidade entre sessões
Ao iniciar cada vídeo novo, arquivar o estado anterior em arquivo/estados/ e limpar os dados temporários do diário ativo, preservando decisões permanentes e o que já estiver pronto para o novo vídeo. A cada parte concluída, inclusive ramificações reutilizáveis, incluir no último registro um resumo geral do vídeo e do projeto, onde parou e o próximo passo, suficiente para retomar após /clear ou em outra sessão.
Ao iniciar trabalho no projeto, consulte o trecho recente de ESTADO_DO_PROJETO.md para recuperar o contexto necessário. Ao concluir cada tarefa ou etapa do projeto, registre uma seção curta e datada no fim desse mesmo arquivo, compartilhado com o Claude Code. Use o título “COMEÇAR AQUI” e registre o que foi feito, caminhos e versões, verificações, pendências e o próximo ponto de retomada. Registre também bloqueios e decisões relevantes quando houver. Não registre conversas sem relação com o projeto nem segredos.

## Responsabilidades nos próximos vídeos
O Claude Code entrega o texto bruto e as vozes. O Codex assume a direção e a animação. A partir do texto e da narração, decide a decupagem, a encenação, a atuação, a continuidade, os movimentos de câmera, a luz e a montagem de cada cena. As direções presentes em roteiros antigos documentam aqueles vídeos. Seguir os portões de aprovação aplicáveis ao trabalho atual.

Nunca abra, copie ou exiba .secrets. Responda em português do Brasil.

## Skill do canal, compartilhada entre Claude e GPT • 20/12/2026
A skill ricksclips tem fonte única em `D:\medieval\biblioteca\skill_canal\` (começar por `LEIA_ME.md`). Ela guarda as regras do canal, a receita de produção, o catálogo de animação, os aprendizados com as preferências do usuário e os programas prontos.

Em todo vídeo, cena ou correção de animação, usar essa skill desde o começo, com qualquer modelo ou nível de esforço. Ao terminar, atualizar a skill com os aprendizados e preferências novos e rodar `python D:/medieval/biblioteca/skill_canal/sincronizar.py`. O usuário pediu que isso aconteça sempre, sem ele lembrar.

O texto antigo da skill que ficava copiado neste arquivo está na fonte e em `arquivo/skill_anterior/AGENTS_20261220.md`.
