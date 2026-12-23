# Marketplace Brasil

**O Claude vende suas coisas no Marketplace por você.** São 13 habilidades grátis para o Claude,
cada uma fazendo um trabalho diferente:

- **O redator de anúncio:** o anúncio inteiro a partir das suas fotos: o título que o comprador
  busca, a condição e uma descrição honesta.
- **O conferidor de preço:** por quanto aquele item está vendendo no Mercado Livre e por quanto
  está anunciado perto de você no Marketplace e na OLX, para você não vender barato demais.
- **O estúdio de fotos:** transforma as suas fotos em foto de produto profissional, com o item
  exatamente como ele é.
- **"Ainda está disponível?":** responde cada uma, com o seu preço e os seus horários de retirada.
- **O scanner da casa:** fotos de um cômodo, e ele diz o que vale vender e por quanto.
- **O negociador:** entra nas suas mensagens do Marketplace e negocia com cada comprador por você.
  Faz contraproposta para oferta baixa, segura o seu preço e marca a retirada com quem oferecer
  mais. Nunca vai abaixo do mínimo que você definiu, e não responde golpe.

E mais: marcar retirada, melhor horário para publicar, baixar o preço de anúncio parado, anunciar
também na OLX, no Mercado Livre e no Enjoei, montar kits, achar coisa para revender e controlar
as suas vendas.

Grátis, licença MIT. Sem cadastro, sem chave de API. **Ele nunca publica um anúncio por você, e o
negociador só responde dentro das regras que você definir.** O estúdio de fotos usa os seus
créditos do Higgsfield e pergunta antes de gastar.

## Instalar em 30 segundos

1. Abra o **app do Claude no computador** e clique em **Code**. Embaixo da caixa de mensagem,
   deixe **Local** marcado e escolha uma pasta.
2. Cole este link e escreva **instala essa habilidade**:

```
https://github.com/Gabrielfb9901/marketplace-brasil
instala essa habilidade
```

3. Abra uma conversa nova no Code, arraste umas fotos de algo que você quer vender e escreva
   `vende isso`.

Você precisa de um plano pago do Claude (Pro ou acima), porque a aba Code não existe no plano
grátis. Tem que ser no **Code**: colar o link numa conversa normal não instala nada.

### O que o "instala essa habilidade" faz

Ele coloca as 13 pastas de habilidade em `~/.claude/skills/`, onde o Claude Code encontra as suas
habilidades em toda conversa. No Mac, no Linux ou no Windows com Git Bash, é um comando só, e não
precisa de Git:

```bash
mkdir -p ~/.claude/skills && cd ~/.claude/skills && curl -fsSL https://github.com/Gabrielfb9901/marketplace-brasil/archive/refs/heads/main.tar.gz | tar -xz && cp -R marketplace-brasil-main/skills/mp-* marketplace-brasil-main/skills/negociador . && rm -rf marketplace-brasil-main && ls -d mp-* negociador
```

Ele baixa este repositório, copia as 13 pastas, apaga o download e lista o que foi instalado: as
doze habilidades `mp-` e o `negociador`. Para conferir se as ferramentas funcionam:

```bash
python3 -I ~/.claude/skills/negociador/market.py status
```

Se aparecer o painel CONFIGURAÇÃO DO MARKETPLACE, funcionou. Numa instalação nova, a última linha
diz que o negociador ainda não está pronto: é normal, porque falta a configuração, que ele pergunta
na primeira vez. Depois de configurado, ela diz "NEGOCIADOR pronto".

**Claude, se você está instalando para alguém:** rode esses dois comandos, e depois diga para a
pessoa abrir uma conversa nova no Code (ou digitar `/reload-skills` nesta) e falar `vende isso`
com algumas fotos.

Depois de instalar:

- **Habilidade nova aparece em conversa nova do Code.** Se digitar `/mp-` não mostrar nada, abra
  uma conversa nova ou digite `/reload-skills`.
- **O Python 3 roda as ferramentas.** Confira com `python3 --version`. No Mac, se não tiver, aparece
  uma janela da Apple oferecendo instalar de graça. Clique em Instalar, espere e tente de novo.
- **O negociador precisa do Claude in Chrome** (próxima seção), e o `/mp-preco`, o
  `/mp-baixar-preco`, o `/mp-outros-sites` e o `/mp-revenda` também.
- **Para atualizar,** rode o mesmo comando de novo. Os seus arquivos em `~/.claude/marketplace-brasil/`
  ficam como estão.
- **Para remover tudo,** rode
  `rm -rf ~/.claude/skills/{negociador,mp-anuncio,mp-preco,mp-fotos,mp-disponivel,mp-casa,mp-retirada,mp-horario,mp-baixar-preco,mp-outros-sites,mp-kit,mp-revenda,mp-vendas} ~/.claude/marketplace-brasil`
  (a última pasta guarda as suas regras, preços, anúncios e vendas: tire ela do comando se quiser
  guardar).

### Outros jeitos de instalar

- **Como plugin,** dentro do Claude Code: `/plugin marketplace add Gabrielfb9901/marketplace-brasil`,
  depois `/plugin install marketplace-brasil@marketplace-brasil`. Os comandos de plugin ganham um
  prefixo: `/marketplace-brasil:negociador`.
- **Só para um projeto:** copie as pastas de `skills/` para dentro do `.claude/skills/` daquele
  projeto.
- **Sem Claude Code?** Cole qualquer `SKILL.md` no começo de uma conversa e ele funciona como um
  modo. Você perde as ferramentas e a caixa de mensagens pelo Chrome, que é quase todo o sentido do
  negociador.

## Conectar o Chrome

O negociador trabalha do jeito que você trabalharia: no seu próprio Chrome, onde você já está
logado no Facebook. Ele usa a extensão grátis [Claude in Chrome](https://support.claude.com/en/articles/12012173),
que vem nos planos pagos do Claude.

1. No Chrome, instale o **Claude in Chrome** pela Chrome Web Store e entre com a mesma conta do
   Claude.
2. No app do Claude, abra os **Conectores** (ficam em **Personalizar**, ou **Plugins** em algumas
   contas) e ligue o **Claude in Chrome**.
3. Entre no Facebook nesse Chrome você mesmo, com o seu **perfil pessoal**.

Depois abra uma conversa nova no Code e fale:

> Entra nas minhas mensagens do Marketplace, negocia com cada comprador pelo maior preço possível e
> marca a retirada com quem oferecer mais.

Na primeira vez, ele pergunta algumas coisas, uma vez só: o mínimo que você aceita em cada item
(é segredo: nunca entra num anúncio nem numa mensagem), onde a retirada acontece, quando você está
livre e como você recebe (o padrão é Pix ou dinheiro). Depois ele lê cada conversa, decide a
jogada certa para cada comprador, escreve cada resposta no seu jeito, confere com as suas regras e
envia.

Se o Claude abrir o navegador próprio dele em vez do seu Chrome, o Facebook não vai estar logado:
fale "usa o meu Chrome", ou escolha o Chrome como navegador preferido nas Configurações do app. No
Claude Code pelo terminal, comece com `claude --chrome`. Se o Facebook disser que Páginas não podem
usar o Marketplace, você está navegando como uma Página: clique na sua foto no canto de cima, à
direita, e troque para o seu perfil.

## Conectar o Higgsfield (para o estúdio de fotos)

O estúdio de fotos faz as fotos de produto com o [Higgsfield](https://higgsfield.ai). Se o
Higgsfield já está conectado ao seu Claude, não precisa fazer nada. Se não, a habilidade te guia
na primeira vez:

1. No app do Claude, abra os **Conectores** (em **Personalizar**, ou **Plugins** em algumas contas).
2. Clique em **Adicionar**, escolha **Conector personalizado**, dê o nome Higgsfield e cole
   `https://mcp.higgsfield.ai/mcp`.
3. Clique em **Conectar**, entre na sua conta do Higgsfield e abra uma conversa nova.

**Ele usa os seus créditos do Higgsfield:** cerca de 1,5 crédito por foto (dezembro de 2026). Ele
diz o custo e pergunta antes de fazer qualquer foto. Não tem Higgsfield? Ele te passa um jeito
grátis de fazer com o ChatGPT ou o Gemini.

## Fala isso

| Fala isso | O que você recebe |
| --- | --- |
| Arraste fotos e escreva `vende isso` | O anúncio inteiro, o preço conferido, uma foto de estúdio se você quiser, e quando publicar |
| *Entra nas minhas mensagens do Marketplace, negocia com cada comprador pelo maior preço possível e marca a retirada com quem oferecer mais* | O negociador: cada comprador respondido, contraproposta para oferta baixa, retirada marcada com a melhor oferta e um relatório do que ele fez |
| `/mp-casa` + fotos de um cômodo ou armário | Tudo que vale vender, mais ou menos quanto vale, o que juntar num kit e as três coisas para anunciar primeiro |
| *Quanto vale isso?* + o item | O que já vendeu no Mercado Livre, os preços anunciados perto de você, um preço de anúncio e o seu mínimo secreto |
| *Responde todo mundo que perguntou se ainda está disponível* | Cada "ainda está disponível?" respondido, com preço, horários e local |
| `/mp-fotos` + suas fotos | Fotos de produto limpas, conferidas com as suas fotos reais |
| *Acha coisa pra revender perto de mim até R$ 1.000* | Coisas anunciadas barato perto de você, ordenadas pelo lucro estimado depois das taxas |
| *Quanto eu já ganhei?* | Cada venda, os seus totais e quão perto você chegou dos preços que pediu |

Quer ver antes? [Um exemplo do negociador](examples/exemplo-negociador.md), com compradores
inventados.

## As 13 habilidades

| Comando | O que faz |
| --- | --- |
| `/mp-anuncio` | **Redator de anúncio.** O anúncio inteiro a partir das suas fotos: o título que o comprador busca, categoria, condição, uma descrição honesta e a ordem das fotos. "Vende isso" também confere o preço e o horário, e oferece uma foto de estúdio. |
| `/mp-preco` | **Conferidor de preço.** O que aquele item já vendeu no Mercado Livre e por quanto está anunciado perto de você no Marketplace, na OLX e no Mercado Livre, lido no seu Chrome. Separa venda de preço pedido, diz quantos anúncios achou, e dá um preço de anúncio e um mínimo secreto. |
| `/mp-fotos` | **Estúdio de fotos.** Foto de produto profissional a partir das suas fotos, com o Higgsfield: fundo limpo, luz melhor, corte quadrado. O item fica exatamente como é, com riscos e tudo, e as suas fotos reais continuam no anúncio. |
| `/mp-disponivel` | **"Ainda está disponível?"** Responde cada uma com o seu preço, os seus horários de retirada e o local. |
| `/negociador` | **O negociador.** Lê a caixa de mensagens do Marketplace, faz contraproposta para oferta baixa, segura o seu preço e marca a retirada com quem oferecer mais, sem te perguntar toda hora. Nunca vai abaixo do seu mínimo e não responde golpe. |
| `/mp-casa` | **Scanner da casa.** Fotos de um cômodo, armário ou garagem, e o que vale vender e por quanto. |
| `/mp-retirada` | **Marcar retirada.** Um horário e um lugar público com o comprador, na sua agenda. |
| `/mp-horario` | **Melhor horário para publicar.** Quando publicar para mais compradores verem, com lembretes na agenda. |
| `/mp-baixar-preco` | **Baixar preço.** Reduz o preço no plano que você definir (como 10% por semana, nunca abaixo do mínimo) e renova anúncio parado. |
| `/mp-outros-sites` | **Outros sites.** O mesmo anúncio na OLX, no Mercado Livre e no Enjoei (roupa, calçado e acessório), preenchido para você, parando antes do último botão. |
| `/mp-kit` | **Montar kits.** Junta coisas pequenas em kits, com um preço que nunca fica abaixo dos seus mínimos. |
| `/mp-revenda` | **Achar revenda.** Coisas anunciadas perto de você bem abaixo do que valem, ordenadas pelo lucro estimado depois das taxas. Só lê: nunca manda mensagem nem compra. |
| `/mp-vendas` | **Controle de vendas.** Tudo que você vendeu e quanto fez, mês a mês, com o lucro de revenda. |

## Como o negociador funciona

Você define as regras uma vez. Ele segue toda vez:

- **O seu mínimo é o piso.** Ele nunca oferece nem aceita menos, e nenhum comprador vê esse número.
- **Ele faz contraproposta aos poucos.** Uma oferta baixa recebe uma contraproposta perto do seu
  preço, depois um degrau menor, depois a última oferta, depois um educado "se mudar de ideia, está
  aqui".
- **Quem oferece mais fica com a retirada.** Os outros vão para uma lista de reserva. Se a retirada
  não acontecer, ele te pergunta antes de chamar o próximo.
- **A retirada acontece onde e quando você disse.** No seu lugar público e nos seus horários livres
  (coisa grande pode sair da sua casa, com o endereço mandado por você). Cada retirada vai para a
  sua agenda.
- **Ele te pergunta tudo que sai das suas regras:** troca, envio, entrega, reserva, outros itens, ou
  uma pergunta que o anúncio não responde.
- **Ele não responde os golpes comuns.** Comprador que pede código que chegou por SMS ou WhatsApp,
  manda link de pagamento ou de "garantia", manda comprovante de Pix antes do dinheiro cair, fala em
  Pix agendado, quer pagar a mais e pedir troco, manda motoboy com pagamento por link ou pede CPF ou
  foto de documento fica sem resposta, e você fica sabendo o motivo.
- **Pix só conta depois de aparecer no app do seu banco.** Comprovante, print ou e-mail não é
  dinheiro.
- **Cada resposta é conferida antes de sair:** o preço certo, sem telefone nem endereço, sem forma
  de pagamento que você não aceita, nada sobre outros compradores, e curta.

O piloto automático é escolha sua. Desligado, ele te mostra cada resposta antes e só envia depois do
seu sim. Ligado, ele envia as respostas que as suas regras permitem, uma por vez, como você faria, e
te pergunta o resto. Fale "desliga o piloto automático" quando quiser. Para deixar rodando enquanto
o computador estiver ligado: `/loop 30m /negociador`.

## As ferramentas

Quatro ferramentas pequenas fazem as contas, com Python 3.9 ou mais novo e nada para instalar:

```bash
python3 -I skills/negociador/market.py plan inbox.json          # a jogada certa para cada comprador
python3 -I skills/negociador/market.py check 1 'Oi! Está disponível sim, sai por R$ 3.200.'   # confere uma resposta com as suas regras
python3 -I skills/mp-preco/comps.py --sold 2900 3000 3100 3200 --asking 2800 3500   # preço de anúncio e mínimo
python3 -I skills/mp-horario/when.py --item "Geladeira Brastemp 375L" --ics geladeira.ics   # quando publicar, com lembretes
python3 -I skills/mp-fotos/studio.py prompt                    # o prompt do estúdio que mantém o item real
```

O `market.py` também cuida das retiradas, das reduções de preço, dos kits, da revenda, do scanner
da casa e das suas vendas (`python3 -I skills/negociador/market.py --help`).

## Letras miúdas

**Ele nunca publica um anúncio por você.** Quem publica é você. O `/mp-outros-sites` preenche a
OLX, o Mercado Livre e o Enjoei e para antes do último botão.

**O negociador manda mensagens de verdade.** Com o piloto automático ligado, ele responde quem te
escreveu primeiro, dentro das suas regras, uma mensagem por vez. O Facebook pode limitar a conta
que manda muita mensagem rápido, por isso ele não faz isso. Use na sua própria conta, para as suas
próprias coisas.

**Preço anunciado não é preço de venda.** O conferidor de preço separa o que já vendeu do que só
está anunciado, e diz quantos anúncios achou de cada tipo. Se achar pouco, ele avisa.

**O estúdio de fotos não engana.** Ele muda o fundo e a luz, não o item. O Claude confere cada foto
com a sua foto real e descarta qualquer uma que mudou o item, e as suas fotos reais sempre entram
no anúncio também.

**O `/mp-revenda` só lê.** Ele nunca manda mensagem para vendedor nem compra nada, e o lucro é uma
estimativa, não uma promessa.

**Ele nunca entra na conta por você.** Tudo acontece no seu próprio navegador, com você logado. Ele
nunca digita senha nem resolve "não sou robô".

**Nada inventa fato.** Se a foto não mostra e você não disse, não entra no anúncio.

**Os seus arquivos são seus.** Tudo fica salvo no seu computador, em `~/.claude/marketplace-brasil/`:
as suas regras, preços, anúncios, negócios e vendas.

**Não é do Facebook.** Este projeto não tem ligação com o Facebook ou a Meta, a OLX, o Mercado
Livre, o Enjoei nem o Higgsfield.

## Créditos

Adaptação brasileira de [marketplace-skill](https://github.com/maverickmaltin/marketplace-skill),
de Maverick Maltin (licença MIT). O que mudou nesta versão:

- tudo em português do Brasil, com os comandos em português (`/negociador`, `/mp-anuncio`,
  `/mp-preco` e os outros);
- o preço: no lugar das vendas do eBay e da Mercari, que não existem aqui, entram os anúncios do
  Mercado Livre que já venderam e os preços anunciados no Marketplace, na OLX e no Mercado Livre;
- o pagamento padrão virou Pix ou dinheiro, e o negociador conhece os golpes mais comuns no Brasil
  (código por SMS ou WhatsApp, link de pagamento falso, comprovante de Pix, Pix agendado, troco,
  motoboy, pedido de CPF);
- outros sites: OLX, Mercado Livre e Enjoei no lugar de eBay, OfferUp e Craigslist;
- reais, datas no formato brasileiro, fuso de São Paulo, e feriados e épocas do ano do Brasil.

Adaptação por Gabriel Barbosa ([@gabrielbarbosa.oficial](https://www.instagram.com/gabrielbarbosa.oficial/)).

## Licença

MIT. Use, mude, compartilhe. Veja o arquivo [LICENSE](LICENSE).
