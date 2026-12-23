---
name: mp-kit
description: "Junta coisas pequenas em kits para o Facebook Marketplace, que costumam vender mais rápido: descobre o que combina para o mesmo comprador (livros infantis, utensílios de cozinha, jogos do mesmo videogame, roupa de bebê por tamanho), precifica o kit para o comprador economizar e o vendedor nunca ficar abaixo dos mínimos, e escreve o anúncio do kit. Use para /mp-kit, \"faz um kit\", \"vende tudo junto\", \"vende em lote\", \"tenho muita coisa pequena\", \"ninguém quer minhas coisas pequenas\", \"bundle these\" ou \"sell as a lot\"."
argument-hint: "[os itens, fotos deles, ou nada para olhar tudo que não vendeu]"
---

# /mp-kit

Ninguém atravessa a cidade por um livro de bolso, mas por uma caixa com vinte, sim. Coisa pequena
costuma vender melhor junta: um anúncio, uma retirada, um preço que parece negócio.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" bundle "Kit 12 livros infantis" --items "Coleção Turma da Mônica" "Livros do Ziraldo"
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" bundle "Kit cozinha" --prices "Panela de pressão Rochedo=80/60" "Jogo de facas Tramontina=60/40" "Tigelas de vidro=30"
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" bundle "Kit 12 livros infantis" --items ... --add
```

Se `${CLAUDE_SKILL_DIR}` não vier preenchido, a ferramenta é
`~/.claude/skills/negociador/market.py`. O `--items` usa itens que já estão em
`~/.claude/marketplace-brasil/items.md`; o `--prices` recebe "nome=preço/mínimo" para o que não
está lá (o mínimo é opcional). Valores em reais inteiros, sem `R$`.

## 1. O que combina

Comece pelo que não vendeu no `items.md` (o que está no ar faz tempo, ou o que vale menos de uns
R$ 50), pelas fotos que o vendedor mandar, ou por um /mp-casa. Agrupe por **quem compra**, não
pelo que é:

- A mesma pessoa, a mesma necessidade: livros infantis por idade, um videogame com os jogos dele,
  roupa de bebê por tamanho, uma câmera com as lentes, material de artesanato, o básico de
  cozinha para quem vai morar sozinho.
- A mesma retirada: coisas que cabem juntas num carro.
- Não esconda um item bom: o que vende bem sozinho (de uns R$ 150 para cima) fica sozinho, a não
  ser que o vendedor queira se livrar rápido.

Sugira os grupos numa lista curta e deixe o vendedor trocar as coisas de lugar.

## 2. O preço

Rode `bundle`. O kit dá um desconto que cresce com a quantidade de peças (pequeno para 2 ou 3
coisas, maior a partir de umas 10) e nunca fica abaixo da soma dos mínimos. Coisa sem preço ganha
um pelo /mp-preco antes, ou pelo chute do próprio vendedor.

## 3. O anúncio

Escreva como o /mp-anuncio escreve, a partir das fotos: um título que diz o quê e quantos ("Kit 12
livros infantis de 6 a 9 anos"), uma foto de tudo junto primeiro, e depois as de perto. A
descrição lista cada peça, a condição dela e "vendo só o kit completo". O preço sai da ferramenta.

## 4. Salvar

Quando o vendedor disser sim, rode de novo com `--add`. Isso põe o kit no `items.md` com o preço e
o mínimo secreto, e marca como parte de kit as coisas dele que já estavam no `items.md`, para o
negociador perguntar antes de vender uma delas separada. Se alguma já está anunciada sozinha,
lembre o vendedor de tirar esse anúncio do ar depois que o kit for publicado.

## A trava

Nada é publicado. Ele sugere, precifica e escreve; quem publica o kit é o vendedor (ou o
/mp-anuncio entrega pronto para colar). A última linha é a pergunta: **faz esses kits, ou quer
mudar?**
