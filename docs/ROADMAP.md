# Roteiro ate a entrega (sexta, 11/12, 23h59 - enviar ate 18h)

Estado: [x] A dataset sintetico (1200 imgs)  [x] B YOLO v1 treinado  [ ] C pipeline  [ ] D simulacao ROS 2
[ ] fotos reais  [ ] relatorio  [ ] video  [ ] README  [ ] entrega

## Como instalar este pacote (raiz do repositorio, Windows)
```
powershell Expand-Archive -Path %USERPROFILE%\Downloads\edrom_pacote_parte2.zip -DestinationPath . -Force
type docs\gitignore_adicionar.txt >> .gitignore
git add . && git commit -m "Pipeline, no ROS 2 e documentos" && git push
```
(no Linux: `unzip -o ~/Downloads/edrom_pacote_parte2.zip` e `cat docs/gitignore_adicionar.txt >> .gitignore`)

## Terca 08/12
- [ ] Baixar `best.pt` + `results.png`, `confusion_matrix.png`, `results.csv`, `PR_curve.png` (Drive: edrom/runs/v1) para `02_treino/` e dar push (ver `02_treino/LEIA-ME.md`; marcar la qual saida e val/test).
- [ ] Notebook: `git pull`; ambiente da secao 1 de `04_simulacao/ros2_ws/README.md`.
- [ ] Testar o pipeline em imagens: `python 03_pipeline/run_image.py --weights 02_treino/best.pt --source 01_dataset/images/test --meta 01_dataset/meta.jsonl --out docs/exemplos --limit 30` e olhar `docs/exemplos` (caixas, campo verde, linhas vermelhas, distancias).
- [ ] `python 03_pipeline/evaluate_distance.py --meta 01_dataset/meta.jsonl --split test --out docs` -> erro por metodo (vai para o relatorio). Se aparecer o aviso de erro > 30%, me mande a saida.
- [ ] Tirar as 100-150 fotos reais (`01_dataset_real/LEIA-ME.md`) e anotar.

## Quarta 09/12
- [ ] `python tools/split_real.py --src <pasta exportada> --out 01_dataset_real` + push.
- [ ] Colab: treino v2 (sim + real) e tabela v1 x v2 no teste real (celulas em `01_dataset_real/LEIA-ME.md`). Baixar `best.pt` do v2 como `02_treino/best_v2.pt`.
- [ ] Notebook: `colcon build` e `ros2 launch edrom_vision sim.launch.py` (README do ros2_ws). Dirigir a camera, ver `/vision/annotated`.
- [ ] Se algo quebrar, mande foto do terminal (a primeira execucao no Webots real pode pedir ajustes).

## Quinta 10/12
- [ ] Protocolo de validacao da distancia na simulacao (secao 4 do README do ros2_ws) -> tabela/grafico.
- [ ] Gravar o video de 2-3 min (OBS): dataset (1 imagem + caixas), treino (graficos), pipeline (imagem anotada), simulacao ROS 2 com a camera andando e a distancia estimada x real. Subir (YouTube nao listado ou Drive) e colocar o link no README.
- [ ] Preencher `docs/RELATORIO_MODELO.md` -> exportar PDF (`docs/relatorio.pdf`). Preencher `docs/README_RAIZ_MODELO.md` -> copiar para `README.md`.

## Sexta 11/12
- [ ] Clonar o repositorio em uma pasta nova e seguir so o README para conferir que roda.
- [ ] Conferir: sem arquivos temporarios (`_teste`, `vis`, zip), nada acima de 100 MB, pesos em `02_treino/`.
- [ ] Enviar o e-mail ate as 18h no formato combinado com a EDROM (link do GitHub + video + relatorio).

## Corte se faltar tempo (nesta ordem)
1. Treino v2 com fotos reais (manter so a avaliacao v1 no teste real).
2. Segmentacao por YOLO-seg (a classica com OpenCV ja cumpre).
3. Fotos reais de trave/robo (so bola).
Nao cortar: pipeline funcionando, simulacao com distancia, relatorio, video, README.
