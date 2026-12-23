---
name: mp-casa
description: "O scanner da casa: com fotos de um cômodo, armário, garagem ou quartinho, lista tudo que vale vender no Facebook Marketplace e quanto cada coisa vale mais ou menos, o que juntar num kit, o que doar e o que o Marketplace não permite, com as três para anunciar primeiro. Use para /mp-casa, \"o que eu posso vender\", \"o que vale vender aqui em casa\", \"olha minha garagem\", \"quero desapegar\", \"quanto vale essa tralha\", \"what can I sell\" ou fotos de um cômodo."
argument-hint: "[fotos de um cômodo, armário ou garagem]"
---

# /mp-casa

Quase toda casa tem algumas centenas de reais parados na garagem e no fundo do armário. As pessoas
não vendem porque não sabem o que vale o trabalho. Esta habilidade olha as fotos, nomeia tudo que
dá para vender e separa em vender, fazer kit, doar e não pode.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" worth ~/.claude/marketplace-brasil/runs/scan.txt --room "Garagem"
```

Se `${CLAUDE_SKILL_DIR}` não vier preenchido, a ferramenta é
`~/.claude/skills/negociador/market.py`.

## 1. Pegar as fotos

Anexadas na conversa ou numa pasta (leia todas as imagens). Fotos abertas de cada cômodo, mais
armários e prateleiras abertos. Foto de iPhone em `.HEIC` que não abre: no Mac, converta antes com
`sips -s format jpeg foto.HEIC --out foto.jpg`.

## 2. Olhar cada foto

Liste cada coisa que pode vender. Leia marca e modelo nas etiquetas e logos quando der; quando
não der, diga com o que parece ("parece um aspirador vertical da Electrolux"). Anote a condição
que dá para ver, e se é **pequeno** (cabe no carro), **médio** ou **grande** (precisa de
caminhonete, frete ou duas pessoas).

## 3. Valor aproximado

Dê a cada coisa uma faixa de preço de usado, em reais, a partir do que você sabe da marca, do
tipo de coisa e da condição. São valores aproximados, e o resultado diz isso: o número de verdade
sai do /mp-preco quando o vendedor for anunciar. Deixe o preço em branco se você não souber mesmo.

Escreva uma linha por coisa em `~/.claude/marketplace-brasil/runs/scan.txt`:
`nome | mínimo | máximo | tamanho | nota`, com os valores em reais inteiros e o tamanho escrito
com um destes códigos: `small` (pequeno), `medium` (médio) ou `big` (grande). Por exemplo:
`Esteira Movement | 900 | 1500 | big |`. Ponha `safety` na nota de tudo que tem recall ou prazo
de validade para conferir (cadeirinha de carro, bebê-conforto, berço, capacete), e `unsure`
quando você não souber o que é: esses vão para CONFERIR. As outras notas são só anotações.

## 4. Separar

Rode `worth`. O painel LEVANTAMENTO DA CASA separa tudo em:

- **VENDER:** vale anunciar sozinho (coisa grande precisa valer um pouco mais, porque dá mais
  trabalho para levar).
- **KIT:** coisas pequenas que valem mais juntas (/mp-kit).
- **DOAR:** coisas grandes que valem pouco demais para o trabalho de vender, e miudezas.
- **CONFERIR:** valores que você não sabe, e o que precisa de checagem de segurança antes.

## Não pode vender

O Marketplace não permite algumas coisas, seja qual for a condição: animais, armas, munição e
réplicas, bebida alcoólica, cigarro e vape (a venda de cigarro eletrônico também é proibida no
Brasil), remédios e produtos de saúde, suplementos, produtos com recall, vale-presente e cartão-
presente, e assinaturas digitais. Cadeirinha de carro e bebê-conforto vencidos, ou que já
passaram por batida, não devem ser vendidos. Aponte isso com gentileza e deixe fora dos totais.

## Entregar

O painel LEVANTAMENTO DA CASA como ele sair, e depois o próximo passo: "As três para anunciar primeiro:
..." com um motivo em uma linha para cada uma, e uma oferta para começar: "Quer que eu escreva os
anúncios dessas três?" (/mp-anuncio, depois /mp-preco para os preços de verdade.)

## A trava

Nada é publicado nem anunciado. É uma lista do que vale vender; quem decide o que vai é o vendedor.
