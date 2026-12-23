---
name: mp-baixar-preco
description: "Mantém andando os anúncios do Facebook Marketplace que não estão vendendo: baixa o preço num plano que o vendedor define uma vez (como 10% a cada 7 dias, nunca abaixo do mínimo), renova anúncio parado e diz o que mudar quando o problema não é o preço. Faz as mudanças no Marketplace do vendedor pelo Claude in Chrome. Use para /mp-baixar-preco, \"não está vendendo\", \"baixa meus preços\", \"renova meus anúncios\", \"dá uma atualizada nos anúncios\", \"plano de redução de preço\", \"it's not selling\" ou \"drop my prices\"."
argument-hint: "[nada para todos os anúncios, ou um item]"
---

# /mp-baixar-preco

Anúncio parado vai ficando para trás, e quem salvou o anúncio está esperando o preço baixar.
Reduções pequenas e regulares costumam funcionar melhor que um corte grande no desespero, e nunca
vão abaixo do que o vendedor decidiu que é o mínimo que ele aceita.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" relist                      # o que vence hoje
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" relist --done "Bicicleta Caloi Elite aro 29"  # depois de mudar
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" rule "Redução de preço" "10% a cada 7 dias, nunca abaixo do mínimo"
```

Se `${CLAUDE_SKILL_DIR}` não vier preenchido, a ferramenta é
`~/.claude/skills/negociador/market.py`. Ela lê os itens, os preços, os mínimos e as datas de
publicação em `~/.claude/marketplace-brasil/items.md`.

## O plano (uma vez)

Pergunte como ele quer baixar os preços e salve com `rule "Redução de preço"`. Sugira o padrão:
**10% a cada 7 dias, nunca abaixo do mínimo.** Outros jeitos também servem: "R$ 50 por semana",
"15% a cada 10 dias", ou "não" (aí esta habilidade só renova e sugere mudanças). Cada item
publicado precisa da data de publicação: `market.py item "Bicicleta Caloi Elite aro 29" --listed 2026-12-03`.

## Cada passada

1. O painel BAIXAR PREÇO do `relist` diz, para cada item publicado: em quantos dias vem a próxima
   redução, **VENCEU** (com o preço novo), **no seu mínimo** (só renovar), ou **prometido** a um
   comprador (sem redução enquanto alguém está com ele, até esse negócio fechar ou cair). Uma redução por passada: a próxima
   vem um período inteiro depois.
2. Para cada item que VENCEU, com o piloto automático ligado (seller.md) ou depois do sim do
   vendedor para a lista, faça a mudança no Chrome (ferramentas `mcp__claude-in-chrome__*`):
   - Abra `https://www.facebook.com/marketplace/you/selling`, abra o anúncio, clique em
     **Editar**, troque o preço pelo novo e clique em **Atualizar** (ou **Salvar**). Mude o preço
     no mesmo anúncio: nunca apague e publique de novo, porque quem salvou o anúncio é avisado da
     redução de preço.
   - Se o Facebook mostrar **Renovar** (ou **Publicar novamente**) no anúncio, clique.
   - Confira que o anúncio mostra o preço novo, e depois rode `relist --done "<item>"`. Isso salva
     o preço novo e muda também a linha PREÇO do arquivo do anúncio.
3. **Já no mínimo** e ainda parado: não reduza. Diga o que tentar, nesta ordem: uma primeira foto
   melhor (/mp-fotos), um título com as palavras que o comprador busca (/mp-anuncio), juntar num
   kit com coisas parecidas (/mp-kit), ou anunciar em outros sites também (/mp-outros-sites).
4. Entregue o painel do `relist` depois das mudanças, mais uma linha sobre o que você não
   conseguiu mudar.

As páginas do Marketplace mudam. Se um botão não estiver onde está escrito aqui, procure na
página, e se não achar, diga o preço novo ao vendedor e deixe que ele mude. Sem Chrome? Entregue
os preços novos numa lista curta com os passos (o anúncio > **Editar** > **Preço** >
**Atualizar**), e rode `relist --done` para cada um que ele mudou.

**Para deixar rodando:** `/loop 1d /mp-baixar-preco` confere uma vez por dia enquanto o
computador estiver ligado.

## Nunca

Nunca abaixo do mínimo. Nunca apague um anúncio, marque como vendido ou mude qualquer coisa além
do preço. Nunca mude um anúncio que está reservado para um comprador (`market.py deals` mostra
quais são).

## A trava

Com o piloto automático desligado, ele mostra as reduções que venceram e não muda nada até o
vendedor dizer sim. Com ele ligado, só faz as reduções que o plano manda, e avisa cada uma.
