#!/usr/bin/env python3
"""Planeja quando anunciar no Marketplace, e o que fazer se o anúncio ficar parado.

  python3 when.py --item "Bicicleta Caloi Elite aro 29"
  python3 when.py --item "Geladeira Brastemp 375L" --price 1800 --lowest 1500 --ics geladeira.ics
  python3 when.py --item "Ventilador Arno" --free "seg a sex 18h-21h, sáb 9h-13h" --tz America/Recife

O Facebook não divulga quando os compradores do Marketplace navegam. Então isto parte de quando
as pessoas têm tempo livre pra olhar e vir buscar (à noite depois do trabalho, de manhã no fim de
semana, um dia antes do fim de semana pra coisa grande), pula os feriados nacionais (Carnaval,
Sexta-feira Santa e Corpus Christi incluídos) e confere a época do item. Quando já houver horários
dos seus próprios compradores registrados (~/.claude/marketplace-brasil/buyer-times.csv, escrito
pelo negociador), ele planeja por eles.

--ics grava lembretes que você abre com dois cliques pra pôr na agenda. Python 3.9+ puro.
"""
import argparse
import csv
import math
import os
import re
import sys
import unicodedata
import uuid
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
except ImportError:  # Python < 3.9
    ZoneInfo = None

DAYS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
WEEKDAY_CODES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
BIG = ["sofa", "sofa cama", "guarda roupa", "roupeiro", "cama", "beliche", "bicama", "colchao", "colchoes", "geladeira",
       "refrigerador", "freezer", "frigobar", "maquina de lavar", "lava e seca", "lava loucas", "tanquinho", "secadora",
       "fogao", "cooktop", "mesa", "estante", "rack", "painel de tv", "painel para tv", "comoda", "armario",
       "sapateira", "cristaleira", "buffet", "aparador", "balcao", "esteira", "bicicleta ergometrica", "eliptico",
       "piano", "churrasqueira", "berco", "escrivaninha", "poltrona", "cadeira", "sinuca", "pebolim", "cama elastica",
       "estacao de musculacao", "piscina", "ar condicionado",
       "couch", "sectional", "dresser", "table", "bed", "mattress", "bookshelf", "bookcase",
       "cabinet", "wardrobe", "armoire", "futon", "recliner", "fridge", "refrigerator", "washer",
       "dryer", "stove", "oven", "dishwasher", "treadmill", "elliptical", "grill", "patio",
       "trampoline", "crib", "desk", "tv stand", "hutch", "loveseat", "headboard", "bunk", "kayak",
       "mower", "home gym", "squat rack", "pool table", "hot tub", "shed", "armchair", "chair"]
# (palavras, meses fortes, meses fracos, explicação). A primeira que combina vale, então a ordem importa.
SEASONS = [
    (["arvore de natal", "pisca pisca", "enfeite de natal", "enfeites de natal", "presepio", "natal", "papai noel",
      "christmas"],
     [10, 11, 12], [1, 2, 3, 4, 5, 6, 7, 8], "coisa de Natal vende de outubro até meados de dezembro"),
    (["fantasia", "abada", "carnaval", "glitter", "costume"],
     [1, 2], [4, 5, 6, 7, 8, 9, 10], "fantasia vende em janeiro e fevereiro, antes do Carnaval"),
    (["festa junina", "caipira", "chapeu de palha", "arraial", "quadrilha", "bandeirinha"],
     [5, 6], [8, 9, 10, 11, 12, 1, 2], "coisa de Festa Junina vende em maio e junho"),
    (["ventilador", "ar condicionado", "climatizador", "piscina", "boia", "guarda sol", "cadeira de praia", "cooler",
      "caixa termica", "prancha", "biquini", "sunga", "air conditioner", "fan", "pool"],
     [12, 1, 2, 3], [5, 6, 7, 8], "ventilador, ar-condicionado e piscina vendem no calor, de dezembro a março"),
    (["aquecedor", "casaco", "jaqueta", "blusa de frio", "moletom", "edredom", "cobertor", "manta", "bota", "lareira",
      "luva", "cachecol", "gorro", "parka", "heater", "winter coat"],
     [6, 7, 8], [11, 12, 1, 2], "aquecedor e casaco vendem no inverno, de junho a agosto"),
    (["esteira", "bicicleta ergometrica", "ergometrica", "halter", "halteres", "anilha", "kettlebell", "eliptico",
      "estacao de musculacao", "spinning", "colchonete", "yoga", "treadmill", "dumbbell", "weights"],
     [1, 2], [6, 7], "aparelho de ginástica costuma vender melhor em janeiro e fevereiro (promessa de Ano Novo)"),
    (["mochila", "material escolar", "calculadora", "livro didatico", "livro escolar", "uniforme", "estojo",
      "lancheira", "escrivaninha", "mesa de estudo", "cadeira de escritorio", "notebook", "backpack"],
     [1, 2], [], "material de escola vende em janeiro e fevereiro, na volta às aulas"),
    (["brinquedo", "boneca", "boneco", "lego", "carrinho de controle", "patinete", "pelucia", "videogame",
      "playstation", "ps5", "ps4", "xbox", "nintendo", "switch", "bicicleta infantil", "toy", "doll"],
     [9, 10, 11, 12], [], "brinquedo vende antes do Dia das Crianças (12 de outubro) e do Natal"),
    (["bolsa", "perfume", "joia", "air fryer", "airfryer", "cafeteira", "batedeira", "liquidificador",
      "maquina de costura", "secador", "chapinha", "panela"],
     [4, 5, 11, 12], [], "presente vende antes do Dia das Mães (maio) e do Natal"),
    (["fone", "headphone", "airpods", "jbl", "caixa de som", "ipad", "tablet", "kindle", "drone", "camera",
      "relogio", "smartwatch", "celular", "iphone", "speaker", "watch"],
     [11, 12], [], "eletrônico de presente vende melhor em novembro e dezembro"),
    (["bicicleta", "bike", "patins", "skate", "barraca", "camping", "churrasqueira", "caiaque", "bicycle", "grill",
      "tent", "kayak", "scooter"],
     [9, 10, 11, 12, 1, 2, 3], [6, 7], "coisa de ar livre (bicicleta, camping, churrasqueira) vende melhor na "
                                       "primavera e no verão, de setembro a março"),
    (["sofa", "guarda roupa", "cama", "colchao", "estante", "rack", "comoda", "armario", "mesa", "cadeira",
      "poltrona", "beliche", "criado mudo", "movel", "moveis", "geladeira", "fogao", "maquina de lavar",
      "couch", "dresser", "table", "bed", "mattress", "furniture"],
     [], [], "móveis e eletrodomésticos vendem o ano todo; o começo do mês, quando cai o salário, ajuda"),
]
BRAZIL_ZONES = ("America/Sao_Paulo", "America/Manaus", "America/Recife", "America/Fortaleza", "America/Belem",
                "America/Cuiaba", "America/Campo_Grande", "America/Porto_Velho", "America/Rio_Branco",
                "America/Noronha", "America/Bahia", "America/Maceio", "America/Araguaina", "America/Santarem",
                "America/Boa_Vista", "America/Eirunepe", "Brazil/East", "Brazil/West", "Brazil/Acre",
                "Brazil/DeNoronha")
DEFAULT_TZ = "America/Sao_Paulo"


def plain(text):
    text = unicodedata.normalize("NFKD", str(text or "")).lower()
    return "".join(c for c in text if not unicodedata.combining(c))


def home_dir():
    return os.path.expanduser(os.environ.get("MARKETPLACE_HOME") or "~/.claude/marketplace-brasil")


def seller_tz():
    """O 'Fuso horário' do seller.md, se tiver."""
    path = os.path.join(home_dir(), "seller.md")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"\s*[-*]\s*\**(fuso horario|fuso|time zone|timezone)\**\s*:\s*(\S+)", plain(line))
            if m:
                return line.split(":", 1)[1].strip().strip("*").strip()
    return None


def local_zone(name=None):
    """--tz, senão $MARKETPLACE_TZ, senão o Fuso horário do seller.md, senão o fuso do computador se for do
    Brasil, senão America/Sao_Paulo."""
    for candidate in (name, os.environ.get("MARKETPLACE_TZ"), seller_tz()):
        if candidate and ZoneInfo:
            try:
                return ZoneInfo(candidate)
            except Exception:
                if candidate == name:
                    sys.exit(f"Não conheço o fuso \"{name}\". Use um como America/Sao_Paulo ou America/Manaus.")
    real = os.path.realpath("/etc/localtime")
    machine = real.split("zoneinfo/", 1)[1] if "zoneinfo/" in real else ""
    if ZoneInfo:
        for candidate in ((machine,) if machine in BRAZIL_ZONES else ()) + (DEFAULT_TZ,):
            try:
                return ZoneInfo(candidate)
            except Exception:
                continue
    return timezone(timedelta(hours=-3), "BRT")


def zone_name(tz):
    return getattr(tz, "key", None) or datetime.now(tz).strftime("%Z")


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


def holidays_for(year):
    """Feriados nacionais do Brasil, os móveis (Carnaval, Sexta-feira Santa, Corpus Christi, contados pela Páscoa)
    e as vésperas de Natal e Ano Novo, quando quase ninguém sai pra buscar coisa."""
    p = easter(year)
    return {date(year, 1, 1): "Ano Novo", p - timedelta(days=48): "segunda de Carnaval",
            p - timedelta(days=47): "terça de Carnaval", p - timedelta(days=2): "Sexta-feira Santa",
            date(year, 4, 21): "Tiradentes", date(year, 5, 1): "Dia do Trabalho",
            p + timedelta(days=60): "Corpus Christi", date(year, 9, 7): "Independência",
            date(year, 10, 12): "Nossa Senhora Aparecida", date(year, 11, 2): "Finados",
            date(year, 11, 15): "Proclamação da República", date(year, 11, 20): "Consciência Negra",
            date(year, 12, 24): "véspera de Natal", date(year, 12, 25): "Natal",
            date(year, 12, 31): "véspera de Ano Novo"}


def has(text, words):
    text = re.sub(r"[-_/]", " ", plain(text))
    return any(re.search(r"\b" + re.escape(plain(w).replace("-", " ")) + r"(?:s|es)?\b", text) for w in words)


# ---------------------------------------------------------------- horários livres (igual ao market.py)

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
                      r"\s*(?:-|–|—|\ba\b|\bas\b|\bao\b|\bate\b(?:\s+(?:as|o)\b)?|\bto\b|\buntil\b|\btill\b)\s*" +
                      TIME_PART, re.I)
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
    """'seg a sex 18h-21h, sáb 9h-13h' ou 'weekdays 18-21, sat 9-13' -> {dia da semana: [(hora_início, hora_fim)]}"""
    out = {}
    if not spec:
        return out
    carry = []

    def add(days, window):
        for d in days or list(range(7)):
            hours = (window[0] // 60, min(24, -(-window[1] // 60)))
            if hours not in out.setdefault(d, []):
                out[d].append(hours)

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
            start = to_min(after.group(1), after.group(2), ap)
            window, cut = (start, min(start + 180, 1440)), after.start()
        elif until:
            end = to_min(until.group(1), until.group(2), until.group(3))
            window, cut = (max(end - 180, 480), end), until.start()
        else:
            for word, rng in PART_OF_DAY.items():
                if re.search(r"\b" + word + r"\b", part):
                    window = rng
                    break
        days = days_in(part[:cut] if (m or after or until) else part)
        if window is None:
            carry += days
            continue
        add(carry + days, window)
        carry = []
    if carry:  # "sábado" sozinho, sem horário: das 9h às 18h
        add(carry, (540, 1080))
    return out


# ---------------------------------------------------------------- o plano

def own_pattern(path):
    path = os.path.expanduser(path or os.path.join(home_dir(), "buyer-times.csv"))
    if not os.path.exists(path):
        return None
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if len(rows) < 15:
        return {"count": len(rows)}
    blocks = Counter()
    for r in rows:
        try:
            hour = int(r["hour"])
            code = plain(r["weekday"])[:3]
            day = WEEKDAY_CODES.index(code.title()) if code.title() in WEEKDAY_CODES else [plain(d) for d in DAYS].index(code)
        except (KeyError, ValueError):
            continue
        blocks[(day, hour // 3 * 3)] += 1
    return {"count": len(rows), "top": blocks.most_common(3)}


def hour_span(h):
    return f"das {h}h às {(h + 3) % 24}h"


def candidates(start, tz, big, holidays, free, mine):
    """Dá nota pros horários de anunciar nos próximos 8 dias."""
    out = []
    now = datetime.now(tz) if start == datetime.now(tz).date() else None
    for offset in range(8):
        day = start + timedelta(days=offset)
        if day in holidays:
            continue
        wd = day.weekday()
        if mine and mine.get("top"):
            slots = [(time(h, 0), 10 * n, f"seus compradores escrevem mais {DAYS[d]} {hour_span(h)}")
                     for (d, h), n in mine["top"] if d == wd]
        else:
            slots = []
            if wd < 5:
                score = 3 + (2 if wd in (3, 4) else 0) + (2 if big and wd in (3, 4) else 0) - (1 if big and wd in (0, 1) else 0)
                why = ("o pessoal olha depois do trabalho, e o anúncio fica novo pro fim de semana" if wd in (3, 4)
                       else "o pessoal olha depois do trabalho")
                if big and wd in (3, 4):
                    why = "o pessoal olha depois do trabalho, e coisa grande se busca no fim de semana"
                slots.append((time(19, 0), score, why))
            else:
                score = 3 if wd == 5 else 2
                slots.append((time(9, 0), score, "manhã de fim de semana, quando as pessoas têm tempo de vir buscar"))
        for t, score, why in slots:
            when = datetime.combine(day, t, tzinfo=tz)
            if now and when < now + timedelta(minutes=20):
                continue
            if free:
                windows = free.get(wd, [])
                if not any(a <= t.hour < b and t.hour + 1 <= b for a, b in windows):
                    continue
            out.append((score, when, why))
    out.sort(key=lambda x: (-x[0], x[1]))
    return out


def shift_off_holiday(d, holidays):
    while d in holidays:
        d += timedelta(days=1)
    return d


def step(price):
    for limit, size in ((20, 1), (100, 5), (500, 10), (1000, 25), (5000, 50)):
        if price < limit:
            return size
    return 100


def round_down(price):
    s = step(price)
    return math.floor(price / s + 1e-9) * s


def brl(x):
    if abs(x - round(x)) < 0.005:
        return "R$ " + f"{int(round(x)):,}".replace(",", ".")
    return "R$ " + f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def money(text):
    """'1.800', 'R$ 1.800', '1,8 mil', '1800' -> 1800."""
    if text is None:
        return None
    low = plain(text)
    m = re.search(r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d+(?:[.,]\d{1,2})?)(?!\d|[.,]\d)(?:\s*(mil|k)\b)?", low)
    if not m:
        raise argparse.ArgumentTypeError(f"não consegui ler o valor \"{text}\"")
    s = m.group(1)
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?", s):
        whole, _, cents = s.partition(",")
        value = float(whole.replace(".", "") + "." + (cents or "0"))
    else:
        value = float(s.replace(",", "."))
    return value * (1000 if m.group(2) else 1)


def clock(dt):
    return f"{dt.hour}h{dt.minute:02d}" if dt.minute else f"{dt.hour}h"


def fmt(dt):
    """'sáb, 26/12, às 9h'."""
    return f"{DAYS[dt.weekday()]}, {dt.day:02d}/{dt.month:02d}, {'à' if dt.hour == 1 else 'às'} {clock(dt)}"


def ics_event(start, title, note, tz, minutes=30):
    utc = start.astimezone(timezone.utc) if start.tzinfo else start
    end = utc + timedelta(minutes=minutes)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    esc = lambda s: s.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")
    return "\r\n".join([
        "BEGIN:VEVENT", f"UID:{uuid.uuid4()}@marketplace-brasil", f"DTSTAMP:{stamp}",
        f"DTSTART:{utc.strftime('%Y%m%dT%H%M%SZ')}", f"DTEND:{end.strftime('%Y%m%dT%H%M%SZ')}",
        f"SUMMARY:{esc(title)}", f"DESCRIPTION:{esc(note)}",
        "BEGIN:VALARM", "TRIGGER:-PT10M", "ACTION:DISPLAY", f"DESCRIPTION:{esc(title)}", "END:VALARM",
        "END:VEVENT"])


def main():
    ap = argparse.ArgumentParser(description="Planeja quando anunciar no Marketplace.")
    ap.add_argument("--item", required=True, help="o que você está vendendo")
    ap.add_argument("--kind", choices=["big", "small"], help="big = precisa de carreto, small = cabe no carro")
    ap.add_argument("--price", type=money, help="o preço do anúncio")
    ap.add_argument("--lowest", type=money, help="o mínimo que você aceita (privado)")
    ap.add_argument("--tz", help="fuso, ex.: America/Sao_Paulo (padrão: o do seller.md, senão America/Sao_Paulo)")
    ap.add_argument("--from", dest="start", help="AAAA-MM-DD (padrão: hoje)")
    ap.add_argument("--free", help="quando você consegue responder, ex.: 'seg a sex 18h-21h, sáb 9h-13h'")
    ap.add_argument("--times", help="seu buyer-times.csv (padrão: ~/.claude/marketplace-brasil/buyer-times.csv)")
    ap.add_argument("--no-holidays", action="store_true", help="não pula os feriados")
    ap.add_argument("--ics", help="grava os lembretes neste arquivo .ics")
    args = ap.parse_args()

    tz = local_zone(args.tz)
    today = datetime.now(tz).date()
    start = datetime.strptime(args.start, "%Y-%m-%d").date() if args.start else today
    item = args.item.strip()
    big = args.kind == "big" if args.kind else has(item, BIG)
    holidays = {} if args.no_holidays else {**holidays_for(start.year), **holidays_for(start.year + 1)}
    mine = own_pattern(args.times)
    free = parse_free(args.free)

    picks = candidates(start, tz, big, holidays, free, mine)
    if not picks and free:
        picks = candidates(start, tz, big, holidays, {}, mine)
        free_note = "Nenhum dos melhores horários cabe nas horas que você passou, então estes contam que você consegue responder."
    else:
        free_note = ""
    if not picks:
        sys.exit("Não achei horário pra anunciar nos próximos 8 dias. Tente --no-holidays ou uma data --from mais pra frente.")
    best = picks[0]
    backup = next((p for p in picks[1:] if p[1].date() != best[1].date()), None)

    lines = [f"QUANDO ANUNCIAR  {item} · {'grande (precisa de carreto)' if big else 'pequeno (cabe no carro)'} · "
             f"{zone_name(tz)}",
             f"ANUNCIE          {fmt(best[1])}   ({best[2]})"]
    if backup:
        lines.append(f"OUTRA OPÇÃO      {fmt(backup[1])}   ({backup[2]})")
    until = best[1] + timedelta(hours=2)
    lines.append(f"PRIMEIRAS HORAS  Fique perto do celular até umas {clock(until)}. Anúncio novo recebe as primeiras "
                 "mensagens logo depois de publicar, e quem responde primeiro costuma levar a venda.")
    if free_note:
        lines.append(f"OBS              {free_note}")

    season = next(((peak, slow, line) for words, peak, slow, line in SEASONS if has(item, words)), None)
    if season:
        peak, slow, line = season
        month = start.month
        if "Natal" in line and month == 12 and start.day > 18 and line.startswith("coisa de Natal"):
            lines.append("ÉPOCA            Última chamada: coisa de Natal para de vender lá pelo dia 20. Anuncie já, "
                         "com preço pra sair.")
        elif month in peak:
            lines.append(f"ÉPOCA            Está na época: {line}.")
        elif month in slow:
            lines.append(f"ÉPOCA            Época fraca: {line}. Se puder esperar, anuncie na época. Se não, "
                         "capriche no preço.")
        else:
            lines.append(f"ÉPOCA            Pode anunciar agora. Pra próxima: {line}.")

    window_days = [start + timedelta(days=i) for i in range(16)]
    skipped = sorted({h for h in window_days if h in holidays})
    if skipped:
        names = ", ".join(f"{holidays[d]} ({d.day:02d}/{d.month:02d})" for d in skipped)
        lines.append(f"FERIADOS         Pulei: {names}. Menos gente sai pra buscar coisa.")

    post = best[1]
    d3 = shift_off_holiday(post.date() + timedelta(days=3), holidays)
    d7 = shift_off_holiday(post.date() + timedelta(days=7), holidays)
    d14 = shift_off_holiday(post.date() + timedelta(days=14), holidays)
    at = lambda d: datetime.combine(d, post.timetz()) if post.tzinfo else datetime.combine(d, post.time())
    drop1 = drop2 = None
    if args.price:
        floor = args.lowest or 0
        drop1 = max(floor, round_down(args.price * 0.9))
        drop2 = max(floor, round_down(drop1 * 0.9))
    step1 = (f"Nenhuma mensagem ainda? Baixe pra {brl(drop1)}" if drop1 and drop1 < (args.price or 0)
             else "Nenhuma mensagem ainda? Baixe o preço uns 10%") + ", ou troque a primeira foto por uma melhor."
    step2 = ("Renove o anúncio se o Facebook mostrar a opção de renovar, pra ele aparecer como novo"
             + (f", e baixe pra {brl(drop2)}." if drop2 and drop1 and drop2 < drop1 else "."))
    final = drop2 or drop1
    step3 = (f"Nada ainda a {brl(final)}? Não é o preço: fotos novas, um título mais claro, ou outro site."
             if final else "Nada ainda? Não é o preço: fotos novas, um título mais claro, ou outro site.")
    ladder = [(at(d3), step1), (at(d7), step2), (at(d14), step3)]
    lines.append(f"SE FICAR PARADO  {fmt(ladder[0][0]).ljust(19)}   {ladder[0][1]}")
    for when, what in ladder[1:]:
        lines.append(f"                 {fmt(when).ljust(19)}   {what}")

    if mine and mine.get("top"):
        (d, h), n = mine["top"][0]
        lines.append(f"SEUS COMPRADORES Planejado pelas {mine['count']} mensagens registradas: a maioria chega "
                     f"{DAYS[d]} {hour_span(h)} ({n}).")
    else:
        have = mine["count"] if mine else 0
        lines.append(f"SEUS COMPRADORES {have} horário{'s' * (have != 1)} de mensagem registrado{'s' * (have != 1)} "
                     "até agora. Depois de uns 15, isto planeja pelo horário em que os seus compradores escrevem de "
                     "verdade.")

    if args.ics:
        path = os.path.expanduser(args.ics)
        events = [ics_event(post, f"Anunciar no Marketplace: {item}" + (f" ({brl(args.price)})" if args.price else ""),
                            "Anuncie agora e fique perto do celular nas primeiras duas horas.", tz)]
        events += [ics_event(w, f"{item}: {what.split('?')[0].split(',')[0]}", what, tz) for w, what in ladder]
        body = "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//marketplace-brasil//when.py//PT",
                            "CALSCALE:GREGORIAN"] + events + ["END:VCALENDAR"]) + "\r\n"
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(body)
        lines.append(f"LEMBRETES        {path}: {len(events)} lembretes. Abra com dois cliques pra pôr na sua agenda.")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
