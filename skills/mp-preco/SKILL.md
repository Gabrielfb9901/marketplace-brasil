---
name: mp-preco
description: "O conferidor de preço: descobre por quanto aquele item exato está vendendo de verdade (anúncios do Mercado Livre que já venderam) e por quanto a mesma coisa está anunciada perto da pessoa no Facebook Marketplace, na OLX e no Mercado Livre, no Chrome dela (Claude in Chrome). Depois define o preço do anúncio e um mínimo secreto, para ela não vender barato demais. O negociador segura esse preço. Use para /mp-preco, \"quanto vale isso\", \"quanto eu cobro\", \"por quanto eu vendo\", \"confere o preço\", \"estou cobrando pouco?\", \"what's this worth\" ou \"price check\"."
argument-hint: "[o item, o mais exato possível: marca, modelo, condição]"
---

# /mp-preco

Preço pedido não quer dizer muita coisa: qualquer um anuncia qualquer coisa por qualquer valor.
O que vale é por quanto a mesma coisa vende de verdade. No Brasil não existe uma lista pública
de "vendidos" como lá fora, então esta habilidade junta o que dá para confiar: anúncios do Mercado
Livre que já venderam, e os preços anunciados perto da pessoa. Ela separa uma coisa da outra e
diz quando achou pouco.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/comps.py" --item "PlayStation 5" --sold 2900 3000 3100 3200 --asking 2800 3300 3500 --sources "Mercado Livre, Marketplace, OLX"
python3 -I "${CLAUDE_SKILL_DIR}/comps.py" vendas.txt --item "PlayStation 5"
```

Se `${CLAUDE_SKILL_DIR}` não vier preenchido, a pasta é `~/.claude/skills/mp-preco/`. Precisa só
do Python 3. Passe os valores em reais inteiros, sem `R$` e sem ponto de milhar (`3200`, não
`3.200`). Um arquivo de vendas tem uma venda por linha, o preço primeiro:
`3000 | 2026-12-03 | Mercado Livre | usado, com 2 controles`. Uma linha com a palavra
`anunciado` é preço pedido, não venda: `3300 | OLX | anunciado`.

## 1. Acertar o item exato

Marca, modelo, versão, tamanho ou memória, cor se fizer diferença, condição, o que vem junto. Se
o modelo não for conhecido, pergunte, ou leia nas fotos (o `/mp-anuncio` pode já ter isso em
`~/.claude/marketplace-brasil/listings/`). A versão é o preço: um PS5 com leitor de disco e um PS5
Digital são valores diferentes, e um iPhone de 128 GB não vale o mesmo que o de 256 GB.

## 2. O que já vendeu (Mercado Livre)

Use o Chrome da própria pessoa (ferramentas com nome `mcp__claude-in-chrome__*`; carregue com
ToolSearch). Abra uma aba nova para cada busca e feche as suas abas no fim.

1. **Mercado Livre:** `https://lista.mercadolivre.com.br/PALAVRAS-SEPARADAS-POR-HIFEN` (por
   exemplo `https://lista.mercadolivre.com.br/playstation-5-usado`). Na coluna de filtros, em
   **Condição**, marque **Usado** (ou a condição do item da pessoa). Abra os anúncios que são o
   mesmo item: no topo do anúncio, perto da condição, aparece quantas unidades já vendeu, quando
   vendeu alguma.
2. **Conta como venda** só o anúncio do **mesmo item, na mesma condição**, que mostra que já
   vendeu. Ele conta **uma vez**, pelo preço que está anunciado hoje (é uma aproximação: a venda
   pode ter saído por outro valor). Anúncio de item novo não serve de venda para item usado.
3. Se o Mercado Livre pedir para a pessoa entrar na conta ou provar que não é robô, nunca entre
   por ela, nunca digite senha e nunca resolva a verificação. Peça para ela fazer isso naquela aba
   e continue depois.

Mire em 8 ou mais vendas. Quase sempre vai achar menos, e tudo bem: o resultado diz quantas achou.

## 3. Quanto está anunciado perto dela

Estes são **preços pedidos, não preços de venda**. Eles mostram o que os compradores perto da
pessoa conseguem em vez do item dela.

- **Facebook Marketplace:** `https://www.facebook.com/marketplace/search/?query=PALAVRAS` (o
  Facebook usa a localização da pessoa). Se ele disser que Páginas não podem usar o Marketplace, a
  pessoa troca para o perfil pessoal (a foto dela no canto de cima, à direita). Se pedir login, ela
  entra.
- **OLX:** `https://www.olx.com.br/brasil?q=PALAVRAS`, e depois escolha a região da pessoa no
  filtro de localização da própria página (o estado e a cidade ou região dela).
- **Mercado Livre:** os anúncios de usados da busca do passo 2 que ainda não venderam nada.

**Sem Chrome?** Peça para a pessoa abrir o app do Mercado Livre, buscar o item, filtrar por Usado
e mandar prints dos anúncios que mostram vendas. Ou use a busca na web, e chame de estimativa todo
número que você não conseguir ligar a um anúncio de verdade.

## 4. Ficar só com o que é igual

Mesmo modelo e versão, condição parecida, uma unidade (não lote, a não ser que o dela seja),
funcionando (não "para retirada de peças" nem "com defeito"). Anote o que muda o valor para mais
ou para menos (caixa e nota fiscal, garantia, edição especial, dano). Escreva cada venda que ficou
numa linha, o preço primeiro, com a data e onde vendeu. Diga quantos anúncios você deixou de fora
e por quê.

## 5. Fazer a conta

Passe as vendas com `--sold` (ou num arquivo), os preços pedidos perto dela com `--asking`, e de
onde vieram os preços com `--sources`. Cada venda de verdade pesa mais que um anúncio. A ferramenta
tira os preços muito fora da curva e imprime o painel **CONFERIR PREÇO**:

- **Fontes:** quantas vendas e quantos anúncios entraram, e de onde.
- **Base:** se o preço saiu de vendas de verdade ou só de preço anunciado.
- **Anunciado** e **Vendeu por:** o preço do meio de cada um, e a faixa do meio.
- **PREÇO DE ANÚNCIO:** um pouco acima do meio, arredondado num valor que as pessoas gostam, para
  sobrar espaço para negociar.
- **MÍNIMO PRIVADO:** o menor que a pessoa deve aceitar. Abaixo disso, ela está vendendo barato
  demais. É segredo: nunca entra no anúncio nem numa mensagem, e o negociador nunca vai abaixo dele.
- **Confiança:** ALTA, MÉDIA ou BAIXA, conforme quantos preços entraram e se tem venda de verdade.
- **Obs.:** avisos, como um anúncio perto dela mais barato que o mínimo (aí ela diz para deixar o
  outro vender primeiro, em vez de correr atrás dele).

**Não achou nenhuma venda?** Normal no Brasil. Não invente: rode só com `--asking`. O painel diz
que a base é só preço anunciado e marca a confiança como BAIXA; repita isso para a pessoa com
todas as letras. Se a ferramenta parar com **PAROU**, leia o motivo que ela dá e corrija.

## Entregar

O painel CONFERIR PREÇO como ele sair, e depois os 3 a 5 anúncios mais parecidos com o dela, cada
um com o link e dizendo se é venda ou só preço pedido, para ela conferir. Salve os preços para o
negociador:

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" item "PlayStation 5" --list <PREÇO DE ANÚNCIO> --lowest <MÍNIMO PRIVADO>
```

A pessoa pode mudar o mínimo quando quiser; o mesmo número do preço quer dizer preço fixo.

## Quando faz parte do "vende isso"

Use o item que o `/mp-anuncio` tirou das fotos, não pergunte nada que dá para achar ali, ponha o
preço no anúncio e pule a pergunta do final (o anúncio pergunta uma vez só, no fim).

## Se faltar o Python

Se `python3` não for encontrado, ou o Mac oferecer instalar as ferramentas de desenvolvedor, peça
para a pessoa clicar em **Instalar**, esperar e rodar de novo. Ou calcule o preço típico (a venda
do meio) na mão e diga que fez assim.

## A trava

Nada aqui publica nem manda mensagem para ninguém. Ele lê anúncios públicos e faz a conta. Toda
passada termina com o painel de preço, e a última linha é a pergunta: **usa esse preço, ou quer
mudar?**
