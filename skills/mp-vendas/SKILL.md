---
name: mp-vendas
description: "O controle de vendas: anota tudo que o vendedor vende no Facebook Marketplace (e na OLX, no Mercado Livre ou no Enjoei) e mostra quanto ele fez, mês a mês, quão perto chegou dos preços que pediu, quanto tempo as coisas levam para vender e o lucro de revenda. Lembra de tirar o item do ar nos outros sites quando vende. Use para /mp-vendas, \"vendi\", \"anota uma venda\", \"quanto eu já ganhei\", \"o que eu vendi esse mês\", \"minhas vendas\", \"lucro da revenda\", \"I sold it\" ou \"how much have I made\"."
argument-hint: "[\"vendi a bicicleta por 1300\", ou nada para os totais]"
---

# /mp-vendas

Vender as próprias coisas soma mais rápido do que parece, e ver o total anima a continuar. Esta
habilidade mantém um arquivo simples com cada venda e transforma em números que importam.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" sold --item "Bicicleta Caloi Elite aro 29" --price 1300 --buyer "Thiago Ribeiro"
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" sold --item "Cadeira Flexform" --price 1500 --paid 400 --where "Mercado Livre"
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" sales                 # desde o começo
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" sales --month 2026-12
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" sales --year 2026
```

Se `${CLAUDE_SKILL_DIR}` não vier preenchido, a ferramenta é
`~/.claude/skills/negociador/market.py`. As vendas ficam em
`~/.claude/marketplace-brasil/sales.csv`, que abre no Excel, no Numbers ou no Planilhas Google.
Valores em reais inteiros, sem `R$`.

## Anotar uma venda

- Pegue o que o vendedor disser ("vendi a bicicleta pro Thiago por 1.300 no Pix") e rode `sold`
  com o item, o preço e o comprador, se ele disse. `--where` se não foi no Marketplace, `--paid`
  se ele comprou para revender, `--date` se não foi hoje.
- O `sold` marca o item como vendido no `items.md`, fecha o negócio no registro do negociador e
  diz em que outros sites ele está anunciado (pela linha "Publicado em" do anúncio), para o
  vendedor tirar do ar lá.
- Lembre o vendedor de marcar como vendido no Facebook (o anúncio > **Marcar como vendido**). Não
  faça por ele.
- Depois de uma retirada marcada pelo negociador, pergunte "Vendeu?" na próxima vez que rodar, e
  anote.

## Os números

Entregue o painel VENDAS do `sales` como ele sair: o total, quantas vendas, a média de quanto do preço
pedido ele conseguiu, a média de dias para vender e a mais rápida, a maior venda, o lucro de
revenda e os totais mês a mês. Depois uma linha que ajude de verdade, tirada dos números: que tipo
de item vendeu mais rápido, ou qual continua parado no mínimo.

## Sem inventar

Só anote vendas que o vendedor contar, ou que você viu marcadas como vendidas. Nunca chute preço.
Isto é um registro, não orientação de imposto: se ele vende muito, pode mostrar este arquivo para
quem cuida do imposto de renda dele.

## A trava

Ele só escreve nos arquivos do próprio vendedor. Nada é publicado, enviado ou marcado em nenhum
site.
