# Treino (etapa B)

Modelo: YOLO26n (Ultralytics), fine-tuning a partir de `yolo26n.pt`, 100 epocas, imgsz 640, batch 16,
GPU T4 no Google Colab. Dataset: `01_dataset` (1200 imagens simuladas; train/val/test divididos por episodio).

## Arquivos para guardar aqui (baixe do Drive: edrom/runs/v1)
- `best.pt` (pesos finais, ~5 MB) -> o pipeline e o no ROS 2 leem este arquivo
- `results.png`, `confusion_matrix.png`, `results.csv`, `PR_curve.png`
- v2 (com fotos reais), se fizer: `best_v2.pt` e os mesmos graficos em `v2/`

```
copy C:\caminho\best.pt 02_treino\best.pt
git add 02_treino && git commit -m "Pesos e graficos do treino v1" && git push
```

## Como reproduzir (celulas do Colab)
```python
!git clone -q https://github.com/franchicop/edrom-visao-2026.git
open("/content/data.yaml", "w").write("""path: /content/edrom-visao-2026/01_dataset
train: images/train
val: images/val
test: images/test
names:
  0: ball
  1: goalpost
  2: robot
""")
from ultralytics import YOLO
model = YOLO("yolo26n.pt")
model.train(data="/content/data.yaml", epochs=100, imgsz=640, batch=16,
            project="/content/drive/MyDrive/edrom/runs", name="v1")
YOLO("/content/drive/MyDrive/edrom/runs/v1/weights/best.pt").val(data="/content/data.yaml", split="test")
```

## Resultados v1 (simulado)  [CONFIRMAR qual saida e val e qual e test]
| conjunto | precisao | recall | mAP50 | mAP50-95 | mAP50-95 bola / trave / robo |
|---|---|---|---|---|---|
| val (fim do treino, salvo em runs/v1) | 0.963 | 0.955 | 0.980 | 0.837 | 0.889 / 0.778 / 0.845 |
| test (m.val split=test, salvo em runs/detect/val) | 0.985 | 0.961 | 0.986 | 0.846 | 0.891 / 0.774 / 0.871 |

A trave tem o menor mAP50-95: e fina e alta, entao pequenos erros de caixa pesam mais no IoU.
