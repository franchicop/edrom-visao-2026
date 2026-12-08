# Simulacao interativa (etapa D): Webots + ROS 2 + visao

```
Webots (futebol_interativo.wbt)                     ROS 2 (Jazzy)
  controlador ros_bridge  --/camera/image_raw-->  no edrom_vision (YOLO + OpenCV + distancia)
        ^   |--/ground_truth/ball_distance-->          |--/vision/annotated, /vision/detections,
        |                                              |  /vision/ball_distance, /vision/mask_*
   /cmd_vel (teleop)                                   '--> docs/distancia_sim.csv (estimada x real)
```
Rode isto no **notebook (Linux Mint / Ubuntu 24.04, ROS 2 Jazzy)**.

## 1. Preparar (uma vez)
```bash
sudo apt install -y ros-jazzy-teleop-twist-keyboard ros-jazzy-rqt-image-view python3-venv
python3 -m venv --system-site-packages ~/venv_visao && source ~/venv_visao/bin/activate
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu   # versao CPU (leve)
pip install ultralytics matplotlib "numpy<2"
cd ~/edrom-visao-2026 && git pull          # traz o best.pt e o codigo
```

## 2. Compilar o pacote
```bash
source /opt/ros/jazzy/setup.bash
cd ~/edrom-visao-2026/04_simulacao/ros2_ws
colcon build --symlink-install
source install/setup.bash
```

## 3. Rodar (3 terminais; em TODOS: source /opt/ros/jazzy/setup.bash e source install/setup.bash)
O ROS roda com o Python do sistema; para ele enxergar o ultralytics do venv, em cada terminal:
```bash
export PYTHONPATH=$HOME/venv_visao/lib/python3.12/site-packages:$PYTHONPATH
```
- **Terminal 1** (Webots + visao): `ros2 launch edrom_vision sim.launch.py`
- **Terminal 2** (dirigir a camera): `ros2 run teleop_twist_keyboard teleop_twist_keyboard`
  (teclas: i frente, k parar, j/l girar; a camera so anda dentro do campo)
- **Terminal 3** (ver a imagem anotada): `ros2 run rqt_image_view rqt_image_view` -> `/vision/annotated`

Interativo: no Webots, na arvore da cena (esquerda), selecione `DEF BALL` ou `DEF ROBOT1..3` e mude o
campo `translation` (a bola fica em z = 0.075). O que aparece na imagem e a distancia estimada mudam na hora.

## 4. Protocolo de validacao da distancia (para o relatorio)
1. Pare a camera. Anote a posicao dela (`DEF CAM_ROBOT` -> translation).
2. Coloque a bola em 1, 2, 3, 4 e 5 m a frente da camera (mesmo y, x maior; ela precisa aparecer na imagem).
3. Em cada ponto, `ros2 topic echo /vision/ball_distance --once` e `ros2 topic echo /ground_truth/ball_distance --once`.
4. O no tambem grava tudo em `docs/distancia_sim.csv` (estimada, real, erro). Faca uma tabela/grafico no relatorio.

## Problemas comuns
- `No module named ultralytics` no no de visao: faltou o `export PYTHONPATH=...` acima.
- Erro de NumPy no `cv_bridge`: `pip install "numpy<2"` no venv.
- Webots abre mas nao publica imagem: o Webots precisa abrir pelo `ros2 launch` (ele herda o ambiente do ROS).
  Veja no console do Webots se aparece erro de `import rclpy`.
- Sem deteccoes: confira `ros2 topic list`, se `02_treino/best.pt` existe, e se o campo de visao (`hfov`) e a
  altura/inclinacao da camera no no (`cam_height`, `cam_pitch`) combinam com o .wbt (0.55 m, 0.3 rad, 1.0 rad).
- Com outra camera/simulador: `ros2 launch edrom_vision vision.launch.py image_topic:=/seu/topico`
  e ajuste `hfov`, `cam_height`, `cam_pitch` (parametros do no).
