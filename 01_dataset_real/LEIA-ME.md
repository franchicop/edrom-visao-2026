# Fotos reais (complemento do dataset)

O dataset principal e sintetico (Webots). Estas fotos mostram se o modelo funciona fora do simulador
(diferenca simulador -> mundo real, ou "domain gap").

## 1. Tirar as fotos (100 a 150)
- Uma bola (qualquer bola de futebol/de tenis, sempre a mesma ou 2 tipos), no chao, em varios lugares:
  perto (0,5 m) e longe (4 m+), centro e borda da imagem, parcialmente escondida atras de algo.
- Variar luz (sol, sombra, lampada), fundo (grama, quadra, piso, parede) e altura/inclinacao do celular.
- Algumas fotos SEM bola (10%) e algumas com a bola parcialmente cortada.
- So tire foto de robos/traves se for anotar TODOS; senao o que ficar sem anotar atrapalha o treino.
- Celular na horizontal, resolucao reduzida (1280x960 ou menos) para o arquivo ficar pequeno.
- Anote a altura do celular em relacao ao chao e a distancia real da bola em 15 a 20 fotos (fita
  metrica): serve para testar o algoritmo de distancia no mundo real.

## 2. Anotar
Roboflow (gratuito, web) ou CVAT/Label Studio: crie a classe `ball` e desenhe a caixa em cada bola.
Exporte em formato YOLO ("YOLOv8"/"Ultralytics"). A classe `ball` precisa ser a classe 0.

## 3. Organizar
```
python tools/split_real.py --src C:\caminho\da\exportacao --out 01_dataset_real
git add 01_dataset_real && git commit -m "Fotos reais anotadas" && git push
```

## 4. Treinar e comparar (Colab, T4)
```python
!git clone -q https://github.com/franchicop/edrom-visao-2026.git
%cd /content/edrom-visao-2026
from ultralytics import YOLO

# v1 (so simulado) no teste REAL: quanto o modelo perde fora do simulador
m1 = YOLO("/content/drive/MyDrive/edrom/runs/v1/weights/best.pt")
r1 = m1.val(data="01_dataset_real/data_real.yaml", split="test")
print("v1 real:", r1.results_dict)

# v2: continua do v1 com simulado + real
m2 = YOLO("/content/drive/MyDrive/edrom/runs/v1/weights/best.pt")
m2.train(data="01_dataset_real/data_mix.yaml", epochs=50, imgsz=640, batch=16,
         project="/content/drive/MyDrive/edrom/runs", name="v2")
r2 = YOLO("/content/drive/MyDrive/edrom/runs/v2/weights/best.pt").val(
    data="01_dataset_real/data_real.yaml", split="test")
print("v2 real:", r2.results_dict)
```
Para ver so o essencial, use `r.results_dict` (e `r.box.maps` para o mAP por classe), nao `print(r)`.
Guarde as duas tabelas (v1 x v2 no teste real) para o relatorio.
