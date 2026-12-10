---
name: estilo
description: Transforma a edição de um vídeo que já passou pelo /breakdown em regras com números (legendas, texto do gancho, ritmo, zooms, imagens de apoio e som) e salva estilo.md, com as cores e as fontes da pessoa. Usar quando a pessoa digitar /estilo ou pedir para copiar o ritmo ou o jeito de editar de um vídeo estudado.
---

# As regras de edição

O ritmo vem do vídeo estudado. As cores e as fontes são da pessoa. O conteúdo do outro vídeo (imagens, falas, música, textos) nunca é reaproveitado.

## 1. O visual da pessoa
Se `meu-visual.md` não existir, monte com ela, uma pergunta por vez:
1. Ela já usa cores fixas? Se tiver logotipo ou posts prontos, peça uma imagem e tire as cores dali. Se não, proponha três combinações que sirvam ao nicho.
2. Feche **uma cor escura, uma clara e uma de destaque**, com os códigos (por exemplo `#1F2A44`). Confira se o texto fica fácil de ler sobre o fundo.
3. Feche **uma fonte para destaques e uma para textos**, grátis e com acentos do português, do Google Fonts.

Grave só depois do OK. As próximas edições usam o mesmo arquivo.

## 2. Medir
Use a pasta do vídeo em `videos/`: `breakdown.md`, `metricas.json`, `transcricao.json` e as fotos. Sem breakdown, faça antes o `/breakdown`.

- **Posição e tamanho dos textos:** em % da altura do quadro, contando do topo, pelos pixels das fotos.
- **Tempo do texto do gancho:** pelas fotos a cada meio segundo.
- **Ritmo:** cortes conferidos, plano mais curto e mais longo, e a maior pausa entre palavras, do `metricas.json`.
- **Zooms:** comparando fotos seguidas do mesmo plano.
- **Som:** diferença entre o volume com fala e sem fala. Você não ouve o vídeo: diga o que é palpite.

## 3. Escrever `estilo.md` na pasta do vídeo
Regras numeradas, curtas e com números. Marque cada uma como **medida** ou **vista nas fotos**.

1. **Legendas:** palavras por vez, linhas, maiúsculas ou minúsculas, tamanho, posição, fundo ou contorno.
2. **Texto do gancho:** etapas, posição, tamanho e quanto tempo fica.
3. **Ritmo:** cortes por 10 s, plano mais longo, maior pausa permitida e de quanto em quanto tempo algo muda na tela.
4. **Zooms:** quanto fecha e quantas vezes.
5. **Imagens de apoio e gráficos:** quando entram, onde e por quanto tempo.
6. **Som:** volume da música em relação à voz e momentos com efeito.
7. **Cores e fontes:** as do `meu-visual.md`, dizendo qual vai em cada tipo de texto. As do original entram só como referência.

Duas regras valem sempre:
- **Nenhum texto cobre os olhos ou a boca de quem fala.** Escreva a faixa proibida em % da altura, conforme o enquadramento que a pessoa vai usar.
- **Como manter o ritmo se ela gravar só falando para a câmera:** alternar o plano aberto com um recorte mais fechado, de 120% a 130%, e de quanto em quanto tempo, para chegar ao número de cortes do original.

## 4. Entregar
Resuma em cinco linhas o que muda na prática para quem vai gravar: distância da câmera, espaço livre para os textos, ritmo da fala e imagens a mais para captar. Pergunte se algo não combina com ela e ajuste. O próximo passo é gravar, como explica a Parte 5 do roteiro.
