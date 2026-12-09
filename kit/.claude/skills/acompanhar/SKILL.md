---
name: acompanhar
description: Liga e cuida da planilha diária automática de outliers dos perfis da watchlist.txt, pela API oficial e grátis da Meta. Confere o token, faz a primeira planilha, agenda no Windows, mostra os outliers mais recentes e resolve falhas. Usar quando a pessoa digitar /acompanhar, perguntar pelos outliers de hoje, disser que a planilha não saiu ou precisar renovar o token da Meta.
---

# Acompanhar os perfis todo dia

Comandos rodados na pasta principal do kit, todos grátis:

`.venv/Scripts/python.exe ferramentas/acompanhar.py COMANDO`, com `conferir` ou `diaria`.

O token da Meta é uma senha. Não leia, não mostre e nunca peça que a pessoa cole na conversa. Se ela mandar um print do site da Meta, avise antes que o token não pode aparecer nele.

## Descobrir o que fazer
1. Se faltar a `watchlist.txt` ou o `.venv/`, pare e sugira `/achar-perfis`.
2. Rode `conferir`.
   - **Falta o token:** a pessoa ainda precisa fazer as etapas da Meta na Parte 4 do roteiro. Pergunte em qual ela está e ajude, um clique por vez. Os tropeços mais comuns estão no fim desta página.
   - **Token vencido ou recusado:** siga "Renovar o token".
   - **Token certo:** continue.
3. Se a tarefa do Windows ainda não existir (`powershell -Command "Get-ScheduledTask -TaskName 'Kit Outliers - planilha diaria'"`), siga "Primeira vez". Se existir, siga "Uso do dia a dia".

## Primeira vez
1. Rode `diaria`. Leva alguns minutos. Conte quantos perfis foram lidos, quantos outliers apareceram e o que houve com os não lidos, usando a aba "Não lidos".
2. Perfil não lido por conta não profissional, nome trocado ou visualizações escondidas nunca vai funcionar aqui. Mostre esses nomes e pergunte se pode tirar da `watchlist.txt`. Só tire com o OK.
3. Pergunte em que horário a pessoa quer a planilha. Sugira 8h30. Explique que o computador precisa estar ligado e que, se não estiver, a planilha sai quando ele ligar.
4. Peça o OK para agendar e rode `powershell -ExecutionPolicy Bypass -File ferramentas/agendar.ps1 -Hora HH:mm`.
5. Feche com o horário, a pasta `diario`, a data em que o token vence e a sugestão de pôr um lembrete no celular uma semana antes.

## Uso do dia a dia
1. Abra a planilha mais recente da pasta `diario`. Ela já traz os outliers dos últimos 14 dias. Se a de hoje não existir, rode `diaria`.
2. Mostre de três a cinco vídeos que mais combinam com o `meu-nicho.md`, com link, visualizações, vezes o normal e uma frase sobre o motivo. A escolha é da pessoa.
3. Se nenhum combinar, diga isso.

## Quando algo falha
1. Leia o fim de `diario/log.txt` e explique em linguagem simples.
2. Limite de consultas: esperar uma hora. Se acontecer todo dia, a lista está grande demais.
3. A planilha não sai no horário: confira se a tarefa existe e se o kit continua em `C:\kit-outliers`. Se a pasta mudou de lugar, rode o `agendar.ps1` de novo.

## Renovar o token
A pessoa repete a etapa "Gerar o token" da Parte 4 e dá dois cliques em "Guardar token da Meta". O app e as permissões já existem. Depois, rode `conferir` e diga a nova data.

## Tropeços comuns no site da Meta
- **Não aparecem as permissões `instagram_basic` e `pages_show_list`:** o app foi criado com outro caso de uso. Precisa criar um app novo com "Gerenciar mensagens e conteúdo no Instagram".
- **O token vem sem Página:** na janela do Facebook, clicar em "Editar acesso" e marcar a Página e o Instagram. Página dentro de portfólio empresarial só aparece com a permissão `business_management`.
- **Permissões com `instagram_business_` no nome:** são de outro tipo de login e não servem para consultar outros perfis.
- **Aviso de que a configuração com login do Facebook é obsoleta:** funcionava em dezembro de 2026. Se parar, avise a pessoa de que o kit precisa de atualização, sem inventar outro caminho.
- As telas da Meta mudam. Se o que a pessoa vê não bate com o roteiro, peça que descreva a tela e procure o botão equivalente antes de orientar.
