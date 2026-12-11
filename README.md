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
| Distância da bola (simulação, 5.100 amostras) | Com Kalman 1D: MAE **0,022 m**, RMSE **0,026 m**, pior erro **0,70 m**. Sem filtro: MAE 0,024 m, RMSE 0,073 m, pior erro 3,52 m |
| Distância da bola (simulação, 5 pontos de 1 a 5 m) | MAE **0,043 m** (RMSE 0,049 m, erro relativo médio 1,89%; estimativa filtrada (Kalman)) |
| Distância da bola (teste offline, caixas reais) | Viés médio **+0,005 m** (`size`, n = 157) e **+0,015 m** (`plane`, n = 156); erros por amostra em `docs/distancia_erros.csv` |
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
```

**3. Simulação interativa (ROS 2 Jazzy; repositório clonado em `~/edrom-visao-2026`):**
```bash
cd ~/edrom-visao-2026/04_simulacao/ros2_ws
source /opt/ros/jazzy/setup.bash && colcon build --symlink-install && source install/setup.bash
export PYTHONPATH=$HOME/venv_visao/lib/python3.12/site-packages:$PYTHONPATH
ros2 launch edrom_vision sim.launch.py                  # terminal 1: Webots + visão
ros2 run teleop_twist_keyboard teleop_twist_keyboard    # terminal 2: dirige a câmera
ros2 run rqt_image_view rqt_image_view                  # terminal 3: veja /vision/annotated
```
Detalhes e solução de problemas em `04_simulacao/ros2_ws/README.md`.

## Como funciona

- **Dataset (A):** o Webots gera as imagens e os rótulos automaticamente (nó `Recognition` da câmera), variando pose da câmera, posição da bola e dos robôs, iluminação e cores. A divisão treino/validação/teste é por cena (episódio), para evitar vazamento de dados.
- **Detecção (B):** YOLO26n ajustado (fine-tuning) para bola, trave e robô, com limiar de confiança 0,25.
- **Segmentação (C):** campo por cor no espaço HSV com operações morfológicas; linhas brancas por limiar de brilho e saturação perto do campo, com transformada de Hough, ignorando o interior das caixas detectadas.
- **Distância (C/D):** modelo pinhole. A bola usa o tamanho conhecido (0,15 m) e a interseção com o plano do centro da bola (z = 0,075 m); traves e robôs usam a base da caixa no plano do chão (z = 0 m).
- **Filtro temporal:** um filtro de Kalman 1D no `vision_node.py` suaviza a distância da bola em tempo real na simulação.
- **ROS 2 (D):** o `ros_bridge` (Webots) publica a imagem e a distância real; o `vision_node` publica detecções, máscaras e distâncias, e grava `docs/distancia_sim.csv`.

## Limitações

- A detecção foi avaliada apenas em simulação; não há avaliação em fotos reais, então o desempenho fora do simulador (diferença entre simulador e mundo real) é desconhecido.
- Robôs e traves do simulador são modelos simples (caixas), e a segmentação clássica depende de cor e iluminação.
- Traves e robôs usam a base da caixa para a distância, o que gera um pequeno viés; na bola, o erro cresce com a distância, pois cada pixel de erro na caixa pesa mais.
- O filtro de Kalman 1D reduz picos de erro (pior erro de 3,52 m para 0,70 m em 5.100 amostras), mas introduz atraso quando a bola se move rápido e não corrige detecções erradas persistentes.
- Desempenho medido em CPU de notebook (cerca de 6,4 img/s). O pacote ROS 2 espera o repositório clonado em `~/edrom-visao-2026`.
