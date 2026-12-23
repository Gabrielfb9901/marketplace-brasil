---
name: mp-horario
description: "Diz ao vendedor quando publicar o anúncio no Facebook Marketplace: o melhor dia e horário para aquele item, a época do ano e o fuso dele, quando estar por perto para as primeiras mensagens e o que fazer se não vender, com lembretes na agenda. Fica mais certeiro quando o negociador já anotou os horários das mensagens dos compradores dele. Use para /mp-horario, \"quando eu publico isso\", \"qual o melhor horário para vender\", \"melhor dia para anunciar no Marketplace\", \"que horas o povo compra\", \"não está vendendo\" ou \"best time to post\"."
argument-hint: "[o item, e o preço se você tiver]"
---

# /mp-horario

Um anúncio novo tem a melhor chance nas primeiras horas, enquanto ainda é novidade. Publicar na
hora em que os compradores estão rolando a tela, e com o vendedor por perto para responder, ajuda
muito. Publicar às 23h de uma terça é começar já lá embaixo da lista.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/when.py" --item "PlayStation 5" --price 3200 --lowest 2800 --ics ps5-lembretes.ics
python3 -I "${CLAUDE_SKILL_DIR}/when.py" --item "Geladeira Brastemp 375L" --free "seg a sex 18h-21h, sáb 9h-13h"
```

Se `${CLAUDE_SKILL_DIR}` não vier preenchido, a pasta é `~/.claude/skills/mp-horario/`. Precisa só
do Python 3. Ele usa o fuso horário deste computador, a não ser que você passe
`--tz America/Sao_Paulo` (ou outro, como `America/Manaus`), e lê sozinho os horários de
compradores anotados em `~/.claude/marketplace-brasil/buyer-times.csv` (`--times` aponta para
outro arquivo). Valores em reais inteiros, sem `R$`.

## Seja sincero sobre o que ele sabe

O Facebook não divulga quando os compradores do Marketplace estão navegando, e não existe estudo
sólido sobre isso. Então o plano parte de três coisas que valem em qualquer lugar, e diz isso:

1. **As pessoas navegam no tempo livre:** à noite, depois do trabalho, nos dias de semana, e de
   manhã no fim de semana.
2. **Elas buscam quando conseguem:** coisa grande (tudo que precisa de frete ou caminhonete) sai
   mais no fim de semana, então publique na quinta ou na sexta à noite, fresquinho para o sábado.
3. **Você precisa estar lá:** as primeiras mensagens chegam logo depois da publicação, e o
   comprador muitas vezes fecha com quem responde primeiro. Só publique quando o vendedor puder
   responder nas próximas duas horas (ou estiver com o negociador no piloto automático).

Ele também pula feriados (menos gente quer buscar coisa), olha a época do item (ventilador e
piscina no verão, de dezembro a março; aquecedor e cobertor antes do inverno, de junho a agosto;
material escolar e escrivaninha em janeiro e fevereiro; brinquedo antes do Dia das Crianças e do
Natal; equipamento de academia em janeiro) e, quando já tem umas 15 mensagens de compradores
anotadas em `~/.claude/marketplace-brasil/buyer-times.csv` (o negociador anota quando os
compradores escreveram, sem nomes), planeja a partir dos compradores do próprio vendedor.

## Antes de rodar

1. Saiba o item, e o preço e o mínimo se o `/mp-preco` já definiu (`market.py items`, na pasta
   do negociador, mostra). Grande ou pequeno sai do item; passe `--kind big` ou `--kind small` se
   ele errar.
2. Pergunte quando o vendedor consegue responder mensagens, se ele ainda não disse, e passe como
   `--free` em palavras simples ("seg a sex 18h-21h, sáb 9h-13h"). Se ele disser "qualquer hora",
   deixe de fora.
3. Se o vendedor tem um plano de redução de preço (`Redução de preço` no seller.md), deixe de fora
   o `--price` e o `--lowest`: o /mp-baixar-preco faz as reduções no plano dele.
4. Grave os lembretes na pasta atual do vendedor com `--ics`, com o nome do item.

## O que entregar

O painel QUANDO ANUNCIAR, como ele sair (ANUNCIE, OUTRA OPÇÃO, PRIMEIRAS HORAS, ÉPOCA, FERIADOS,
SE FICAR PARADO, SEUS COMPRADORES e os lembretes). Depois uma
linha sobre o que mudaria o plano (uma semana de chuva forte para quem vende bicicleta, uma
mudança com data marcada, o começo do mês, quando muita gente recebe o salário). Não ponha os
lembretes na agenda de ninguém: quem abre o arquivo é o vendedor.

## Não está vendendo

Se o vendedor disser que um anúncio está parado, pergunte há quanto tempo está no ar, quantas
mensagens e ofertas teve, e o preço. Depois:
- **Mensagem tem, venda não:** o preço está perto; o problema é o anúncio ou as respostas. Olhe a
  descrição e as últimas conversas (/negociador).
- **Nenhuma mensagem em 3 dias:** o comprador não está clicando. Uma redução (/mp-baixar-preco,
  nunca abaixo do mínimo) ou uma primeira foto e um título melhores (/mp-fotos, /mp-anuncio).
  Depois renove no próximo horário bom.
- **Nada depois de duas semanas no mínimo:** é a foto, o título ou a época, não o preço. Junte
  num kit (/mp-kit) ou anuncie em outros sites também (/mp-outros-sites).

## Quando faz parte do "vende isso"

Use o item e os preços do `/mp-anuncio` e do `/mp-preco`, não pergunte nada que dá para achar ali,
ponha o plano no bloco do anúncio e pule a pergunta do final (o anúncio pergunta uma vez só, no
fim).

## A trava

Nada aqui publica, renova ou muda um anúncio. Ele planeja e cria um arquivo de lembretes que o
vendedor abre. A última linha de toda passada é a pergunta: **usa esse plano, ou quer mudar?**
