# Preparacao para a entrevista (12 a 18/12)

Responda cada pergunta em 2-3 frases com as suas palavras. Pratique falando em voz alta.

**Dataset**
1. Por que sintetico? Rotulos automaticos e variacao controlada; baixo custo. Limite: diferenca para o mundo real, por isso as fotos reais.
2. Por que dividir por episodio e nao por imagem? Imagens da mesma cena sao quase iguais; misturar infla a metrica (vazamento).
3. Como os rotulos sao gerados? `Recognition` da camera do Webots da posicao/tamanho na imagem; converti para YOLO normalizado e descartei caixas minusculas ou quase fora da imagem.
4. Por que algumas imagens sem objetos? Exemplos negativos reduzem falsos positivos.

**Treino e metricas**
5. O que e IoU? Area de intersecao / area de uniao entre caixa prevista e real.
6. mAP50 x mAP50-95? mAP medio com limiar de IoU 0,5 x media de 0,5 a 0,95 (exige caixa mais justa).
7. Precisao x recall? Precisao: dos que previ, quantos estavam certos. Recall: dos que existiam, quantos achei.
8. Por que a trave tem o menor mAP50-95? Objeto fino: pequenos desvios de caixa derrubam o IoU.
9. O que e fine-tuning? Partir de pesos ja treinados e ajustar para as minhas classes, com menos dados e tempo.
10. Como saber se ha overfitting? Metrica boa no treino e ruim em val/teste; aqui acompanhei val e testei em cenas nunca vistas.
11. Por que YOLO26n? Pequeno e rapido, roda em CPU de notebook; troca: menos precisao que modelos maiores.
12. O que e a diferenca simulador/real (domain gap)? Imagens do simulador tem texturas/iluminacao/formas diferentes; medi o v1 no teste real e treinei o v2 com fotos reais.

**Pipeline e distancia**
13. Como segmentou o campo? Mascara HSV do verde, componentes grandes, fecho morfologico e preenchimento de contornos.
14. Como achou as linhas? Pixels claros/pouco saturados perto do campo, fora das caixas detectadas; Hough para segmentos.
15. Explique o modelo pinhole. Ponto 3D projeta em pixel por semelhanca de triangulos; `f = (W/2)/tan(FOV/2)`; `Z = f*D/w`.
16. Como a inclinacao da camera entra? Giro o raio do pixel pelo angulo de inclinacao e intersecto com o plano do chao.
17. De onde vem o erro de distancia? Erro de caixa (px), distancia (1 px vale mais longe), altura/inclinacao imprecisas, base da caixa nao e o centro do objeto.
18. Como validou? Distancia real do Webots (offline com meta.jsonl e ao vivo no topico de ground truth); MAE, RMSE e erro % por faixa de distancia.

**ROS 2**
19. O que sao node, topic, publisher/subscriber? Processos que trocam mensagens tipadas por topicos nomeados.
20. Por que `qos_profile_sensor_data` na imagem? Best effort e baixa latencia: perder um quadro nao importa; atraso importa.
21. Como a camera do Webots chega ao ROS? `ros_bridge` converte a imagem (BGRA) para `sensor_msgs/Image` e publica em `/camera/image_raw`.

**Honestidade** - Saiba dizer: o que nao ficou pronto, o que voce faria com mais tempo, e quais partes usaram ajuda de IA e voce consegue explicar.
