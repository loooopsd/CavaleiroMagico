# Cavaleiro na praça

**Versão final v03** · [Cena no Blender](Heroi_na_Vila_v03.blend) · [Galeria](galeria.html) · [Cinco ângulos](angulos_v03.png) · [Vidro e aço](v03_vidro.png)

EEVEE com 40 amostras. A cena está salva com 32 amostras para prévia. Na rodada final, o primeiro render levou 66,84 s com carregamento e compilação. Os demais levaram de 5,79 a 10,33 s. Os cinco prints mediram L* de 60,9 a 63,6 e contraste de 21,8 a 26,1. O sol fica fixo, com preenchimento quente e correção gradual de 0,21 EV na lateral.

Estudo do personagem da [folha original](../../refs/heroi/heroi_ref.jpg), a partir da [v01 aprovada](../heroi_2d_v01/Heroi_2D_v01.blend). A vila veio de `biblioteca/cenarios/cidade_medieval/cidade_medieval_luz.blend`. Os originais foram preservados. A cena usa as texturas e o HDRI da biblioteca local.

## Uso

Na cena, selecione `CAM_Heroi` e use a vista da câmera. Percorra os marcadores com a linha do tempo. O personagem fica no mesmo ponto e o sol permanece fixo. Para mudar o enquadramento manualmente, altere as chaves da câmera ou duplique a câmera para outro plano. Ao trocar de câmera, aponte a restrição de rotação em `FRENTE • câmera` para a câmera do novo plano. A câmera de detalhe já está vinculada ao mesmo sistema.

| Quadro | Local no enquadramento | Azimute | Inclinação |
|---|---|---:|---:|
| 1 | Barracas | 234° | 11° de baixo |
| 31 | Fachadas | 204° | 7° de cima |
| 61 | Rua principal | 180° | 4° de cima |
| 91 | Calçamento | 120° | 32° de cima |
| 121 | Lateral da praça | 90° | 9° de cima |

Para o close, use `CAM_Detalhe • frascos` no quadro 31, com saída 1440 × 900. Os outros enquadramentos usam 1080 × 1440.

## Como foi montado

- `POSIÇÃO • solo` é a raiz de posicionamento. O esqueleto `HEROI • Controles` mantém os controles de pose, expressão e olhar da v01. Para ver os ossos na viewport, ative as sobreposições.
- `FRENTE • câmera` segue os eixos do sensor. `PLANO • espessura` reduz o eixo de profundidade de todo o conjunto. A frente continua desenhada em 2D e pode ser editada por partes. A vista livre da viewport não dirige o personagem. Perfil e costas exigem desenhos próprios.
- Aço com superfícies curvas, microrriscos, rugosidade variável e uma sonda de reflexão da praça. Os frascos têm casca frontal, parede interna, líquido colorido, menisco e reflexos. É um material de vidro fino adaptado ao desenho 2D. Não há simulação de fluido nem refração volumétrica.
- O piso tem uma sombra de contato adicional na posição dos pés em repouso. Para animar uma caminhada, vincule as duas referências de contato aos apoios de cada passo. Se o personagem sair da praça, reposicione a sonda e o preenchimento. A água simulada da fonte ficou desligada fora dos enquadramentos testados.
- As malhas de relevo preservam as curvas originais ocultas. O arquivo de montagem intermediário `Heroi_2D_v02.blend` precede os ajustes de luz e materiais. Para reutilizar a versão final, importe a coleção `HEROI_base` da cena final da vila e confira o alvo da restrição.

## Verificação

Primeiro, teste de rotação em 37 posições com os materiais originais. Depois, conferência de projeção das caixas de todas as peças visíveis nos 121 quadros do percurso. Profundidade de 1,94 mm, desvio máximo calculado de 0,215 px em relação ao plano central e margem mínima de 89 px. A medição usa a pose de repouso e as lentes dessa cena. Consulte [trajeto](qa/trajeto.json) e [checagem da vila](qa/qa_relatorio.json). Os prints são quadros individuais.
