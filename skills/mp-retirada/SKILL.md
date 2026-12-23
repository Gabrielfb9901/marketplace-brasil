---
name: mp-retirada
description: "Combina dia, horário e um local público de retirada com o comprador do Facebook Marketplace, confirma na conversa e põe na agenda do vendedor com lembretes. Mostra os próximos horários livres, pega horário marcado em dobro e lista o que vem pela frente. Use para /mp-retirada, \"marca a retirada\", \"quando ele pode vir buscar\", \"marca a Aline para sábado\", \"põe a retirada na agenda\", \"quais retiradas eu tenho\", \"o comprador não apareceu\" ou \"set up a pickup\"."
argument-hint: "[comprador e item, ou nada para ver as próximas retiradas]"
---

# /mp-retirada

A maioria dos negócios do Marketplace morre entre o "vou querer" e a retirada: nenhum horário
combinado, o lugar errado, um sábado esquecido. Esta habilidade fecha um horário e um lugar,
confirma com o comprador e põe na agenda do vendedor com lembretes.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" slots            # próximos horários livres
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" deals            # todos os negócios e retiradas
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" pickup --item "Geladeira Brastemp 375L" --buyer "Aline Castro" --when "2026-12-19 10:00" --price 1200
```

Se `${CLAUDE_SKILL_DIR}` não vier preenchido, a ferramenta é
`~/.claude/skills/negociador/market.py`. Ela usa o local de retirada e os horários livres do
vendedor que estão em `~/.claude/marketplace-brasil/seller.md` (o passo 1 do /negociador
configura). Datas e horas vão no formato `AAAA-MM-DD HH:MM`; para o vendedor, fale como
brasileiro fala ("sábado, 19/12, às 10h").

## Marcar uma retirada com o comprador na conversa

Faça pelo plano do negociador, para a resposta ser checada antes de sair:

1. Leia a conversa daquele comprador no Chrome e escreva em
   `~/.claude/marketplace-brasil/runs/inbox.json` com `wants` igual a `pickup` (ou `yes`), o preço
   combinado em `agreed` e o horário que ele pediu em `time` (`AAAA-MM-DD HH:MM`, ou só a data se
   ele disse o dia). Veja o passo 2 do /negociador. Sem preço combinado em `agreed`, a
   ferramenta não marca a retirada: ela responde com o preço e os horários primeiro.
2. `market.py plan ~/.claude/marketplace-brasil/runs/inbox.json`:
   - **PICKUP:** o horário serve. Confirme em uma linha com o dia, a hora e o local.
   - **PICKUP_TIMES:** não serve (fora dos horários livres, ou já tem outra retirada). Ofereça os
     horários que o plano der, do mais próximo para o mais distante.
3. `check N` na resposta, envie (piloto automático ligado, ou o sim do vendedor) e depois
   `sent N`. Numa PICKUP, o `sent` marca a retirada e cria o arquivo de agenda.

Se o vendedor combinou o horário por conta própria (pessoalmente, por telefone), basta registrar:
`market.py pickup ...` como acima. Use `--where` para outro local.

## Na agenda

- **Google Agenda conectado?** Crie um evento na agenda do vendedor: "Retirada Marketplace: item
  (comprador)", no local, 20 minutos, com lembretes 1 hora e 15 minutos antes. Sem convidados:
  nunca convide o comprador.
- **Se não,** abra o arquivo `.ics` que a ferramenta criou (`open "<arquivo>"` no Mac, depois
  clique em OK no Calendário). No Windows, dê dois cliques nele.

## Coisa grande saindo de casa

Quando a regra do vendedor diz que item grande é retirado em casa, a resposta diz "te passo o
endereço", e quem manda o endereço é o próprio vendedor, depois de combinado o horário. Sugira
que mais alguém esteja em casa e que o item espere perto da porta ou na garagem.

## Segurança, uma linha cada (fale uma vez, na primeira vez)

Encontre de dia, num lugar movimentado. Conte o dinheiro, ou veja o Pix cair no app do seu banco,
antes de entregar o item: comprovante, print ou "o Pix já foi" não é dinheiro. Nada de Pix
agendado, link de pagamento nem código por SMS.

## Quando não acontece

- **Vendeu:** `market.py sold --item "Geladeira Brastemp 375L" --price 1200 --buyer "Aline Castro"`
  (veja o /mp-vendas).
- **Não apareceu:** `market.py fell-through "Geladeira Brastemp 375L"`. Ele libera o item e lista
  os compradores de reserva, da maior oferta para a menor. Pergunte ao vendedor antes de mandar
  mensagem para um deles.

## A trava

Nada vai para o comprador sem PASS no `check`, e com o piloto automático desligado nada sai até o
vendedor dizer sim. Eventos vão só para a agenda do próprio vendedor.
