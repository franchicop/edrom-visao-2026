# Relatório — Desafio Técnico EDROM (Visão)
**Autor:** Francisco Ferreira Pereira  
**Data:** 11 de dezembro de 2026

---

## 1. Visão geral
Este projeto implementa um sistema completo de percepção visual para futebol de robôs, desenvolvido para o Processo Seletivo da EDROM (UFU). O objetivo é detectar os principais elementos de campo (bola, traves e robôs), segmentar o gramado e as linhas demarcatórias e estimar a distância dos objetos em tempo real dentro de uma simulação integrada ao ROS 2.

O trabalho foi estruturado em quatro etapas sequenciais:
- **Etapa A (Dataset):** geração de conjunto sintético anotado automaticamente no Webots.
- **Etapa B (Fine-tuning):** treinamento e avaliação de um detector YOLO leve voltado para execução em CPU.
- **Etapa C (Pipeline de visão):** integração de detecção neural, segmentação clássica em espaço HSV e cálculo geométrico de distância.
- **Etapa D (Simulação ROS 2):** execução interativa em tempo real no Webots com controle da câmera via `/cmd_vel` e validação da distância estimada contra o *ground truth* do simulador.

Fluxo principal de processamento:

`Imagem (Webots / arquivo) -> Detecção YOLO (bola, trave, robô) -> Segmentação HSV + Morfologia (campo e linhas) -> Estimativa de distância (Pinhole + Kalman 1D na simulação) -> Publicação em tópicos ROS 2`

---

## 2. Etapa A — Dataset
- **Ambiente e sensor:** simulado no Webots em um campo de 9 × 6 m contendo linhas demarcatórias, 4 traves, 1 bola e 3 robôs simplificados. A câmera virtual possui resolução de 640 × 480 pixels e campo de visão horizontal (FOV) de 1,0 rad.
- **Rotulação automática:** as anotações em formato YOLO foram extraídas diretamente pelo nó `Recognition` da câmera para três classes (`bola`, `trave` e `robo`). Caixas muito pequenas ou com mais de 65% da área fora do quadro foram descartadas automaticamente para reduzir ruído nos rótulos.
- **Diversidade de cenários:** foram introduzidas variações sistemáticas na posição, altura e inclinação da câmera, na distribuição espacial da bola e dos robôs, na iluminação e nas cores do campo, da bola e dos robôs.
- **Estrutura e divisão:** foram gerados 24 episódios com 50 imagens cada, totalizando **1.200 imagens**. A divisão em treino, validação e teste (**800 / 200 / 200**) foi realizada **por episódio** (e não por imagem aleatória) para evitar vazamento de dados (*data leakage*) entre quadros muito semelhantes.
- **Distribuição de instâncias:**
  - Validação: 159 bolas, 201 traves e 296 robôs.
  - Teste: 159 bolas, 203 traves e 287 robôs.
- **Metadados:** cada quadro armazena em `meta.jsonl` a pose da câmera e a distância real (*ground truth*) de cada objeto visível, permitindo a validação quantitativa offline do estimador de distância.
- **Escopo sintético:** nesta versão do projeto, o treinamento e a validação foram conduzidos integralmente sobre o dataset sintético do Webots, mantendo a captura e avaliação em imagens reais planejadas como etapa futura para mensurar o *domain gap* (sim-to-real).

---

## 3. Etapa B — Fine-tuning
- **Arquitetura e treinamento:** utilizou-se o modelo **YOLO26n** (Ultralytics), inicializado com pesos pré-treinados e ajustado por 100 épocas (`imgsz = 640`, `batch = 16`) em GPU T4 no Google Colab.
- **Justificativa da variante nano (`n`):** a escolha pela arquitetura compacta (`best.pt` com aproximadamente 5,2 MB) prioriza baixa latência e viabilidade de inferência em tempo real diretamente em CPU de notebook, sem dependência de GPU dedicada — característica essencial para execução conjunta com o simulador Webots e para futura embarcação em hardware de robótica móvel.

### Resultados quantitativos (modelo v1)

| Conjunto | Precisão | Recall | mAP50 | mAP50-95 |
| :--- | :---: | :---: | :---: | :---: |
| Validação | 0,963 | 0,955 | 0,980 | 0,837 |
| Teste (simulado) | 0,985 | 0,961 | 0,986 | 0,846 |

Desempenho por classe no conjunto de teste (`mAP50-95`):
- **Bola:** 0,891
- **Robô:** 0,871
- **Trave:** 0,774

![Curvas de treinamento do modelo YOLO v1](../02_treino/v1/results.png)

![Matriz de confusão no conjunto de teste](../02_treino/v1_test/confusion_matrix.png)

- **Análise:** o modelo atingiu alta precisão e alto recall em todas as classes no domínio simulado. A **trave** apresentou o menor `mAP50-95` por ser uma estrutura fina, alongada e frequentemente recortada na borda superior da imagem, tornando o alinhamento exato da *bounding box* (IoU elevado) mais sensível a pequenas variações de pixels. Embora os resultados em simulação sejam sólidos, métricas elevadas em ambiente sintético não garantem generalização direta para câmeras reais, motivo pelo qual o domínio real permanece como principal ponto de atenção para iterações futuras.

---

## 4. Etapa C — Pipeline de visão
O pipeline (`03_pipeline/`) foi desenhado de forma modular em `vision_core` para operar tanto offline quanto integrado ao ROS 2:

- **Aquisição:** aceita imagens de arquivo/diretório (`run_image.py`), webcam ou fluxo de vídeo vindo de tópico ROS 2 (`/camera/image_raw`).
- **Detecção:** inferência com o modelo `02_treino/best.pt` utilizando limiar de confiança `0,25`.
- **Segmentação clássica (OpenCV):**
  - **Campo (`/vision/mask_field`):** filtragem de pixels verdes no espaço de cor HSV, seguida de operações morfológicas (abertura e fechamento com elemento estruturante elíptico) para eliminar ruído isolado, unir regiões principais e preencher a área do gramado.
  - **Linhas (`/vision/mask_lines`):** seleção de pixels claros e de baixa saturação (`white_v_min` e `white_s_max`) restritos à vizinhança do campo e excluindo o interior das caixas detectadas, seguida de filtragem morfológica e extração de segmentos por transformada de Hough.

![Exemplo 1 de detecção e segmentação](exemplos/ep05_000.jpg)

![Exemplo 2 de detecção e segmentação](exemplos/ep05_010.jpg)

![Exemplo 3 de detecção e segmentação](exemplos/ep05_022.jpg)

- **Limitações da segmentação clássica:** métodos baseados em limiares HSV são sensíveis a variações bruscas de iluminação, sombras projetadas, reflexos especulares no piso e mudanças de balanço de branco da câmera. Além disso, observou-se na simulação que linhas brancas muito distantes (com espessura de apenas 1 a 2 pixels em perspectiva) podem ser parcialmente fragmentadas pela abertura morfológica (`MORPH_OPEN`), evidenciando o compromisso clássico entre supressão de ruído e preservação de estruturas finas.

---

## 5. Etapa D — Simulação interativa e estimativa de distância

### Arquitetura Webots + ROS 2 Jazzy
A simulação roda no Webots R2025a (`futebol_interativo.wbt`) integrada ao ROS 2 Jazzy pelo pacote `edrom_vision`:
- O controlador `ros_bridge` captura os quadros da câmera virtual e publica `/camera/image_raw` e `/ground_truth/ball_distance`, além de receber comandos de velocidade em `/cmd_vel` (via `teleop_twist_keyboard`) para movimentar a câmera pelo campo.
 - O nó `vision_node` consome a imagem, executa o pipeline de detecção, segmentação e distância, aplica um filtro de Kalman 1D para suavizar a distância da bola em tempo real, publica `/vision/annotated`, `/vision/detections`, `/vision/detections_json`, `/vision/ball_distance`, `/vision/mask_field` e `/vision/mask_lines`, e registra continuamente as medições em `docs/distancia_sim.csv`.

### Formulação geométrica (modelo pinhole)
A distância focal em pixels é obtida a partir da largura da imagem `W` e do campo de visão horizontal `FOV`:

`f = (W / 2) / tan(FOV / 2)`

Foram combinados dois métodos geométricos de estimativa:
- **Tamanho aparente conhecido (bola):** utilizando o diâmetro real da bola (`D_real = 0,15 m`), calcula-se `Z = f * D_real / largura_px`.
- **Interseção com o plano do chão (homografia/raio projetivo):** o raio óptico correspondente ao ponto de referência do objeto na imagem é rotacionado pela inclinação (`pitch`) da câmera e intersectado com o plano horizontal conhecido — o nível do solo (`z = 0 m`) para a base central das caixas de traves e robôs, e a altura do centro da bola (`z = 0,075 m`) para a bola.

### Validação offline (conjunto de teste)
A avaliação offline sobre as 755 detecções do conjunto de teste (`docs/distancia_erros.csv`), comparando a distância estimada com o *ground truth* (`erro = estimada - real`), apresentou o seguinte comportamento por classe e método:

| Classe | Método | Amostras (`n`) | Distância real média (mediana) | Distância estimada média (mediana) | Erro médio / viés | Mediana do erro |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| Bola (`ball`) | Tamanho aparente (`size`) | 157 | 2,555 m (2,144 m) | 2,561 m (2,109 m) | +0,005 m | +0,001 m |
| Bola (`ball`) | Plano da bola (`plane`) | 156 | 2,536 m (2,102 m) | 2,551 m (2,111 m) | +0,015 m | +0,007 m |
| Robô (`robot`) | Plano do chão (`plane_ground`) | 264 | 10,008 m (2,786 m) | 9,908 m (2,607 m) | −0,100 m | −0,109 m |
| Trave (`goalpost`) | Plano do chão (`plane_ground`) | 178 | 6,046 m (6,235 m) | 5,799 m (6,046 m) | −0,246 m | −0,216 m |

Os resultados mostram viés próximo de zero para a bola em ambos os métodos, com leve vantagem para o tamanho aparente (`+0,5 cm`). Para robôs (`−10,0 cm`) e traves (`−24,6 cm`), a subestimação sistemática decorre do fato de a borda inferior da *bounding box* interceptar a face frontal mais próxima da câmera, enquanto o *ground truth* referencia o centro geométrico do objeto.

![Distribuição de erros de estimativa de distância no conjunto de teste](distancia_erros.png)

### Validação na simulação interativa (bola de 1 m a 5 m)
Para validar o estimador em tempo real no Webots, a câmera (`DEF CAM_ROBOT`) foi fixada em `(-2,5; 0; 0,55)` com orientação nula (`rotation = 0 0 1 0`), e a bola (`DEF BALL`) foi posicionada em cinco distâncias horizontais sucessivas ao longo do eixo `+x` (`y = 0`, `z = 0,075 m`). Em cada ponto, comparou-se `/vision/ball_distance` com `/ground_truth/ball_distance` (que mede a distância euclidiana 3D entre o centro da câmera e o centro da bola):

| Posição horizontal (`x`) | Distância real (3D) | Distância estimada | Erro absoluto | Erro relativo |
| :--- | :---: | :---: | :---: | :---: |
| 1 m (`x = -1,5`) | 1,107 m | 1,164 m | 0,057 m | 5,11% |
| 2 m (`x = -0,5`) | 2,056 m | 2,074 m | 0,018 m | 0,89% |
| 3 m (`x = 0,5`) | 3,037 m | 3,079 m | 0,041 m | 1,36% |
| 4 m (`x = 1,5`) | 4,028 m | 4,009 m | 0,019 m | 0,48% |
| 5 m (`x = 2,5`) | 5,023 m | 4,942 m | 0,080 m | 1,60% |

**Resumo da validação na simulação (5 pontos de 1 m a 5 m, estimativa filtrada — Kalman 1D):**
- **Erro médio absoluto (MAE):** 0,043 m (4,3 cm)
- **Erro quadrático médio (RMSE):** 0,049 m (4,9 cm)
- **Erro relativo médio:** 1,89%
- **Erro máximo observado:** 0,080 m (aos 5 m) em valor absoluto e 5,11% (a 1 m) em valor relativo.

### Filtragem temporal na simulação (Kalman 1D em 5.100 amostras)
Para reduzir picos de erro gerados por variações pontuais na *bounding box* durante a execução contínua (`docs/distancia_sim.csv`), foi adicionado um filtro de Kalman 1D à estimativa de distância da bola no `vision_node.py`:

| Estimativa (5.100 amostras) | MAE | RMSE | Pior erro |
| :--- | :---: | :---: | :---: |
| Sem filtro (bruta) | 0,024 m | 0,073 m | 3,52 m |
| Com filtro de Kalman 1D | **0,022 m** | **0,026 m** | **0,70 m** |

O filtro reduziu expressivamente os picos isolados (pior erro de 3,52 m para 0,70 m e RMSE de 0,073 m para 0,026 m), ao custo de introduzir um leve atraso em movimentos rápidos da bola e sem corrigir detecções erradas persistentes.

### Principais fontes de erro
- **Quantização e erro de caixa em pixels:** como a distância varia inversamente com a largura aparente em pixels, desvios de apenas 1 ou 2 pixels na *bounding box* do YOLO amplificam o erro absoluto em distâncias maiores.
- **Sensibilidade à pose da câmera:** pequenas imprecisões na altura (`cam_height`) ou no ângulo de inclinação (`cam_pitch`) provocam deslocamentos expressivos na interseção do raio com o plano do chão a médias e longas distâncias.
- **Ponto de contato da *bounding box*:** em traves e robôs, a borda inferior da caixa corresponde à face frontal mais próxima da câmera, e não ao centro geométrico do objeto, gerando um viés sistemático pequeno.
- **Oclusão parcial:** quando outro robô ou a borda do quadro oculta parte da bola ou da base de um objeto, a largura aparente ou a coordenada vertical da base deixa de representar o objeto inteiro.

---

## 6. Conclusões e trabalhos futuros
O sistema cumpriu integralmente as quatro etapas propostas, entregando um fluxo funcional de ponta a ponta capaz de detectar bola, traves e robôs, segmentar campo e linhas e estimar a distância da bola com erro médio inferior a 2% na faixa de 1 m a 5 m dentro da simulação ROS 2 + Webots.

Como principais limitações atuais, destacam-se a dependência de dados exclusivamente sintéticos no treinamento, a sensibilidade da segmentação HSV a mudanças de iluminação, o desempenho medido apenas em CPU de notebook (cerca de 6,4 img/s; 156,8 ms/img) e as limitações do filtro de Kalman 1D frente a movimentos muito rápidos ou falsos positivos persistentes.

Para evoluir o sistema rumo ao robô real da equipe, os próximos passos prioritários são:
1. **Calibração de câmera real:** estimar matriz intrínseca e coeficientes de distorção radial/tangencial da câmera física.
2. **Coleta e *fine-tuning* com dados reais (v2):** incorporar imagens reais anotadas em diferentes condições de iluminação para reduzir o *domain gap*.
3. **Segmentação aprendida (YOLO-seg):** substituir ou complementar a segmentação HSV por modelos neurais de segmentação para maior robustez a sombras e reflexos. 
4. **Rastreamento multi-objeto:** evoluir o filtro de Kalman 1D atual (aplicado apenas à distância da bola) para rastreamento 2D/3D com associação de dados (ex.: SORT/ByteTrack) para todos os robôs e manutenção de trajetória em oclusões breves.
5. **Otimização de inferência:** exportar o modelo para ONNX Runtime ou TensorRT para maximizar a taxa de quadros (FPS) em hardware embarcado.

---

## 7. Como reproduzir
Todas as instruções detalhadas de instalação, treinamento e execução estão documentadas no repositório:
- **Visão geral e comandos rápidos:** `README.md`
- **Treinamento e métricas do modelo:** `02_treino/LEIA-ME.md`
- **Simulação interativa Webots + ROS 2:** `04_simulacao/ros2_ws/README.md`