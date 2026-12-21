# Vídeo 03 | biblioteca de modelagem
Usar video03_assets_v02.blend. As referências do Flow ficam em ../../refs/video03_flow/ESCOLHAS.md. A v01 é intermediária. A v02 acrescentou poeira, controles de boca e abertura no acervo.
## Uso
Na cena Video03 | Acervo, escolher a camada no canto superior direito e usar Home para enquadrar. No arquivo de produção, usar Append > Collection pelo nome e instanciar com o deslocamento de coleção já definido. Manter biblioteca/texturas no caminho original. Os JPGs são miniaturas de inspeção. Os PNGs de revisão são vistas sólidas, sem pós e sem iluminação final.
- Quarteto (equipados.png). FIG03_Cavaleiro, Elfa, Maga e Ladino derivados de heroi_master.blend. Rigs e shape keys próprios. ACC_ nas mãos ou coluna. Trocar a coleção da instância do escudo por Escudo_mordido. Aljava e adagas separadas. Atuação e ajuste de pegada por pose pendentes.
- Acessorios (acessorios.png). Escudos, cajado, arco, aljava com flechas, duas adagas, corda, presa. Materiais com mapas de imagem ou ruído e relevo procedurais. Figurinos lisos e metal texturizado.
- Armadilhas (piso.png, sala.png e peitoral.png). Fosso, Piso_falso, Botao, Alavanca, Trava, Fio, Dardos, Sala_runica e Peitoral_furado. Para trocar o peitoral, alinhar a variante no espaço local do rig e vinculá-la à coluna. Recorte booleano com cortador oculto. A variante ainda não está ligada ao rig.
- Pedra e gelo (pedra.png). Pedra_natural, Pedra_congelada, Pedra_partida com oito blocos e cascalho, Raio e Poeira. Partes soltas para animar. Cicatriz, geada e musgo devem acompanhar os blocos ou ser ocultados na explosão.
- Bau (bau.png e bau_fechado.png). Bau_texturizado. Tampa_V03 gira no X local de 0 a -1,05 rad. Presa.032 é dourada. Verificar a transição e contato da mordida durante a animação.
- Tesouro (ouro.png e tesouro.png). Tesouro_vivo com cinco montes. Propriedade abertura de cada CTRL_Guela de 0 a 1. As seis instâncias no salão compartilham os controles.
- Cena Video03 | Salao mimico (salao.png). Variante para montagem com arquitetura da masmorra v2 e cobertura destacável. Luz e efeitos do cenário original não foram transferidos. Preservada a masmorra original.
## Verificação
qa.txt registra a leitura no Blender 5.2.3. O aviso Library file, loading empty scene ocorre com a exportação parcial. A conferência da cena ativa e das seis camadas confirmou o conteúdo. Os scripts são trechos da sessão interativa, não um gerador autônomo. O .blend é a fonte de trabalho. Não houve teste de animação ou render final.
