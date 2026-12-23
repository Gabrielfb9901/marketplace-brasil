---
name: mp-disponivel
description: "Responde cada \"ainda está disponível?\" da caixa do Facebook Marketplace do vendedor com uma resposta de verdade: sim (ou vendido, ou reservado), o preço, e os próximos horários e o local de retirada. Lê a caixa pelo Claude in Chrome e deixa ofertas e o que for mais complicado para o /negociador. Use para /mp-disponivel, \"ainda está disponível\", \"responde quem perguntou se ainda tem\", \"responde todo mundo que perguntou se está disponível\", \"tá disponível?\", uma pilha de conversas \"ainda tem?\" ou \"is this still available\"."
argument-hint: "[nada para a caixa inteira, ou um item]"
---

# /mp-disponivel

"Ainda está disponível?" é a mensagem pronta que o Facebook põe embaixo de todo anúncio, então é
a maior parte da caixa de qualquer vendedor. O comprador que recebe uma resposta rápida e útil
(sim, o preço, quando pode buscar) é o que aparece. Esta habilidade responde todos numa passada
só, e mais nada.

Ela usa a ferramenta e as regras do negociador (`~/.claude/marketplace-brasil/`), então o preço,
o local de retirada e os horários livres são sempre os do próprio vendedor:

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negociador/market.py" status
```

Se `${CLAUDE_SKILL_DIR}` não vier preenchido, a ferramenta é
`~/.claude/skills/negociador/market.py`.

## Como funciona

1. **Configuração.** Se o `status` disser que falta o local de retirada, os horários livres ou o
   preço de algum item, faça a configuração do passo 1 do /negociador (uma mensagem, depois salve
   as respostas). Leia `${CLAUDE_SKILL_DIR}/../negociador/SKILL.md` para os detalhes, se ainda
   não leu nesta sessão.
2. **Leia a caixa** no Chrome do vendedor, exatamente como no passo 2 do /negociador, mas fique
   só com as conversas em que a última mensagem do comprador pergunta se ainda está disponível (a
   mensagem pronta do Facebook, "ainda tem?", "já vendeu?", "tá disponível?") ou quanto custa.
   Escreva essas conversas em `~/.claude/marketplace-brasil/runs/inbox.json` com `wants` igual a
   `available` (ou `price`). Pule as conversas em que o vendedor, ou a resposta automática "Sim,
   está disponível" da Meta AI, já respondeu e o comprador não escreveu mais nada depois.
   Se aparecer golpe no meio (código por SMS, link de pagamento, comprovante de Pix), marque
   `red_flag` como diz o /negociador: não responda e avise o vendedor.
3. **Plano:** `market.py plan ~/.claude/marketplace-brasil/runs/inbox.json`. Cada conversa recebe
   AVAILABLE, PRICE, SOLD, PENDING, BACKUP ou GONE, com o preço e as duas próximas janelas de
   retirada.
4. **Escreva, cheque, envie** cada resposta como no passo 3 do /negociador: no jeito do vendedor,
   em português informal e educado, com menos de 40 palavras, o preço e os horários do plano;
   `check N` com um heredoc entre aspas; envie só com PASS (com o piloto automático
   ligado, ou depois do sim do vendedor), uma por vez; depois `sent N`.
5. **Relatório:** `market.py report`, como ele sair. Feche a sua aba.

Uma boa resposta tem três partes, nesta ordem:

- **A resposta:** "Oi! Está disponível sim." (ou vendido, ou reservado: nunca "vendido" quando
  não foi).
- **O preço,** o número do plano, com `R$`.
- **O próximo passo:** as duas janelas de retirada e o local, do plano, e depois "Qual fica melhor
  pra você?" Só diga "hoje" ou "hoje à noite" quando os horários do plano forem hoje.

Exemplo: "Oi! Está disponível sim. Sai por R$ 1.400. Dá pra retirar hoje das 18h30 às 21h ou
amanhã das 18h às 21h, no estacionamento do supermercado da esquina. Qual fica melhor pra você?"

## A resposta automática do Facebook

O Facebook pode responder "ainda está disponível?" pelo vendedor com a Meta AI (ele oferece isso
quando a pessoa cria o anúncio). Essa resposta só diz que sim. Se o vendedor usa, esta habilidade
manda o preço e os horários quando o comprador escrever de novo. Dá para deixar as duas ligadas.

## A trava

A mesma do /negociador: com o piloto automático desligado, nada sai até o vendedor dizer sim para
as respostas exatas; com ele ligado, só saem as respostas que deram PASS no `check`. Ofertas, reservas,
trocas e perguntas ficam para o /negociador.
