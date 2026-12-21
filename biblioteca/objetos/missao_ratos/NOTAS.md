# Rato castanho e queijo Emmental • 20/12/2026

**Prévia legada** em rato_queijo_v02.blend. A referência fotográfica ref/flow.jpg veio do Google Flow com Nano Banana 2.1 e heroi_ref.jpg anexado. A miniatura está em ref/miniatura.webp.

- A coleção Rato castanho tem pivô no chão em Rato • raiz. O focinho aponta para +X. A malha tem anéis de seção variável, mechas em geometria, bigodes, olhos com reflexo, cauda e patas independentes. O material mistura cores por ruído e usa relevo fino. A extensão do corpo é de cerca de 36 cm sem a cauda, antes de ajustar a escala.
- A coleção Queijo Emmental contém uma cunha com cavidades de geometria real, massa e casca com relevo e cores próprios. Origem na base. Usar instâncias ou cópias com dados de malha compartilhados.
- Para animar com cena.py, carregar ferramentas/papel2d/ratos.py no mesmo contexto. Usar clona(raiz,nome) e bicho(raiz,quadro,tempo,x,y,z,e,d,passo,fase,olhar,virar). A fase avança pela distância percorrida em comprimentos de passada. O d vale 1 ou -1. O olhar e a curva estão em graus.
- Aplicação em videos/05_missao_ratos/producao/roteiros/porao.py e objetos.py. Olho fechado feito em cópia local da cabeça do segundo rato. Ninho, bota, utensílios e caixotes vêm do kit de interiores.

## Revisão de 20/12/2026
A versão rato_queijo_v03.blend usa mechas afiladas em duas seções no lombo e no focinho. Para movimento, usar papel2d/ratos_v03.py no contexto do cena.py. O parâmetro dorme desliga os toques de pata e salto controla a flexão no ar. As expressões da tomada ficam em final_v03/roteiros/detalhes.py.
A textura pergaminho_flow.jpg foi gerada pelo Nano Banana 2.1 com heroi_ref.jpg no Flow. A malha animada está em final_v03/01_taverna.blend e 03_sotao.blend, objeto Missão • velino. A fonte é roteiros/folha.py.
