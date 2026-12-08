# Relatorio - Desafio tecnico EDROM (Visao)
Francisco Ferreira Pereira - [data]

(3 a 5 paginas. Troque tudo que estiver em [PREENCHER]; apague as dicas em italico.)

## 1. Visao geral
Objetivo, as quatro etapas (A dataset, B fine-tuning, C pipeline, D simulacao) e um diagrama simples do fluxo
imagem -> YOLO -> segmentacao -> distancia -> ROS 2. [PREENCHER]

## 2. Etapa A - Dataset
- Ferramenta: Webots; campo 9x6 m com linhas, 4 traves, bola, 3 robos (modelos simples), camera 640x480, FOV 1,0 rad.
- Rotulos automaticos: no `Recognition` da camera -> caixas YOLO (classes: bola, trave, robo). Caixas muito pequenas
  ou mais de 65% fora da imagem sao descartadas.
- Variacoes: posicao/altura/inclinacao da camera, posicoes da bola e dos robos, luz, cor do campo e da bola, cor dos robos.
- 24 episodios x 50 imagens = 1200. Divisao por episodio (nao por imagem) para evitar vazamento: 800/200/200.
- Instancias por classe (val): bola 159, trave 201, robo 296; (teste): bola 159, trave 203, robo 287.
- Fotos reais: [N] fotos da bola anotadas a mao (Roboflow/CVAT), divididas em 70/15/15. [PREENCHER]
- Metadados: `meta.jsonl` com pose da camera e distancia real de cada objeto (usado na validacao da distancia).

## 3. Etapa B - Fine-tuning
- Modelo: YOLO26n (Ultralytics), partindo de pesos pre-treinados; 100 epocas, imgsz 640, batch 16, GPU T4 (Colab).
  Por que o "n": roda em CPU de notebook; [PREENCHER outras razoes].
- Resultados (inserir `results.png` e `confusion_matrix.png`):

| conjunto | precisao | recall | mAP50 | mAP50-95 |
|---|---|---|---|---|
| val | 0.963 | 0.955 | 0.980 | 0.837 |
| teste (sim.) | 0.985 | 0.961 | 0.986 | 0.846 |
| teste real, v1 | [PREENCHER] | | | |
| teste real, v2 (sim + real) | [PREENCHER] | | | |

  [CONFIRMAR qual saida do Colab e val e qual e teste.] Por classe (mAP50-95, teste): bola 0.891, trave 0.774, robo 0.871.
- Analise: a trave e a classe mais fraca (fina e alta). As metricas altas em simulacao nao garantem desempenho real;
  por isso a avaliacao com fotos reais. [PREENCHER a analise do v1 x v2]

## 4. Etapa C - Pipeline
- Aquisicao: imagem de arquivo, webcam ou topico ROS 2.
- Deteccao: YOLO (limiar de confianca 0,25).
- Segmentacao: campo = pixels verdes (HSV), componentes grandes unidos e preenchidos; linhas = pixels claros e pouco
  saturados perto do campo, fora das caixas detectadas, com Hough para extrair segmentos. [mostrar 3 imagens]
- Limitacoes da segmentacao classica: depende da cor/iluminacao; [PREENCHER].

## 5. Etapa D - Simulacao e distancia
- Webots + ROS 2 Jazzy: `ros_bridge` publica `/camera/image_raw` e a distancia real; `vision_node` publica
  `/vision/annotated`, `/vision/detections`, `/vision/ball_distance`, mascaras; a camera anda por `/cmd_vel`.
- Modelo pinhole: `f = (W/2) / tan(FOV/2)`.
  - Tamanho conhecido: `Z = f * D_real / largura_px` (bola: D = 0,15 m).
  - Plano do chao: o raio do pixel e girado pela inclinacao da camera e intersectado com o plano; a base de traves e
    robos (meio da borda de baixo da caixa) fica no chao; para a bola usa-se o plano na altura do centro (0,075 m).
- Validacao offline (caixas reais, teste): tabela de `docs/distancia_erros.csv` / grafico `docs/distancia_erros.png`. [PREENCHER]
- Validacao na simulacao (bola a 1-5 m): tabela estimada x real e grafico. [PREENCHER]
- Fontes de erro: [PREENCHER: erro de caixa em pixels cresce com a distancia, inclinacao/altura da camera, caixa
  da trave/robo toca a base na frente do centro, etc.]

## 6. Conclusoes e trabalhos futuros
[PREENCHER: o que funcionou, limites, proximos passos: camera real calibrada, YOLO-seg, rastreamento/filtro de Kalman,
mais fotos reais, ONNX/TensorRT para FPS.]

## 7. Como reproduzir
Ver `README.md` (comandos), `02_treino/LEIA-ME.md` (treino) e `04_simulacao/ros2_ws/README.md` (simulacao).
