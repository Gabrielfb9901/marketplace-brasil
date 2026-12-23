---
name: mp-fotos
description: "O estúdio de fotos: transforma as fotos que o vendedor tirou do item em fotos de produto limpas e profissionais com o Higgsfield (fundo limpo, luz melhor, corte quadrado), mantendo o item real exatamente como é, com riscos e desgaste, para o anúncio nunca enganar ninguém. Confere cada resultado com a foto original e mantém as fotos reais no anúncio também. Usa os créditos de Higgsfield do próprio vendedor, sempre com o custo dito antes; sem Higgsfield, ensina um jeito grátis com ChatGPT ou Gemini. Use para /mp-fotos, \"deixa minhas fotos profissionais\", \"foto de produto\", \"fundo branco\", \"tira o fundo\", \"foto de estúdio\", \"melhora as fotos do anúncio\" ou \"product photos\"."
argument-hint: "[fotos do item, ou uma pasta]"
---

# /mp-fotos

A primeira foto decide se o comprador para de rolar a tela. Fundo limpo e boa luz fazem uma
coisa usada parecer bem cuidada. Mas uma foto que deixa o item melhor do que ele é vira comprador
que não aparece ou comprador bravo. Por isso este estúdio só muda o fundo e a luz. O item fica
exatamente como é.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/studio.py" prep ~/Desktop/ps5-1.HEIC ~/Desktop/ps5-2.jpg --item "PlayStation 5"
python3 -I "${CLAUDE_SKILL_DIR}/studio.py" prompt --look white
python3 -I "${CLAUDE_SKILL_DIR}/studio.py" check --item "PlayStation 5" --flaws "risco na tampa lateral"
python3 -I "${CLAUDE_SKILL_DIR}/studio.py" page --item "PlayStation 5" ~/Desktop/ps5-2.jpg=<foto de estúdio>
```

Se `${CLAUDE_SKILL_DIR}` não vier preenchido, a pasta é `~/.claude/skills/mp-fotos/`. As fotos
de estúdio ficam em `~/.claude/marketplace-brasil/photos/<item>/`. As fotos originais do vendedor
nunca são alteradas nem mudadas de lugar.

## 1. O Higgsfield está conectado?

Procure as ferramentas do Higgsfield (ToolSearch por `generate_image media_upload
models_explore`; o conector pode aparecer com um ID comprido, então confira que o nome é
Higgsfield). Se estiverem lá, siga.

Se não estiverem, configure uma vez e volte:

- **No app do Claude:** abra **Conectores** (fica em **Personalizar**, ou **Plugins** em algumas
  contas), clique em **Adicionar** (ou **+**) e escolha **Conector personalizado**. Dê o nome
  Higgsfield, cole `https://mcp.higgsfield.ai/mcp`, clique em **Conectar** e entre na conta do
  Higgsfield na janela que abrir. Depois abra uma conversa nova e peça as fotos de novo.
- **No Claude Code pelo terminal:** rode
  `claude mcp add --transport http --scope user higgsfield https://mcp.higgsfield.ai/mcp`,
  depois digite `/mcp`, escolha higgsfield e entre na conta.
- **Sem conta no Higgsfield e sem vontade de criar:** use o jeito grátis do fim.

## 2. Preparar as fotos

Pegue as fotos do vendedor (anexadas ou numa pasta) e rode `prep`: ele converte foto HEIC de
iPhone para JPEG e lista o que está pronto. Escolha uma ou duas fotos que valem virar foto de
estúdio: a vista mais nítida do item inteiro. Anote cada defeito que dá para ver nessas fotos
(para a conferência do passo 5, nunca para o prompt). Um defeito que o vendedor contou e que
nenhuma foto mostra vai na descrição do anúncio, não nessa conferência.

## 3. Escolher o modelo, ver o custo, perguntar

1. `models_explore` com action `list` e type `image`. Use o modelo cujo **propósito** é editar
   uma imagem enviada mantendo todo o resto igual (em dezembro de 2026, era o Seedream 5.5,
   `seedream_5_5`). Use `get` nele para ler o papel da referência e os tamanhos.
2. `estimate_image_cost` para o conjunto todo: esse modelo, proporção `1:1`, resolução `2k`,
   `use_case` `product`, `count` com quantas você vai fazer.
3. Pergunte, em uma linha: "Faço 2 fotos de estúdio com o Higgsfield? Custa uns N créditos da
   sua conta do Higgsfield." (Em dezembro de 2026, dava cerca de 1,5 crédito por foto; use sempre
   o número que o `estimate_image_cost` der.) Espere o sim. Se o Higgsfield oferecer uma cota de
   teste grátis, ele pergunta antes; repasse essa pergunta.

## 4. Fazer as fotos

Para cada foto:

1. `media_upload` com o nome do arquivo, mande o arquivo por PUT para o `upload_url` que ele
   devolver (`curl -sS -X PUT -T "<arquivo>" -H "Content-Type: image/jpeg" "<upload_url>"`), e
   depois `media_confirm` com type `image`.
2. Gere com esse modelo: o prompt do `studio.py prompt` (branco por padrão; `gray` para cinza,
   `wood` para coisa pequena em cima de uma mesa, `floor` para móvel), a foto enviada como
   referência em `medias` com o papel de referência do modelo, `aspect_ratio` `1:1`, resolução
   `2k`, `use_case` `product`, `count` 1. Várias fotos: `generate_image_batch`, depois
   `jobs_wait`.
3. Baixe cada resultado na pasta de fotos do item como `studio-1.jpg`, `studio-2.jpg`.

Nunca ponha o nome, a marca ou os defeitos do item no prompt: modelo de imagem acrescenta o que o
prompt cita.

## 5. Conferir uma por uma

Olhe cada foto de estúdio ao lado da original, contra o `studio.py check` com os defeitos que você
anotou: o mesmo item, os mesmos logos e textos, cada marca ainda lá, nada acrescentado, nada
cortado, sem parecer mais novo do que é. **Errou qualquer coisa: não use.** Diga o que estava
errado, fique com a original e ofereça uma nova tentativa (custa de novo, então pergunte).

Depois rode `studio.py page` com cada par original=estúdio e abra a página para o vendedor
(`open "<página>"` no Mac).

## 6. Para o anúncio

A foto de estúdio vai **primeiro**, e depois **todas** as fotos reais do vendedor, inclusive as
de perto dos defeitos. Sugira uma linha para a descrição: "Primeira foto editada só no fundo; as
outras são como foram tiradas." A linha FOTOS do /mp-anuncio diz a ordem.

## Sem Higgsfield (grátis)

Entregue ao vendedor o prompt do `studio.py prompt` e estes passos: abra o ChatGPT (ou o Gemini),
anexe a foto, cole o prompt e baixe o resultado. Depois confira contra a foto real do mesmo jeito
(o mesmo item, cada marca ainda lá) antes de usar.

## A trava

Nenhum crédito é gasto sem o sim do vendedor para o custo. Nada é publicado. Uma foto de estúdio
que muda o item nunca é usada.
