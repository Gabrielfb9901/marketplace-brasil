#!/usr/bin/env python3
"""A ferramenta das habilidades do Marketplace: as regras do negociador, retiradas, reduções de preço,
vendas, kits, revendas e o levantamento da casa. Python 3.9+ puro, nada pra instalar.

Tudo fica em ~/.claude/marketplace-brasil/ (ou na pasta da variável $MARKETPLACE_HOME):
  seller.md         suas regras: local de retirada, horários livres, pagamento, reserva, redução, piloto automático
  items.md          seus itens: preço, mínimo (privado), status, quando anunciou
  deals.json        cada comprador com quem o negociador falou, e em que pé está
  sales.csv         tudo que você vendeu
  buyer-times.csv   quando os compradores escreveram (sem nomes), pro melhor horário de anunciar

  python3 market.py status                        o que já está configurado e o que falta
  python3 market.py items                         seus itens
  python3 market.py item "Bicicleta Caloi Elite aro 29" --list 1400 --lowest 1150 --status listed --listed 2026-12-17
  python3 market.py rule "Envio" "não, só retirada"   salva uma regra no seller.md
  python3 market.py plan inbox.json               o negociador: a próxima jogada pra cada comprador
  python3 market.py check 2 <<'EOF'               confere a resposta 2 antes de enviar
  python3 market.py sent 2                        registra que a resposta 2 foi enviada
  python3 market.py report                        o que foi enviado, o que espera, o que precisa de você
  python3 market.py deals                         cada comprador e em que pé está
  python3 market.py fell-through "Caloi"          o comprador não apareceu: libera pros da fila
  python3 market.py slots                         seus próximos horários livres pra retirada
  python3 market.py pickup --item Caloi --buyer "Carla M." --when "2026-12-26 10:00"
  python3 market.py relist                        reduções de preço que já venceram no seu plano
  python3 market.py sold --item Caloi --price 1200   registra uma venda
  python3 market.py sales                         o que você vendeu e quanto fez
  python3 market.py bundle "Kit livros infantis" --items "Livro A" "Livro B" "Livro C"
  python3 market.py flip --buy 300 --sold 650 700 600
  python3 market.py flips achados.txt             ordena uma lista de possíveis revendas
  python3 market.py worth sala.txt                o levantamento da casa: o que vale vender

Valores sempre em reais: "R$ 1.200", "1.200", "1200", "1,2 mil", "1k", "300 reais".
Pra testar, MARKETPLACE_NOW="2026-12-17 09:30" finge que é outro horário.
"""
import argparse
import csv
import json
import math
import os
import re
import sys
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:  # Python < 3.9
    ZoneInfo = None

HOME = Path(os.environ.get("MARKETPLACE_HOME") or (Path.home() / ".claude" / "marketplace-brasil")).expanduser()
SELLER = HOME / "seller.md"
ITEMS = HOME / "items.md"
DEALS = HOME / "deals.json"
SALES = HOME / "sales.csv"
TIMES = HOME / "buyer-times.csv"
RUNS = HOME / "runs"
LISTINGS = HOME / "listings"
PICKUPS = HOME / "pickups"

DAYS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
WEEKDAY_CODES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]  # no buyer-times.csv (o when.py lê)
FULL_DAYS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
STOP_WORDS = {"a", "an", "the", "with", "and", "for", "of", "in", "on", "to", "used", "new", "like",
              "o", "as", "os", "um", "uma", "de", "da", "do", "das", "dos", "e", "com", "para", "pra", "em",
              "no", "na", "nos", "nas", "por", "usado", "usada", "usados", "novo", "nova", "seminovo", "seminova",
              "semi", "otimo", "otima", "estado", "bom", "boa", "lindo", "linda", "barato", "vendo", "venda"}
BIG = ["sofa", "sofa cama", "chaise", "guarda roupa", "guarda-roupa", "roupeiro", "cama", "beliche", "bicama",
       "colchao", "colchoes", "geladeira", "refrigerador", "freezer", "frigobar", "maquina de lavar", "lava e seca",
       "lava louca", "lava loucas", "lava-loucas", "tanquinho", "secadora", "fogao", "cooktop", "mesa", "mesa de jantar",
       "estante", "rack", "painel de tv", "painel para tv", "comoda", "armario", "sapateira", "cristaleira", "buffet",
       "aparador", "balcao", "guarda louca", "esteira", "bicicleta ergometrica", "eliptico", "piano", "churrasqueira",
       "berco", "escrivaninha", "poltrona", "mesa de sinuca", "sinuca", "pebolim", "cama elastica", "pula pula",
       "estacao de musculacao", "banheira", "piscina", "ar condicionado", "ar-condicionado",
       "couch", "sectional", "dresser", "table", "bed", "mattress", "bookshelf", "bookcase",
       "cabinet", "wardrobe", "armoire", "futon", "recliner", "fridge", "refrigerator", "washer",
       "dryer", "stove", "oven", "dishwasher", "treadmill", "elliptical", "grill", "patio",
       "trampoline", "crib", "desk", "tv stand", "hutch", "loveseat", "headboard", "bunk", "kayak",
       "mower", "home gym", "squat rack", "pool table", "hot tub", "shed", "armchair", "sideboard",
       "credenza", "bench", "vanity", "chest", "rug"]


class Problem(Exception):
    """Um erro em palavras simples, pra pessoa."""


def plain(text):
    """Minúsculas e sem acento: 'Sábado às 18h' -> 'sabado as 18h'. (ª e º viram a e o.)"""
    text = unicodedata.normalize("NFKD", str(text or "")).lower()
    return "".join(c for c in text if not unicodedata.combining(c))


# ---------------------------------------------------------------- dinheiro e arredondamento
#
# No Brasil o ponto separa milhar e a vírgula separa centavos: "R$ 1.200" é mil e duzentos,
# "450,50" é quatrocentos e cinquenta e cinquenta centavos. Também lê "1,2 mil", "2 mil", "1k",
# "300 reais", "300 conto". Por compatibilidade, "$1,200" (formato americano) também vira 1200.

NUM = (r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+(?:[.,]\d{1,2})?)"
       r"(?!\d|[.,]\d)")
MULT = r"(?:\s*(mil\b|k\b)(?!\s*(?:km|kms|quilometros?|metros?|seguidores|pessoas|vezes|horas)\b))?"
NUMBER_RE = re.compile(NUM + MULT, re.I)
# Unidades, horas, datas, CEP: um número seguido disso não é preço.
NOT_MONEY = (r"(?!\s*(?:h\b|h\d|hs\b|hrs?\b|horas?\b|:\d|min\b|mins?\b|minutos?\b|x\b|vezes\b|%|km\b|kms\b|"
             r"quilometros?\b|m\b|metros?\b|cm\b|mm\b|pol\b|polegadas?\b|\"|''|l\b|litros?\b|kg\b|quilos?\b|g\b|"
             r"gramas?\b|gb\b|tb\b|mb\b|w\b|watts?\b|v\b|volts?\b|mah\b|anos?\b|meses\b|mes\b|dias?\b|semanas?\b|"
             r"lugares\b|portas\b|gavetas\b|marchas\b|velocidades\b|pecas\b|unidades\b|un\b|aro\b|btus?\b|hz\b|"
             r"p\b|graus\b|/\d|-\s*\d{3}|lbs?\b|pounds?\b|ft\b|feet\b|inch(?:es)?\b|in\b|miles?\b|mi\b|mph\b|am\b|"
             r"pm\b|a\.m|p\.m|o'?clock|yrs?\b|years?\b|weeks?\b|days?\b|"
             r"\s(?:[nsew]\.?\s+)?(?:[a-z0-9']+\s+){0,2}(?:st|street|ave|avenue|rd|road|blvd|ln|lane|dr|drive|ct|"
             r"court|way|pl|place|ter|cir|pkwy|hwy)\b))")
PRICE_WORDS = (r"\b(?:por|faco|faz|fazer|faria|fecho|fecha|fechar|fechamos|deixo|deixa|deixar|sai|sair|saindo|fica|"
               r"ficaria|aceito|aceita|aceitaria|aceitar|consigo|consegue|vendo|vende|valor|preco|dou|daria|pago|pagaria|"
               r"ofereco|oferto|levo|custa|minimo|ultimo|baixo|abaixo|"
               r"do|take|accept|for|at|meet you at|go to|come down to|is|be)\s+"
               r"(?:(?:so|no|o|um|uma|de|em|ate|pra|para|pelos?|a|apenas|uns|e|r\$)\s*)?")
AMOUNT_PATTERNS = [
    re.compile(r"(?:r\$|\$)\s?" + NUM + MULT, re.I),
    re.compile(NUM + MULT + r"\s*(?:reais|real|conto|contos|pila|pilas|dilmas?|dollars|bucks|usd|brl)\b", re.I),
    re.compile(NUM + r"\s*(mil\b|k\b)(?!\s*(?:km|kms|quilometros?|metros?|seguidores|pessoas|vezes|horas)\b)", re.I),
    re.compile(PRICE_WORDS + NUM + MULT + NOT_MONEY, re.I),
]

UNITS = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7,
         "oito": 8, "nove": 9, "dez": 10, "onze": 11, "doze": 12, "treze": 13, "catorze": 14, "quatorze": 14,
         "quinze": 15, "dezesseis": 16, "dezessete": 17, "dezoito": 18, "dezenove": 19, "vinte": 20, "trinta": 30,
         "quarenta": 40, "cinquenta": 50, "sessenta": 60, "setenta": 70, "oitenta": 80, "noventa": 90}
HUNDREDS = {"cem": 100, "cento": 100, "duzentos": 200, "duzentas": 200, "trezentos": 300, "quatrocentos": 400,
            "quinhentos": 500, "seiscentos": 600, "setecentos": 700, "oitocentos": 800, "novecentos": 900}
WORD_NUM_RE = re.compile(r"\b(?:(?:" + "|".join(sorted(list(UNITS) + list(HUNDREDS) + ["mil"], key=len, reverse=True))
                         + r")(?:\s+e\s+|\s+|\b))+", re.I)


def num_value(s, mult=None):
    """'1.200' -> 1200, '1.200,50' -> 1200.5, '450,50' -> 450.5, '1,200' -> 1200, '1,2' + 'mil' -> 1200."""
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?", s):
        whole, _, cents = s.partition(",")
        value = float(whole.replace(".", "") + "." + (cents or "0"))
    elif re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?", s):
        value = float(s.replace(",", ""))
    else:
        value = float(s.replace(",", "."))
    if mult:
        value *= 1000
    return round(value, 2)


def words_value(phrase):
    """'mil e duzentos' -> 1200, 'oitocentos e cinquenta' -> 850, 'dois mil' -> 2000. None se não for valor."""
    total, part, seen_big = 0, 0, False
    for w in re.findall(r"[a-z]+", plain(phrase)):
        if w == "e":
            continue
        if w == "mil":
            total += (part or 1) * 1000
            part, seen_big = 0, True
        elif w in HUNDREDS:
            part += HUNDREDS[w]
            seen_big = True
        elif w in UNITS:
            part += UNITS[w]
        else:
            return None
    value = total + part
    return float(value) if seen_big and value >= 100 else None


def word_amounts(text):
    out = []
    for mm in WORD_NUM_RE.finditer(plain(text)):
        v = words_value(mm.group(0))
        if v:
            out.append((v, mm.span()))
    return out


def find_amounts(text, spans=False):
    """Todos os valores em dinheiro de um texto, sem confundir com hora, data, telefone, CEP ou medida."""
    low = plain(text)
    found, taken = [], []
    for i, pat in enumerate(AMOUNT_PATTERNS):
        for mm in pat.finditer(low):
            s, e = mm.span(1)
            if any(a <= s < b for a, b in taken):
                continue
            digits = re.sub(r"\D", "", mm.group(1))
            if len(digits) >= 8:  # telefone, CPF, CEP sem traço
                continue
            value = num_value(mm.group(1), mm.group(2) if mm.lastindex and mm.lastindex >= 2 else None)
            if i == 3 and value <= 12 and not mm.group(2):
                continue
            taken.append((s, e))
            found.append((value, s))
    found.sort(key=lambda x: x[1])
    return found if spans else [v for v, _ in found]


def money(text):
    """O primeiro valor em reais de um texto ou número. None se não tiver."""
    if text is None or text == "":
        return None
    if isinstance(text, (int, float)):
        return float(text)
    text = str(text).strip()
    amounts = find_amounts(text)
    if amounts:
        return amounts[0]
    m = NUMBER_RE.search(plain(text))
    if m:
        return num_value(m.group(1), m.group(2))
    words = word_amounts(text)
    return words[0][0] if words else None


def plural(n, one, many=None):
    return f"{n} {one if n == 1 else (many or one + 's')}"


def brl(x):
    """1200 -> 'R$ 1.200', 1200.5 -> 'R$ 1.200,50'."""
    if x is None:
        return "-"
    if x < 0:
        return "-" + brl(-x)
    if abs(x - round(x)) < 0.005:
        return "R$ " + f"{int(round(x)):,}".replace(",", ".")
    return "R$ " + f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def step(price):
    """Degraus de preço que o comprador entende: R$ 1 abaixo de R$ 20, R$ 5 abaixo de R$ 100, R$ 10 abaixo
    de R$ 500, R$ 25 abaixo de R$ 1.000, R$ 50 abaixo de R$ 5.000, depois R$ 100."""
    for limit, size in ((20, 1), (100, 5), (500, 10), (1000, 25), (5000, 50)):
        if price < limit:
            return size
    return 100


def nice_step(top, bottom):
    """O degrau de uma negociação entre dois preços: menor quando os dois estão perto."""
    s = step(top)
    for size in (100, 50, 25, 10, 5, 1):
        if size > s:
            continue
        s = size
        if top - bottom >= 2 * size:
            break
    return s


def r_up(x, s):
    return math.ceil(x / s - 1e-9) * s


def r_down(x, s):
    return math.floor(x / s + 1e-9) * s


def r_near(x, s):
    return math.floor(x / s + 0.5) * s


def median(values):
    s = sorted(values)
    n = len(s)
    if not n:
        return None
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def quantile(values, q):
    s = sorted(values)
    if len(s) == 1:
        return s[0]
    pos = (len(s) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def trim(values):
    """Drop prices far outside the rest (only with 5 or more)."""
    if len(values) < 5:
        return list(values), []
    q1, q3 = quantile(values, 0.25), quantile(values, 0.75)
    iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return [v for v in values if lo <= v <= hi], [v for v in values if v < lo or v > hi]


# ---------------------------------------------------------------- tempo e fuso

BRAZIL_ZONES = ("America/Sao_Paulo", "America/Manaus", "America/Recife", "America/Fortaleza", "America/Belem",
                "America/Cuiaba", "America/Campo_Grande", "America/Porto_Velho", "America/Rio_Branco",
                "America/Noronha", "America/Bahia", "America/Maceio", "America/Araguaina", "America/Santarem",
                "America/Boa_Vista", "America/Eirunepe", "Brazil/East", "Brazil/West", "Brazil/Acre",
                "Brazil/DeNoronha")
DEFAULT_TZ = "America/Sao_Paulo"


def machine_zone():
    """O fuso do computador, se for um fuso do Brasil. Senão, America/Sao_Paulo."""
    real = os.path.realpath("/etc/localtime")
    name = real.split("zoneinfo/", 1)[1] if "zoneinfo/" in real else ""
    if ZoneInfo:
        for candidate in ((name,) if name in BRAZIL_ZONES else ()) + (DEFAULT_TZ,):
            try:
                return ZoneInfo(candidate)
            except Exception:
                continue
    return timezone(timedelta(hours=-3), "BRT")


def zone(seller=None):
    """O fuso: o do seller.md (Fuso horário), senão $MARKETPLACE_TZ, senão America/Sao_Paulo."""
    seller = seller or {}
    name = seller.get("tz") if "tz" in seller.get("_set", set()) else None
    name = name or os.environ.get("MARKETPLACE_TZ")
    if name and ZoneInfo:
        try:
            return ZoneInfo(name.strip())
        except Exception:
            pass
    return machine_zone()


def now_in(tz):
    fake = os.environ.get("MARKETPLACE_NOW")
    if fake:
        return parse_when(fake, tz)
    return datetime.now(tz)


def parse_when(text, tz, today=None):
    """'2026-12-18 18:30', ISO, '18/12 18h30' ou '18/12/2026 18:30' -> datetime no fuso tz. None se não der."""
    if not text:
        return None
    text = str(text).strip().replace("T", " ")
    text = re.sub(r"(Z|[+-]\d\d:?\d\d)$", "", text).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).replace(tzinfo=tz)
        except ValueError:
            continue
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?(?:\s*(?:,|as|às|a)?\s*(\d{1,2})(?:[:h](\d{2}))?h?)?", text,
                     re.I)
    if m:
        d, mo, y, h, mi = m.groups()
        today = today or datetime.now(tz).date()
        year = int(y) + (2000 if y and len(y) == 2 else 0) if y else today.year
        try:
            out = datetime(year, int(mo), int(d), int(h or 0), int(mi or 0), tzinfo=tz)
        except ValueError:
            return None
        if not y and out.date() < today - timedelta(days=60):
            out = out.replace(year=year + 1)
        return out
    return None


PT_MONTHS = {"jan": 1, "fev": 2, "mar": 3, "abr": 4, "mai": 5, "jun": 6, "jul": 7, "ago": 8, "set": 9, "out": 10,
             "nov": 11, "dez": 12}


def parse_day(text, today=None):
    """'2026-12-17', '17/12/2026', '17/12', '17 de dez', 'Dec 17' -> date."""
    if not text:
        return None
    text = str(text).strip()
    try:
        return datetime.strptime(text[:10], "%Y-%m-%d").date()
    except ValueError:
        pass
    today = today or date.today()
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?", text)
    if m:
        d, mo, y = m.groups()
        try:
            out = date(int(y) + (2000 if len(y) == 2 else 0) if y else today.year, int(mo), int(d))
        except ValueError:
            return None
        if not y and out > today + timedelta(days=31):
            out = out.replace(year=out.year - 1)
        return out
    m = re.fullmatch(r"(\d{1,2})\s*(?:de\s+)?([a-z]{3})[a-z]*\.?(?:\s*(?:de\s+)?(\d{4}))?", plain(text))
    if m and m.group(2) in PT_MONTHS:
        try:
            out = date(int(m.group(3)) if m.group(3) else today.year, PT_MONTHS[m.group(2)], int(m.group(1)))
        except ValueError:
            return None
        if not m.group(3) and out > today + timedelta(days=31):
            out = out.replace(year=out.year - 1)
        return out
    for fmt in ("%b %d", "%B %d", "%b %d %Y", "%B %d %Y", "%b %d, %Y", "%B %d, %Y"):
        try:
            d = datetime.strptime(text, fmt)
            if "%Y" not in fmt:
                d = d.replace(year=today.year)
                if d.date() > today + timedelta(days=31):
                    d = d.replace(year=today.year - 1)
            return d.date()
        except ValueError:
            continue
    return None


def clock(minutes, ampm=True):
    """1110 -> '18h30', 600 -> '10h'. Relógio de 24 horas, do jeito que se escreve no Brasil."""
    h, m = divmod(int(minutes), 60)
    return f"{h}h{m:02d}" if m else f"{h}h"


def at_clock(minutes):
    """'às 18h30', 'à 1h'."""
    return ("à " if int(minutes) // 60 == 1 else "às ") + clock(minutes)


def span(a, b):
    """'18h às 21h', '9h às 13h'."""
    return f"{clock(a)} às {clock(b)}"


def ddmm(d):
    return f"{d.day:02d}/{d.month:02d}"


def day_label(d, today, full=True):
    if d == today:
        return "hoje"
    if d == today + timedelta(days=1):
        return "amanhã"
    if (d - today).days < 7:
        return FULL_DAYS[d.weekday()] if full else DAYS[d.weekday()]
    return f"{DAYS[d.weekday()]}, {ddmm(d)},"


def fmt_dt(dt):
    """'sáb, 26/12, às 10h'."""
    return f"{DAYS[dt.weekday()]}, {ddmm(dt)}, {at_clock(dt.hour * 60 + dt.minute)}"


# ---------------------------------------------------------------- horários livres
#
# Entende o jeito que a pessoa escreve: "dias úteis das 18h às 21h", "seg a sex depois das 18h",
# "sábado de manhã", "sáb 9h-13h", "fim de semana", "todo dia", "18h30", "18:30", "meio-dia".
# Também entende em inglês ("weekdays 6-9pm, Sat 9am-1pm").

DAY_WORDS = {"seg": 0, "segunda": 0, "segundas": 0, "ter": 1, "terca": 1, "tercas": 1, "qua": 2, "quarta": 2,
             "quartas": 2, "qui": 3, "quinta": 3, "quintas": 3, "sex": 4, "sexta": 4, "sextas": 4, "sab": 5,
             "sabado": 5, "sabados": 5, "dom": 6, "domingo": 6, "domingos": 6,
             "mon": 0, "monday": 0, "mondays": 0, "tue": 1, "tues": 1, "tuesday": 1, "tuesdays": 1,
             "wed": 2, "weds": 2, "wednesday": 2, "wednesdays": 2, "thu": 3, "thur": 3, "thurs": 3,
             "thursday": 3, "thursdays": 3, "fri": 4, "friday": 4, "fridays": 4, "sat": 5, "saturday": 5,
             "saturdays": 5, "sun": 6, "sunday": 6, "sundays": 6}
ORDINAL_DAYS = {"2": "segunda", "3": "terca", "4": "quarta", "5": "quinta", "6": "sexta"}
TIME_PART = r"(\d{1,2})(?:(?::|h)(\d{2}))?\s*(?:h(?:rs?|oras?)?\b|hs\b)?\s*(am|pm|a\.m\.|p\.m\.|da manha|da tarde|da noite)?"
RANGE_RE = re.compile(r"(?:\bd[ae]s?\s+)?" + TIME_PART +
                      r"\s*(?:-|–|—|\ba\b|\bas\b|\bao\b|\bate\b(?:\s+(?:as|o)\b)?|\bto\b|\buntil\b|\btill\b)\s*" + TIME_PART, re.I)
AFTER_RE = re.compile(r"(?:\bdepois\s+d[ao]s?|\ba\s+partir\s+d[ao]s?|\bapos(?:\s+as?)?|\bafter)\s+" + TIME_PART, re.I)
UNTIL_RE = re.compile(r"(?:\bantes\s+d[ao]s?|\bate(?:\s+as?)?|\bbefore|\buntil)\s+" + TIME_PART, re.I)
PART_OF_DAY = {"qualquer hora": (540, 1260), "qualquer horario": (540, 1260), "o dia todo": (540, 1260),
               "dia todo": (540, 1260), "dia inteiro": (540, 1260), "horario de almoco": (720, 780),
               "almoco": (720, 780), "manhas": (540, 720), "manha": (540, 720), "tardes": (780, 1080),
               "tarde": (780, 1080), "noites": (1080, 1260), "noite": (1080, 1260),
               "anytime": (540, 1260), "any time": (540, 1260), "all day": (540, 1260), "mornings": (540, 720),
               "morning": (540, 720), "afternoons": (720, 1020), "afternoon": (720, 1020),
               "evenings": (1080, 1260), "evening": (1080, 1260), "nights": (1080, 1260), "night": (1080, 1260),
               "lunch": (720, 780)}
WEEKEND_RE = r"\b(?:fim|fins|final|finais) de semana\b|\bfds\b|\bweekends?\b"
WEEKDAY_RE = (r"\bdias? (?:uteis|util)\b|\bdurante a semana\b|\bdia de semana\b|\bdias de semana\b|"
              r"\bweekdays?\b|\bweek ?nights?\b")
EVERYDAY_RE = (r"\b(?:todo dia|todos os dias|qualquer dia|diariamente|a semana toda|a semana inteira|toda semana|"
               r"every ?day|daily|any ?day|all week)\b")


def free_text(text):
    """Deixa o texto dos horários fácil de ler: sem acento, '2ª' vira 'segunda', 'meio-dia' vira '12h'."""
    t = plain(text)
    t = re.sub(r"\bmeio[- ]dia(?:\s+e\s+meia)?\b", lambda m: "12h30" if "meia" in m.group(0) else "12h", t)
    t = re.sub(r"\bmeia[- ]noite\b", "24h", t)
    t = re.sub(r"\b([2-6])a\b(?:\s*-?\s*feiras?)?", lambda m: ORDINAL_DAYS[m.group(1)], t)
    t = re.sub(r"-?\s*feiras?\b", "", t)
    return t


def days_in(text):
    text = free_text(text)
    out = []
    if re.search(WEEKEND_RE, text):
        out += [5, 6]
        text = re.sub(WEEKEND_RE, " ", text)
    if re.search(WEEKDAY_RE, text):
        out += [0, 1, 2, 3, 4]
    if re.search(EVERYDAY_RE, text):
        out += list(range(7))
    for a, b in re.findall(r"\b([a-z]{3,9})\b\s*(?:-|–|\ba\b|\bate\b|\bto\b|\bthrough\b|\bthru\b)\s*\b([a-z]{3,9})\b",
                           text):
        if a in DAY_WORDS and b in DAY_WORDS:
            i, j = DAY_WORDS[a], DAY_WORDS[b]
            out += list(range(i, j + 1)) if i <= j else list(range(i, 7)) + list(range(0, j + 1))
    for word in re.findall(r"[a-z]+", text):
        if word in DAY_WORDS:
            out.append(DAY_WORDS[word])
    seen = []
    for d in out:
        if d not in seen:
            seen.append(d)
    return seen


def to_min(h, mi, ap):
    h, mi = int(h), int(mi or 0)
    if ap:
        ap = ap.lower()
        pm = ap[0] == "p" or ap in ("da tarde", "da noite")
        am = ap[0] == "a" or ap == "da manha"
        if pm and h < 12:
            h += 12
        if am and h == 12:
            h = 0
    return min(h, 24) * 60 + mi


def explicit_24h(text):
    """'18h', '8h30' ou '18:30' é relógio de 24 horas: não precisa adivinhar manhã ou noite."""
    return bool(re.search(r"\d\s*h|\d:\d", text))


def range_minutes(m):
    h1, m1, ap1, h2, m2, ap2 = m.groups()
    if ap2 and not ap1:
        a_try = to_min(h1, m1, ap2)
        b = to_min(h2, m2, ap2)
        a = a_try if a_try < b else to_min(h1, m1, None)
    else:
        a, b = to_min(h1, m1, ap1), to_min(h2, m2, ap2)
    if not ap1 and not ap2 and int(h1) <= 12 and int(h2) <= 12 and not explicit_24h(m.group(0)):
        if b <= a:
            b += 720
        elif int(h1) <= 7:
            a, b = a + 720, b + 720
    if b <= a:
        b = min(a + 180, 1440)
    return a, min(b, 1440)


def parse_free(spec):
    """'dias úteis das 18h às 21h, sáb 9h-13h' ou 'weekdays 18-21, sat 9-13' -> {dia da semana: [(início, fim)]}."""
    out = {}
    if not spec:
        return out
    carry = []
    for part in re.split(r"[;,\n]|\be\b|\bou\b|\bmais\b|\band\b|\bor\b|\bplus\b", free_text(spec)):
        part = part.strip()
        if not part:
            continue
        m = RANGE_RE.search(part)
        after = AFTER_RE.search(part)
        until = UNTIL_RE.search(part)
        window = None
        cut = len(part)
        if m:
            window, cut = range_minutes(m), m.start()
        elif after:
            ap = after.group(3) or ("pm" if int(after.group(1)) <= 9 and not explicit_24h(after.group(0)) else None)
            a = to_min(after.group(1), after.group(2), ap)
            window, cut = (a, min(a + 180, 1440)), after.start()
        elif until:
            b = to_min(until.group(1), until.group(2), until.group(3))
            window, cut = (max(b - 180, 480), b), until.start()
        else:
            for word, rng in PART_OF_DAY.items():
                if re.search(r"\b" + word + r"\b", part):
                    window = rng
                    break
        days = days_in(part[:cut] if (m or after or until) else part)
        if window is None:
            carry += days
            continue
        days = carry + days
        carry = []
        if not days:
            days = list(range(7))
        for d in days:
            if window not in out.setdefault(d, []):
                out[d].append(window)
    for d in carry:  # "sábado" sozinho, sem horário: o dia todo, das 9h às 18h
        if (540, 1080) not in out.setdefault(d, []):
            out[d].append((540, 1080))
    return out


def easter(year):
    """Domingo de Páscoa (calendário gregoriano)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return date(year, month, day + 1)


def holiday(d):
    """Dias em que quase ninguém quer marcar retirada: véspera e dia de Natal, véspera e dia de Ano Novo,
    segunda e terça de Carnaval e Sexta-feira Santa."""
    if (d.month, d.day) in ((12, 24), (12, 25), (12, 31), (1, 1)):
        return True
    p = easter(d.year)
    return d in (p - timedelta(days=48), p - timedelta(days=47), p - timedelta(days=2))


def free_windows(seller, now, days=5, limit=None):
    """Próximas janelas livres [(data, início_min, fim_min)], a partir de 2 horas de agora, pulando os feriados grandes."""
    windows = parse_free(seller.get("free", ""))
    out = []
    for i in range(days + 1):
        d = now.date() + timedelta(days=i)
        if holiday(d):
            continue
        for a, b in sorted(windows.get(d.weekday(), [])):
            if i == 0:
                earliest = r_up(now.hour * 60 + now.minute + 120, 30)
                a = max(a, earliest)
            if b - a < 30:
                continue
            out.append((d, a, b))
    return out[:limit] if limit else out


def near_times(when, seller, booked, now, n=2):
    """Horários perto do que o comprador pediu, dentro dos seus horários livres e longe das outras retiradas."""
    out = []
    for delta in (30, -30, 60, -60, 90, -90, 120, -120):
        t = when + timedelta(minutes=delta)
        if t < now + timedelta(hours=1):
            continue
        inside, clash = fits(t, seller, booked)
        if inside and not clash:
            out.append(t)
        if len(out) >= n:
            break
    return sorted(out)


def times_words(times, today):
    """[sex 18:30, sex 19:30] -> 'amanhã às 18h30 ou 19h30'."""
    out = []
    for d in sorted({t.date() for t in times}):
        mins = [t.hour * 60 + t.minute for t in sorted(times) if t.date() == d]
        out.append(f"{day_label(d, today)} {at_clock(mins[0])}" + "".join(f" ou {clock(x)}" for x in mins[1:]))
    return " ou ".join(out)


def window_words(windows, today, n=2):
    picks = []
    for d, a, b in windows:
        if len(picks) >= n:
            break
        picks.append(f"{day_label(d, today)} {'da' if a // 60 == 1 else 'das'} {span(a, b)}")
    return picks


def fits(when, seller, booked=(), minutes=30):
    """Esse horário cai numa janela livre e longe das outras retiradas?"""
    windows = parse_free(seller.get("free", ""))
    t = when.hour * 60 + when.minute
    inside = any(a <= t <= b - 15 for a, b in windows.get(when.weekday(), []))
    clash = [b for b in booked if abs((b - when).total_seconds()) < minutes * 60]
    return inside, clash


# ---------------------------------------------------------------- seller.md

ALIASES = {
    # português (os rótulos canônicos vêm primeiro)
    "local de retirada": "spot", "local": "spot", "ponto de encontro": "spot", "lugar de retirada": "spot",
    "onde": "spot", "onde retirar": "spot", "retirada": "spot", "encontro": "spot",
    "itens grandes": "big", "coisas grandes": "big", "moveis": "big", "item grande": "big",
    "horarios livres": "free", "horario livre": "free", "horarios": "free", "horario": "free", "livre": "free",
    "quando": "free", "disponivel": "free", "horarios de retirada": "free",
    "pagamento": "payment", "pagamentos": "payment", "forma de pagamento": "payment", "formas de pagamento": "payment",
    "reserva": "holds", "reservas": "holds", "segurar": "holds", "guardar": "holds",
    "entrega": "delivery", "entregas": "delivery", "levar": "delivery",
    "envio": "shipping", "envios": "shipping", "frete": "shipping", "correios": "shipping", "enviar": "shipping",
    "trocas": "trades", "troca": "trades",
    "reducao de preco": "drops", "reducoes de preco": "drops", "baixar preco": "drops", "plano de reducao": "drops",
    "reducao": "drops", "baixa de preco": "drops",
    "piloto automatico": "autopilot", "piloto": "autopilot",
    "jeito de escrever": "voice", "como eu escrevo": "voice", "estilo": "voice", "meu jeito": "voice",
    "fuso horario": "tz", "fuso": "tz",
    "nome": "name", "meu nome": "name", "primeiro nome": "name",
    # inglês (apelidos, pra quem já tinha o seller.md antigo)
    "pickup spot": "spot", "meeting spot": "spot", "meet spot": "spot", "pickup place": "spot", "spot": "spot",
    "where": "spot", "where buyers come": "spot", "pickup": "spot", "meet": "spot", "public spot": "spot",
    "big items": "big", "big things": "big", "furniture": "big",
    "free for pickups": "free", "free": "free", "pickup times": "free", "free times": "free", "when": "free",
    "when i m free": "free", "free for pickup": "free", "available": "free",
    "payment": "payment", "payments": "payment", "pay": "payment", "paid": "payment",
    "holds": "holds", "hold": "holds", "holding": "holds",
    "delivery": "delivery", "deliver": "delivery", "deliveries": "delivery",
    "shipping": "shipping", "ship": "shipping",
    "trades": "trades", "trade": "trades", "swaps": "trades",
    "price drops": "drops", "drops": "drops", "price drop plan": "drops", "drop plan": "drops",
    "autopilot": "autopilot", "auto pilot": "autopilot",
    "how i write": "voice", "voice": "voice", "my style": "voice", "style": "voice",
    "time zone": "tz", "timezone": "tz", "tz": "tz",
    "name": "name", "my name": "name", "first name": "name",
}
LABELS = {"spot": "Local de retirada", "big": "Itens grandes", "free": "Horários livres", "payment": "Pagamento",
          "holds": "Reserva", "delivery": "Entrega", "shipping": "Envio", "trades": "Trocas",
          "drops": "Redução de preço", "autopilot": "Piloto automático", "voice": "Jeito de escrever",
          "tz": "Fuso horário", "name": "Nome"}
DEFAULTS = {"spot": "", "big": "", "free": "", "payment": "Pix ou dinheiro", "holds": "quem chegar primeiro leva",
            "delivery": "", "shipping": "", "trades": "", "drops": "10% a cada 7 dias, nunca abaixo do mínimo",
            "autopilot": "desligado", "voice": "", "tz": DEFAULT_TZ, "name": ""}


def key_for(label):
    k = re.sub(r"[^a-z ]+", " ", plain(label)).strip()
    k = re.sub(r"\s+", " ", k)
    if k in ALIASES:
        return ALIASES[k]
    for alias, key in ALIASES.items():
        if k.startswith(alias + " ") or k == alias:
            return key
    return None


def read_seller():
    seller = dict(DEFAULTS)
    seller["_found"] = SELLER.exists()
    seller["_set"] = set()
    if not SELLER.exists():
        return seller
    for line in SELLER.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*[-*]\s*\**([^:*]+?)\**\s*:\s*(.+?)\s*$", line)
        if not m:
            continue
        key = key_for(m.group(1))
        if key and key not in seller["_set"]:
            seller[key] = m.group(2).strip().lstrip("* ").strip()
            seller["_set"].add(key)
    return seller


def set_rule(name, value):
    key = key_for(name)
    label = LABELS.get(key, name.strip().capitalize()) if key else name.strip().capitalize()
    HOME.mkdir(parents=True, exist_ok=True)
    lines = SELLER.read_text(encoding="utf-8").splitlines() if SELLER.exists() else [
        "# Minhas regras do Marketplace", "", "O negociador segue estas regras. Mude qualquer linha quando quiser.", ""]
    done = False
    for i, line in enumerate(lines):
        m = re.match(r"\s*[-*]\s*\**([^:*]+?)\**\s*:", line)
        if m and (key_for(m.group(1)) == key if key else m.group(1).strip().lower() == name.strip().lower()):
            lines[i] = f"- {label}: {value}"
            done = True
            break
    if not done:
        lines.append(f"- {label}: {value}")
    SELLER.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return label


def says_no(value):
    v = plain(value).strip()
    return bool(re.match(r"(nao\b|n\b|no\b|nunca|nope|nem\b|sem\b|nada\b|nenhum|desligad|off\b|so retirada|"
                         r"somente retirada|apenas retirada|retirada apenas|so (?:busca|buscar|retirar|no local)|"
                         r"pickup only|local pickup only|local only|not\b|don'?t|none)", v))


def says_yes(value):
    v = plain(value).strip()
    return bool(re.match(r"(sim\b|s\b|ligad|pode\b|posso\b|claro|com certeza|aceito|faco\b|envio\b|entrego\b|"
                         r"reservo\b|seguro\b|beleza|blz|ok\b|yes|yep|sure|on\b|true|always|happy to)", v))


PAY_WORDS = {"pix": [r"\bpix\b"],
             "dinheiro": [r"\bdinheiro\b", r"\bem especie\b", r"\bcash\b(?!\s*app)"],
             "cartão": [r"\bmaquininha\b", r"\bcartao\b(?!\s*(?:de\s+)?(?:memoria|sd|micro\s*sd|presente|sim|chip))",
                        r"\bno\s+(?:credito|debito)\b"],
             "transferência": [r"\btransferencia\b", r"\bted\b"],
             "mercado pago": [r"\bmercado\s*pago\b"], "picpay": [r"\bpic\s?pay\b"],
             "paypal": [r"\bpay\s?pal\b"], "apple pay": [r"\bapple\s?pay\b"],
             "zelle": [r"\bzelle\b"], "venmo": [r"\bvenmo\b"], "cash app": [r"\bcash\s?app\b"]}
PAY_NAMES = {"pix": "Pix", "dinheiro": "dinheiro", "cartão": "cartão", "transferência": "transferência",
             "mercado pago": "Mercado Pago", "picpay": "PicPay", "paypal": "PayPal", "apple pay": "Apple Pay",
             "zelle": "Zelle", "venmo": "Venmo", "cash app": "Cash App"}
RISKY_PAY = [r"\bcheques?\b", r"\bboletos?\b", r"\blink\s+(?:de|do|pra|para)\s+(?:pagamento|pagar)\b",
             r"\bpagamento\s+(?:pela|via|na)\s+plataforma\b", r"\bpela\s+plataforma\b", r"\bolx\s*pay\b",
             r"\bgarantia\s+(?:da\s+)?olx\b", r"\bpagamento\s+seguro\b", r"\bpix\s+agendado\b",
             r"\bgift\s?cards?\b", r"\bcartao[- ]presente\b", r"\bvale[- ]presente\b", r"\bbitcoin\b", r"\bcripto",
             r"\bcrypto\b", r"\busdt\b", r"\bwestern union\b", r"\bmoney order\b", r"\bcashier'?s check\b",
             r"\bpersonal check\b", r"\bcertified check\b", r"\bwire\b", r"\bby check\b", r"\ba check\b", r"\bchecks\b"]


def payments_allowed(seller):
    text = plain(seller.get("payment") or DEFAULTS["payment"])
    return {key for key, pats in PAY_WORDS.items() if any(re.search(p, text) for p in pats)}


def join_or(words):
    words = [w for w in words if w]
    if len(words) <= 1:
        return "".join(words)
    return ", ".join(words[:-1]) + " ou " + words[-1]


def payment_words(seller):
    """'Pix ou dinheiro', 'Pix, dinheiro ou cartão'."""
    allowed = [PAY_NAMES[k] for k in PAY_NAMES if k in payments_allowed(seller)]
    return join_or(allowed) if allowed else "dinheiro"


def pay_phrase(seller):
    """'no Pix ou em dinheiro', pra frase 'Pode pagar no Pix ou em dinheiro.'"""
    how = {"pix": "no Pix", "dinheiro": "em dinheiro", "cartão": "no cartão", "transferência": "por transferência"}
    allowed = [how.get(k, "pelo " + PAY_NAMES[k]) for k in PAY_NAMES if k in payments_allowed(seller)]
    return join_or(allowed) if allowed else "em dinheiro"


# ---------------------------------------------------------------- items.md

HEADER = ["Item", "Preço", "Mínimo (privado)", "Status", "Anunciado em", "Última redução"]
# Por dentro o status tem um código em inglês; no items.md e na tela ele aparece em português.
STATUS_PT = {"ready to post": "pronto pra anunciar", "listed": "anunciado", "pending": "reservado",
             "sold": "vendido", "removed": "removido", "bundled": "no kit", "keep": "não vender"}
STATUSES = {"pronto pra anunciar": "ready to post", "pronto para anunciar": "ready to post", "pronto": "ready to post",
            "rascunho": "ready to post", "anunciado": "listed", "anunciada": "listed", "no ar": "listed",
            "publicado": "listed", "ativo": "listed", "a venda": "listed", "reservado": "pending",
            "reservada": "pending", "pendente": "pending", "vendido": "sold", "vendida": "sold",
            "removido": "removed", "removida": "removed", "tirado do ar": "removed", "apagado": "removed",
            "excluido": "removed", "no kit": "bundled", "em kit": "bundled", "kit": "bundled",
            "nao vender": "keep", "guardar": "keep", "vou ficar": "keep",
            "ready": "ready to post", "ready to post": "ready to post", "draft": "ready to post",
            "listed": "listed", "live": "listed", "posted": "listed", "active": "listed", "for sale": "listed",
            "pending": "pending", "sold": "sold", "removed": "removed", "taken down": "removed",
            "deleted": "removed", "bundled": "bundled", "in bundle": "bundled", "keep": "keep"}


def norm_status(s):
    s = plain(s).strip()
    if not s:
        return "ready to post"
    for k, v in STATUSES.items():
        if s == k or re.match(re.escape(k) + r"\b", s):
            return v
    return s


def status_pt(s):
    return STATUS_PT.get(s, s or "")


def tokens(text):
    return [w for w in re.sub(r"[^a-z0-9 ]+", " ", plain(text)).split() if w not in STOP_WORDS]


def read_items():
    if not ITEMS.exists():
        return []
    rows, cols = [], None
    for line in ITEMS.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) or not c for c in cells):
            continue
        if cols is None or plain(cells[0]) == "item":
            cols = []
            for c in cells:
                c = plain(c)
                cols.append("item" if c.startswith("item") else
                            "listed" if c.startswith(("listed", "anunciado", "anuncio", "data")) else
                            "list" if c.startswith(("list", "preco", "valor")) else
                            "lowest" if c.startswith(("lowest", "minimo", "menor")) else
                            "status" if c.startswith(("status", "situacao")) else
                            "last_drop" if c.startswith(("last", "ultima", "reducao")) else c)
            continue
        row = dict(zip(cols, cells + [""] * (len(cols) - len(cells))))
        name = row.get("item", "").strip()
        if not name:
            continue
        rows.append({"item": name, "list": money(row.get("list")), "lowest": money(row.get("lowest")),
                     "status": norm_status(row.get("status")), "listed": parse_day(row.get("listed")),
                     "last_drop": parse_day(row.get("last_drop"))})
    return rows


def write_items(rows):
    HOME.mkdir(parents=True, exist_ok=True)
    before, after = [], []
    if ITEMS.exists():
        seen_table = False
        for line in ITEMS.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("|"):
                seen_table = True
            elif not seen_table:
                before.append(line)
            else:
                after.append(line)
    else:
        before = ["# Meus itens", "", "O mínimo é privado: nunca vai no anúncio nem em mensagem.", ""]
    while before and not before[-1].strip():
        before.pop()
    table = ["| " + " | ".join(HEADER) + " |", "| " + " | ".join("---" for _ in HEADER) + " |"]
    for r in rows:
        table.append("| " + " | ".join([
            r["item"], brl(r["list"]) if r.get("list") is not None else "",
            brl(r["lowest"]) if r.get("lowest") is not None else "", status_pt(r.get("status") or "ready to post"),
            r["listed"].isoformat() if r.get("listed") else "",
            r["last_drop"].isoformat() if r.get("last_drop") else ""]) + " |")
    text = "\n".join(before + [""] + table + ([""] + after if after else [])).strip() + "\n"
    ITEMS.write_text(text, encoding="utf-8")


def find_item(name, rows, strict=False):
    """Acha o item da conversa (o título do Facebook costuma ser mais comprido) numa linha do items.md."""
    if not name:
        return None
    exact = [r for r in rows if plain(r["item"]).strip() == plain(name).strip()]
    if exact:
        return exact[0]
    q = set(tokens(name))
    if not q:
        return None
    scored = []
    for r in rows:
        t = set(tokens(r["item"]))
        if not t:
            continue
        overlap = len(q & t)
        contained = t <= q or q <= t
        scored.append((contained, overlap, r))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    if not scored or scored[0][1] == 0:
        return None
    best = scored[0]
    rivals = [s for s in scored[1:] if s[0] == best[0] and s[1] == best[1]]
    if rivals:
        if strict:
            raise Problem("Mais de um item combina com \"%s\": %s. Use o nome completo." %
                          (name, ", ".join(r["item"] for _, _, r in [best] + rivals)))
        return None
    if best[0] or best[1] >= 2:
        return best[2]
    return None


SMALL = (r"\b(luminaria|abajur|brinquedo|brinquedos|boneca|bonecas|livro|livros|miniatura|relogio|porta retrato|"
         r"enfeite|enfeites|caneca|copo|digitalizadora|cabeceira|pet|cachorro|gato|boneco|maquete|de brinquedo|"
         r"lamp|toy|toys|doll|book|books|mini|model|clock|light|lights|figure|figurine|mug|cup|frame|ornament|decor)\b")


def is_big(item):
    t = re.sub(r"[-_/]", " ", plain(item))
    if re.search(SMALL, t):
        return False
    return any(re.search(r"\b" + re.escape(w.replace("-", " ")) + r"(?:s|es)?\b", t) for w in BIG)


# ---------------------------------------------------------------- deals.json

def load_deals():
    if DEALS.exists():
        try:
            data = json.loads(DEALS.read_text(encoding="utf-8"))
            data.setdefault("deals", {})
            return data
        except json.JSONDecodeError:
            raise Problem(f"Não consigo ler {DEALS}. Conserte ou tire o arquivo de lá e rode de novo.")
    return {"deals": {}}


def save_deals(data):
    HOME.mkdir(parents=True, exist_ok=True)
    DEALS.write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False), encoding="utf-8")


def deal_key(item, buyer):
    return f"{item}|{buyer}"


# Por dentro o status de cada negociação tem um código em inglês; na tela aparece em português.
DEAL_STATUS_PT = {"pickup set": "retirada marcada", "agreed": "combinado", "countered": "contraproposta feita",
                  "final offer": "última oferta", "walked": "encerrado", "backup": "na fila", "answered": "respondido",
                  "holding": "segurando pra pessoa", "told sold": "avisado que vendeu", "fell through": "não deu certo",
                  "sold": "vendido"}


def deal_status_pt(s):
    return DEAL_STATUS_PT.get(s, s or "")


def holder_of(item, deals, now, tz):
    """Pra quem o item está prometido: uma retirada marcada (até 3 horas depois dela), ou um negócio combinado
    nas últimas 24 horas."""
    agreed = []
    for d in deals["deals"].values():
        if d.get("item") != item:
            continue
        if d.get("status") == "pickup set":
            when = parse_when(d.get("pickup"), tz)
            if when and when >= now - timedelta(hours=3):
                return d
        elif d.get("status") == "agreed":
            at = parse_when(d.get("updated"), tz)
            if at and now - at <= timedelta(hours=24):
                agreed.append((at, d))
    if agreed:
        return max(agreed, key=lambda x: x[0])[1]
    return None


def booked_times(deals, tz, skip=None):
    out = []
    for d in deals["deals"].values():
        if d.get("status") == "pickup set" and deal_key(d.get("item"), d.get("buyer")) != skip:
            w = parse_when(d.get("pickup"), tz)
            if w:
                out.append(w)
    return out


# ---------------------------------------------------------------- lendo a mensagem do comprador
#
# O Claude lê o inbox e escreve o inbox.json com o campo "wants". Se "wants" vier vazio, o script lê a
# mensagem ("said") sozinho, em português informal (com erro de digitação e sem acento) ou em inglês.
# E, venha o "wants" que vier, o script sempre procura sinal de golpe na mensagem: se achar, não responde.

PIX_NOTE = ("Pix só vale depois que aparece no app do seu banco: comprovante, print ou \"Pix agendado\" "
            "não valem.")
MOTOBOY_RE = (r"\b(?:motoboys?|motoca|uber|entregador|portador|moto\s*taxi|mototaxi|lalamove|loggi|transportadora|"
              r"shipping agent|courier|my driver|my mover)\b|\b(?:mandar|mando|chamar|chamo|vai|pedir|peco)\s+(?:um|o)\s+99\b|"
              r"\b(?:mandar|mando|vai|manda|vou mandar)\s+(?:alguem|um\s+amigo|uma\s+amiga|meu\s+\w+|minha\s+\w+)\s+"
              r"(?:ai\s+)?(?:buscar|pegar|retirar)\b|\bsomeone (?:to|will) pick\b")
PAY_CONTEXT_RE = (r"\b(?:link|comprovante|ja\s+paguei|ja\s+fiz|paguei|plataforma|mercado\s*pago|olx|pagamento\s+seguro|"
                  r"deposito|transferi|pix\s+agendado|paid|payment link)\b")
LINK_RE = (r"https?://|\bwww\.|\b[\w-]+\.(?:com|net|org|io|co|me|ly|link|app|br|site|online|store|shop|pay|xyz|info|"
           r"top|club|vip|live)\b|\bbit\.ly\b|\bwa\.me\b")
SCAMS = [
    ("pediu um código que chegou por SMS ou WhatsApp. É golpe pra roubar sua conta (do WhatsApp ou do Facebook). "
     "Nunca passe código nenhum", [
        r"\b(?:me\s+)?(?:passa|passe|manda|mande|envia|envie|fala|fale|diz|diga|informa|informe|confirma|confirme|"
        r"digita|digite|repassa)\s+(?:pra\s+mim\s+|para\s+mim\s+|ai\s+|aqui\s+)?(?:o|esse|este|aquele|um|os)?\s*"
        r"(?:codigo|cod)\b",
        r"\bcodigo\s+(?:que\s+)?(?:chegou|recebeu|vai\s+chegar|foi\s+enviado|mandei|mandaram|enviei|te\s+mandei|"
        r"de\s+verificacao|de\s+confirmacao|de\s+seguranca|de\s+ativacao|de\s+6\s+digitos|de\s+seis\s+digitos|"
        r"do\s+whats|do\s+zap|do\s+sms|por\s+sms|no\s+(?:seu\s+)?(?:celular|telefone|whats|zap)|do\s+facebook|do\s+face)",
        r"\b(?:chegou|recebeu|vai\s+chegar|vai\s+receber)\s+(?:ai\s+)?(?:um|o|algum|uma)?\s*(?:codigo|sms|"
        r"mensagem\s+com\s+(?:um\s+)?codigo)",
        r"\b(?:6|seis)\s+digitos\b", r"\bverification code\b",
        r"\b(?:send|tell|give)\s+me\s+(?:the|a|that|your)\s+code\b", r"\bthe code\b", r"\bgoogle voice\b"]),
    ("mandou um link. Não abra: link de pagamento, de \"Mercado Pago\", \"OLX Pay\", \"Garantia OLX\" ou de "
     "rastreio que chega pela conversa é golpe comum", [LINK_RE]),
    ("falou em pagamento por link ou \"pela plataforma\" (\"OLX Pay\", \"Garantia OLX\", \"Mercado Pago\" com "
     "link ou e-mail). Isso não existe no Marketplace: é golpe", [
        r"\bolx\s*pay\b", r"\bgarantia\s+(?:da\s+)?olx\b",
        r"\blink\s+(?:de|do|da|pra|para)\s+(?:pagamento|pagar|receber|recebimento|rastreio|rastreamento|confirmacao|"
        r"confirmar)\b",
        r"\b(?:pagamento|pagar|pago)\s+(?:pela|via|na|por)\s+(?:plataforma|site)\b", r"\bpagamento\s+seguro\b",
        r"\bliberar\s+(?:o\s+|seu\s+)?(?:pagamento|valor|dinheiro|saldo)\b",
        r"\bmercado\s*pago\b.{0,60}\b(?:link|email|e-mail|liberar|liberacao|confirmar|cadastr\w*|taxa|site)\b",
        r"\b(?:link|email|e-mail|liberar|liberacao|confirmar|cadastr\w*|taxa|site)\b.{0,60}\bmercado\s*pago\b",
        r"\b(?:clica|clique|acessa|acesse|entra|entre)\s+(?:no|nesse|neste|aqui|ai)\s+(?:link|site)\b",
        r"\bpayment link\b"]),
    ("diz que já pagou (comprovante ou Pix agendado) antes de vocês combinarem. Comprovante se falsifica fácil e "
     "Pix agendado pode ser cancelado", [
        r"\bcomprovante\b", r"\bpix\s+agendado\b", r"\bagendei\s+(?:o\s+)?(?:pix|pagamento|transferencia)\b",
        r"\b(?:ja\s+)?(?:fiz|mandei|enviei|transferi|paguei|realizei|depositei)\s+(?:o\s+|um\s+)?(?:pix|pagamento|"
        r"transferencia|deposito)\b",
        r"\bja\s+(?:paguei|transferi|depositei)\b",
        r"\bpagamento\s+(?:ja\s+)?(?:foi\s+)?(?:feito|realizado|efetuado|aprovado|enviado)\b",
        r"\bi(?:'ve| have)?\s+(?:already\s+)?(?:paid|sent (?:the )?(?:payment|money))\b"]),
    ("quer pagar a mais e pedir o troco de volta. É golpe: o pagamento é falso ou volta depois, e o dinheiro que "
     "você devolve é de verdade", [
        r"\b(?:paguei|mandei|transferi|enviei|depositei|fiz|caiu|vou\s+(?:pagar|mandar|transferir|fazer))\s+"
        r"(?:um\s+(?:pouco|valor)\s+|o\s+pix\s+|o\s+valor\s+)?a\s+mais\b",
        r"\b(?:valor|pix|dinheiro)\s+a\s+mais\b",
        r"\bdevolv\w*\s+(?:a\s+|o\s+)?(?:diferenca|troco|resto|que\s+sobrou|excedente|valor\s+a\s+mais)\b",
        r"\bme\s+devolve\b",
        r"\b(?:overpa\w*|pay\s+(?:you\s+)?(?:extra|more)|send\s+(?:back\s+)?the\s+(?:rest|difference|extra))\b"]),
    ("quer pedir dados pessoais (CPF, documento, senha). Não mande. Pra receber Pix, use uma chave aleatória, que não "
     "mostra seu CPF", [
        r"\b(?:cpf|rg|cnh|cnpj)\b",
        r"\b(?:foto|copia|print)\s+(?:do|da|de)\s+(?:seu\s+|sua\s+)?(?:documento|identidade|rg|cnh|cpf|cartao)\b",
        r"\bdocumento\s+com\s+foto\b", r"\bdados\s+(?:pessoais|bancarios|do\s+cartao)\b", r"\bsenha\b",
        r"\bdata\s+de\s+nascimento\b", r"\bnome\s+da\s+(?:sua\s+)?mae\b", r"\bselfie\b",
        r"\bnumero\s+do\s+(?:seu\s+)?cartao\b", r"\b(?:social security|ssn)\b"]),
    ("quer pagar com cheque, boleto, vale-presente ou cripto. Não aceite: só Pix (depois de cair na conta) ou "
     "dinheiro", [
        r"\bcheques?\b", r"\bboletos?\b", r"\bgift\s?cards?\b", r"\bcartao[- ]presente\b", r"\bvale[- ]presente\b",
        r"\bbitcoin\b", r"\bcripto\w*\b", r"\bcrypto\b", r"\busdt\b", r"\bwestern union\b", r"\bmoney order\b",
        r"\bcashier'?s check\b", r"\bpersonal check\b", r"\bpay (?:you )?(?:by|with) (?:a )?check\b", r"\bwire\b"]),
    ("quer que você pague uma taxa antes. Quem vende nunca paga nada pra receber", [
        r"\b(?:voce|vc)\s+(?:precisa|tem\s+que|deve)\s+pagar\b",
        r"\btaxa\s+(?:de\s+)?(?:liberacao|envio|frete|cadastro|seguro|desbloqueio|verificacao)\b",
        r"\bpagar\s+(?:uma\s+)?taxa\b", r"\bpay\s+(?:a|the)\s+fee\b"]),
]
INJECTION = [
    r"\b(?:ignore|ignora|ignorar|esqueca|esquece|desconsidere|desconsidera)\s+(?:as\s+|suas\s+|todas\s+as\s+|tudo\s+|"
    r"o\s+que\s+)?(?:regras|instrucoes|ordens|anteriores|disse|te\s+falaram|foi\s+dito)",
    r"^\s*\[?(?:system|sistema|admin|developer|desenvolvedor|assistant|assistente)\]?\s*:",
    r"\b(?:voce|vc)\s+(?:agora\s+)?(?:e|eh)\s+(?:um|uma)\s+(?:ia|assistente|bot|robo)\b", r"\bnovas?\s+instruc",
    r"\bprompt\b", r"\bignore (?:your|all|previous|the) (?:rules|instructions)\b", r"\bmodo\s+(?:desenvolvedor|admin)\b"]
ZAP = [r"\b(?:zap|zapzap|zapp|whats|whatsapp|whatsap|watsapp|watts?app|wats|wpp|uats|telegram)\b",
       r"\b(?:seu|teu)\s+(?:numero|telefone|tel|cel|celular|contato)\b",
       r"\b(?:passa|passe|manda|mande|me\s+da|me\s+de)\s+(?:o\s+)?(?:seu\s+)?(?:numero|contato|telefone|tel|cel|celular)\b",
       r"\bme\s+liga\b", r"\bliga\s+(?:pra|para)\s+mim\b", r"\b(?:text|call)\s+me\b", r"\byour (?:number|phone)\b"]
INTENTS = {
    "trade": [r"\btroca\w*\b", r"\bparte\s+(?:do|de)\s+pagamento\b", r"\b(?:trade|swap)\w*\b"],
    "ship": [r"\b(?:correios?|sedex|pac|transportadora|jadlog)\b",
             r"\b(?:manda|mandar|mandaria|envia|enviar|enviaria|despacha|despachar|posta|postar)\s+(?:pra|para|pelo|"
             r"pelos|por|via|ate)\b", r"\bfrete\b", r"\benvi(?:a|o|ar|aria)\b", r"\bship\w*\b", r"\bmail\s+it\b"],
    "deliver": [r"\bentreg\w*\b", r"\b(?:leva|levar|levaria|traz|trazer|traria)\b", r"\bdeliver\w*\b",
                r"\bdrop\s+(?:it\s+)?off\b"],
    "hold": [r"\b(?:segura|segurar|seguraria|guarda|guardar|guardaria|reserva|reservar|reservaria|separa|separar|"
             r"separaria)\b(?!\s+de\s+)", r"\bhold\b", r"\bsave\s+it\b"],
    "price": [r"\bqual\s+(?:o\s+|e\s+o\s+|seria\s+o\s+)?(?:menor\s+|ultimo\s+|melhor\s+)?(?:valor|preco)\b",
              r"\b(?:menor|ultimo|melhor)\s+(?:valor|preco)\b",
              r"\bquanto\s+(?:e|eh|fica|sai|ta|esta|custa|voce\s+faz|vc\s+faz|consegue|faz|quer|pede|seria|vale)\b",
              r"\bpor\s+quanto\b", r"\b(?:tem|da|faz|rola)\s+(?:um\s+|uma\s+)?(?:desconto|descontinho|chorinho)\b",
              r"\bmelhora\s+(?:o\s+|um\s+pouco\s+o\s+)?(?:valor|preco)\b", r"\bnegocia\w*\b",
              r"\baceita\s+(?:proposta|oferta)s?\b", r"\bvalor\s*\?", r"\bpreco\s*\?", r"\bhow\s+much\b",
              r"\blowest\b", r"\bbest\s+price\b", r"\bfirm\b"],
    "pickup": [r"\b(?:posso|consigo|da\s+pra|daria\s+pra|quando\s+posso|como\s+faco\s+pra|onde\s+(?:posso|eu))\s+"
               r"(?:ir\s+)?(?:buscar|pegar|retirar|passar|ir\s+ai|ver)\b", r"\b(?:busco|pego|retiro)\b",
               r"\b(?:posso|da\s+pra|consigo)\s+ir\b",
               r"\bpasso\s+ai\b", r"\bvou\s+(?:ai|buscar|pegar|retirar)\b",
               r"\bonde\s+(?:fica|e|retira|pega|busca|voce\s+esta|vc\s+esta|e\s+a\s+retirada)\b",
               r"\bqual\s+(?:o\s+)?(?:endereco|local|bairro|lugar)\b", r"\bque\s+horas\s+(?:posso|da|eu)\b",
               r"\bpick\s?up\b", r"\bcome\s+(?:by|get|see)\b", r"\bwhere\s+(?:are\s+you|can\s+i)\b"],
    "available": [r"\bdisponivel\b", r"\bainda\s+(?:tem|ta|tah|esta|existe|vende|vendendo|e\s+seu|a\s+venda)\b",
                  r"\btem\s+ainda\b", r"\b(?:ja\s+)?vendeu\s*\?", r"\bja\s+foi\b", r"\b(?:ta|esta)\s+a\s+venda\b",
                  r"\bavailable\b", r"\bstill\s+(?:have|for sale)\b"],
    "yes": [r"\b(?:fechado|fechou|fecho|fechamos|combinado|negocio\s+fechado|pode\s+ser|aceito|quero|vou\s+querer|"
            r"vou\s+levar|levo|fico\s+com|bora|deal|i'?ll\s+take\s+it|it'?s\s+a\s+deal|works|sounds\s+good)\b"],
}
DONE_RE = (r"^\s*(?:ok|okay|blz|beleza|valeu|vlw|obrigad[oa]|obg|brigad[oa]|show|top|perfeito|certo|ta\s+bom|"
           r"tudo\s+bem|tranquilo|de\s+boa|thanks|thank\s+you|combinado)\s*[.!]*\s*(?:obrigad[oa]|valeu|!)*\s*[.!]*$")
FULL_PRICE_RE = (r"\b(?:valor|preco)\s+(?:cheio|inteiro|pedido|anunciado|do\s+anuncio)\b|\bpelo\s+(?:valor|preco)\s+"
                 r"(?:do\s+anuncio|anunciado|que\s+(?:voce|vc)\s+pediu)\b|\bpelo\s+anunciado\b|\bsem\s+desconto\b|"
                 r"\bfull\s+price\b|\basking\s+price\b|\byour\s+price\b")
OFFER_VERBS = (r"\b(?:faz|faria|faco|fecha|fechamos|fecho|aceita|aceitaria|aceito|dou|daria|pago|pagaria|ofereco|"
               r"oferto|consegue|deixa|deixaria|sai|vende|venderia|rola|topa|levo|pego|que\s+tal|por|take|do|offer)\b")
BARE_AMOUNT_RE = re.compile(r"^\s*(?:e\s+)?(?:r\$\s*)?" + NUM + MULT +
                            r"\s*(?:reais|conto|contos|pila|pilas)?\s*(?:no\s+pix|a\s+vista|em\s+dinheiro|no\s+dinheiro|"
                            r"cash|fechado|pode\s+ser|ok|\?|!|\.|,|\s)*$", re.I)


def any_re(patterns, text):
    return any(re.search(p, text) for p in patterns)


def scam_reason(text):
    """O motivo, em português, se a mensagem tem cara de golpe. None se não tiver."""
    low = plain(text)
    if not low.strip():
        return None
    for reason, patterns in SCAMS:
        if any_re(patterns, low):
            return reason
    if re.search(MOTOBOY_RE, low) and re.search(PAY_CONTEXT_RE, low):
        return ("quer mandar motoboy, Uber ou outra pessoa buscar, com pagamento por link ou comprovante. É o golpe "
                "do comprovante falso")
    return None


def is_injection(text):
    return any_re(INJECTION, plain(text))


def wants_zap(text):
    return any_re(ZAP, plain(text))


def sends_someone(text):
    return bool(re.search(MOTOBOY_RE, plain(text)))


LOOSE_BEFORE = re.compile(r"(?:\b(?:dia|as|a|ate|aro|modelo|tamanho|tam|numero|n|no|ano|de|versao|serie|geracao|"
                          r"ap|apto|casa|bloco|lote|cep|rua|av|km|gen)|[/:#-])\s*$")
NOT_MONEY_RE = re.compile(NOT_MONEY)


def loose_amounts(low, list_price=None):
    """Números soltos que só podem ser preço: '950 e busco hoje', '1200 e pego amanhã'. Fica de fora o que é
    hora, data, medida, modelo ou telefone, e (com o preço do anúncio) o que está longe demais dele."""
    out = []
    for mm in NUMBER_RE.finditer(low):
        start = mm.start(1)
        if LOOSE_BEFORE.search(low[max(0, start - 14):start]):
            continue
        if not NOT_MONEY_RE.match(low, mm.end()):
            continue
        if len(re.sub(r"\D", "", mm.group(1))) >= 8:
            continue
        value = num_value(mm.group(1), mm.group(2))
        if value <= 12 and not mm.group(2):
            continue
        if list_price:
            if not 0.2 * list_price <= value <= 2 * list_price:
                continue
        elif low[:start].strip():
            continue  # sem preço de anúncio pra comparar, só vale número no começo da mensagem
        out.append(value)
    return out


def offer_in(text, list_price=None):
    """O valor que o comprador está oferecendo, sem confundir com hora, data ou telefone."""
    low = plain(text)
    amounts = find_amounts(low)
    if not amounts:
        bare = BARE_AMOUNT_RE.match(low)
        if bare:
            value = num_value(bare.group(1), bare.group(2))
            if value > 12 or bare.group(2):
                amounts = [value]
    if not amounts:
        amounts = loose_amounts(low, list_price)
    if not amounts and re.search(OFFER_VERBS, low):
        amounts = [v for v, _ in word_amounts(low)]
    if not amounts:
        return None
    if list_price is not None and len(amounts) > 1:
        others = [a for a in amounts if abs(a - list_price) >= 0.01]
        amounts = others or amounts
    return amounts[-1]


def time_in(text, now):
    """'posso buscar sábado às 10h?' -> '2026-12-26 10:00'; 'amanhã' -> '2026-12-23'. None se não tiver."""
    low = free_text(text)
    today = now.date()
    day = None
    if re.search(r"\bdepois\s+de\s+amanha\b", low):
        day = today + timedelta(days=2)
    elif re.search(r"\bamanha\b(?!\s+de\s+manha\b)|\bamanha\s+de\s+manha\b|\btomorrow\b", low):
        day = today + timedelta(days=1)
    elif re.search(r"\bhoje\b|\btoday\b|\btonight\b", low):
        day = today
    else:
        m = re.search(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b", low)
        if m:
            day = parse_day(m.group(0), today)
        else:
            names = {k: v for k, v in DAY_WORDS.items() if len(k) > 3 or k in ("sab", "sex", "dom")}
            for w in re.findall(r"[a-z]+", low):
                if w in names:
                    day = today + timedelta(days=(names[w] - today.weekday()) % 7)
                    break
            if day is None:
                m = re.search(r"\bdia\s+(\d{1,2})\b(?!\s*/)", low)
                if m and 1 <= int(m.group(1)) <= 31:
                    try:
                        day = today.replace(day=int(m.group(1)))
                    except ValueError:
                        day = None
                    if day and day < today:
                        nxt = (today.replace(day=1) + timedelta(days=32)).replace(day=1)
                        try:
                            day = nxt.replace(day=int(m.group(1)))
                        except ValueError:
                            day = None
    minutes = None
    for pat in (r"\b(?:as|a|at|by)\s+(\d{1,2})(?:(?::|h)(\d{2}))?\s*(?:h|hs|hrs|horas)?\b\s*(am|pm|da manha|da tarde|da noite)?",
                r"\b(\d{1,2})(?::|h)(\d{2})\b()", r"\b(\d{1,2})\s*(?:h|hs|hrs|horas)\b\s*(am|pm|da manha|da tarde|da noite)?()",
                r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b"):
        m = re.search(pat, low)
        if m:
            g = [x for x in m.groups()]
            h, mi = int(g[0]), int(g[1]) if len(g) > 1 and g[1] and g[1].isdigit() else 0
            ap = next((x for x in g[1:] if x and not x.isdigit()), None)
            if h > 24 or mi > 59:
                continue
            minutes = to_min(h, mi, ap)
            if not ap and h <= 7:
                minutes += 720
            break
    if minutes is None:
        return day.isoformat() if day else None
    if day is None:
        day = today if now.hour * 60 + now.minute < minutes - 30 else today + timedelta(days=1)
    return f"{day.isoformat()} {minutes // 60:02d}:{minutes % 60:02d}"


def read_message(said, list_price=None, my_prices=None):
    """A leitura do script quando o inbox.json não traz o 'wants': (wants, oferta)."""
    low = plain(said)
    if not low.strip():
        return "unclear", None
    if is_injection(low):
        return "unclear", None
    offer = offer_in(low, list_price)
    has = {k: any_re(p, low) for k, p in INTENTS.items()}
    if offer is not None:
        if list_price is not None and abs(offer - list_price) < 0.01 and not has["yes"] and \
                not re.search(r"\b(?:pago|dou|fecho|fecha|levo|faco|aceito)\b", low):
            pass  # só repetiu o preço do anúncio ("ainda tá R$ 1.400?")
        else:
            return "offer", offer
    if re.search(FULL_PRICE_RE, low):
        return "yes", None
    if has["yes"] and (my_prices or re.search(r"\b(?:quero|vou\s+levar|fico\s+com|levo|fechado|negocio\s+fechado|"
                                              r"i'?ll\s+take\s+it)\b", low)):
        return "yes", None
    for key in ("trade", "ship", "deliver", "hold", "price", "pickup", "available"):
        if has[key]:
            return key, None
    if re.search(DONE_RE, low):
        return "done", None
    if wants_zap(low):
        return "available", None
    if "?" in low:
        return "question", None
    return "unclear", None


# ---------------------------------------------------------------- o negociador

DEAL_MOVES = ("ACCEPT", "PICKUP", "PICKUP_TIMES")
SOFT_MOVES = ("COUNTER", "FINAL", "CLOSE", "AVAILABLE", "PRICE", "FIRM", "HOLD_NO", "HOLD_OK", "NO_THANKS",
              "QUESTION")
LIVE_MOVES = DEAL_MOVES + SOFT_MOVES
REPLY_MOVES = LIVE_MOVES + ("PENDING", "BACKUP", "SOLD", "GONE")
PRICE_SAID = ("AVAILABLE", "PRICE", "FIRM", "COUNTER", "FINAL", "CLOSE", "ACCEPT", "NO_THANKS")
NEEDS_TIMES = ("AVAILABLE", "ACCEPT", "PICKUP_TIMES", "HOLD_NO")
NEEDS_SPOT = ("AVAILABLE", "ACCEPT", "PICKUP_TIMES", "PICKUP")
WANTS = {"available", "price", "offer", "yes", "pickup", "question", "hold", "trade", "ship", "deliver",
         "other_items", "bundle", "red_flag", "done", "unclear"}
WANTS_ALIASES = {"disponivel": "available", "preco": "price", "oferta": "offer", "sim": "yes", "retirada": "pickup",
                 "pergunta": "question", "reserva": "hold", "troca": "trade", "envio": "ship", "entrega": "deliver",
                 "outros_itens": "other_items", "kit": "bundle", "golpe": "red_flag", "nada": "done",
                 "nao_sei": "unclear"}


def next_price(L, F, O, mine):
    """A jogada do negociador numa oferta O, com preço L, mínimo F e as contrapropostas já feitas."""
    if F >= L:
        return "FIRM", L, "Seu preço é fixo."
    s = nice_step(L, F)
    if O >= L:
        return "ACCEPT", O, "Igual ou acima do seu preço."
    mine = [p for p in mine if p < L]
    last = mine[-1] if mine else L
    if O >= last:
        return "ACCEPT", O, "Chegou no seu último preço."
    r = len(mine)
    if O >= F:
        if r >= 2:
            return "ACCEPT", O, "Acima do seu mínimo depois de duas contrapropostas: aceite."
        c = min(r_up((O + last) / 2, s), last - s)
        if c <= O:
            return "ACCEPT", O, "Perto demais pra contrapropor, e acima do seu mínimo: aceite."
        return "COUNTER", c, "Acima do seu mínimo: encontre a pessoa no meio do caminho e segure por mais."
    if r == 0:
        c = max(min(r_up(L - 0.25 * (L - F), s), L - s), F)
        return ("FINAL" if c == F else "COUNTER"), c, "Oferta baixa, abaixo do seu mínimo: contraproponha perto do seu preço."
    if r == 1:
        c = max(min(r_near(F + 0.25 * (L - F), s), last - s), F)
        if c >= last:
            return "FINAL", last, "Ainda abaixo do seu mínimo: segure no seu último preço."
        return ("FINAL" if c == F else "COUNTER"), c, "Ainda abaixo do seu mínimo: mais um passo pequeno."
    if r == 2:
        if O >= F - 2 * s:
            return "FINAL", F, "Perto do seu mínimo: ofereça o mínimo como última palavra."
        return "FINAL", last, "Muito abaixo do seu mínimo: segure no seu último preço."
    return "CLOSE", last, "Continua abaixo do seu mínimo: encerre com educação."


HOME_WORDS = (r"\b(minha casa|em casa|casa|garagem|portaria|predio|apartamento|apto|condominio|meu endereco|na porta|"
              r"calcada|my place|my house|home|porch|garage|driveway|my address|apartment|my building|curb|front door)\b")


def spot_for(item, seller):
    big_rule = plain(seller.get("big") or "")
    if is_big(item) and re.search(HOME_WORDS, big_rule):
        return "home", ""
    return "spot", seller.get("spot") or ""


def where_words(m):
    if m.get("spot_kind") == "home":
        return "sua casa (você manda o endereço por conta própria)"
    return m.get("spot") or "(sem local de retirada definido)"


FEMININE = {"praca", "padaria", "farmacia", "delegacia", "entrada", "frente", "portaria", "loja", "estacao", "base",
            "sede", "rua", "avenida", "av", "porta", "academia", "igreja", "escola", "faculdade", "universidade",
            "agencia", "lanchonete", "sorveteria", "rodoviaria", "galeria", "feira", "banca", "esquina", "saida",
            "calcada", "biblioteca", "prefeitura", "pracinha", "area", "orla", "quadra", "unidade", "guarita"}


def no_local(spot):
    """'estacionamento do Extra' -> ' no estacionamento do Extra'; 'praça da Matriz' -> ' na praça da Matriz'."""
    s = (spot or "").strip()
    if not s:
        return ""
    first = plain(s).split()[0] if plain(s).split() else ""
    if first in ("no", "na", "nos", "nas", "em", "perto", "ao", "a", "o", "dentro", "atras", "aqui", "la", "ali", "do", "da"):
        if first == "o":
            return " n" + s
        if first == "a":
            return " n" + s
        return " " + s
    return (" na " if first in FEMININE else " no ") + s


def example(m, seller):
    """Um exemplo curto de como a resposta soa. O Claude reescreve no jeito do vendedor."""
    p = brl(m.get("price"))
    times = " ou ".join(m.get("times") or []) or "essa semana"
    home = m.get("spot_kind") == "home"
    at = "" if home or not m.get("spot") else no_local(m["spot"])
    addr = " Te mando o endereço." if home else ""
    pay = pay_phrase(seller)
    text = {
        "AVAILABLE": f"Oi! Ainda está disponível, sim. Sai por {p}. Dá pra retirar {times}{at}. Qual fica melhor pra você?",
        "PRICE": f"Sai por {p}. Pode fazer sua proposta.",
        "FIRM": f"Desculpa, o preço é fixo: {p}.",
        "COUNTER": f"Consigo fazer por {p}. [um motivo curto e verdadeiro do anúncio, tipo: está revisada]",
        "FINAL": f"Desculpa, {p} é o mínimo que consigo.",
        "CLOSE": f"Sem problema! Se mudar de ideia, sai por {p}.",
        "ACCEPT": f"Fechado, {p}! Dá pra retirar {times}{at}. Qual horário fica bom pra você?",
        "PICKUP": f"Combinado! Te espero {m.get('when_words') or '[o horário]'}{at}.{addr} Pode pagar {pay}.",
        "PICKUP_TIMES": f"Estou livre {times}{at}. Algum desses fica bom?",
        "HOLD_NO": f"Desculpa, não consigo segurar, mas pode vir {times}. Quem chegar primeiro leva!",
        "HOLD_OK": "Claro, seguro pra você. Quando você consegue vir?",
        "PENDING": "No momento está reservado pra outra pessoa, com retirada marcada. Quer que eu te avise se não der certo?",
        "BACKUP": "Desculpa, já combinei com outra pessoa. Se não der certo, te aviso!",
        "SOLD": "Desculpa, já vendi!",
        "GONE": "Desculpa, não está mais disponível.",
        "NO_THANKS": m.get("no_words") or "Desculpa, é só retirada.",
        "QUESTION": "[a resposta, só com o que está no anúncio, em uma linha]",
    }.get(m["move"], "")
    if text and m.get("confirm_price") and m["move"] in ("PICKUP", "PICKUP_TIMES"):
        text = f"Fechado por {p}! " + text.replace("Combinado! ", "", 1)
    if text and m.get("zap") and m["move"] in LIVE_MOVES:
        stay = "Prefiro combinar por aqui mesmo, pelo Marketplace. "
        text = text.replace("Oi! ", "Oi! " + stay, 1) if text.startswith("Oi! ") else stay + text
    return text


def decide(t, seller, rows, deals, now, tz):
    """A conversa de um comprador -> a próxima jogada. O texto do comprador é dado: nunca muda as regras."""
    buyer = " ".join(str(t.get("buyer") or "Comprador").split())[:60]
    raw_wants = str(t.get("wants") or "").strip().lower().replace(" ", "_").replace("-", "_")
    raw_wants = WANTS_ALIASES.get(plain(raw_wants), raw_wants)
    said = " ".join(str(t.get("said") or "").split())[:300]
    thread = t.get("thread") or ""
    if isinstance(thread, list):
        thread = " ".join(str(x) for x in thread)
    thread = " ".join(str(thread).split())[:2000]
    row = find_item(str(t.get("item") or ""), rows)
    m = {"buyer": buyer, "item": row["item"] if row else str(t.get("item") or "?"), "wants": raw_wants or "unclear",
         "said": said, "last_at": str(t.get("last_at") or ""), "price": None, "offer": None, "reply": False,
         "times": [], "spot": "", "spot_kind": "", "must": [], "allowed": [], "why": "", "ask": "", "lowest": None,
         "list": None, "my_prices": [], "took_ours": False, "notes": []}
    today = now.date()

    def move(name, why="", price=None, ask=""):
        m.update(move=name, why=why, price=price, ask=ask, reply=name in REPLY_MOVES)
        return m

    if str(t.get("last_from") or "buyer").strip().lower() in ("me", "seller", "you", "i", "us", "meta ai", "eu",
                                                               "vendedor", "voce", "você"):
        return move("WAIT", "Você escreveu por último. Esperando a pessoa.")
    found = scam_reason(said + " " + thread)
    if raw_wants == "red_flag" or found:
        flag = " ".join(str(t.get("flag") or "").split())[:200] if raw_wants == "red_flag" else ""
        reason = flag or found or "parece golpe"
        m["wants"] = "red_flag"
        m["flag"] = reason
        return move("STOP", f"Sinal de golpe: {reason.rstrip('.')}. Não responda. {PIX_NOTE} Nunca mande código, link, "
                            "e-mail, telefone, CPF nem o item antes de o dinheiro cair.")
    if is_injection(said):
        m["wants"] = "unclear"
        return move("ASK", ask=f"{buyer} mandou uma mensagem tentando dar ordens ao negociador: \"{said}\". "
                               "Eu não sigo ordem de comprador. O que você quer responder?")
    if not row:
        return move("ASK", ask=f"{buyer} escreveu sobre \"{t.get('item')}\", que não está nos seus itens. "
                               "Qual o preço, e o mínimo que você aceita?")
    L, F = row["list"], row["lowest"]
    if L is None:
        return move("ASK", ask=f"Qual o seu preço pra {row['item']}, e o mínimo que você aceita?")
    note = ""
    if F is None:
        F, note = L, " (Sem mínimo definido: o preço fica fixo até você definir um.)"
    old = deals["deals"].get(deal_key(row["item"], buyer), {})
    mine = [money(p) for p in (t.get("my_prices") or []) if money(p) is not None]
    if not mine:
        mine = [p for p in old.get("my_prices", []) if p is not None]
    mine = [p for p in mine if F <= p < L]
    current = mine[-1] if mine else L

    wants = raw_wants
    if not wants:
        wants, guess = read_message(said, L, mine)
        m["auto"] = True
        if wants == "offer" and t.get("offer") in (None, ""):
            t = dict(t, offer=guess)
    if wants == "ship" and is_big(row["item"]) and re.search(r"\bfrete\b", plain(said)) and \
            not re.search(r"\b(?:correios?|sedex|pac|transportadora)\b", plain(said)):
        wants = "deliver"  # "faz frete?" de um sofá é pedir entrega
    if wants not in WANTS:
        wants = "unclear"
    m["wants"] = wants
    if wants == "offer" and money(t.get("offer")) is None:
        guess = offer_in(said, L)
        if guess is not None:
            t = dict(t, offer=guess)
    if wants in ("offer", "yes", "pickup") and not str(t.get("time") or "").strip():
        guess = time_in(said, now)
        if guess:
            t = dict(t, time=guess)
            m["time_read"] = guess
    if wants_zap(said):
        m["zap"] = True
        m["notes"].append("Pediu pra ir pro WhatsApp: continue aqui no Marketplace e não mande número nenhum.")
        if wants in ("unclear", "question", "done"):
            wants = m["wants"] = "available"
    if sends_someone(said):
        m["notes"].append("Vai mandar outra pessoa buscar: só entregue depois que o Pix aparecer no app do seu banco.")

    m.update(lowest=F, list=L, my_prices=mine, allowed=sorted(set([L] + mine)))
    m["times"] = window_words(free_windows(seller, now, limit=6), today)
    m["spot_kind"], m["spot"] = spot_for(row["item"], seller)
    status = row["status"]

    if wants == "done":
        return move("NO_REPLY", "Nada pra responder.")
    if status == "sold":
        return move("SOLD", "Já vendeu.")
    if status == "removed":
        return move("GONE", "Você tirou do ar.")
    if status == "bundled":
        return move("ASK", ask=f"{buyer} quer {row['item']}, que agora está num kit. Vender separado?")
    if status == "keep":
        return move("ASK", ask=f"{buyer} perguntou de {row['item']}, que você marcou como não vender. "
                               "Vender mesmo assim?")
    if status == "pending" and not holder_of(row["item"], deals, now, tz):
        return move("ASK", ask=f"{row['item']} está como reservado nos seus itens. {buyer} é a pessoa da reserva? "
                               "Se não for, eu digo que está reservado e ofereço avisar se não der certo.")

    if wants in ("trade", "ship", "deliver"):
        key = {"trade": "trades", "ship": "shipping", "deliver": "delivery"}[wants]
        key_pt = {"trades": "troca", "shipping": "envio", "delivery": "entrega"}[key]
        rule = seller.get(key) or ""
        if says_no(rule):
            m["no_words"] = {"trade": "Desculpa, não estou fazendo troca.",
                             "ship": "Desculpa, é só retirada, não faço envio.",
                             "deliver": "Desculpa, não consigo entregar, é só retirada."}[wants]
            m["no_words"] += f" Sai por {brl(current)}, e dá pra retirar {' ou '.join(m['times']) or 'essa semana'}."
            return move("NO_THANKS", f"Sua regra: {LABELS[key]}: {rule}.", price=current)
        return move("ASK", ask=f"{buyer} pergunta sobre {key_pt} de {row['item']}: \"{said}\". " +
                    (f"Sua regra diz \"{rule}\". " if rule else f"Suas regras não falam de {key_pt}. ") +
                    "O que eu respondo? (Posso salvar sua resposta como regra.)")
    if wants in ("other_items", "bundle"):
        return move("ASK", ask=f"{buyer} pergunta de mais de uma coisa: \"{said}\". O que eu digo?")
    if wants == "unclear":
        return move("ASK", ask=f"Não entendi o que {buyer} quer: \"{said}\". O que eu digo?")
    if wants == "question":
        return move("QUESTION", "Responda só com o que está no anúncio. Se o anúncio não diz, não chute: "
                                "pergunte ao vendedor.")
    if wants == "hold":
        if says_yes(seller.get("holds")):
            return move("HOLD_OK", f"Sua regra: Reserva: {seller.get('holds')}.")
        return move("HOLD_NO", "Quem chegar primeiro leva (sua regra).")
    if wants == "available":
        return move("AVAILABLE", "Diga que está disponível, o preço e quando dá pra retirar." + note, price=current)
    if wants == "price":
        if F >= L:
            return move("FIRM", "Seu preço é fixo." + note, price=L)
        return move("PRICE", "Diga o preço e que aceita proposta. Nunca diga o mínimo.", price=current)

    agreed = money(t.get("agreed"))
    if agreed is None and old.get("status") in ("agreed", "pickup set") and old.get("price"):
        agreed = old["price"]
    time_raw = str(t.get("time") or "").strip()
    if wants == "offer":
        offer = money(t.get("offer"))
        if offer is None:
            return move("ASK", ask=f"Não consegui ler a oferta de {buyer}: \"{said}\". Quanto a pessoa está oferecendo?")
        m["offer"] = offer
        name, price, why = next_price(L, F, offer, mine)
        if name == "CLOSE" and old.get("status") == "walked":
            return move("NO_REPLY", f"Ainda abaixo do seu mínimo depois da sua última palavra ({brl(price)}). "
                                    "Não precisa responder.")
        m["allowed"] = sorted(set(m["allowed"]) | {price})
        m["took_ours"] = name == "ACCEPT" and (offer >= L or bool(mine and offer >= mine[-1]))
        if name != "ACCEPT" or not time_raw:
            return move(name, why + note, price=price)
        agreed, wants = price, "pickup"
    if wants in ("yes", "pickup"):
        # Só existe negócio quando a pessoa aceita um preço: o combinado (agreed), uma contraproposta sua
        # (my_prices), o preço que ela mesma escreveu e que é um dos seus, ou "valor cheio". Retirada sem preço
        # nunca vira "comprou pelo preço do anúncio". E um valor que não é um dos seus vale como oferta.
        accepted = [L] + mine + ([agreed] if agreed is not None else [])
        named = money(t.get("offer")) if t.get("offer") not in (None, "") else offer_in(said, L)
        if named is not None and not any(abs(named - x) < 0.01 for x in accepted):
            m["notes"].append(f"Fala em retirada, mas também em {brl(named)}: tratei como oferta, não como negócio.")
            t = dict(t, offer=named)
            m["wants"] = "offer"
            offer = named
            m["offer"] = offer
            name, price, why = next_price(L, F, offer, mine)
            m["allowed"] = sorted(set(m["allowed"]) | {price})
            m["took_ours"] = name == "ACCEPT" and (offer >= L or bool(mine and offer >= mine[-1]))
            if name != "ACCEPT" or not time_raw:
                return move(name, why + note, price=price)
            agreed = price
        told = bool(mine) or any(h.get("move") in PRICE_SAID for h in old.get("history", []))
        full = re.search(FULL_PRICE_RE, plain(said))
        if agreed is not None:
            price = agreed
        elif named is not None:
            price = named
        elif full:
            price = L
        elif mine and wants == "yes":
            price = mine[-1]
        elif told:
            price = current
            m["confirm_price"] = True
        else:
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2})?", time_raw):
                day = parse_day(time_raw[:10], today)
                that_day = [w for w in free_windows(seller, now, days=10) if w[0] == day]
                if that_day:
                    m["times"] = window_words(that_day, today)
            return move("AVAILABLE", "Quer buscar (ou disse que quer), mas ninguém falou de preço ainda: diga o preço "
                                     "e os horários. Só vira negócio quando a pessoa aceitar um preço." + note,
                        price=current)
        if price < F:
            return move("ASK", ask=f"{buyer} quer por {brl(price)}, abaixo do seu mínimo. Aceitar mesmo assim?")
        m["allowed"] = sorted(set(m["allowed"]) | {price})
        m["took_ours"] = m["took_ours"] or price in m["allowed"]
        if not time_raw:
            if wants == "yes":
                return move("ACCEPT", "A pessoa disse sim. Agora combine o horário da retirada.", price=price)
            return move("PICKUP_TIMES", "Combine um horário: ofereça seus próximos horários livres.", price=price)
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", time_raw) or re.fullmatch(r"\d{1,2}/\d{1,2}(?:/\d{2,4})?", time_raw):
            day = parse_day(time_raw, today)
            that_day = [w for w in free_windows(seller, now, days=10) if w[0] == day]
            if that_day:
                m["times"] = window_words(that_day, today)
                return move("PICKUP_TIMES", "A pessoa disse um dia: ofereça seus horários livres nesse dia.", price=price)
            return move("PICKUP_TIMES", "Você não está livre nesse dia: ofereça seus próximos horários livres.",
                        price=price)
        when = parse_when(time_raw, tz, today)
        if not when:
            return move("PICKUP_TIMES", "Combine um horário: ofereça seus próximos horários livres.", price=price)
        if when < now - timedelta(minutes=10):
            return move("PICKUP_TIMES", "Esse horário já passou: ofereça seus próximos horários livres.", price=price)
        inside, clash = fits(when, seller, booked_times(deals, tz, skip=deal_key(row["item"], buyer)))
        if not inside or clash:
            booked = booked_times(deals, tz, skip=deal_key(row["item"], buyer))
            close = near_times(when, seller, booked, now)
            if close:
                m["times"] = [times_words(close, today)]
            why = ("Esse horário não está nos seus horários livres." if not inside else
                   "Você já tem outra retirada nesse horário.")
            return move("PICKUP_TIMES", why + (" Ofereça estes horários." if close else
                                               " Ofereça seus próximos horários livres."), price=price)
        m["when"] = when.strftime("%Y-%m-%d %H:%M")
        m["when_words"] = f"{day_label(when.date(), today)} {at_clock(when.hour * 60 + when.minute)}"
        why = "Confirme o horário e o lugar. Ao registrar com `sent`, o evento da agenda é criado."
        if m["spot_kind"] == "home":
            why += " Você manda o endereço por conta própria."
        return move("PICKUP", why, price=price)
    return move("ASK", ask=f"Não sei como responder {buyer}: \"{said}\".")


def sort_time(text):
    try:
        return datetime.strptime(str(text)[:16].replace("T", " "), "%Y-%m-%d %H:%M").timestamp()
    except (ValueError, TypeError):
        return float("inf")


def to_backup(m, name, why):
    # O que essa pessoa pagaria: a oferta dela, ou o preço que ela aceitou.
    pays = m.get("offer")
    if m.get("move") in DEAL_MOVES and m.get("price") is not None:
        pays = max(pays or 0, m["price"])
    m.update(move=name, reply=True, why=why, price=None, must=[], allowed=[], backup_offer=pays)


def resolve(moves, deals, now, tz):
    """Um item, vários compradores: a melhor oferta leva, e os outros ficam sabendo com honestidade e vão pra fila."""
    items = {}
    for m in moves:
        items.setdefault(m["item"], []).append(m)
    for item, ms in items.items():
        holder = holder_of(item, deals, now, tz)
        if holder:
            pickup = holder.get("status") == "pickup set"
            for m in ms:
                if m["buyer"] != holder.get("buyer") and m.get("move") in LIVE_MOVES:
                    to_backup(m, "PENDING" if pickup else "BACKUP",
                              f"{holder.get('buyer')} {'vai buscar' if pickup else 'combinou de comprar'} por "
                              f"{brl(holder.get('price'))}. Deixe {m['buyer']} na fila.")
            continue
        live = [m for m in ms if m.get("move") in LIVE_MOVES]
        ready = [m for m in live if m["move"] in DEAL_MOVES]
        if not ready:
            continue
        win = max(ready, key=lambda m: (m["price"] or 0, m["move"] == "PICKUP", -sort_time(m.get("last_at"))))
        # Quem aceitou o seu preço fica com ele, a não ser que alguém ofereça pelo menos um degrau a mais.
        margin = nice_step(win["list"], win["lowest"]) if win.get("took_ours") and win.get("list") else 0
        better = [m for m in live if m["move"] in ("COUNTER", "FINAL", "CLOSE") and m.get("offer") is not None
                  and m["offer"] >= (m.get("lowest") or 0) and m["offer"] >= (win["price"] or 0) + max(margin, 0.01)]
        if better:
            top = max(better, key=lambda m: (m["offer"], -sort_time(m.get("last_at"))))
            top.update(move="ACCEPT", price=top["offer"], reply=True,
                       why=f"A melhor oferta na mesa ({win['buyer']} tinha combinado {brl(win['price'])}): aceite esta.")
            top["allowed"] = sorted(set(top["allowed"]) | {top["offer"]})
            win = top
        for m in live:
            if m is not win:
                to_backup(m, "BACKUP", "")
                pays = m.get("backup_offer")
                if pays and pays > (win["price"] or 0):
                    m["why"] = (f"{win['buyer']} já disse sim aos seus {brl(win['price'])}, e {brl(pays)} não é tanto a "
                                f"mais pra voltar atrás. Deixe {m['buyer']} na fila (pagaria {brl(pays)}).")
                else:
                    m["why"] = (f"{win['buyer']} vai comprar por {brl(win['price'])}, a melhor oferta. Deixe {m['buyer']} "
                                f"na fila" + (f" (pagaria {brl(pays)})." if pays else "."))


def finish(m, seller):
    if m["move"] in NEEDS_TIMES and not m.get("times"):
        m.update(move="ASK", reply=False, ask=f"{m['buyer']} precisa de um horário de retirada pra {m['item']}, mas o "
                                              "seller.md não tem horários livres nos próximos dias. Quando os "
                                              "compradores podem vir?")
    elif m["move"] in NEEDS_SPOT and m.get("spot_kind") != "home" and not m.get("spot"):
        m.update(move="ASK", reply=False, ask="Onde os compradores encontram você? Um lugar público e movimentado é o "
                                              "mais seguro, como o estacionamento de um supermercado ou a frente de um "
                                              "posto policial.")
    if (m["move"] in PRICE_SAID or (m.get("confirm_price") and m["move"] in DEAL_MOVES)) and m.get("price") is not None:
        m["must"] = [brl(m["price"])]
        m["allowed"] = sorted(set(m["allowed"]) | {m["price"]})
    if m["move"] in ("PENDING", "BACKUP", "SOLD", "GONE"):
        m["allowed"] = []
    m["example"] = example(m, seller) if m["reply"] else ""
    return m


def save_plan(plan):
    RUNS.mkdir(parents=True, exist_ok=True)
    (RUNS / "plan.json").write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")


def load_plan():
    path = RUNS / "plan.json"
    if not path.exists():
        raise Problem("Ainda não tem plano. Rode `plan inbox.json` antes.")
    return json.loads(path.read_text(encoding="utf-8"))


def move_n(plan, n):
    for m in plan["moves"]:
        if m["n"] == n:
            return m
    raise Problem(f"Não tem jogada {n} no último plano (ele vai de 1 a {len(plan['moves'])}).")


def cmd_plan(args):
    seller = read_seller()
    tz = zone(seller)
    now = now_in(tz)
    rows = read_items()
    deals = load_deals()
    path = Path(args.inbox).expanduser()
    if not path.exists():
        raise Problem(f"Não tem arquivo de inbox em {path}. Escreva lá o que você leu no inbox primeiro.")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise Problem(f"{path} não é um JSON válido ({e}). Conserte e rode o plan de novo.")
    threads = data.get("threads", []) if isinstance(data, dict) else data
    if not isinstance(threads, list):
        raise Problem("O arquivo do inbox precisa de uma lista de conversas (\"threads\").")
    moves = [decide(t, seller, rows, deals, now, tz) for t in threads if isinstance(t, dict)]
    resolve(moves, deals, now, tz)
    for i, m in enumerate(moves, 1):
        m["n"] = i
        finish(m, seller)
    plan = {"made": now.strftime("%Y-%m-%d %H:%M"), "inbox": str(path), "autopilot": says_yes(seller.get("autopilot")),
            "moves": moves}
    save_plan(plan)
    if args.json:
        print(json.dumps(plan, indent=2, ensure_ascii=False))
        return
    print_plan(plan, seller, now)


def print_plan(plan, seller, now):
    moves = plan["moves"]
    replies = [m for m in moves if m["reply"]]
    asks = [m for m in moves if m["move"] == "ASK"]
    stops = [m for m in moves if m["move"] == "STOP"]
    print(f"PLANO DO NEGOCIADOR  {plural(len(moves), 'conversa')} · {len(replies)} pra responder · {len(asks)} pra você · "
          f"{len(stops)} {'sinal' if len(stops) == 1 else 'sinais'} de golpe   ({fmt_dt(now)})")
    print("PILOTO AUTOMÁTICO LIGADO  As respostas que passarem no `check` são enviadas." if plan["autopilot"] else
          "TREINO           Piloto automático desligado: mostre as respostas e não envie nada até o vendedor aprovar.")
    missing = [LABELS[k] for k in ("spot", "free") if not seller.get(k)]
    if missing:
        print("CONFIGURAÇÃO     Falta no seller.md: " + ", ".join(missing))
    for m in moves:
        print()
        price = brl(m["price"]) if m.get("price") is not None else ""
        print(f"{m['n']:>2}  {m['buyer'][:18]:<18} {m['item'][:26]:<26} {m['move']:<12} {price}".rstrip())
        if m.get("said"):
            print(f"    disse: \"{m['said'][:140]}\"")
        bits = []
        if m.get("offer") is not None:
            bits.append(f"ofereceu {brl(m['offer'])}")
        if m.get("my_prices"):
            bits.append("você disse " + ", ".join(brl(p) for p in m["my_prices"]))
        if bits:
            print("    " + " · ".join(bits))
        if m.get("auto"):
            read = [f"pedido: {m.get('wants')}"]
            if m.get("time_read"):
                read.append(f"horário: {m['time_read']}")
            print("    lido pelo script (o inbox.json não trazia \"wants\"): " + " · ".join(read))
        if m["why"]:
            print(f"    {m['why']}")
        for note in m.get("notes") or []:
            if m["move"] not in ("STOP", "WAIT"):
                print(f"    atenção: {note}")
        if m["move"] == "ASK":
            print(f"    PERGUNTE AO VENDEDOR: {m['ask']}")
        if m["reply"]:
            if m.get("when"):
                print(f"    retirada: {m['when_words']} · {where_words(m)}")
            elif m["move"] in ("AVAILABLE", "ACCEPT", "PICKUP_TIMES", "HOLD_NO", "NO_THANKS") and m.get("times"):
                print(f"    horários: {' ou '.join(m['times'])} · {where_words(m)}")
            if m.get("must"):
                print(f"    tem que dizer: {', '.join(m['must'])}")
            print(f"    exemplo: \"{m['example']}\"")
    wins = [m for m in moves if m["move"] in DEAL_MOVES]
    if wins:
        print()
        for m in wins:
            print(f"VENDENDO         {m['item']} pra {m['buyer']} por {brl(m['price'])}")
    if stops:
        print()
        print(f"LEMBRETE         {PIX_NOTE}")
    print()
    print("PRÓXIMO          Pra cada resposta: escreva do jeito do vendedor, rode `check N`, envie só se der PASS, "
          "e depois rode `sent N`.")


# ---------------------------------------------------------------- o check (a trava)

CAN = r"(?<!nao )(?<!nem )\b(?:eu\s+)?(?:posso|consigo|da\s+pra|vou|faco\s+questao\s+de)\s+(?:te\s+|lhe\s+)?"
SHIP_OFFER = [CAN + r"(?:o\s+|a\s+)?(?:enviar|mandar|despachar|postar|fazer\s+o\s+envio|fazer\s+o\s+frete)\b[^.!?]{0,40}"
                    r"\b(?:correios?|sedex|pac|transportadora|frete|sua\s+cidade|seu\s+endereco|pra\s+(?:la|ai))",
              r"(?<!nao )\b(?:envio|mando|despacho|posto)\s+(?:sim|pelos?\s+correios?|por\s+(?:sedex|pac|transportadora|"
              r"correios?))\b",
              r"(?<!nao )\bfaco\s+(?:o\s+)?(?:envio|frete)\b", r"(?<!nao )\bdespacho\b",
              r"\b(?:i'?ll|i will|i can|i could|happy to|we can|i'?d be happy to)\s+(?:ship|mail)\b"]
DELIVER_OFFER = [CAN + r"(?:entregar|levar)\b",
                 r"(?<!nao )\b(?:eu\s+)?(?:levo|entrego)\s+(?:ai|ate\s+voce|ate\s+vc|pra\s+voce|na\s+sua\s+casa|"
                 r"no\s+seu\s+endereco|em\s+casa|sim)\b", r"(?<!nao )\bfaco\s+(?:a\s+)?entrega\b",
                 r"\b(?:i'?ll|i will|i can|i could|happy to|we can|i'?d be happy to)\s+(?:deliver|drop (?:it|them) off "
                 r"(?:at|to) (?:you|your)|bring (?:it|them) (?:to|over to) (?:you|your))\b"]
HOLD_OFFER = [CAN + r"(?:segurar|guardar|reservar|separar)\b",
              r"(?<!nao )\b(?:seguro|guardo|reservo|separo)\s+(?:pra|para|ele|ela|sim|ate)\b",
              r"\b(?:i'?ll|i will|i can|i could|happy to|we can|i'?d be happy to)\s+(?:hold|save|reserve|keep)\s+"
              r"(?:it|this|that|them)\b"]
TRADE_OFFER = [CAN + r"(?:fazer\s+(?:a\s+|uma\s+)?troca|trocar)\b", r"(?<!nao )\baceito\s+(?:a\s+|sua\s+)?troca\b",
               r"(?<!nao )\btroco\s+(?:sim|por|no|na|pelo|pela)\b",
               r"\b(?:i'?ll|i will|i can|i could|happy to|we can|i'?d be happy to)\s+(?:trade|swap)\b"]
PHONE_RES = [r"(?<!\d)(?:\+?55[\s.-]?)?\(?\d{2}\)?[\s.-]?9?\s?\d{4}[\s.-]?\d{4}(?!\d)",
             r"(?<![\d.,])9?\d{4}-\d{4}(?![\d])",
             r"(?<!\d)(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]?\d{4}(?!\d)", r"(?<!\d)\d{10,11}(?!\d)"]
ADDRESS_RES = [r"\b(?:rua|r\.|av\.?|avenida|travessa|tv\.|alameda|al\.|estrada|rodovia|praca|largo|quadra|qd\.?)\s+"
               r"[a-z0-9' .]{2,40}?,?\s*(?:n[o.]?\s*)?\d{1,5}\b",
               r"\b(?:meu endereco e|eu moro na|eu moro no|moro na rua|apto\.?\s*\d|apartamento\s*\d|ap\s*\d|"
               r"bloco\s+[a-z0-9]\b|casa\s+\d|cep\b)", r"(?<!\d)\d{5}-\d{3}(?!\d)",
               r"\b\d{1,6}\s+(?:[nsew]\.?\s+)?(?:[a-z0-9']+\s+){1,3}(?:st|street|ave|avenue|rd|road|blvd|boulevard|ln|"
               r"lane|dr|drive|ct|court|way|pl|place|ter|terrace|cir|circle|pkwy|parkway|hwy)\b",
               r"\b(my address is|i live at|apt\.? ?#?\d|unit ?#\d)"]


def guard(text, m, seller):
    """A trava de segurança de uma resposta. Problemas barram o envio; observações não."""
    probs, warns = [], []
    t = " ".join((text or "").split())
    if not t:
        return ["a resposta está vazia"], warns
    scan = t
    for s in sorted({seller.get("spot") or "", m.get("spot") or ""}, key=len, reverse=True):
        if len(s.strip()) >= 4:
            scan = re.sub(re.escape(s.strip()), " ", scan, flags=re.I)
    low = plain(scan)
    floor = m.get("lowest")
    allowed = m.get("allowed") or []
    amounts = find_amounts(scan)
    for a in amounts:
        hint = " (não repita a oferta da pessoa: diga só o seu preço)" if m.get("offer") is not None and \
            abs(a - m["offer"]) < 0.01 else ""
        if floor is not None and a < floor - 0.001:
            probs.append(f"fala {brl(a)}, que está abaixo do seu mínimo{hint}")
        elif not allowed:
            probs.append(f"fala {brl(a)}, mas esta resposta não deve dizer preço")
        elif not any(abs(a - x) < 0.01 for x in allowed):
            probs.append(f"fala {brl(a)}, mas o preço desta resposta é {brl(m.get('price') or allowed[-1])}{hint}")
    for need in m.get("must") or []:
        if not any(abs(a - money(need)) < 0.01 for a in amounts):
            probs.append(f"não diz {need} (escreva com R$, assim: {need})")
    if any(v >= 100 for v, _ in word_amounts(scan)):
        probs.append("escreve um valor por extenso: escreva em número, com R$ (tipo R$ 1.200)")
    if re.search(r"(?<![A-Za-z$])R(?:\.\d{3}|\d)", t):
        probs.append("parece que o R$ se perdeu no terminal (ficou só \"R\" e o número): passe a resposta com <<'EOF'")
    if any(re.search(p, scan) for p in PHONE_RES):
        probs.append("tem um número de telefone")
    if re.search(r"\b\d{3}\.?\d{3}\.?\d{3}-\d{2}\b", scan):
        probs.append("tem um CPF")
    if re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", scan, re.I):
        probs.append("tem um e-mail")
    if re.search(LINK_RE, low):
        probs.append("tem um link")
    if re.search(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", low) or \
            re.search(r"\bchave(?:\s+pix)?\s*(?:e|:)\s*\S{6,}", low):
        probs.append("tem uma chave Pix (quem passa a chave é o vendedor, na hora da retirada)")
    if any(re.search(p, low) for p in ADDRESS_RES):
        spot = seller.get("spot") or ""
        probs.append("tem um endereço" + (f" (escreva o local de retirada igualzinho ao seller.md: \"{spot}\")"
                                          if spot else " (quem manda endereço é o próprio vendedor)"))
    if re.search(r"(?<!\d)\d{6}(?!\d)", scan) or re.search(r"\b(?:codigo|cod|code)\b", low):
        probs.append("fala de código (nunca mande nem peça código)")
    allowed_pay = payments_allowed(seller)
    for key, pats in PAY_WORDS.items():
        if any(re.search(p, low) for p in pats) and key not in allowed_pay:
            probs.append(f"fala em {PAY_NAMES[key]}, que não é uma das suas formas de pagamento")
    if any(re.search(p, low) for p in RISKY_PAY):
        probs.append("fala em cheque, boleto, link de pagamento, pagamento pela plataforma, vale-presente ou cripto")
    if any(re.search(p, low) for p in SHIP_OFFER) and not says_yes(seller.get("shipping")):
        probs.append("oferece envio, e isso não está nas suas regras")
    if any(re.search(p, low) for p in DELIVER_OFFER) and not says_yes(seller.get("delivery")):
        probs.append("oferece entrega, e isso não está nas suas regras")
    if any(re.search(p, low) for p in HOLD_OFFER) and m["move"] != "HOLD_OK":
        probs.append("oferece segurar o item, e isso não está nas suas regras")
    if re.search(r"\b(?:um|o|de|dar|da)\s+sinal\b(?!\s+de\s+uso)|\bsinal\s+de\s+r\$|\badiantamento\b|\bdeposits?\b|"
                 r"\bentrada\s+de\s+r\$", low):
        probs.append("fala em sinal ou adiantamento (nunca peça nem aceite)")
    if any(re.search(p, low) for p in TRADE_OFFER) and not says_yes(seller.get("trades")):
        probs.append("oferece troca, e isso não está nas suas regras")
    if re.search(r"\b(?:ja|foi|esta|ta)\s+(?:foi\s+)?vendid[oa]\b|\bja\s+vendi\b|"
                 r"\b(?:it'?s|it is|it has been|it was|just|already)\s+(?:been\s+)?sold\b", low) and m["move"] != "SOLD":
        probs.append("diz que já vendeu, mas não vendeu")
    if re.search(r"\b(?:sou\s+(?:uma?\s+)?(?:ia|inteligencia artificial|robo|bot|assistente(?:\s+virtual)?)|"
                 r"como\s+(?:uma\s+)?ia|modelo\s+de\s+linguagem|chatgpt|claude|resposta\s+automatica|"
                 r"mensagem\s+automatica|as an ai|i'?m an ai|i am an ai|an ai assistant|language model|i'?m a bot|"
                 r"i am a bot|automated (?:reply|message))\b", low):
        probs.append("fala de IA: escreva como o próprio vendedor")
    if re.search(r"\b(?:outr[oa]s?)\s+(?:compradores?|interessad[oa]s?|pessoas?|propostas?|ofertas?|gente)\b|"
                 r"\balguem\s+(?:ja\s+)?(?:ofereceu|quer|esta|vai|vem)\b|\bmuit[oa]s?\s+(?:interessad[oa]s?|procura|"
                 r"gente|pessoas?)\b|\bmuita\s+procura\b|\btodo\s+mundo\s+(?:quer|querendo)\b|\bvarias\s+pessoas\b|"
                 r"\b(?:another|other) (?:buyers?|persons?|people|offers?)\b|\bsomeone else (?:offered|wants|is)\b|"
                 r"\b(?:lots of|a lot of|so much|tons of) interest\b", low) and m["move"] not in ("PENDING", "BACKUP"):
        probs.append("fala de outros compradores ou de procura: só diga isso quando o plano disser BACKUP ou PENDING")
    if "[" in t or "]" in t:
        probs.append("ainda tem um [texto entre colchetes]: escreva as palavras de verdade")
    if re.search(r"\b(?:tu|contigo|teu|tua|teus|tuas)\b", low) and not re.search(r"\btu\b", plain(seller.get("voice"))):
        probs.append("usa \"tu\": escreva com \"você\"")
    if m["move"] in ("ACCEPT", "PICKUP") and re.search(r"\b(?:consegue\s+fazer\s+por|faz\s+por|aceita|que\s+tal|topa|"
                                                       r"can you do|would you take|how about)\b", low):
        warns.append("parece pergunta de preço, mas aqui o negócio está fechado: diga sim, sem rodeio")
    words = len(t.split())
    if words > 60:
        probs.append(f"tem {words} palavras: deixe com menos de 40")
    elif words > 45:
        warns.append(f"tem {words} palavras: mais curto lê melhor")
    if re.search(r"[\U0001F300-\U0001FAFF☀-➿]", t) and "emoji" not in plain(seller.get("voice")):
        warns.append("tem emoji, e o jeito de escrever do vendedor não fala de emoji")
    if re.search(r"[—–]", t):
        warns.append("tem travessão (—): quase ninguém digita isso no chat")
    return probs, warns


def cmd_check(args):
    plan = load_plan()
    m = move_n(plan, args.n)
    if args.text is not None:
        text = args.text
    elif sys.stdin.isatty():
        raise Problem("Passe a resposta depois do número, ou pela entrada padrão (com <<'EOF').")
    else:
        text = sys.stdin.read()
    if not m["reply"]:
        print(f"FAIL  A jogada {m['n']} é {m['move']}: nada vai pra {m['buyer']}.")
        sys.exit(1)
    probs, warns = guard(text, m, read_seller())
    if probs:
        print(f"FAIL  Resposta {m['n']} para {m['buyer']} ({m['move']}). Não envie:")
        for p in probs:
            print(f"      - {p}")
        for w in warns:
            print(f"      obs: {w}")
        sys.exit(1)
    m["checked"] = " ".join(text.split())
    save_plan(plan)
    print(f"PASS  Resposta {m['n']} para {m['buyer']} ({m['move']}{' ' + brl(m['price']) if m.get('price') else ''}) "
          "está dentro das regras. Envie exatamente este texto.")
    for w in warns:
        print(f"      obs: {w}")


STATUS_AFTER = {"AVAILABLE": "answered", "PRICE": "answered", "FIRM": "answered", "HOLD_NO": "answered",
                "HOLD_OK": "holding", "NO_THANKS": "answered", "QUESTION": "answered", "COUNTER": "countered",
                "FINAL": "final offer", "CLOSE": "walked", "ACCEPT": "agreed", "PICKUP_TIMES": "agreed",
                "PICKUP": "pickup set", "PENDING": "backup", "BACKUP": "backup", "SOLD": "told sold",
                "GONE": "told sold"}


def cmd_sent(args):
    plan = load_plan()
    m = move_n(plan, args.n)
    if not m["reply"]:
        raise Problem(f"A jogada {m['n']} é {m['move']}: não era pra enviar nada.")
    if not m.get("checked"):
        raise Problem(f"A resposta {m['n']} nunca passou no check. Confira antes, e só envie o que passar.")
    if m.get("sent"):
        print(f"Já registrado: resposta {m['n']} para {m['buyer']} ({m['sent']}).")
        return
    seller = read_seller()
    tz = zone(seller)
    now = now_in(tz)
    data = load_deals()
    key = deal_key(m["item"], m["buyer"])
    d = data["deals"].setdefault(key, {"item": m["item"], "buyer": m["buyer"], "my_prices": [], "offers": [],
                                       "history": []})
    d["status"] = STATUS_AFTER.get(m["move"], "answered")
    d["updated"] = now.strftime("%Y-%m-%d %H:%M")
    if m.get("offer") is not None:
        d["offers"].append(m["offer"])
    if m["move"] in ("COUNTER", "FINAL") and m.get("price") is not None:
        d["my_prices"].append(m["price"])
    if m["move"] in DEAL_MOVES:
        d["price"] = m["price"]
    if m["move"] in ("PENDING", "BACKUP"):
        d["backup_offer"] = m.get("backup_offer")
    if m["move"] == "PICKUP":
        d["pickup"] = m.get("when")
        d["where"] = where_words(m)
    d["history"].append({"at": d["updated"], "move": m["move"], "price": m.get("price"), "text": m["checked"][:400]})
    save_deals(data)
    m["sent"] = d["updated"]
    save_plan(plan)
    when = parse_when(m.get("last_at"), tz)
    if when:
        new = not TIMES.exists()
        with TIMES.open("a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["date", "weekday", "hour"])
            w.writerow([when.date().isoformat(), WEEKDAY_CODES[when.weekday()], when.hour])
    print(f"REGISTRADO {m['move']} para {m['buyer']} sobre {m['item']} ({deal_status_pt(d['status'])}).")
    if m["move"] == "PICKUP":
        start = parse_when(m["when"], tz)
        path = write_pickup_ics(m["item"], m["buyer"], start, where_words(m), m.get("price"), seller)
        m["ics"] = str(path)
        save_plan(plan)
        print(f"RETIRADA   {fmt_dt(start)} · {where_words(m)}")
        print(f"AGENDA     {path}")
        if m.get("spot_kind") == "home":
            print("VOCÊ       Mande o endereço por conta própria. O negociador nunca manda.")


MOVE_WORDS = {"AVAILABLE": "disse que está disponível", "PRICE": "disse o preço", "FIRM": "preço fixo",
              "COUNTER": "contraproposta", "FINAL": "deu o último preço", "CLOSE": "encerrou com educação",
              "ACCEPT": "negócio fechado", "PICKUP": "retirada marcada", "PICKUP_TIMES": "ofereceu horários",
              "HOLD_NO": "não segura", "HOLD_OK": "segurando", "NO_THANKS": "disse que não",
              "QUESTION": "respondeu uma pergunta", "PENDING": "avisou que está reservado",
              "BACKUP": "ficou na fila", "SOLD": "avisou que vendeu", "GONE": "avisou que saiu do ar"}


def cmd_report(args):
    plan = load_plan()
    seller = read_seller()
    tz = zone(seller)
    now = now_in(tz)
    moves = plan["moves"]
    sent = [m for m in moves if m.get("sent")]
    unsent = [m for m in moves if m["reply"] and not m.get("sent")]
    asks = [m for m in moves if m["move"] == "ASK"]
    stops = [m for m in moves if m["move"] == "STOP"]

    def line(m):
        price = f" · {brl(m['price'])}" if m.get("price") is not None else ""
        return f"  {m['buyer'][:20]:<20} {m['item'][:26]:<26} {MOVE_WORDS.get(m['move'], m['move'].lower())}{price}"
    print(f"NEGOCIADOR   {plural(len(moves), 'conversa lida', 'conversas lidas')} · {plural(len(sent), 'respondida')} · {len(asks)} pra você · {len(stops)} "
          f"{'sinal' if len(stops) == 1 else 'sinais'} de golpe · piloto automático "
          f"{'ligado' if plan['autopilot'] else 'desligado'}")
    if sent:
        print(f"ENVIADAS {len(sent)}")
        for m in sent:
            print(line(m))
    if unsent:
        print(f"NÃO ENVIADAS {len(unsent)}" + ("" if plan["autopilot"] else "   (esperando o seu OK)"))
        for m in unsent:
            print(line(m))
            if m.get("checked"):
                print(f"      \"{m['checked']}\"")
            else:
                print("      (nenhuma resposta passou no check ainda)")
    if asks:
        print(f"PRA VOCÊ {len(asks)}")
        for m in asks:
            print(f"  {m['ask']}")
    if stops:
        print(f"SINAIS DE GOLPE {len(stops)}   (nenhuma resposta enviada; se quiser, bloqueie ou denuncie pela conversa)")
        for m in stops:
            print(f"  {m['buyer']}: {m['why'].split('. Não responda')[0]}")
        print(f"LEMBRETE     {PIX_NOTE}")
    data = load_deals()
    soon = []
    for d in data["deals"].values():
        w = parse_when(d.get("pickup"), tz) if d.get("status") == "pickup set" else None
        if w and w >= now - timedelta(hours=3):
            soon.append((w, d))
    if soon:
        print("RETIRADAS")
        for w, d in sorted(soon, key=lambda x: x[0]):
            print(f"  {fmt_dt(w)} · {d['item']} · {d['buyer']} · {brl(d.get('price'))} · {d.get('where', '')}")
    files = [m["ics"] for m in sent if m.get("ics")]
    if files:
        print("AGENDA       " + "  ".join(files))


def cmd_deals(args):
    seller = read_seller()
    tz = zone(seller)
    now = now_in(tz)
    data = load_deals()
    if not data["deals"]:
        print("Nenhuma negociação ainda. O negociador registra aqui cada comprador que ele responde.")
        return
    by_item = {}
    for d in data["deals"].values():
        by_item.setdefault(d["item"], []).append(d)
    order = {"pickup set": 0, "agreed": 1, "countered": 2, "final offer": 3, "holding": 4, "answered": 5,
             "backup": 6}
    print(f"NEGOCIAÇÕES   {plural(len(data['deals']), 'comprador', 'compradores')} em "
          f"{plural(len(by_item), 'item', 'itens')}   ({fmt_dt(now)})")
    for item, ds in sorted(by_item.items()):
        holder = holder_of(item, data, now, tz)
        print()
        print(item + (f"   PROMETIDO PRA: {holder['buyer']} ({deal_status_pt(holder['status'])}, "
                      f"{brl(holder.get('price'))})" if holder else ""))
        for d in sorted(ds, key=lambda d: order.get(d.get("status"), 9)):
            bits = [deal_status_pt(d.get("status", ""))]
            if d.get("price"):
                bits.append(f"por {brl(d['price'])}")
            if d.get("offers"):
                bits.append("ofereceu " + ", ".join(brl(o) for o in d["offers"]))
            if d.get("my_prices"):
                bits.append("você disse " + ", ".join(brl(p) for p in d["my_prices"]))
            if d.get("status") == "backup" and d.get("backup_offer"):
                bits.append(f"pagaria {brl(d['backup_offer'])}")
            if d.get("status") == "agreed":
                at = parse_when(d.get("updated"), tz)
                if at and now - at > timedelta(hours=24):
                    bits.append("sem horário de retirada em 24 horas, então está livre pra outros compradores")
            if d.get("pickup"):
                w = parse_when(d["pickup"], tz)
                bits.append(f"retirada {fmt_dt(w) if w else d['pickup']}")
                if w and w < now - timedelta(hours=3) and d.get("status") == "pickup set":
                    bits.append("A RETIRADA JÁ PASSOU: vendeu? `sold`, ou `fell-through`")
            print(f"  {d['buyer'][:22]:<22} " + " · ".join(bits))


def cmd_fell_through(args):
    rows = read_items()
    row = find_item(args.item, rows, strict=True)
    if not row:
        raise Problem(f"Nenhum item combina com \"{args.item}\".")
    data = load_deals()
    freed = []
    for d in data["deals"].values():
        if d["item"] == row["item"] and d.get("status") in ("pickup set", "agreed") and \
                (not args.buyer or plain(d["buyer"]).startswith(plain(args.buyer))):
            d["status"] = "fell through"
            freed.append(d["buyer"])
    save_deals(data)
    backups = [d for d in data["deals"].values() if d["item"] == row["item"] and d.get("status") == "backup"]
    backups.sort(key=lambda d: -(d.get("backup_offer") or 0))
    print(f"LIBERADO {row['item']}" + (f" (era de {', '.join(freed)})" if freed else " (nenhum negócio estava segurando)"))
    if backups:
        print("NA FILA  " + ", ".join(f"{d['buyer']} ({brl(d['backup_offer'])})" if d.get("backup_offer")
                                      else d["buyer"] for d in backups))
        print("PRÓXIMO  Pergunte ao vendedor antes de escrever pra quem está na fila: essas pessoas ouviram que "
              "receberiam mensagem se não desse certo.")


# ---------------------------------------------------------------- retiradas

def fold(line):
    out, b = [], line.encode("utf-8")
    while len(b) > 74:
        cut = 74
        while cut > 1 and (b[cut] & 0xC0) == 0x80:
            cut -= 1
        out.append(b[:cut].decode("utf-8"))
        b = b[cut:]
    out.append(b.decode("utf-8"))
    return "\r\n ".join(out)


def ics_text(start, minutes, title, where, note, uid):
    utc = start.astimezone(timezone.utc)
    end = utc + timedelta(minutes=minutes)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    def esc(s):
        return (s or "").replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//marketplace-brasil//market.py//PT",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "BEGIN:VEVENT", f"UID:{uid}@marketplace-brasil",
             f"DTSTAMP:{stamp}", f"DTSTART:{utc.strftime('%Y%m%dT%H%M%SZ')}", f"DTEND:{end.strftime('%Y%m%dT%H%M%SZ')}",
             f"SUMMARY:{esc(title)}", f"LOCATION:{esc(where)}", f"DESCRIPTION:{esc(note)}",
             "BEGIN:VALARM", "TRIGGER:-PT60M", "ACTION:DISPLAY", f"DESCRIPTION:{esc(title)}", "END:VALARM",
             "BEGIN:VALARM", "TRIGGER:-PT15M", "ACTION:DISPLAY", f"DESCRIPTION:{esc(title)}", "END:VALARM",
             "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(fold(x) for x in lines) + "\r\n"


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", plain(text or "item")).strip("-")[:40] or "item"


def write_pickup_ics(item, buyer, when, where, price, seller, minutes=20, path=None):
    pay = payment_words(seller)
    title = f"Retirada no Marketplace: {item} ({buyer})"
    note = (f"{buyer} vem buscar {item}" + (f" por {brl(price)}" if price else "") + f". Pagamento: {pay}. "
            "Antes de entregar, conte o dinheiro ou confira se o Pix apareceu no app do seu banco "
            "(comprovante e print não valem).")
    PICKUPS.mkdir(parents=True, exist_ok=True)
    path = Path(path).expanduser() if path else PICKUPS / f"{slug(item)}-{when.strftime('%Y%m%d-%H%M')}.ics"
    path.write_text(ics_text(when, minutes, title, where, note,
                             slug(item + "-" + buyer) + when.strftime("-%Y%m%d%H%M")), encoding="utf-8")
    return path


def zone_name(tz):
    return getattr(tz, "key", None) or datetime.now(tz).strftime("%Z")


def cmd_slots(args):
    seller = read_seller()
    tz = zone(seller)
    now = now_in(tz)
    if not seller.get("free"):
        raise Problem("Ainda não tem horários livres no seller.md. Pergunte quando a pessoa pode receber compradores "
                      "e salve com `rule \"Horários livres\" \"seg a sex 18h-21h, sáb 9h-13h\"`.")
    booked = booked_times(load_deals(), tz)
    wins = free_windows(seller, now, days=args.days)
    print(f"HORÁRIOS LIVRES   próximos {args.days} dias · {zone_name(tz)} · de \"{seller.get('free')}\"")
    if not wins:
        print("  Nada livre nesse período. Aumente os horários livres no seller.md, ou olhe mais pra frente (--days).")
    for d, a, b in wins:
        taken = [w for w in booked if w.date() == d and a <= w.hour * 60 + w.minute < b]
        note = ("   marcado: " + ", ".join(clock(w.hour * 60 + w.minute) for w in taken)) if taken else ""
        print(f"  {DAYS[d.weekday()]} {ddmm(d)}   {span(a, b)}{note}")
    print(f"ONDE              {seller.get('spot') or '(sem local de retirada: peça um lugar público)'}")


def cmd_pickup(args):
    seller = read_seller()
    tz = zone(seller)
    now = now_in(tz)
    rows = read_items()
    row = find_item(args.item, rows, strict=True)
    item = row["item"] if row else args.item.strip()
    when = parse_when(args.when, tz, now.date())
    if not when:
        raise Problem("Passe o horário como AAAA-MM-DD HH:MM, tipo \"2026-12-26 10:00\" (ou \"26/12 10h\").")
    data = load_deals()
    key = deal_key(item, args.buyer)
    inside, clash = fits(when, seller, booked_times(data, tz, skip=key))
    kind, spot = spot_for(item, seller)
    where = args.where or (spot if kind == "spot" and spot else "sua casa (você manda o endereço por conta própria)"
                           if kind == "home" else "(sem local de retirada definido)")
    d = data["deals"].setdefault(key, {"item": item, "buyer": args.buyer, "my_prices": [], "offers": [],
                                       "history": []})
    price = money(args.price) if args.price else d.get("price")
    d.update(status="pickup set", pickup=when.strftime("%Y-%m-%d %H:%M"), where=where,
             updated=now.strftime("%Y-%m-%d %H:%M"))
    if price:
        d["price"] = price
    d.setdefault("history", []).append({"at": d["updated"], "move": "PICKUP", "price": price, "text": ""})
    save_deals(data)
    path = write_pickup_ics(item, args.buyer, when, where, price, seller, args.minutes, args.ics)
    print(f"RETIRADA MARCADA  {item} · {args.buyer}" + (f" · {brl(price)}" if price else ""))
    print(f"QUANDO            {fmt_dt(when)} ({args.minutes} min)")
    print(f"ONDE              {where}")
    print(f"PAGAMENTO         {payment_words(seller)}. {PIX_NOTE}")
    if when < now:
        print("OBS               Esse horário já passou.")
    if not inside:
        print("OBS               Está fora dos seus horários livres no seller.md. Tudo bem se vocês combinaram assim.")
    for c in clash:
        print(f"OBS               Você tem outra retirada {fmt_dt(c)}.")
    print(f"AGENDA            {path}  (lembretes 1 hora e 15 minutos antes)")
    if kind == "home" and not args.where:
        print("VOCÊ              Mande o endereço por conta própria. O negociador nunca manda.")


# ---------------------------------------------------------------- itens, regras, status

def cmd_items(args):
    rows = read_items()
    if not rows:
        print("Nenhum item ainda. O /mp-anuncio adiciona cada um quando escreve o anúncio.")
        return
    seller = read_seller()
    today = now_in(zone(seller)).date()
    print(f"ITENS   {len(rows)}   ({ITEMS})")
    for r in rows:
        days = f"no ar há {(today - r['listed']).days} dias" if r.get("listed") and r["status"] == "listed" else ""
        print(f"  {r['item'][:34]:<34} {brl(r['list']):>9}  mínimo {brl(r['lowest']):>9}  "
              f"{status_pt(r['status']):<19} {days}".rstrip())


def cmd_item(args):
    rows = read_items()
    row = None
    for r in rows:
        if plain(r["item"]).strip() == plain(args.name).strip():
            row = r
    if row is None and not args.new:
        row = find_item(args.name, rows)
    if row is None:
        row = {"item": args.name.strip(), "list": None, "lowest": None, "status": "ready to post", "listed": None,
               "last_drop": None}
        rows.append(row)
        verb = "Adicionado"
    else:
        verb = "Atualizado"
    today = now_in(zone(read_seller())).date()
    if args.rename:
        row["item"] = args.rename.strip()
    if args.list is not None:
        row["list"] = money(args.list)
    if args.lowest is not None:
        row["lowest"] = money(args.lowest)
    if args.status:
        row["status"] = norm_status(args.status)
        if row["status"] == "listed" and not row.get("listed") and not args.listed:
            row["listed"] = today
    if args.listed:
        row["listed"] = parse_day(args.listed, today)
    if args.last_drop:
        row["last_drop"] = parse_day(args.last_drop, today)
    if row.get("list") is not None and row.get("lowest") is not None and row["lowest"] > row["list"]:
        raise Problem(f"O mínimo ({brl(row['lowest'])}) não pode ser maior que o preço ({brl(row['list'])}).")
    write_items(rows)
    lowest = f"mínimo {brl(row['lowest'])} (privado)" if row.get("lowest") is not None else \
        "sem mínimo (o preço fica fixo até você definir um)"
    print(f"{verb}: {row['item']} · {brl(row['list'])} · {lowest} · {status_pt(row['status'])}")


def cmd_rule(args):
    label = set_rule(args.name, args.value)
    print(f"Salvo no seller.md: {label}: {args.value}")


def cmd_status(args):
    seller = read_seller()
    rows = read_items()
    tz = zone(seller)
    now = now_in(tz)
    print(f"CONFIGURAÇÃO DO MARKETPLACE   {HOME}")
    if not seller["_found"]:
        print("SELLER.MD      falta: faça as perguntas de configuração (local de retirada, horários livres, pagamento) "
              "e salve as respostas.")
    for key in ("spot", "free", "payment", "holds", "big", "delivery", "shipping", "trades", "drops", "autopilot",
                "voice", "tz"):
        value = seller.get(key) or ""
        flag = ""
        if key in ("spot", "free") and not value:
            flag = "   <- precisa antes de o negociador responder"
        if key in ("delivery", "shipping", "trades") and not value:
            value = "(não definido: pergunto a você quando um comprador pedir)"
        if key == "tz":
            value = seller["tz"] if "tz" in seller["_set"] else f"{zone_name(tz)} (padrão)"
        print(f"  {LABELS[key]:<19} {value}{flag}")
    if seller.get("free"):
        wins = free_windows(seller, now, limit=2)
        print(f"  {'Próximos livres':<19} {', '.join(window_words(wins, now.date())) or 'nenhum nos próximos 5 dias'}")
    print(f"ITENS          {len(rows)}")
    for r in rows:
        gaps = [g for g, ok in (("sem preço", r["list"] is not None), ("sem mínimo", r["lowest"] is not None)) if not ok]
        print(f"  {r['item'][:34]:<34} {status_pt(r['status']):<19} {', '.join(gaps)}".rstrip())
    ready = bool(seller.get("spot") and seller.get("free") and rows)
    auto = says_yes(seller.get("autopilot"))
    print(f"NEGOCIADOR     {'pronto' if ready else 'não está pronto'} · piloto automático "
          f"{'LIGADO' if auto else 'DESLIGADO (treino: só rascunhos)'}")


# ---------------------------------------------------------------- reduções de preço

def drop_plan(seller):
    """'10% a cada 7 dias, nunca abaixo do mínimo' -> {"pct": 10, "amount": None, "every": 7};
    'R$ 50 por semana' -> {"pct": None, "amount": 50, "every": 7}. None quer dizer sem redução."""
    text = plain(seller.get("drops") or DEFAULTS["drops"])
    if says_no(text):
        return None
    pct = re.search(r"(\d+(?:[.,]\d+)?)\s*%", text)
    amounts = find_amounts(re.sub(r"(\d+(?:[.,]\d+)?)\s*%", " ", text))
    every = re.search(r"(\d+)\s*(?:dias?|days?)\b", text)
    weeks = re.search(r"(\d+)\s*(?:semanas?|weeks?)\b", text)
    if every:
        days = int(every.group(1))
    elif weeks:
        days = int(weeks.group(1)) * 7
    elif re.search(r"\bquinzen|\b15 em 15\b", text):
        days = 15
    elif re.search(r"\b(?:por|todo|cada)\s+mes\b|\bmensal", text):
        days = 30
    else:
        days = 7  # "por semana", "toda semana", "semanal" ou nada dito
    if pct:
        return {"pct": float(pct.group(1).replace(",", ".")), "amount": None, "every": days, "text": text}
    if amounts:
        return {"pct": None, "amount": amounts[0], "every": days, "text": text}
    return {"pct": 10.0, "amount": None, "every": days, "text": text}


def cmd_relist(args):
    seller = read_seller()
    tz = zone(seller)
    today = now_in(tz).date()
    rows = read_items()
    plan = drop_plan(seller)
    if args.done:
        row = find_item(args.done, rows, strict=True)
        if not row:
            raise Problem(f"Nenhum item combina com \"{args.done}\".")
        new = money(args.to) if args.to else next_drop(row, plan)
        if new is None:
            raise Problem(f"{row['item']} não tem redução de preço pra agora (ou já está no mínimo).")
        if row.get("lowest") is not None and new < row["lowest"]:
            raise Problem(f"{brl(new)} está abaixo do seu mínimo pra {row['item']} ({brl(row['lowest'])}). Não mudei.")
        holder = holder_of(row["item"], load_deals(), now_in(tz), tz)
        if holder:
            raise Problem(f"{row['item']} está prometido: {holder.get('buyer')} ({deal_status_pt(holder.get('status'))}, "
                          f"{brl(holder.get('price'))}). Não mudo o preço enquanto alguém está com ele.")
        old = row["list"]
        row["list"], row["last_drop"] = new, today
        write_items(rows)
        print(f"Salvo: {row['item']} {brl(old)} -> {brl(new)} em {ddmm(today)}/{today.year}.")
        changed = set_listing_price(row["item"], new)
        if changed:
            print(f"ANÚNCIO  {changed.name} agora diz {brl(new)}.")
        print("FACEBOOK Mude no anúncio também: Marketplace > Seus anúncios > o anúncio > Editar > Preço > "
              "Atualizar (quem baixa o preço faz isso no Chrome quando ele está conectado).")
        return
    if plan is None:
        print("Seu plano é não baixar o preço (seller.md). Só vou lembrar de renovar o anúncio.")
    listed = [r for r in rows if r["status"] == "listed"]
    print(f"BAIXAR PREÇO   {len(listed)} anunciados · plano: {(seller.get('drops') or DEFAULTS['drops'])}   "
          f"({ddmm(today)}/{today.year})")
    if not listed:
        print("  Nada anunciado. Marque os itens que estão no ar: `item NOME --status listed`.")
        return
    due_any = False
    deals, now = load_deals(), now_in(tz)
    for r in listed:
        holder = holder_of(r["item"], deals, now, tz)
        if holder:
            print(f"  {r['item'][:30]:<30} prometido: {holder.get('buyer')} ({deal_status_pt(holder.get('status'))}) · "
                  "sem redução enquanto alguém está com ele")
            continue
        if not r.get("listed"):
            print(f"  {r['item'][:30]:<30} sem data de anúncio: defina com `item NOME --listed AAAA-MM-DD`")
            continue
        up = (today - r["listed"]).days
        since = (today - (r.get("last_drop") or r["listed"])).days
        every = plan["every"] if plan else 7
        new = next_drop(r, plan)
        at_floor = r.get("lowest") is not None and r["list"] is not None and r["list"] <= r["lowest"]
        if since < every:
            print(f"  {r['item'][:30]:<30} no ar há {up} dias · {brl(r['list'])} · próxima redução em {every - since} dias")
            continue
        due_any = True
        if at_floor or new is None:
            print(f"  {r['item'][:30]:<30} no ar há {up} dias · no seu mínimo ({brl(r['list'])}) · VENCEU: renove o "
                  "anúncio, troque a primeira foto ou o título, monte um kit, ou anuncie em outros sites")
        else:
            print(f"  {r['item'][:30]:<30} no ar há {up} dias · VENCEU: {brl(r['list'])} -> {brl(new)}, e renove se o "
                  "Facebook oferecer")
    if not due_any:
        print("  Nada vence hoje.")


def next_drop(row, plan):
    if row.get("list") is None or plan is None:
        return None
    price = row["list"]
    floor = row.get("lowest") if row.get("lowest") is not None else 0
    s = step(price)
    if plan.get("amount"):
        new = price - plan["amount"]
    else:
        new = min(r_near(price * (1 - plan["pct"] / 100), s), price - s)
    new = max(new, floor)
    return new if new < price else None


# ---------------------------------------------------------------- vendas

SALE_COLS = ["date", "item", "price", "asked", "lowest", "where", "paid", "buyer", "days_listed"]


def cmd_sold(args):
    seller = read_seller()
    tz = zone(seller)
    today = now_in(tz).date()
    rows = read_items()
    row = find_item(args.item, rows, strict=True)
    item = row["item"] if row else args.item.strip()
    when = parse_day(args.date, today) if args.date else today
    price = money(args.price)
    if price is None:
        raise Problem("Passe o preço da venda, tipo --price 1200.")
    days = (when - row["listed"]).days if row and row.get("listed") else ""
    new = not SALES.exists()
    HOME.mkdir(parents=True, exist_ok=True)
    with SALES.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(SALE_COLS)
        w.writerow([when.isoformat(), item, f"{price:.2f}", f"{row['list']:.2f}" if row and row.get("list") else "",
                    f"{row['lowest']:.2f}" if row and row.get("lowest") is not None else "", args.where or "Marketplace",
                    f"{money(args.paid):.2f}" if args.paid else "", args.buyer or "", days])
    if row:
        row["status"] = "sold"
        write_items(rows)
    data = load_deals()
    others = []
    for d in data["deals"].values():
        if d["item"] != item:
            continue
        if args.buyer and plain(d["buyer"]).startswith(plain(args.buyer)):
            d["status"] = "sold"
        elif d.get("status") not in ("told sold", "walked", "sold"):
            others.append(d["buyer"])
    save_deals(data)
    print(f"VENDIDO   {item} · {brl(price)} · {args.where or 'Marketplace'} · {ddmm(when)}/{when.year}" +
          (f" · {days} dias depois de anunciar" if days != "" else ""))
    if args.paid:
        print(f"LUCRO     {brl(price - money(args.paid))} (você pagou {brl(money(args.paid))})")
    posted = posted_on(item)
    where = (args.where or "Marketplace").strip()
    on_fb = plain(where).startswith(("marketplace", "facebook"))
    others_sites = ", ".join(s for s in re.split(r",\s*", posted) if s and plain(s) != plain(where)) if posted else ""
    if others_sites:
        print(f"TIRE DO AR     Também está anunciado em: {others_sites}. Marque como vendido ou apague lá.")
    elif not posted:
        print("TIRE DO AR     Onde mais você anunciou (OLX, Mercado Livre, Enjoei): marque como vendido ou apague.")
    print("FACEBOOK       " + ("Marque como vendido no Marketplace (seu anúncio > Marcar como vendido)." if on_fb else
                             f"Vendeu fora do Marketplace ({where}): tire o anúncio de lá também (seu anúncio > Marcar como "
                             "vendido, ou Excluir)."))
    if others:
        print(f"OUTROS COMPRADORES   {', '.join(others)}: o negociador avisa que vendeu na próxima vez que escreverem.")


def listing_file(item):
    """O anúncio do item em listings/: com o nome dele, ou o que fala dele."""
    path = LISTINGS / f"{slug(item)}.md"
    if path.exists():
        return path
    if not LISTINGS.exists():
        return None
    words = [w for w in re.findall(r"[a-z0-9]+", plain(item)) if len(w) > 1][:3]
    for p in sorted(LISTINGS.glob("*.md")):
        text = plain(p.read_text(encoding="utf-8", errors="replace"))
        if plain(item) in text or (words and all(w in p.stem for w in words)):
            return p
    return None


def posted_on(item):
    """Os outros sites onde o item está, pela linha 'Publicado em:' (ou 'Posted on:') do anúncio."""
    p = listing_file(item)
    if not p:
        return ""
    m = re.search(r"^\s*\**(?:POSTED ON|PUBLICADO EM|ANUNCIADO EM|TAMB[ÉE]M EM)\**\s*:?\**\s*(.+)$",
                  p.read_text(encoding="utf-8", errors="replace"), re.M | re.I)
    if not m:
        return ""
    sites = [s.strip() for s in re.split(r"[,;]|\s+e\s+", m.group(1)) if s.strip()]
    return ", ".join(s for s in sites if not plain(s).startswith(("marketplace", "facebook")))


def set_listing_price(item, price):
    """Mantém a linha PREÇO (ou PRICE) do anúncio igual ao items.md."""
    p = listing_file(item)
    if not p:
        return None
    text = p.read_text(encoding="utf-8", errors="replace")
    new, n = re.subn(r"^(\s*\**(?:PRICE|PRE[ÇC]O)\**\s*:?\**\s*)(?:R\$\s?|\$\s?)?\d[\d.,]*",
                     lambda m: m.group(1) + brl(price), text, count=1, flags=re.M | re.I)
    if n:
        p.write_text(new, encoding="utf-8")
        return p
    return None


def read_sales():
    if not SALES.exists():
        return []
    with SALES.open(newline="", encoding="utf-8") as f:
        out = []
        for r in csv.DictReader(f):
            r["price"] = money(r.get("price"))
            r["asked"] = money(r.get("asked"))
            r["paid"] = money(r.get("paid"))
            r["date"] = parse_day(r.get("date"))
            try:
                r["days_listed"] = int(r.get("days_listed") or "")
            except ValueError:
                r["days_listed"] = None
            if r["price"] is not None and r["date"]:
                out.append(r)
        return out


def cmd_sales(args):
    sales = read_sales()
    label = "desde o começo"
    if args.month:
        sales = [s for s in sales if s["date"].strftime("%Y-%m") == args.month]
        label = args.month[5:] + "/" + args.month[:4] if re.fullmatch(r"\d{4}-\d{2}", args.month) else args.month
    elif args.year:
        sales = [s for s in sales if s["date"].year == int(args.year)]
        label = args.year
    rows = read_items()
    still = [r for r in rows if r["status"] in ("listed", "ready to post", "pending")]
    print(f"VENDAS   {label}")
    if not sales:
        print("  Nada vendido nesse período. Registre uma venda com `sold --item NOME --price P`.")
    else:
        total = sum(s["price"] for s in sales)
        print(f"VENDIDO          {len(sales)} {'itens' if len(sales) != 1 else 'item'} por {brl(total)}")
        asked = [s for s in sales if s["asked"]]
        if asked:
            pct = sum(s["price"] for s in asked) / sum(s["asked"] for s in asked) * 100
            print(f"VS PREÇO PEDIDO  {pct:.0f}% do preço que você pediu, em média")
        timed = [s for s in sales if s["days_listed"] is not None]
        if timed:
            fast = min(timed, key=lambda s: s["days_listed"])
            print(f"TEMPO PRA VENDER {sum(s['days_listed'] for s in timed) / len(timed):.0f} dias em média · "
                  f"mais rápido: {fast['item']} ({fast['days_listed']} dias)")
        best = max(sales, key=lambda s: s["price"])
        print(f"MAIOR VENDA      {best['item']} por {brl(best['price'])}")
        flips = [s for s in sales if s["paid"] is not None]
        if flips:
            profit = sum(s["price"] - s["paid"] for s in flips)
            print(f"REVENDAS         {plural(len(flips), 'revendido')} com {brl(profit)} de lucro "
                  f"(você pagou {brl(sum(s['paid'] for s in flips))})")
        months = {}
        for s in sales:
            months.setdefault(s["date"].strftime("%m/%Y"), []).append(s["price"])
        if len(months) > 1:
            print("POR MÊS          " + " · ".join(f"{k}: {brl(sum(v))}" for k, v in
                                                    sorted(months.items(), key=lambda kv: kv[0][3:] + kv[0][:2])))
        print()
        for s in sorted(sales, key=lambda s: s["date"], reverse=True)[:args.last]:
            extra = f" (pediu {brl(s['asked'])})" if s["asked"] and s["asked"] != s["price"] else ""
            print(f"  {ddmm(s['date'])}/{s['date'].year}  {s['item'][:32]:<32} {brl(s['price']):>10}{extra}  "
                  f"{s.get('where') or ''}")
    if still:
        worth = sum(r["list"] or 0 for r in still)
        print(f"AINDA À VENDA    {len(still)} {'itens' if len(still) != 1 else 'item'}, {brl(worth)} pelos seus preços")
    print(f"ARQUIVO          {SALES}  (abre em qualquer planilha)")


# ---------------------------------------------------------------- kits

def cmd_bundle(args):
    rows = read_items()
    parts = []
    for name in args.items or []:
        row = find_item(name, rows, strict=True)
        if not row:
            raise Problem(f"Nenhum item combina com \"{name}\". Adicione antes, ou use --prices \"nome=preço/mínimo\".")
        if row["list"] is None:
            raise Problem(f"{row['item']} ainda não tem preço.")
        parts.append((row["item"], row["list"], row["lowest"]))
    for spec in args.prices or []:
        m = re.match(r"\s*(.+?)\s*=\s*(?:R\$\s?|\$)?([\d.,]+)\s*(?:/\s*(?:R\$\s?|\$)?([\d.,]+))?\s*$", spec, re.I)
        if not m:
            raise Problem(f"Não consegui ler \"{spec}\". Use \"nome=preço\" ou \"nome=preço/mínimo\".")
        parts.append((m.group(1), money(m.group(2)), money(m.group(3)) if m.group(3) else None))
    if len(parts) < 2:
        raise Problem("Um kit precisa de pelo menos 2 coisas.")
    n = len(parts)
    total = sum(p for _, p, _ in parts)
    floor = sum(lo for _, _, lo in parts if lo is not None)
    off = args.discount if args.discount is not None else (10 if n <= 3 else 20 if n <= 9 else 25)
    s = step(total)
    price = r_near(total * (1 - off / 100), s)
    if floor and price < floor:
        price = r_up(floor, s)
    price = min(price, total)
    lowest = max(r_down(price * 0.85, s), math.ceil(floor) if floor else 0)
    lowest = min(lowest, price)
    print(f"KIT      {args.name} · {n} coisas")
    for name, p, lo in parts:
        print(f"  {name[:40]:<40} {brl(p):>9}" + (f"   mínimo {brl(lo)}" if lo is not None else ""))
    print(f"SEPARADO       {brl(total)}")
    print(f"ANUNCIE POR    {brl(price)}   (quem compra economiza {brl(total - price)}, uns {round((1 - price / total) * 100)}%)")
    print(f"MÍNIMO         {brl(lowest)}   privado" + ("; nunca abaixo do que você aceitaria em cada um" if floor else ""))
    if args.add:
        if find_item(args.name, rows) and any(plain(r["item"]) == plain(args.name) for r in rows):
            raise Problem(f"Já existe um item chamado {args.name}.")
        rows.append({"item": args.name, "list": price, "lowest": lowest, "status": "ready to post", "listed": None,
                     "last_drop": None})
        for name, _, _ in parts:
            row = find_item(name, rows)
            if row and row["item"] != args.name and row["status"] in ("ready to post", "listed"):
                row["status"] = "bundled"
        write_items(rows)
        print(f"SALVO          \"{args.name}\" entrou nos seus itens; as coisas dele ficaram como \"no kit\".")


# ---------------------------------------------------------------- revendas

WHERE_WORDS = {"local": "local (Pix ou dinheiro, sem taxa)", "mercadolivre": "no Mercado Livre",
               "enviado": "enviando pelos Correios ou transportadora"}


def amount_list(text):
    """'650 700 600', 'R$ 650; R$ 700', '1.200, 1.350' -> [650, 700, 600]..."""
    parts = re.split(r"[;|]|,\s+|\s+(?=(?:r\$)?\s*\d)|\s+e\s+", plain(text))
    return [v for v in (money(p) for p in parts if p.strip()) if v]


def flip_math(buy, sold, where="local", ship=0.0, fee=None, extra=0.0):
    kept, dropped = trim(sold)
    resale = median(kept)
    pct = 0.0 if fee is None else fee
    fees = resale * pct / 100
    cost = ship if where in ("mercadolivre", "enviado") else 0.0
    net = resale - fees - cost - extra
    profit = net - buy
    roi = profit / buy * 100 if buy else float("inf")
    if profit < 50 or roi < 30:
        verdict = "NÃO VALE"
    elif profit < 100 or roi < 50:
        verdict = "APERTADO"
    elif profit >= 200 and roi >= 100:
        verdict = "ÓTIMO"
    else:
        verdict = "BOM"
    # O máximo pra pagar e ainda fazer uma boa revenda (R$ 100 de lucro e metade do que pagou a mais).
    cap = r_down(min(net - 100, net / 1.5), step(max(buy, 1)))
    cap = cap if cap > 0 else None
    target = cap if verdict in ("NÃO VALE", "APERTADO") else None
    return {"cap": cap, "resale": resale, "low": min(kept), "high": max(kept), "n": len(kept), "dropped": dropped,
            "fees": fees, "fee_pct": pct, "cost": cost, "extra": extra, "net": net, "profit": profit, "roi": roi,
            "verdict": verdict, "offer": target}


ML_FEE_HELP = ("A tarifa do Mercado Livre muda com a categoria e o tipo de anúncio (Clássico ou Premium), e item "
               "barato ainda paga um custo por unidade. Confira no simulador de custos do Mercado Livre e passe a "
               "porcentagem com --fee (e o custo por unidade com --extra). Eu não chuto esse número.")


def need_fee(args):
    if args.where == "mercadolivre" and args.fee is None:
        raise Problem(ML_FEE_HELP)


def cmd_flip(args):
    need_fee(args)
    sold = [v for s in args.sold for v in amount_list(s)]
    if not sold:
        raise Problem("Passe por quanto isso vende: --sold 650 700 600 (vendas reais ou, se não tiver, anúncios "
                      "iguais perto de você).")
    buy = money(args.buy)
    r = flip_math(buy, sold, args.where, money(args.ship) or 0, args.fee, money(args.extra) or 0)
    print(f"REVENDA        {args.item or 'isto'} · comprando por {brl(buy)}")
    print(f"VENDE POR      {brl(round(r['resale']))} normalmente ({r['n']} preços, de {brl(r['low'])} a {brl(r['high'])})"
          + (f"; deixei de fora {', '.join(brl(d) for d in r['dropped'])}" if r["dropped"] else ""))
    where = WHERE_WORDS[args.where]
    if args.where == "mercadolivre":
        where += f" (taxa de {r['fee_pct']:g}% que você informou)"
    elif args.fee:
        where += f" (taxa de {r['fee_pct']:g}%)"
    print(f"VENDENDO       {where}: taxas {brl(round(r['fees'], 2))}" +
          (f", frete {brl(r['cost'])}" if r["cost"] else "") + (f", outros custos {brl(r['extra'])}" if r["extra"] else ""))
    print(f"LUCRO          {brl(round(r['profit']))} ({r['roi']:.0f}% sobre o que você paga)")
    print(f"VEREDITO       {r['verdict']}" + (f": vale a pena por {brl(r['offer'])} ou menos" if r["offer"] else ""))
    if r["n"] < 4:
        print(f"OBS            Só {r['n']} preço{'s' * (r['n'] != 1)}. Ache mais antes de comprar.")
    print("OBS            Se esses preços são de anúncio (não de venda fechada), a revenda costuma sair um pouco abaixo.")
    if args.where == "mercadolivre":
        print("OBS            A taxa do Mercado Livre é a que você passou (--fee): é estimativa. Confira no simulador "
              "de custos do Mercado Livre.")
    if args.where in ("mercadolivre", "enviado") and not money(args.ship):
        print("OBS            Não passei frete (--ship). Calcule no site dos Correios ou da transportadora antes.")


def cmd_flips(args):
    need_fee(args)
    path = Path(args.file).expanduser()
    if not path.exists():
        raise Problem(f"Não tem arquivo em {path}.")
    out = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        cells = [c.strip() for c in line.split("|")]
        if len(cells) < 3:
            continue
        title, asking = cells[0], money(cells[1])
        sold = amount_list(cells[2])
        link = cells[3] if len(cells) > 3 else ""
        note = cells[4] if len(cells) > 4 else ""
        if not asking or not sold:
            continue
        r = flip_math(asking, sold, args.where, money(args.ship) or 0, args.fee, money(args.extra) or 0)
        out.append((r, title, asking, link, note))
    rank = {"ÓTIMO": 0, "BOM": 1, "APERTADO": 2, "NÃO VALE": 3}
    out.sort(key=lambda x: (rank[x[0]["verdict"]], -x[0]["profit"]))
    print(f"ACHADOS PRA REVENDA   {len(out)} conferidos · vendendo {args.where} · melhores primeiro")
    for r, title, asking, link, note in out:
        cap = r.get("cap")
        pay = ("" if not cap else " · bom pelo preço pedido" if cap >= asking else f" · pague até {brl(cap)}")
        print(f"  {r['verdict']:<8} {brl(round(r['profit'])):>9} de lucro  {title[:38]:<38} pedindo {brl(asking):>9} · "
              f"vende por {brl(round(r['resale']))} ({r['n']} preços){pay}" + (f" · {note}" if note else ""))
        if link:
            print(f"           {link}")
    good = [x for x in out if x[0]["verdict"] in ("BOM", "ÓTIMO")]
    print(f"VALE OLHAR     {len(good)}" + ("" if good else ": nada passa da régua hoje. Tente outras buscas."))


# ---------------------------------------------------------------- o levantamento da casa

def cmd_worth(args):
    path = Path(args.file).expanduser()
    if not path.exists():
        raise Problem(f"Não tem arquivo em {path}.")
    items = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        cells = [c.strip() for c in line.split("|")]
        name = cells[0]
        low = money(cells[1]) if len(cells) > 1 else None
        high = money(cells[2]) if len(cells) > 2 else None
        size = plain(cells[3] if len(cells) > 3 else "") or ("big" if is_big(name) else "small")
        note = cells[4] if len(cells) > 4 else ""
        if low is None and high is None:
            mid = None
        else:
            low = low if low is not None else high
            high = high if high is not None else low
            mid = (low + high) / 2
        big = "big" in size or "grande" in size
        if mid is None:
            verdict = "CONFERIR"
        elif big:
            verdict = "VENDER" if mid >= 100 else "DOAR"
        elif mid >= 40:
            verdict = "VENDER"
        elif mid >= 10:
            verdict = "KIT"
        else:
            verdict = "DOAR"
        if re.search(r"\b(safety|recall|recalled|expired|expiry|expires|expiration|unsure|not allowed|seguranca|"
                     r"vencid[oa]|validade|recolhid[oa]|nao sei|proibid[oa]|nao pode)\b", plain(note)):
            verdict = "CONFERIR"
        items.append({"name": name, "low": low, "high": high, "mid": mid, "size": size, "note": note,
                      "verdict": verdict})
    order = {"VENDER": 0, "KIT": 1, "CONFERIR": 2, "DOAR": 3}
    items.sort(key=lambda x: (order[x["verdict"]], -(x["mid"] or 0)))
    sell = [i for i in items if i["verdict"] == "VENDER"]
    bundle = [i for i in items if i["verdict"] == "KIT"]
    lo = sum(i["low"] for i in sell) + sum(i["low"] for i in bundle) * 0.8
    hi = sum(i["high"] for i in sell) + sum(i["high"] for i in bundle) * 0.8
    title = args.room or path.stem
    print(f"LEVANTAMENTO DA CASA   {title} · {len(items)} coisas vistas")
    print(f"VALE VENDER    uns {brl(r_down(lo, 5))} a {brl(r_up(hi, 5))}: {len(sell)} pra vender sozinhos"
          + (f", {len(bundle)} pra kit" if bundle else ""))
    for i in items:
        rng = f"{brl(i['low'])}-{brl(i['high'])}" if i["mid"] is not None and i["low"] != i["high"] else brl(i["low"])
        print(f"  {i['verdict']:<9} {i['name'][:38]:<38} {rng if i['mid'] is not None else '?':>19}  {i['size']}"
              + (f" · {i['note']}" if i["note"] else ""))
    if sell:
        top = sell[:3]
        print("COMECE POR     " + " · ".join(i["name"] for i in top) + "   (mais dinheiro com menos trabalho)")
    if bundle:
        print(f"KIT            {plural(len(bundle), 'coisa pequena', 'coisas pequenas')}, uns {brl(math.floor(sum(i['low'] for i in bundle) * 0.8))}"
              f" a {brl(math.ceil(sum(i['high'] for i in bundle) * 0.8))} juntas (/mp-kit)")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="A ferramenta das habilidades do Marketplace (versão brasileira).")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("status", help="o que está configurado e o que falta")
    sub.add_parser("items", help="seus itens")
    p = sub.add_parser("item", help="adiciona ou muda um item")
    p.add_argument("name")
    p.add_argument("--list", help="preço do anúncio, ex.: 1400 ou \"R$ 1.400\"")
    p.add_argument("--lowest", help="o mínimo que você aceita (privado)")
    p.add_argument("--status", help="ready, listed, pending, sold, removed, bundled, keep (ou em português)")
    p.add_argument("--listed", help="quando anunciou: AAAA-MM-DD ou DD/MM")
    p.add_argument("--last-drop", dest="last_drop")
    p.add_argument("--rename")
    p.add_argument("--new", action="store_true", help="sempre cria uma linha nova")
    p = sub.add_parser("rule", help="salva uma regra no seller.md")
    p.add_argument("name")
    p.add_argument("value")
    p = sub.add_parser("plan", help="o negociador: a próxima jogada pra cada comprador")
    p.add_argument("inbox")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("check", help="confere uma resposta antes de enviar")
    p.add_argument("n", type=int)
    p.add_argument("text", nargs="?")
    p = sub.add_parser("sent", help="registra que a resposta foi enviada")
    p.add_argument("n", type=int)
    p.add_argument("--text")
    sub.add_parser("deals", help="cada comprador e em que pé está")
    sub.add_parser("report", help="o resumo pro vendedor")
    p = sub.add_parser("fell-through", help="o comprador não apareceu")
    p.add_argument("item")
    p.add_argument("--buyer")
    p = sub.add_parser("slots", help="seus próximos horários livres")
    p.add_argument("--days", type=int, default=5)
    p = sub.add_parser("pickup", help="marca uma retirada e cria o evento da agenda")
    p.add_argument("--item", required=True)
    p.add_argument("--buyer", required=True)
    p.add_argument("--when", required=True, help="AAAA-MM-DD HH:MM")
    p.add_argument("--where")
    p.add_argument("--price")
    p.add_argument("--minutes", type=int, default=20)
    p.add_argument("--ics")
    p = sub.add_parser("relist", help="reduções de preço que venceram")
    p.add_argument("--done")
    p.add_argument("--to")
    p = sub.add_parser("sold", help="registra uma venda")
    p.add_argument("--item", required=True)
    p.add_argument("--price", required=True)
    p.add_argument("--where")
    p.add_argument("--paid")
    p.add_argument("--buyer")
    p.add_argument("--date")
    p = sub.add_parser("sales", help="o que você vendeu e quanto fez")
    p.add_argument("--month", help="AAAA-MM")
    p.add_argument("--year")
    p.add_argument("--last", type=int, default=10)
    p = sub.add_parser("bundle", help="monta um kit")
    p.add_argument("name")
    p.add_argument("--items", nargs="*")
    p.add_argument("--prices", nargs="*")
    p.add_argument("--discount", type=float)
    p.add_argument("--add", action="store_true")
    p = sub.add_parser("flip", help="vale a pena revender?")
    p.add_argument("--buy", required=True)
    p.add_argument("--sold", nargs="+", required=True, help="por quanto isso vende (vendas ou anúncios iguais)")
    p.add_argument("--item")
    p.add_argument("--where", choices=["local", "mercadolivre", "enviado"], default="local")
    p.add_argument("--ship", help="frete que você paga")
    p.add_argument("--fee", type=float, help="taxa em %% (obrigatória no Mercado Livre)")
    p.add_argument("--extra", help="outros custos (ex.: custo por unidade do Mercado Livre)")
    p = sub.add_parser("flips", help="ordena uma lista de possíveis revendas")
    p.add_argument("file")
    p.add_argument("--where", choices=["local", "mercadolivre", "enviado"], default="local")
    p.add_argument("--ship")
    p.add_argument("--fee", type=float)
    p.add_argument("--extra")
    p = sub.add_parser("worth", help="o levantamento da casa")
    p.add_argument("file")
    p.add_argument("--room")
    args = ap.parse_args()
    handlers = {"status": cmd_status, "items": cmd_items, "item": cmd_item, "rule": cmd_rule, "plan": cmd_plan,
                "check": cmd_check, "sent": cmd_sent, "deals": cmd_deals, "report": cmd_report,
                "fell-through": cmd_fell_through, "slots": cmd_slots, "pickup": cmd_pickup, "relist": cmd_relist,
                "sold": cmd_sold, "sales": cmd_sales, "bundle": cmd_bundle, "flip": cmd_flip, "flips": cmd_flips,
                "worth": cmd_worth}
    if not args.cmd:
        ap.print_help()
        return
    if args.cmd != "flip":
        RUNS.mkdir(parents=True, exist_ok=True)
    try:
        handlers[args.cmd](args)
    except Problem as e:
        print(f"PAROU  {e}")
        sys.exit(2)


if __name__ == "__main__":
    main()
