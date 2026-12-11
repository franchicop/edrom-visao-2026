# Desafio Técnico EDROM 2026-2 — Visão

**Francisco Ferreira Pereira** — Engenharia Mecatrônica, UFU

Dataset sintético para futebol de robôs, *fine-tuning* de detector YOLO, pipeline modular de detecção + segmentação + estimativa de distância e simulação interativa com ROS 2 e Webots.

**Vídeo de demonstração:** **Vídeo de demonstração:** [Assistir demonstração](https://drive.google.com/file/d/1gkT7190HWI5Oq_Q_hpMdhsvQYCxzW4BV/view?usp=sharing)  |  **Relatório:** [`docs/relatorio.pdf`](docs/relatorio.pdf)  |  **Relatório:** [`docs/relatorio.pdf`](docs/relatorio.pdf)

## Resultados

| Item | Resultado |
| :--- | :--- |
| Dataset | 1.200 imagens simuladas no Webots (800 treino / 200 validação / 200 teste, divididos por episódio) |
| Detecção (validação sim., v1) | Precisão **0,963**, Recall **0,955**, mAP50 **0,980**, mAP50-95 **0,837** |
| Detecção (teste sim., v1) | Precisão **0,985**, Recall **0,961**, mAP50 **0,986**, mAP50-95 **0,846** (bola **0,891**, robô **0,871**, trave **0,774**) |
| Detecção (teste real) | Não avaliado nesta entrega (escopo focado no modelo `v1` e na simulação ROS 2) |
| Distância da bola (simulação 1–5 m) | MAE **0,043 m** (RMSE **0,049 m**, erro relativo médio **1,89%**, 5 pontos no Webots) |
| Distância da bola (teste offline) | Viés médio **+0,005 m** (`size`, n = 157) e **+0,015 m** (`plane`, n = 156) |
| Velocidade (CPU notebook) | | Velocidade (CPU notebook) | 6,4 img/s (156,8 ms/img, inferência YOLO em CPU) |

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

**3. Simulação interativa (Ubuntu 24.04 / Linux Mint + ROS 2 Jazzy):**
Consulte o passo a passo completo de ambiente e compilação em `04_simulacao/ros2_ws/README.md`. Em resumo:
```bash
# Em cada terminal (com o workspace compilado e o venv_visao preparado):
source /opt/ros/jazzy/setup.bash
source 04_simulacao/ros2_ws/install/setup.bash
export PYTHONPATH=$HOME/venv_visao/lib/python3.12/site-packages:$PYTHONPATH

# Terminal 1 — Webots + nó de visão
ros2 launch edrom_vision sim.launch.py

# Terminal 2 — controle da câmera
ros2 run teleop_twist_keyboard teleop_twist_keyboard

# Terminal 3 — visualização anotada e máscaras
ros2 run rqt_image_view rqt_image_view
```

## Como funciona (resumo)
- **Dataset:** o Webots gera automaticamente as imagens e caixas YOLO pelo nó `Recognition` da câmera, variando pose da câmera, posição da bola/robôs, iluminação e cores; a divisão `800 / 200 / 200` é feita por episódio para evitar vazamento de dados (*data leakage*).
- **Detecção:** modelo **YOLO26n** ajustado por *fine-tuning* (`02_treino/best.pt`) para detectar `ball`, `goalpost` e `robot` com limiar de confiança `0,25`.
- **Segmentação:** máscara do gramado por cor em espaço HSV com operações morfológicas (`/vision/mask_field`) e linhas brancas por limiar de brilho/saturação na vizinhança do campo com Hough (`/vision/mask_lines`), excluindo o interior das caixas detectadas.
- **Distância:** modelo *pinhole* combinando tamanho aparente conhecido para a bola (`D = 0,15 m`) e interseção de raios projetivos com o plano do chão (`z = 0 m` para traves e robôs) ou com o plano do centro da bola (`z = 0,075 m`).
- **ROS 2:** o controlador `ros_bridge` publica `/camera/image_raw` e `/ground_truth/ball_distance` (recebendo `/cmd_vel` para mover a câmera), enquanto o `vision_node` publica `/vision/annotated`, `/vision/detections`, `/vision/ball_distance` e as máscaras, além de gravar `docs/distancia_sim.csv`.

## Limitações
- **Domínio sintético (*sim-to-real*):** o treinamento e a avaliação foram realizados apenas em ambiente simulado no Webots, sem validação em dataset de fotos reais nesta entrega.
- **Geometria e câmera simplificadas:** os robôs são modelados como blocos simples e a câmera virtual não apresenta distorção de lente nem ruído óptico de câmera física calibrada.
- **Segmentação clássica (HSV):** sensível a variações bruscas de iluminação, sombras, reflexos e fragmentação de linhas muito finas em longas distâncias.
- **Desempenho e estabilidade temporal:** a inferência em CPU limita a taxa de quadros sem otimização (ONNX/TensorRT), e ainda não há filtro temporal (como filtro de Kalman ou média móvel) para suavizar a estimativa de distância entre quadros consecutivos.
