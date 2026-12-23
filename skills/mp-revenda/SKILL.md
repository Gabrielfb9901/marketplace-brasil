---
name: mp-revenda
description: "O caçador de revenda: procura no Facebook Marketplace perto da pessoa (pelo Claude in Chrome) coisas anunciadas bem abaixo do que valem, compara cada uma com o que o mesmo item anuncia e vende no Mercado Livre e na OLX, e ordena pelo lucro estimado depois das taxas, com o link, uma oferta justa e o que conferir antes de comprar. Só lê: nunca manda mensagem para vendedor nem compra nada. Use para /mp-revenda, \"acha coisa pra revender\", \"o que dá pra revender\", \"isso é uma boa revenda?\", \"coisa barata perto de mim\", \"quero ganhar dinheiro revendendo\", \"find me flips\" ou \"is this a good flip\"."
argument-hint: "[o que procurar, o seu orçamento, ou um anúncio para avaliar]"
---

# /mp-revenda

Todo dia alguém perto de você anuncia uma cadeira de R$ 2.000 por R$ 400 porque vai se mudar
amanhã. O truque é ver antes dos outros e ter certeza de que vale mais mesmo. Esta habilidade faz
as duas coisas: procura no Marketplace perto da pessoa, compara cada achado com o que o mesmo item
anuncia e vende em outros sites, e só mostra o que tem lucro estimado depois das taxas.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" flips ~/.claude/marketplace-brasil/runs/found.txt
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" flips ~/.claude/marketplace-brasil/runs/found.txt --where mercadolivre --fee <taxa em %> --extra <custo por unidade> --ship 40
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" flip --item "Cadeira Flexform" --buy 400 --sold 1500 1700 1400 1800
```

Se `${CLAUDE_SKILL_DIR}` não vier preenchido, a ferramenta é
`~/.claude/skills/negociador/market.py`. Valores em reais inteiros, sem `R$` e sem ponto de milhar.

## 1. Pergunte uma vez

O que procurar (algumas coisas que a pessoa conhece, ou "qualquer coisa"), o máximo que ela gasta,
até onde ela vai buscar, e onde ela revenderia: no próprio Marketplace, perto dela (sem taxa, é o
padrão), no Mercado Livre (`--where mercadolivre`) ou vendendo com envio (`--where enviado`, com
o frete em `--ship`).

**No Mercado Livre, a ferramenta exige `--fee`** (sem ele, ela para e explica o motivo). A tarifa
muda com a categoria e o tipo de anúncio, e item barato ainda paga um custo por unidade, então não
chute: na hora, abra o simulador de custos oficial do Mercado Livre no Chrome da pessoa, simule a
venda daquele item pelo preço de revenda, e passe a porcentagem em `--fee` e o custo por unidade
em `--extra`. O frete vai em `--ship`. Diga à pessoa de onde veio cada número.

Boa revenda é coisa que as pessoas buscam pelo nome e que segura o valor: cadeira de escritório
de marca (Flexform, Cavaletti, Herman Miller), ferramenta elétrica (Bosch, Makita, DeWalt),
bicicleta, videogame, câmera e lente, batedeira planetária, aspirador Dyson, LEGO, instrumento
musical.

## 2. Procure perto da pessoa

No Chrome da pessoa (ferramentas `mcp__claude-in-chrome__*`), abra
`https://www.facebook.com/marketplace/search/?query=PALAVRAS` (o Facebook usa a localização dela)
e, se a página deixar, ordene pelos mais recentes. Passe os olhos procurando preço bem abaixo do
esperado. Abra os promissores e leia o anúncio: o modelo exato, a condição, o que vem junto, há
quanto tempo está no ar. Se o Facebook disser que Páginas não podem usar o Marketplace, ela troca
para o perfil pessoal; se pedir login, ela entra.

## 3. Confira quanto vale de verdade

Para cada candidato, ache 4 ou mais preços do mesmo modelo, em condição parecida:

- **Mercado Livre:** `https://lista.mercadolivre.com.br/PALAVRAS-SEPARADAS-POR-HIFEN`, com
  **Usado** marcado em **Condição**. Anúncio do mesmo item que mostra que já vendeu é o melhor
  sinal (conta uma vez, pelo preço anunciado hoje).
- **OLX:** `https://www.olx.com.br/brasil?q=PALAVRAS`, filtrando a região na própria página. Aqui
  é preço pedido, não venda: use como referência e diga isso.

Pule lote, "para retirar peças" e item com defeito. Pule o que passa do orçamento ou fica mais
longe do que ela iria. Escreva uma linha por achado em `~/.claude/marketplace-brasil/runs/found.txt`:
`título | preço pedido | preços de venda | link | nota` (por exemplo
`Cadeira Flexform Uni Pro | 400 | 1500 1700 1400 1800 | https://www.facebook.com/marketplace/item/... | 5 km`).

## 4. Ordene

Rode `flips` (painel ACHADOS PRA REVENDA; para um achado só, `flip` mostra REVENDA, VENDE POR,
LUCRO e VEREDITO). Ele tira preços fora da curva, calcula o lucro estimado depois das taxas e dá um
veredito para cada um (ÓTIMO, BOM, APERTADO ou NÃO VALE), do melhor para o pior, com o máximo a
pagar para ainda valer a pena. Se parar com **PAROU** (por exemplo, `--where mercadolivre` sem
`--fee`), leia o motivo e corrija.
Entregue o painel e, para cada achado com veredito ÓTIMO ou BOM:

- o que conferir pessoalmente: se funciona (ligar na tomada, dar uma volta na bicicleta), se o
  modelo e o tamanho batem, se não falta nada; peça a nota fiscal quando fizer sentido; para
  celular, confira o IMEI (aparece digitando `*#06#`) no Celular Seguro (`celularseguro.mj.gov.br`)
  ou no Celular Legal da Anatel, para ver se não tem restrição por roubo ou perda;
- uma oferta justa: um pouco abaixo do preço pedido (de 10% a 15% a menos é normal no
  Marketplace), nunca acima do máximo a pagar, e uma primeira mensagem curta que a própria pessoa
  pode mandar ("Oi! Ainda está disponível? Consigo buscar hoje.");
- sinais de golpe, se viu algum: preço bom demais em conta nova, foto de catálogo, "só envio",
  pedido de sinal ou Pix antes de ver o item.

## A trava

Ele só lê anúncios e faz a conta. Nunca manda mensagem para vendedor, nunca faz oferta e nunca
compra nada: quem faz isso é a pessoa. O lucro é uma estimativa a partir de preços de outros
anúncios, não uma promessa.
