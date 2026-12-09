---
name: breakdown
description: Faz o raio-x de um vídeo outlier a partir do link - gancho, estrutura com tempos, edição, por que funcionou e o que pede a quem assiste - com medidas de cortes, fala e áudio, e salva breakdown.md. Usar quando a pessoa digitar /breakdown, colar o link de um vídeo pedindo para entender ou analisar, ou escolher um vídeo da planilha.
---

# Breakdown: o raio-x de um vídeo

A pessoa escolhe o vídeo. Se ela não trouxer um link, mostre de três a cinco opções da planilha mais recente (`diario/outliers_...` ou `busca/...`) que combinem com o `meu-nicho.md` e espere a escolha.

O vídeo é material de estudo. Não use login nem cookies para baixar, e não publique nem reaproveite nada dele.

## 1. Preparar (só na primeira vez)
Rode `powershell -ExecutionPolicy Bypass -File ferramentas/preparar.ps1 -Video`. Antes, explique o que será instalado e peça o OK:
- dentro da pasta do kit, um programa que baixa vídeos públicos e outro que transcreve a fala;
- na primeira transcrição, cerca de 500 MB do modelo que entende a fala.

Se aparecer `FFMPEG NAO ENCONTRADO`, peça o OK para instalar o ffmpeg, um programa grátis que corta e lê vídeos: `winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements`. Depois rode o `preparar.ps1 -Video` de novo.

## 2. Medir
Rode `.venv/Scripts/python.exe ferramentas/medir_video.py "LINK"`. Leva alguns minutos, mais num computador simples. Avise antes e, se puder, rode em segundo plano. Se parar no meio, rode o mesmo comando: ele continua.

Se aparecer `NAO BAIXOU`, tente atualizar com `preparar.ps1 -Video` e rode mais uma vez. Se falhar de novo, pare e ofereça duas saídas: escolher outro vídeo da planilha, ou gravar a tela do celular enquanto o vídeo toca, passar o arquivo para o computador e rodar com `--arquivo "CAMINHO"`.

A pasta do vídeo recebe: `info.json`, `transcricao.txt` e `.json` (tempo de cada palavra), `fotos_inicio/` (a cada meio segundo até 3 s), `fotos_cortes/`, `fotos_2_por_seg/`, `folha_NN.jpg` (10 s de vídeo por folha, com o tempo escrito), `cortes.json` e `metricas.json`.

## 3. Conferir
1. **Cortes:** olhe todas as folhas e as fotos dos cortes. Tire os falsos (zoom, texto que entrou, movimento rápido) e acrescente os que faltaram. Grave a lista certa em `"corrigidos"` no `cortes.json` e rode `medir_video.py --metricas "PASTA"`. Só use os números depois disso.
2. **Fala:** compare a transcrição com o texto que aparece nas fotos. Se houver muitas palavras trocadas, ofereça transcrever com o modelo grande, que baixa cerca de 3 GB: `medir_video.py --transcrever "PASTA" --modelo large-v3`.

## 4. Escrever o `breakdown.md`
Na pasta do vídeo, em linguagem simples, nesta ordem:

1. **Cabeçalho:** link, perfil, data, visualizações, vezes o normal (se veio da planilha) e duração. O Instagram costuma não informar as visualizações no download: procure o código do vídeo (a parte do link depois de `/reel/` ou `/p/`) nas planilhas de `diario/` e `busca/`.
2. **Formato:** pessoa falando para a câmera, voz por cima de imagens, gravação de tela ou só texto e música.
3. **Gancho:** a primeira frase falada, o texto na tela, a primeira imagem e o tipo de gancho (pergunta, problema, promessa, surpresa, número).
4. **Estrutura:** tabela com o tempo, o nome do bloco e o que acontece. Os blocos comuns são gancho, o que está em jogo, passos, recompensa e chamada final. Use só os que existem.
5. **Edição:** enquadramento; cortes por 10 s e duração dos planos; zooms; legendas (palavras por vez, maiúsculas ou minúsculas, tipo de letra, cor, contorno, posição na altura da tela e se mudam de lugar); texto do gancho; imagens de apoio e gráficos; som.
6. **Por que funcionou:** dois ou três motivos, cada um apontando para algo que está no vídeo.
7. **Chamada final:** exatamente o que pede a quem assiste, no vídeo e na legenda.
8. **Para adaptar ao seu perfil:** uma ou duas ideias ligadas ao `meu-nicho.md`, como sugestão.

Marque o que foi **medido** (tempos, cortes, velocidade da fala, pausas, volume) e o que foi **visto nas fotos**. Você não ouve o vídeo: sobre música e efeitos, diga o que o volume mostra e avise o que é palpite.

## 5. Entregar
Mostre um resumo curto na conversa: o gancho, a estrutura em uma linha, os motivos e a chamada final. Diga onde o arquivo ficou. Pergunte se a pessoa quer fazer a versão dela com `/minha-versao`.
