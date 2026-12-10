---
name: editar
description: Edita a gravação da pessoa com ffmpeg e HyperFrames, do jeito que ela escolher - seguindo o que foi descoberto no /breakdown ou com um pedido próprio dela. Corta erros e pausas sem perder palavra, mostra as legendas para aprovação e entrega o vídeo em pé, pronto para postar. Usar quando a pessoa digitar /editar, disser que gravou o vídeo ou pedir para cortar ou legendar a gravação.
---

# Editar a gravação

O programa `.venv/Scripts/python.exe ferramentas/editar_video.py COMANDO "PASTA"` faz o trabalho. Você decide o que fica, escreve o plano e confere o resultado olhando as fotos. PASTA é a do vídeo estudado, em `videos/`.

A gravação original nunca é alterada.

## 0. A pessoa escolhe como editar
Se ela já disse na mensagem, não pergunte de novo. Senão, pergunte:

- **A. Igual ao vídeo estudado:** o layout descoberto no `/breakdown` (posição dos textos, ritmo, cortes, zooms), com as cores e as letras dela. Segue o `estilo.md` à risca; se ele não existir, faça antes o `/estilo`.
- **B. Com um pedido próprio:** ela descreve como quer, com as palavras dela. **Vale o pedido dela.** Não puxe regras do `estilo.md` sem ela pedir. Também serve para um vídeo sem breakdown: use uma pasta nova, `videos/AAAA-MM-DD_assunto`.

As duas se misturam, se ela quiser: "igual ao estudado, mas sem zoom". O que ela pedir prevalece sobre o `estilo.md`.

No caminho B, repita em poucas linhas o que entendeu antes de começar: legendas, textos, ritmo, cenas e música. Pergunte só o que faltar para decidir. O que ela não mencionar fica simples: legenda limpa, sem título, sem destaque e sem zoom.

## 1. Juntar o que precisa
1. A pasta do vídeo. Se houver `minha-versao.md` com lacunas abertas, avise.
2. **A gravação:** peça que a pessoa arraste o arquivo para a conversa ou diga onde está. Pode ser mais de um, na ordem da fala.
3. **Cenas de apoio e música:** pergunte se há, uma coisa por vez. Sem elas, siga em frente. Não busque nem crie por conta própria. Na música, pergunte se ela pode usar aquele arquivo e lembre que também dá para pôr uma música na hora de postar, pelo Instagram.

## 2. Preparar os programas (só na primeira vez)
Explique que vai instalar dois programas grátis, o ffmpeg, que corta o vídeo, e o HyperFrames, que monta textos e animações, junto com as instruções dele para você. Peça o OK. Rode `powershell -ExecutionPolicy Bypass -File ferramentas/preparar.ps1 -Edicao`.
- `NODE NAO ENCONTRADO`: peça o OK para instalar o Node, de que o HyperFrames precisa: `winget install -e --id OpenJS.NodeJS.LTS --accept-source-agreements --accept-package-agreements`. O Windows pode pedir uma confirmação na tela. Depois rode o `preparar.ps1 -Edicao` de novo.
- `FFMPEG NAO ENCONTRADO`: peça o OK e rode `winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements`. Depois rode o `preparar.ps1 -Edicao` de novo.

## 3. Transcrever
Rode `preparar "PASTA" "GRAVAÇÃO"`. Cada palavra sai com um número.

Olhe também algumas fotos da gravação (`ffmpeg -ss 2 -i .../edicao/bruto.mp4 -frames:v 1 foto.jpg`) e anote em que faixa da altura ficam o topo da cabeça, os olhos, a boca e o fim do queixo ou da barba.

## 4. Cortar
Escreva `edicao/plano.json`. Para o corte, importam dois campos:
- `manter`: lista de trechos `[primeira, última]` pelos números das palavras.
- `pausa_maxima`: a maior pausa permitida, do `estilo.md`. Sem referência, use 0.4.

O que tirar:
- quando a frase foi repetida, fica a **última versão completa**;
- quando a pessoa erra e se corrige ("leva dois ovos, quer dizer, três ovos"), sai o erro e a emenda;
- começos que ela abandonou, "é…", e conversa antes ou depois da fala.

Compare com o `minha-versao.md`. Se ela mudou o texto na hora, vale o que ela falou. Se faltou uma parte importante ou houver dúvida sobre qual versão fica, pergunte. Conte o que vai sair e rode `cortar "PASTA"`.

O programa transcreve de novo o vídeo cortado. Para cada diferença que ele mostrar, veja se é só uma palavra que a transcrição entendeu de outro jeito ou se o corte comeu fala. No segundo caso, ajuste os trechos e corte de novo.

## 5. Aprovar as legendas e os textos
1. Ponha `palavras_por_legenda` no plano, conforme o `estilo.md`, e rode `legendas "PASTA"`.
2. Corrija no `legendas.json` as palavras que a transcrição errou. Use o roteiro, o `meu-nicho.md` e o sentido da frase: ela erra nomes, termos técnicos e palavras parecidas. Corrija só a escrita, sem mudar o que foi dito nem os tempos. Só marque `"destaque": true` se o caminho escolhido pedir destaques.
3. **Mostre todas as legendas à pessoa, com o tempo**, e aponte as que você corrigiu ou de que tem dúvida. Numa lista separada, mostre o **título** e os **destaques** que pretende pôr, explique que o título não é legenda e pergunte se ela quer título. Se ela não quiser, o vídeo fica sem. **Não monte antes do OK dela.** Nomes próprios, números e preços: peça que confira um por um.

Rodar `legendas` de novo apaga as correções. Só rode outra vez se o corte mudar.

## 6. Montar
Complete o `plano.json`: no caminho A, com o `estilo.md`; no B, com o pedido dela. As cores e as letras vêm do `meu-visual.md`, se existir, ou do que ela pedir. Os tempos contam no vídeo **já cortado**, e as posições são em % da altura, do topo.

```json
{
  "manter": [[0, 7], [14, 41]],
  "pausa_maxima": 0.3,
  "palavras_por_legenda": 5,
  "legenda":  {"fonte": "Montserrat", "peso": 700, "tamanho": 58, "cor": "#14324A", "fundo": "#FFFFFF", "contorno": null, "maiusculas": false, "y": 76},
  "destaque": {"fonte": "Anton", "peso": 400, "tamanho": 92, "cor": "#14324A", "fundo": "#FFC72C", "y": 8},
  "textos":   [{"texto": "PRIMEIRA LINHA\nSEGUNDA LINHA", "inicio": 0, "fim": 2.4, "estilo": "destaque", "y": 8}],
  "recortes": [{"inicio": 0, "zoom": 1}, {"inicio": 3.0, "zoom": 1.2}, {"inicio": 6.0, "zoom": 1, "ate": 1.06}],
  "centro_x": 50, "centro_y": 40,
  "cenas":    [{"arquivo": "C:/caminho/cena.mp4", "inicio": 8.0, "fim": 11.0, "desde": 0}],
  "musica":   {"arquivo": "C:/caminho/musica.mp3", "volume": 0.08}
}
```

- `fundo: null` tira a tarja; nesse caso, use `contorno` com uma cor para dar leitura.
- `textos` são de dois tipos, e quem assiste não pode confundir nenhum deles com uma legenda errada:
  - **Título** (o gancho, no começo): diz o assunto do vídeo. Só entra se estiver no roteiro ou se a pessoa aprovar. Escreva como título, nunca como uma frase em primeira pessoa que ela diz em outro momento: "CASA E BARRACÃO AO MESMO TEMPO", e não "ESTOU CONSTRUINDO UMA CASA".
  - **Destaque**: repete palavras da fala, e só aparece enquanto elas são ditas. Só entra se o estilo escolhido tiver destaques ou se ela pedir.
- Enquanto um aparece, a legenda some; para ter os dois, use `"junto": true`. As quebras de linha são suas: até uns 16 caracteres por linha com letra grande.
- `recortes` alterna o plano aberto e o fechado, sempre no começo de uma frase. `ate` faz um zoom lento. `centro_y` é a altura dos olhos.
- **Nenhum texto sobre os olhos ou a boca**, também no recorte fechado, em que o rosto cresce. Se o rosto toma quase toda a tela, ponha os textos acima da cabeça ou abaixo do queixo.
- Evite os 18% de baixo da tela, onde o Instagram mostra os botões e a descrição.

Rode `montar "PASTA" --rascunho` e depois `conferir "PASTA"`.

### Quando o pedido vai além do plano
Animação, gráfico, tela dividida, lista que cresce, desenho sobre a imagem: o plano não cobre. Nesses casos:
1. Monte primeiro com o plano, para ter o corte e as legendas certos em `edicao/projeto/`.
2. Leia a skill `hyperframes` e altere o `edicao/projeto/index.html`. Guarde o que já existe: o vídeo, as legendas e o som.
3. Rode `montar "PASTA" --manter-projeto --rascunho`. **Sem `--manter-projeto`, o programa refaz o projeto e apaga as suas alterações.**

Da skill `hyperframes`, use só o que ensina a montar. Não rode `events`, `feedback`, `publish`, `cloud` nem `skills`, não use serviços pagos ou que peçam conta e não ofereça outros aplicativos. Para renderizar, use sempre o `montar`.

Se o pedido não for possível com a gravação que ela tem, diga logo e ofereça o mais próximo.

## 7. Conferir você mesmo antes de mostrar
Abra as 6 fotos de `edicao/fotos/` (`meu_1` a `meu_6`) e a `comparacao.jpg`. Procure texto sobre o rosto, texto cortado na borda, palavra errada, letra difícil de ler, quadro preto e texto grande que não combina com o que é dito naquele momento. Tire fotos de outros momentos se houver texto que não apareceu nessas seis. Corrija e monte de novo até ficar certo.

Então rode `montar "PASTA"` sem `--rascunho`, e `conferir` mais uma vez.

## 8. Entregar
Mostre a comparação e diga:
- onde está o `meu-video.mp4` e quanto tempo tem;
- o que foi cortado;
- **o que ainda não bate** com o estilo estudado (A) ou com o pedido dela (B), incluindo o que faltou (música, cenas, efeitos);
- que ela precisa assistir inteiro, com som, antes de postar: você vê as fotos, mas não ouve o vídeo.

Aceite pedidos de mudança à vontade. O `rascunho.mp4` pode ser apagado com o OK dela. Se quiser, ofereça escrever a legenda do post com o jeito dela.
