---
name: achar-perfis
description: Acha no Instagram, pela Apify, os perfis pequenos do nicho da pessoa que estão tendo vídeos outliers, monta a planilha e atualiza a watchlist.txt. Prepara o Python e a chave na primeira vez e controla o gasto do crédito grátis. Usar quando a pessoa digitar /achar-perfis, pedir para buscar perfis ou vídeos outliers, ou quando o crédito mensal da Apify renovar.
---

# Achar os perfis que produzem outliers

O resultado é uma planilha de outliers e a lista `watchlist.txt`, aprovada pela pessoa. Rodar uma vez por mês.

Todos os comandos são rodados na pasta principal do kit. A base é:

`.venv/Scripts/python.exe ferramentas/buscar_perfis.py COMANDO`

## Regras do gasto
- Os comandos `hashtags`, `perfis` e `reels` gastam crédito. Rode primeiro **sem** `--sim`, mostre a estimativa em dólar e pergunte. Só use `--sim` depois do sim da pessoa, um para cada etapa.
- Nunca use `--nova` sem a pessoa pedir outra busca, sabendo que gasta crédito de novo.
- Se o comando parar no meio ou demorar demais, rode o mesmo comando outra vez: ele continua a coleta já paga. Cada coleta pode levar vários minutos; avise a pessoa antes e, se puder, rode em segundo plano.
- Não leia nem mostre a chave da Apify. O programa lê sozinho.

## 1. Conferir o que já está pronto
1. `meu-nicho.md` existe? Se não, pare e sugira `/meu-nicho`.
2. `.venv/Scripts/python.exe` existe? Se não, explique que falta preparar o Python, o programa que faz as contas, e rode `powershell -ExecutionPolicy Bypass -File ferramentas/preparar.ps1`.
   - Se aparecer `PYTHON NAO ENCONTRADO`, **pergunte se pode instalar** o Python, que é grátis. Com o sim, rode `winget install -e --id Python.Python.3.13 --scope user --accept-source-agreements --accept-package-agreements` e depois o `preparar.ps1` de novo.
   - Se o `winget` falhar ou travar, oriente a instalar por python.org/downloads, um clique por vez, e rode o `preparar.ps1` de novo.
3. Rode `credito`. Se faltar a chave ou ela for recusada, mande a pessoa seguir a etapa "Guardar a chave" da Parte 3 do roteiro: copiar a chave no site da Apify e dar dois cliques em "Guardar chave da Apify", na pasta do kit. **Ela nunca deve colar a chave na conversa.**
4. Diga quanto crédito há e quando renova. Se sobrar pouco para uma busca completa, recomende esperar a renovação.

## 2. Buscar pelas hashtags
1. Rode `hashtags`, peça o sim e rode com `--sim`.
2. Leia a lista de candidatos e compare com o nicho, os subtemas e o "Fora do meu perfil" do `meu-nicho.md`. Separe os que **claramente** não são do assunto: outro tema, outro idioma, loja ou página de notícias sem relação.
3. Mostre à pessoa quais você tiraria e o motivo, em grupos curtos. Na dúvida sobre um perfil, deixe na lista: a próxima etapa mostra a descrição dele.
4. Com o OK dela, acrescente esses nomes ao `fora.txt`, um por linha. Não apague o que já estiver lá.
5. Se alguma hashtag trouxe quase só assunto errado, conte a ela e sugira trocar no `meu-nicho.md` antes da próxima busca.

## 3. Ver o tamanho dos perfis
1. Rode `perfis`, peça o sim e rode com `--sim`.
2. Leia a descrição de cada perfil e repita a limpeza: sugira, espere o OK e acrescente ao `fora.txt`. Vale a pena caprichar aqui, porque a próxima etapa é a mais cara e só analisa 50 perfis.

## 4. Analisar os Reels
1. Rode `reels`, peça o sim e rode com `--sim`. A planilha sai no fim.
2. Mostre os resultados em linguagem simples: quantos perfis foram analisados, quantos outliers apareceram e os cinco maiores, com o link, quantas vezes passaram do normal e sobre o que são.
3. Aponte de dois a quatro pontos em comum entre os outliers, só com base nas legendas e nos números. Diga que é uma leitura das legendas, porque os vídeos ainda não foram vistos.
4. Se não houver outlier, diga isso sem enfeitar. Olhe a aba "Quase outliers", veja quais hashtags renderam e sugira ajustes para o próximo mês. Não afrouxe a regra por conta própria.

## 5. Atualizar a lista
1. Rode `lista` e mostre quem entra. Se ela não quiser acompanhar algum, ponha o nome no `fora.txt` e rode de novo.
2. **A partir da segunda busca**, o comando mostra também quem passou 30 dias sem nenhum outlier e quem nunca foi lido. Se faltar vaga para os novos, sugira tirar primeiro os nunca lidos e depois os parados. Se sobrar vaga, pode deixar.
3. Só tire um perfil da `watchlist.txt` com o OK dela, apagando a linha dele. Quem sai por estar parado **não** vai para o `fora.txt`, porque pode voltar a ter outliers.
4. Com tudo aprovado, rode `lista --sim`.

Feche com o gasto total da busca, o caminho da planilha e a data em que o crédito renova, que é quando vale repetir. O próximo passo é a Parte 4 do roteiro, que acompanha a lista todo dia. Não comece o breakdown aqui.
