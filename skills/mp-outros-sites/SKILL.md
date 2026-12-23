---
name: mp-outros-sites
description: "Põe o mesmo anúncio do Facebook Marketplace também na OLX, no Mercado Livre e, se for roupa, calçado ou acessório, no Enjoei: reescreve para cada site, preenche o formulário de cada um no Chrome do próprio vendedor e para antes do último botão. Anota onde cada item está publicado, para tirar do ar em todo lugar quando vender. Use para /mp-outros-sites, \"põe na OLX também\", \"anuncia no Mercado Livre\", \"coloca no Enjoei\", \"anuncia em outros sites\", \"vende em todo lugar\", \"cross-post\" ou \"post it everywhere\"."
argument-hint: "[o item, ou o anúncio dele]"
---

# /mp-outros-sites

Mais gente vendo costuma ajudar a vender. Nem todo comprador olha os mesmos apps: tem quem só
procura na OLX, e o Mercado Livre chega ao país inteiro para o que dá para mandar pelo correio. Um
anúncio, escrito uma vez, vai para todos.

## 1. Comece pelo anúncio

Use o anúncio do item em `~/.claude/marketplace-brasil/listings/` (do /mp-anuncio) e o preço dele
em `~/.claude/marketplace-brasil/items.md` (é o atual, depois de qualquer redução). Ainda não tem
anúncio? Rode o /mp-anuncio primeiro.

## 2. Escreva a versão de cada site

Acrescente cada versão no arquivo do anúncio do item, com o próprio título, para ficar tudo num
lugar só:

- **OLX:** título curto com marca, modelo e o que é ("Bicicleta Caloi Elite aro 29 quadro M"), a
  categoria certa, a condição, a descrição e o CEP da região do vendedor (nunca o endereço). A OLX
  não cobra comissão na venda combinada direto entre as pessoas, e libera um número limitado de
  anúncios grátis por mês, que muda conforme a categoria. Se pedir para pagar (anúncio extra,
  destaque, "turbinar"), não escolha: diga ao vendedor.
- **Mercado Livre:** título com o que o comprador digita (marca, modelo, o que é, um detalhe:
  "Playstation 5 Com 2 Controles Usado"), dentro do limite de caracteres que o formulário mostrar;
  a condição **Usado**; as características que ele pede (marca, modelo, cor, voltagem). O Mercado
  Livre cobra uma tarifa quando vende, que muda com a categoria e o tipo de anúncio (e item barato
  ainda paga um custo por unidade), além do frete. Não chute: o próprio formulário (ou o simulador
  de custos oficial do Mercado Livre) mostra quanto fica para o vendedor. Se o valor líquido ficar
  abaixo do preço do Marketplace, sugira subir o preço no Mercado Livre o suficiente para cobrir a
  tarifa e o frete, e diga isso. Veja no formulário as opções de envio que ele permite para aquele
  item; coisa grande e pesada costuma não compensar.
- **Enjoei (só roupa, calçado e acessório):** título simples com marca, peça, tamanho e cor
  ("Tênis Nike Air Max 90 branco tamanho 40"), o tamanho, a condição e as medidas da peça quando
  fizer sentido. O Enjoei cobra uma comissão por venda e mostra quanto antes de publicar: passe
  esse valor ao vendedor. Para o resto (eletrônico, móvel, eletrodoméstico), pule o Enjoei.

Os fatos ficam iguais em todo lugar: a mesma condição, os mesmos defeitos, as mesmas fotos
(começando pela mesma primeira foto). Nunca ponha telefone, e-mail ou endereço no texto do
anúncio.

## 3. Preencha os formulários

Com o Chrome do próprio vendedor (ferramentas `mcp__claude-in-chrome__*`), abra cada site já com
a conta dele: `https://www.olx.com.br` (botão **Anunciar**), `https://www.mercadolivre.com.br`
(botão **Vender**) e, se for o caso, `https://www.enjoei.com.br` (opção de vender). Se algum site
pedir login, código ou um "não sou robô", quem faz é o vendedor. Nunca digite senha. Preencha
título, preço, categoria, condição, descrição e fotos (envie os arquivos de foto do vendedor com a
ferramenta de upload de arquivo do navegador).

**Pare antes do último botão** (Publicar, Anunciar, Finalizar) e mostre ao vendedor um resumo de
uma linha por site, com tudo que custa dinheiro (tarifa do Mercado Livre, comissão do Enjoei,
qualquer destaque pago: nunca escolha opção paga). Ele aperta, ou diz "pode publicar" e você
aperta. Depois atualize a linha do arquivo do anúncio para `Publicado em: Facebook, OLX, Mercado
Livre`, para o /mp-vendas lembrar de tirar do ar em todo lugar quando vender.

Sem Chrome? Entregue cada versão num bloco separado para colar, com os passos de cada site.

## Mensagens dos outros sites

Quem responde os compradores da OLX, do Mercado Livre e do Enjoei é o próprio vendedor (o
negociador trabalha na caixa do Facebook). Os mesmos golpes aparecem lá: desconfie de link de
pagamento ou de "garantia" mandado por comprador, de comprovante de Pix antes do dinheiro cair e
de pedido de código por SMS. Pix só conta depois de aparecer no app do banco.

## A trava

Nada vai ao ar sem o sim do vendedor para aquele site. A última linha é a pergunta: **publica
esses, ou quer mudar?**
