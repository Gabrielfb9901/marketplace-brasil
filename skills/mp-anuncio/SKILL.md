---
name: mp-anuncio
description: "O redator de anúncio: escreve o anúncio inteiro do Facebook Marketplace só com as fotos do item: o título que o comprador brasileiro digita na busca, o preço (de vendas de verdade), a categoria, a condição e uma descrição honesta, mais qual foto vai primeiro. Nunca inventa o que a foto não mostra. Com \"vende isso\", também confere o preço, oferece foto de estúdio e planeja quando publicar. Use para /mp-anuncio, \"vende isso\", \"anuncia isso\", \"escreve meu anúncio\", \"me ajuda a vender meu...\", fotos de algo para vender, \"sell this\" ou \"write my listing\"."
argument-hint: "[fotos, uma pasta de fotos, ou \"vende isso\"]"
---

# /mp-anuncio

O comprador do Marketplace decide em dois segundos, pela primeira foto e pelo título. Depois ele
lê a descrição procurando um motivo para não mandar mensagem. Então o título tem que ser o que ele
digita na busca, e a descrição tem que responder as dúvidas antes de ele perguntar.

**Quem publica é o vendedor.** Esta habilidade escreve o anúncio; ele cola no Facebook e aperta
Publicar.

## Antes de escrever

1. **Pegue as fotos.** Anexadas na conversa ou numa pasta (leia todas as imagens). Foto de iPhone
   em `.HEIC` que não abre: no Mac, converta antes com
   `sips -s format jpeg foto.HEIC --out foto.jpg`. Sem foto? Peça de 3 a 6: o item inteiro, a
   etiqueta, os detalhes, qualquer defeito.
2. **Leia a configuração do vendedor** com
   `python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" status` (a pasta é
   `~/.claude/skills/negociador/` se `${CLAUDE_SKILL_DIR}` não vier preenchido). Se faltar o
   local de retirada, os horários livres ou o pagamento, pergunte uma vez, numa mensagem só, e
   salve cada resposta com `market.py rule` (veja o passo 1 do /negociador): onde a retirada
   acontece (um lugar público; nunca o endereço de casa no anúncio), quando ele está livre, como
   recebe (o padrão é Pix ou dinheiro) e se segura item para alguém (a maioria diz "quem chegar
   primeiro leva"). Se ele disser "pode ir", use só o bairro ou a região, Pix ou dinheiro, quem
   chegar primeiro leva.
3. **Nunca invente nada.** Nem modelo, nem tamanho, nem "pouco uso", "funcionando perfeitamente",
   "sem detalhes", "original" ou "nunca deu problema". Se a foto não mostra e o vendedor não
   disse, não entra.

## Olhe cada foto

Anote o que dá para ver de verdade:
- O que é, a marca e o modelo exato. Logo ou etiqueta legível conta. Formato que parece um modelo
  não conta: diga "parece uma Caloi Elite, confira o modelo no quadro" e pergunte. O preço depende
  do modelo exato, então pergunte antes de conferir o preço. Se o vendedor continuar sem saber,
  deixe o modelo fora do título e da descrição, precifique pelo mais parecido e diga com clareza
  que o preço considera esse modelo.
- Cor, pistas de tamanho (aro, voltagem, litros, polegadas), o que vem junto (caixa, cabos,
  controle, manual, nota fiscal, peças).
- Desgaste e defeito, foto por foto. O comprador perdoa o defeito que você contou e briga pelo
  que você escondeu.

Depois pergunte, numa lista curta, só o que a foto não mostra (as que fizerem sentido, no máximo
quatro):
- Funciona, e como você sabe? (liguei hoje, testei, ou não testei)
- O modelo, se não dá para ler (diga onde costuma ficar a etiqueta).
- A voltagem (110 V, 220 V ou bivolt), para eletrodoméstico e eletrônico.
- O que vem junto, se as fotos não mostram (tem nota fiscal? caixa?).
- Medidas, para móvel e tudo que precisa caber em algum lugar.
- Algum problema que não aparece nas fotos.

Não pergunte o preço nessa lista: a conferência de preço vem depois, a não ser que ele já tenha
um.

## O preço

Rode o `/mp-preco` para o item, a não ser que o vendedor já tenha dado o preço. Se ele quiser o
anúncio na hora, escreva com `[PREÇO]` e diga que a conferência vem em seguida. Nunca ponha o
mínimo no anúncio.

## Escreva o anúncio

- **Título:** o que o comprador brasileiro digita na busca. Marca, modelo, o que é, um detalhe
  que importa: "Bicicleta Caloi Elite aro 29 quadro M", "Geladeira Brastemp 375L Frost Free
  110V", "PlayStation 5 com 2 controles". Uns 60 caracteres, para caber no celular. Sem tudo em
  maiúsculas, sem emoji, sem "OPORTUNIDADE!!!", sem "LEIA A DESCRIÇÃO", sem preço no título.
- **Preço:** do `/mp-preco`, em reais.
- **Categoria:** a mais próxima no menu do Facebook (diga qual procurar, como "Videogames",
  "Eletrodomésticos" ou "Bicicletas").
- **Condição:** a opção mais parecida da lista do Facebook (Novo, ou Usado: como novo, em bom
  estado ou razoável; o nome exato pode variar um pouco), com o motivo em uma linha, tirado das
  fotos.
- **Descrição:** frases curtas, no jeito de escrever do vendedor.
  1. O que é, em uma linha, com o melhor motivo para comprar.
  2. A condição, com honestidade: o que funciona, e cada defeito com a foto em que aparece. Um
     defeito que o vendedor contou e que nenhuma foto mostra entra também, sem rodeio; sugira uma
     foto de perto dele.
  3. O que vem junto.
  4. Medidas, se for móvel. Voltagem, se for elétrico.
  5. Retirada e pagamento, do seller.md: o bairro ou a região, quando ele está livre, como recebe
     (Pix ou dinheiro). Nunca endereço de casa, telefone ou e-mail.
- **Fotos:** qual foto vai primeiro (a mais nítida do item inteiro, com boa luz), uma que vale
  acrescentar se faltar algo (a etiqueta, o defeito, algo que mostre o tamanho) e, se ele quiser
  uma primeira foto mais limpa, a oferta do `/mp-fotos` (usa os créditos de Higgsfield dele, com
  o custo dito antes).

## Salvar

Salve o anúncio em `~/.claude/marketplace-brasil/listings/<item>.md` (um arquivo por item, como
`playstation-5.md`) com o bloco que você entrega, mais uma última linha `Publicado em: Facebook`
quando ele publicar (o /mp-outros-sites acrescenta os outros sites nessa linha). Cadastre o item
para o negociador, com o mínimo secreto do `/mp-preco`:

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" item "PlayStation 5" --list <preço> --lowest <mínimo> --status ready
```

Quando ele publicar: `market.py item "PlayStation 5" --status listed` (isso grava hoje como o
dia da publicação, que o /mp-baixar-preco e o /mp-horario usam).

## O que entregar

```
ANÚNCIO     PlayStation 5 (de 3 fotos)
TÍTULO      PlayStation 5 com 2 controles e caixa
PREÇO       <do /mp-preco>
CATEGORIA   Videogames
CONDIÇÃO    Usado - em bom estado   (risquinhos na tampa lateral, foto 3)
DESCRIÇÃO
  ...a descrição, pronta para colar...
FOTOS       Comece pela foto 2. Acrescente uma da etiqueta de trás.
MÍNIMO      <o mínimo>   segredo: só para você e o negociador, nunca no anúncio
```

Depois: "Para publicar: Facebook > Marketplace > Criar novo classificado > Item à venda, ponha
as fotos, cole cada parte e aperte Publicar." (Os nomes dos botões podem mudar um pouco.)

## "Vende isso"

Quando o vendedor disser "vende isso" com fotos, faça tudo sem parar para perguntar o que dá para
descobrir:

1. Esta habilidade escreve o anúncio (faça as perguntas da lista só se as respostas mudarem o
   anúncio).
2. O `/mp-preco` acha por quanto vende e define o preço e o mínimo.
3. O `/mp-horario` escolhe quando publicar e cria os lembretes.

Depois entregue um bloco só: o que cada passo fez, o anúncio pronto para colar e "Quando os
compradores escreverem, fale: entra nas minhas mensagens do Marketplace (é o /negociador)."
Acrescente uma linha oferecendo foto de estúdio: "Quer uma primeira foto de estúdio? Usa alguns
créditos do seu Higgsfield, e eu digo o custo exato antes." Se ele já pediu foto de estúdio no
começo, rode o `/mp-fotos` antes do passo do horário (ele pergunta antes de gastar crédito).

## A trava

Nada aqui publica. Esta habilidade escreve e o vendedor publica. Toda passada termina com o
anúncio num bloco só, fácil de copiar, e a última linha é a pergunta: **publica assim, ou quer
mudar?**
