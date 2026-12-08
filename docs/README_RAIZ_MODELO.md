# Desafio tecnico EDROM 2026-2 - Visao

Francisco Ferreira Pereira - Engenharia Mecatronica, UFU

Dataset de deteccao de objetos do futebol de robos, fine-tuning de YOLO, pipeline de deteccao +
segmentacao + medicao de distancia, e simulacao interativa com ROS 2 e Webots.

**Video de demonstracao:** [PREENCHER link]  |  **Relatorio:** `docs/relatorio.pdf`

## Resultados
| item | resultado |
|---|---|
| Dataset | 1200 imagens simuladas (800 treino / 200 val / 200 teste, divididos por episodio) + [N] fotos reais |
| Deteccao (teste sim.) | mAP50 0.986, mAP50-95 0.846 (bola 0.891, trave 0.774, robo 0.871) [CONFIRMAR] |
| Deteccao (teste real) | v1: [PREENCHER] -> v2: [PREENCHER] |
| Distancia (bola) | erro medio [PREENCHER] m (sim., metodo [PREENCHER]) |
| Velocidade (CPU notebook) | [PREENCHER] img/s |

## Estrutura
| pasta | etapa | conteudo |
|---|---|---|
| `01_dataset/` | A | imagens + rotulos YOLO (train/val/test), `data.yaml`, `meta.jsonl` (pose da camera e distancia real) |
| `01_dataset_real/` | A | fotos reais anotadas e `data_real.yaml` / `data_mix.yaml` |
| `02_treino/` | B | `best.pt`, graficos, metricas e como reproduzir no Colab |
| `03_pipeline/` | C | `vision_core` (YOLO, segmentacao, distancia), `run_image.py`, `evaluate_distance.py` |
| `04_simulacao/` | D | mundos e controladores do Webots, pacote ROS 2 `edrom_vision` |
| `docs/` | - | relatorio, exemplos, erros de distancia |
| `tools/` | - | `check_labels.py`, `split_real.py` |

## Como rodar
**Gerar o dataset (Webots, Windows ou Linux):** abrir `04_simulacao/webots/worlds/futebol.wbt`, modo Fast
(`QUICK_TEST = False` em `controllers/gen_dataset/gen_dataset.py`).

**Pipeline em imagens:**
```
pip install -r 03_pipeline/requirements.txt
python 03_pipeline/run_image.py --weights 02_treino/best.pt --source 01_dataset/images/test --meta 01_dataset/meta.jsonl --out docs/exemplos --limit 30
python 03_pipeline/evaluate_distance.py --meta 01_dataset/meta.jsonl --split test --out docs
```

**Simulacao interativa (Ubuntu 24.04 / ROS 2 Jazzy):** ver `04_simulacao/ros2_ws/README.md`.
```
ros2 launch edrom_vision sim.launch.py
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

## Como funciona (resumo)
- **Dataset:** o Webots gera as imagens e os rotulos automaticamente (nó Recognition da camera), variando
  pose da camera, posicao de bola/robos, luz e cor do campo/bola; a divisao treino/val/teste e por cena.
- **Deteccao:** YOLO26n ajustado (fine-tuning) para bola, trave e robo.
- **Segmentacao:** campo por cor (HSV) e linhas brancas por limiar + Hough, ignorando as caixas detectadas.
- **Distancia:** modelo pinhole; bola pelo tamanho conhecido e pelo plano do chao; trave/robo pelo plano do chao.
- **ROS 2:** `ros_bridge` (Webots) publica imagem e distancia real; `vision_node` publica deteccoes, mascaras e distancia.

## Limitacoes
[PREENCHER: diferenca simulador/mundo real, robos como caixas, FPS em CPU, camera sem calibracao real, etc.]
