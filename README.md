# Desafio Técnico EDROM 2026-2 — Visão

**Francisco Ferreira Pereira** — Engenharia Mecatrônica, UFU

Dataset sintético para futebol de robôs, *fine-tuning* de detector YOLO, pipeline modular de detecção + segmentação + estimativa de distância e simulação interativa com ROS 2 e Webots.

**Vídeo de demonstração:** [Assistir demonstração](https://drive.google.com/file/d/1gkT7190HWI5Oq_Q_hpMdhsvQYCxzW4BV/view?usp=sharing)  |  **Relatório:** [`docs/relatorio.pdf`](docs/relatorio.pdf)

## Resultados

| Item | Resultado |
| :--- | :--- |
| Dataset | 1.200 imagens simuladas no Webots (800 treino / 200 validação / 200 teste, divididos por episódio) |
| Detecção (validação sim., v1) | Precisão **0,963**, Recall **0,955**, mAP50 **0,980**, mAP50-95 **0,837** |
| Detecção (teste sim., v1) | Precisão **0,985**, Recall **0,961**, mAP50 **0,986**, mAP50-95 **0,846** (bola **0,891**, robô **0,871**, trave **0,774**) |
| Detecção (teste real) | Não avaliado nesta entrega (escopo focado no modelo `v1` e na simulação ROS 2) |
| Distância da bola (simulação 1–5 m) | MAE **0,043 m** (RMSE **0,049 m**, erro relativo médio **1,89%**, 5 pontos no Webots) |
| Distância da bola (teste offline) | Viés médio **+0,005 m** (`size`, n = 157) e **+0,015 m** (`plane`, n = 156) |
| Velocidade (CPU notebook) | 6,4 img/s (156,8 ms/img, inferência YOLO em CPU) |

## Estrutura

| Pasta | Etapa | Conteúdo |
| :--- | :---: | :--- |
| `01_dataset/` | A | Imagens e rótulos YOLO (`train`/`val`/`test`), `data.yaml`, `meta.jsonl` (pose da câmera e distância real) |
| `01_dataset_real/` | A | Estrutura reservada para futuras imagens reais e `data_real.yaml` / `data_mix.yaml` |
| `02_treino/` | B | `best.pt` (YOLO26n v1), gráficos e matrizes (`v1/`, `v1_test/`), métricas e instruções do Colab (`LEIA-ME.md`) |
| `03_pipeline/` | C | `vision_core` (YOLO, segmentação HSV/linhas, distância *pinhole*), `run_image.py`, `evaluate_distance.py` |
| `04_simulacao/` | D | Mundos e controladores do Webots (`futebol.wbt`, `futebol_interativo.wbt`) e pacote ROS 2 `edrom_vision` |
| `docs/` | — | Relatório (`relatorio.pdf`, `relatorio.md`), exemplos em `exemplos/`, erros de distância (`distancia_erros.*`, `distancia_sim.csv`) |
| `tools/` | — | Scripts auxiliares (`check_labels.py`, `split_real.py`) |

## Como rodar

**1. Gerar o dataset (Webots, Windows ou Linux):**
Abrir `04_simulacao/webots/worlds/futebol.wbt` em modo *Fast* (com `QUICK_TEST = False` em `controllers/gen_dataset/gen_dataset.py`).

**2. Pipeline offline em imagens:**
```bash
pip install -r 03_pipeline/requirements.txt
python 03_pipeline/run_image.py --weights 02_treino/best.pt --source 01_dataset/images/test --meta 01_dataset/meta.jsonl --out docs/exemplos --limit 30
python 03_pipeline/evaluate_distance.py --meta 01_dataset/meta.jsonl --split test --out docs