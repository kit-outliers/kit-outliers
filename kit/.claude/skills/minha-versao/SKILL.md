---
name: minha-versao
description: Escreve o roteiro da pessoa a partir de um vídeo que já passou pelo /breakdown - mesma ideia e mesma estrutura, bloco a bloco, com o assunto, as palavras e os fatos verdadeiros dela, uma frase por linha. Usar quando a pessoa digitar /minha-versao ou pedir a versão dela ou o roteiro dela de um vídeo estudado.
---

# A versão da pessoa

Aproveita o esqueleto de um vídeo que funcionou. As frases, os exemplos e os fatos são da pessoa.

## 1. Juntar o material
1. **O breakdown:** a pasta em `videos/` do vídeo escolhido. Se houver mais de uma, pergunte qual. Se não houver `breakdown.md`, faça antes o `/breakdown`.
2. **O nicho:** `meu-nicho.md`. Se não existir, sugira `/meu-nicho`.
3. **A voz:** `minha-voz.md`. Se não existir, peça três textos dela, um por mensagem: legendas de posts, falas de vídeos ou mensagens em que explicou algo a um cliente. Se ela não tiver, faça três perguntas sobre o assunto e peça que responda como falaria com um amigo. Grave os textos como vieram, sem corrigir, e tire nomes, telefones e dados de outras pessoas.

## 2. Conferir os fatos antes de escrever
Veja quais números, casos e resultados o roteiro vai precisar e pergunte à pessoa, um por vez. O que ela não souber vira uma lacuna com chaves duplas no texto, dizendo o que falta: `{{preço do bolo de 2 kg}}`.

Nunca invente experiência, cliente, resultado, preço ou prazo. Se o assunto envolver saúde, dinheiro, lei, segurança ou norma técnica, marque `{{conferir: ...}}` no que não tiver certeza e diga onde conferir.

## 3. Escrever `minha-versao.md` na pasta do vídeo
- No começo: em qual vídeo se baseia, a duração parecida e "rascunho, falta aprovar".
- **Um bloco para cada bloco do breakdown**, na mesma ordem e com duração parecida. No título, ponha o tempo do original.
- **Uma frase por linha**, curta, do jeito que se fala. Leia em voz alta na cabeça: se trava, reescreva.
- Use o vocabulário e o jeito de explicar do `minha-voz.md`.
- Não copie nem faça paráfrase próxima das frases do original. Compare no fim, linha por linha, e reescreva as que ficaram parecidas.
- Total de palavras perto do original. Se a pessoa fala mais devagar, corte texto em vez de apressar a fala.
- Embaixo de cada bloco, em itálico, **o que aparece na tela**, só com coisas que ela disse que consegue gravar.
- A chamada final serve ao objetivo do `meu-nicho.md`.
- No fim, a lista de todas as lacunas e do que precisa ser gravado.

## 4. Aprovar parte por parte
Mostre um bloco por vez e pergunte se ela falaria assim. Ajuste até ela aprovar e siga para o próximo. Se ela preferir ver tudo de uma vez, mostre tudo.

Não dê o roteiro por pronto com lacuna aberta. Quando tudo estiver aprovado e preenchido, troque "rascunho" por "aprovado em DD/MM/AAAA" e indique o próximo passo, `/estilo`.
