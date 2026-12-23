#!/usr/bin/env python3
"""Confere o preço de um item pelo que está anunciado (e, quando tiver, pelo que vendeu de verdade).

  python3 comps.py --asking 1300 1450 1200 1500 1350 --item "Bicicleta Caloi Elite aro 29"
  python3 comps.py --asking 1300 1450 1200 --sold 1250 1300 --item "Bicicleta Caloi Elite aro 29"
  python3 comps.py vendas.txt --item "Geladeira Brastemp 375L"

No Brasil quase não existe preço de venda concluída público (não tem "vendidos do eBay").
O normal é usar o preço ANUNCIADO de anúncios iguais no Marketplace, na OLX e no Mercado Livre
perto de você: é o que entra em --asking. Anúncio do Mercado Livre com "vendidos" é venda de
verdade ao preço do anúncio: esse entra em --sold, e cada venda pesa 3 vezes mais que um anúncio.

vendas.txt tem uma venda por linha, primeiro o preço e depois o que quiser (data, site, título):
  "1250 | 2026-12-03 | Mercado Livre | Caloi Elite aro 29, 12 vendidos"
Linha com "anunciado", "anúncio", "pedindo" ou "asking" é preço anunciado, não venda:
  "R$ 1.300 | OLX | anunciado"
Linhas que começam com # são ignoradas.

Mostra o painel do preço: o preço de anúncio e o mínimo pra aceitar (privado).
Valores em reais: "1.300", "R$ 1.300", "1,3 mil". Python 3.9+ puro, nada pra instalar.
"""
import argparse
import json
import math
import re
import sys
import unicodedata
from datetime import date, datetime

NUM = (r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+(?:[.,]\d{1,2})?)"
       r"(?!\d|[.,]\d)")
MULT = r"(?:\s*(mil\b|k\b))?"
PRICE_MARK = re.compile(r"(?:r\$|\$)\s?" + NUM + MULT, re.I)
PRICE_ANY = re.compile(NUM + MULT, re.I)
ISO = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)\b")
BR_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(20\d\d)\b")
WORDY = re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{1,2}),?\s+(20\d\d)\b", re.I)
SOLD_WEIGHT = 3  # uma venda de verdade vale 3 anúncios


def plain(text):
    text = unicodedata.normalize("NFKD", str(text or "")).lower()
    return "".join(c for c in text if not unicodedata.combining(c))


def num_value(s, mult=None):
    """'1.200' -> 1200, '1.200,50' -> 1200.5, '450,50' -> 450.5, '1,2' + 'mil' -> 1200."""
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?", s):
        whole, _, cents = s.partition(",")
        value = float(whole.replace(".", "") + "." + (cents or "0"))
    elif re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?", s):
        value = float(s.replace(",", ""))
    else:
        value = float(s.replace(",", "."))
    return round(value * (1000 if mult else 1), 2)


def money(text):
    """O primeiro valor em reais (um 'R$' na frente ganha de um número solto)."""
    if isinstance(text, (int, float)):
        return float(text)
    low = plain(text)
    m = PRICE_MARK.search(low) or PRICE_ANY.search(low)
    if not m:
        return None
    return num_value(m.group(1), m.group(2))


def sale_date(text):
    m = ISO.search(text)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    m = BR_DATE.search(text)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            return None
    m = WORDY.search(text)
    if m:
        try:
            return datetime.strptime(f"{m.group(1)[:3].title()} {m.group(2)} {m.group(3)}", "%b %d %Y").date()
        except ValueError:
            return None
    return None


def quantile(values, q):
    """Interpolação entre as posições mais próximas (o jeito comum das planilhas)."""
    s = sorted(values)
    if len(s) == 1:
        return s[0]
    pos = (len(s) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def step(price):
    """Degraus que o comprador entende: R$ 1 abaixo de R$ 20, R$ 5 abaixo de R$ 100, R$ 10 abaixo de R$ 500,
    R$ 25 abaixo de R$ 1.000, R$ 50 abaixo de R$ 5.000, depois R$ 100."""
    for limit, size in ((20, 1), (100, 5), (500, 10), (1000, 25), (5000, 50)):
        if price < limit:
            return size
    return 100


def round_up(price):
    s = step(price)
    return math.ceil(price / s - 1e-9) * s


def round_near(price):
    s = step(price)
    return round(price / s) * s


def round_down(price):
    s = step(price)
    return math.floor(price / s + 1e-9) * s


def brl(x):
    if abs(x - round(x)) < 0.005:
        return "R$ " + f"{int(round(x)):,}".replace(",", ".")
    return "R$ " + f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def trim(values):
    """Tira os preços muito fora do resto (só com 5 ou mais)."""
    if len(values) < 5:
        return list(values), []
    q1, q3 = quantile(values, 0.25), quantile(values, 0.75)
    iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return [p for p in values if lo <= p <= hi], [p for p in values if p < lo or p > hi]


def analyse(sold, asking=None, dates=None, today=None):
    """O preço de anúncio e o mínimo. Funciona só com anúncios (--asking), só com vendas, ou com os dois:
    aí cada venda pesa 3 vezes mais que um anúncio."""
    today = today or date.today()
    sold, sold_out = trim(list(sold or []))
    asking, ask_out = trim(list(asking or []))
    n_sold, n_ask = len(sold), len(asking)
    if not n_sold and not n_ask:
        raise ValueError("sem preços")

    # Com vendas: anuncie uns 10% acima do que vende (sobra espaço pra negociar), mínimo no quartil de baixo.
    # Com anúncios: anuncie no meio dos anúncios (o preço pedido já tem a gordura da negociação), e o mínimo
    # fica uns 10% abaixo do quartil de baixo, porque usado costuma fechar abaixo do anunciado.
    targets = []
    if n_sold:
        s_med, s_q1 = quantile(sold, 0.5), quantile(sold, 0.25)
        targets.append((SOLD_WEIGHT * n_sold, s_med * 1.10, min(s_q1, s_med)))
    if n_ask:
        a_med, a_q1 = quantile(asking, 0.5), quantile(asking, 0.25)
        targets.append((n_ask, a_med, a_q1 * 0.90))
    weight = sum(w for w, _, _ in targets)
    list_raw = sum(w * t for w, t, _ in targets) / weight
    low_raw = sum(w * lo for w, _, lo in targets) / weight
    list_at = round_up(list_raw) if n_sold else round_near(list_raw)
    lowest = round_near(low_raw)
    if lowest >= list_at:
        lowest = round_down(list_at * 0.85)

    base = "vendas e anúncios" if n_sold and n_ask else "vendas" if n_sold else "anúncios"
    if n_sold >= 8 or (n_sold >= 4 and n_ask >= 4):
        confidence = "ALTA"
    elif n_sold >= 4 or n_ask >= 5 or (n_sold and n_sold + n_ask >= 5):
        confidence = "MÉDIA"
    else:
        confidence = "BAIXA"

    notes = []
    if not n_sold:
        notes.append("Baseado só em preço anunciado (o que as pessoas estão pedindo), não em venda fechada. "
                     "No Brasil quase não tem preço de venda público, então isso é o normal.")
    elif n_ask:
        notes.append(f"Cada venda de verdade pesou {SOLD_WEIGHT} vezes mais que um anúncio.")
    known = [d for d in (dates or []) if d]
    if known:
        oldest = (today - min(known)).days
        if oldest > 90:
            notes.append(f"Tem preço de {oldest} dias atrás. Os mais novos valem mais.")
            if confidence == "ALTA" and (today - sorted(known)[len(known) // 2]).days > 90:
                confidence = "MÉDIA"
    total = n_sold + n_ask
    if total < 4:
        notes.append(f"Só {total} preço{'s' * (total != 1)}. Use como ideia geral e procure mais.")
    ref = sold if n_sold >= 3 else asking if n_ask >= 3 else sold + asking
    mid = quantile(ref, 0.5)
    if mid and len(ref) >= 3 and (quantile(ref, 0.75) - quantile(ref, 0.25)) / mid > 0.6:
        notes.append("Os preços variam muito: o modelo exato ou o estado devem fazer diferença. "
                     "Compare só com a mesma versão.")

    nearby = None
    if n_ask:
        cheapest = min(asking)
        nearby = {"count": n_ask, "low": cheapest, "high": max(asking), "median": quantile(asking, 0.5),
                  "middle_low": quantile(asking, 0.25), "middle_high": quantile(asking, 0.75)}
        if cheapest < lowest:
            notes.append(f"Tem anúncio a {brl(cheapest)}, abaixo do seu mínimo. Pode ser versão diferente, defeito ou "
                         f"até golpe. Não corra atrás dele abaixo de {brl(lowest)}: deixe vender primeiro.")
        elif n_sold and cheapest < list_at:
            under = sum(1 for a in asking if a < list_at)
            notes.append(f"{under} perto de você {'pede' if under == 1 else 'pedem'} menos que {brl(list_at)} "
                         f"(a partir de {brl(cheapest)}). Se o seu não estiver melhor (estado, acessórios), anuncie por "
                         f"{brl(max(round_near(cheapest), lowest))}.")
    sales = None
    if n_sold:
        sales = {"count": n_sold, "low": min(sold), "high": max(sold), "median": quantile(sold, 0.5),
                 "middle_low": quantile(sold, 0.25), "middle_high": quantile(sold, 0.75)}
    return {"base": base, "sales_used": n_sold, "asking_used": n_ask, "dropped": sorted(sold_out + ask_out),
            "sales": sales, "nearby": nearby, "list_at": list_at, "lowest": lowest, "confidence": confidence,
            "notes": notes}


def panel(r, item=None, sources=None, today=None):
    checked = today or date.today()
    lines = ["CONFERIR PREÇO" + (f"   {item}" if item else "")]
    counts = []
    if r["asking_used"]:
        counts.append(f"{r['asking_used']} anúncio{'s' * (r['asking_used'] != 1)}")
    if r["sales_used"]:
        counts.append(f"{r['sales_used']} venda{'s' * (r['sales_used'] != 1)}")
    dropped = ""
    if r["dropped"]:
        dropped = (f" ({len(r['dropped'])} deixado{'s' * (len(r['dropped']) != 1)} de fora por estar muito fora: " +
                   ", ".join(brl(p) for p in r["dropped"]) + ")")
    lines.append(f"Fontes           {' e '.join(counts)}" + (f" ({sources})" if sources else "") + dropped +
                 f", conferido em {checked:%d/%m}")
    lines.append("Base             " + {"anúncios": "preço anunciado, não venda fechada",
                                       "vendas": "vendas de verdade",
                                       "vendas e anúncios": "vendas de verdade e preço anunciado"}[r["base"]])
    if r["nearby"]:
        nb = r["nearby"]
        if nb["count"] >= 3:
            lines.append(f"Anunciado        {brl(round(nb['median']))} no meio   (metade do meio: "
                         f"{brl(round(nb['middle_low']))} a {brl(round(nb['middle_high']))}; de {brl(nb['low'])} a "
                         f"{brl(nb['high'])})")
        else:
            lines.append(f"Anunciado        " + (brl(nb["low"]) if nb["low"] == nb["high"] else
                                                 f"de {brl(nb['low'])} a {brl(nb['high'])}"))
    if r["sales"]:
        sl = r["sales"]
        if sl["count"] >= 3:
            lines.append(f"Vendeu por       {brl(round(sl['median']))} no meio   (metade do meio: "
                         f"{brl(round(sl['middle_low']))} a {brl(round(sl['middle_high']))})")
        else:
            lines.append(f"Vendeu por       " + (brl(sl["low"]) if sl["low"] == sl["high"] else
                                                 f"{brl(sl['low'])} e {brl(sl['high'])}"))
    lines.append(f"PREÇO DE ANÚNCIO {brl(r['list_at'])}")
    lines.append(f"MÍNIMO PRIVADO   {brl(r['lowest'])}   o menor que você aceita: nunca coloque no anúncio")
    lines.append(f"Confiança        {r['confidence']}")
    for note in r["notes"]:
        lines.append(f"Obs.             {note}")
    lines.append(f"Quer vender hoje? Anuncie por {brl(r['lowest'])} e escreva \"preço pra vender rápido\".")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="Confere o preço pelo que está anunciado (e pelo que vendeu, se tiver).")
    ap.add_argument("file", nargs="?", help="uma venda por linha, o preço primeiro (veja o começo deste script)")
    ap.add_argument("--asking", nargs="*", default=[],
                    help="preços anunciados perto de você (Marketplace, OLX, Mercado Livre)")
    ap.add_argument("--sold", nargs="*", default=[],
                    help="vendas de verdade (ex.: anúncio do Mercado Livre com \"vendidos\")")
    ap.add_argument("--item", help="o que você está vendendo, pro painel")
    ap.add_argument("--sources", default="Marketplace, OLX, Mercado Livre", help="de onde vieram os preços")
    ap.add_argument("--today", help="AAAA-MM-DD (padrão: hoje)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    sold = [money(s) for s in args.sold]
    asking = [money(s) for s in args.asking]
    dates = []
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                price = money(line)
                if price is None:
                    continue
                if re.search(r"\b(anunciad[oa]s?|anuncio|pedindo|asking)\b", plain(line)) and \
                        not re.search(r"\b(vendid[oa]s?|vendeu|sold)\b", plain(line)):
                    asking.append(price)
                else:
                    sold.append(price)
                dates.append(sale_date(line))
    sold = [p for p in sold if p]
    asking = [p for p in asking if p]
    if not sold and not asking:
        sys.exit("Nenhum preço informado. Procure anúncios iguais no Marketplace, na OLX e no Mercado Livre perto de "
                 "você e passe com --asking (ou --sold pra venda de verdade, como anúncio do Mercado Livre com "
                 "\"vendidos\").")
    today = datetime.strptime(args.today, "%Y-%m-%d").date() if args.today else None
    result = analyse(sold, asking, dates, today)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(panel(result, args.item, args.sources, today))


if __name__ == "__main__":
    main()
