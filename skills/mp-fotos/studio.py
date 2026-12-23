#!/usr/bin/env python3
"""O ajudante do estúdio de fotos: prepara as fotos, escreve o pedido de edição, a lista de conferência e uma
página pra comparar lado a lado.

  python3 studio.py prep foto1.HEIC foto2.jpg --item "Bicicleta Caloi Elite aro 29"   cópias em JPEG prontas pra subir
  python3 studio.py prompt --look white                    o pedido de edição (white, gray, wood ou floor)
  python3 studio.py check --item "Bicicleta Caloi Elite aro 29" --flaws "risco no quadro" "banco gasto"
  python3 studio.py page --item "Bicicleta Caloi Elite aro 29" original.jpg=studio-1.jpg ...   página lado a lado

O pedido de edição fica em inglês de propósito: os modelos de imagem entendem melhor. Todo o resto é em português.
Python 3 puro, nada pra instalar. Os arquivos vão em ~/.claude/marketplace-brasil/photos/<item>/
(ou na pasta de $MARKETPLACE_HOME).
"""
import argparse
import html
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

HOME = Path(os.environ.get("MARKETPLACE_HOME") or (Path.home() / ".claude" / "marketplace-brasil")).expanduser()

LOOKS = {
    "white": "a clean, seamless pure white studio background",
    "gray": "a smooth, seamless light gray studio background",
    "wood": "a plain light wood tabletop against a soft white wall",
    "floor": "a plain light floor against a plain white wall, like a simple photo studio",
}

# O pedido nunca diz o nome do item nem os defeitos: o modelo de imagem acrescenta o que o pedido cita.
PROMPT = (
    "Turn this photo into a clean, professional product photo of the item in it. "
    "Keep the item, and any accessories shown with it, exactly as they are: the same shape, size, proportions, "
    "color, material, logos, text, buttons and parts, and every scratch, scuff, mark, stain and sign of wear "
    "exactly where it is. Do not repair, clean, restyle, sharpen or replace anything, and do not add or remove "
    "any part or accessory. Change only the background and the light: put it on {look}, with soft, even studio "
    "light and a gentle, natural shadow under it. Show the whole item, centered, with a little space around it. "
    "Add nothing that isn't in the original photo: no props, no text, no hands."
)


def plain(text):
    text = unicodedata.normalize("NFKD", str(text or "")).lower()
    return "".join(c for c in text if not unicodedata.combining(c))


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", plain(text or "item")).strip("-")[:40] or "item"


def folder(item):
    path = HOME / "photos" / slug(item)
    path.mkdir(parents=True, exist_ok=True)
    return path


def size_of(path):
    if sys.platform != "darwin":
        return ""
    try:
        out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)], capture_output=True,
                             text=True, timeout=30).stdout
        w = re.search(r"pixelWidth:\s*(\d+)", out)
        h = re.search(r"pixelHeight:\s*(\d+)", out)
        return f"{w.group(1)}x{h.group(1)}" if w and h else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def cmd_prep(args):
    out = folder(args.item)
    ready = []
    for i, name in enumerate(args.photos, 1):
        src = Path(name).expanduser()
        if not src.exists():
            print(f"NÃO ACHEI  {src}")
            continue
        ext = src.suffix.lower()
        if ext in (".jpg", ".jpeg", ".png"):
            ready.append(src)
            continue
        if ext in (".heic", ".heif", ".webp", ".tif", ".tiff"):
            if sys.platform != "darwin" or not shutil.which("sips"):
                print(f"CONVERTER  {src.name}: salve como JPEG antes (abra a foto e exporte como JPEG).")
                continue
            dest = out / f"original-{i}.jpg"
            subprocess.run(["sips", "-s", "format", "jpeg", str(src), "--out", str(dest)], capture_output=True,
                           timeout=60)
            if dest.exists():
                ready.append(dest)
            else:
                print(f"CONVERTER  {src.name} não converteu. Salve como JPEG antes.")
            continue
        print(f"PULEI      {src.name}: não é uma foto que dá pra usar (JPEG, PNG ou HEIC).")
    print(f"PRONTAS PRA SUBIR   {len(ready)} foto{'s' * (len(ready) != 1)} de {args.item}")
    for p in ready:
        mb = p.stat().st_size / 1_000_000
        dims = size_of(p)
        print(f"  {p}   {mb:.1f} MB{'   ' + dims if dims else ''}")
    print(f"AS FOTOS DE ESTÚDIO VÃO EM   {out}/studio-1.jpg, studio-2.jpg ...")
    print("AS ORIGINAIS                ficam onde estão, sem mexer. Elas vão no anúncio também.")


def cmd_prompt(args):
    print(PROMPT.format(look=LOOKS[args.look]))


def cmd_check(args):
    print(f"CONFIRA CADA FOTO DE ESTÚDIO COM A ORIGINAL   {args.item}")
    print("  [ ] Mesmo item: formato, proporção, cor e material iguais")
    print("  [ ] Marcas, escritas, botões e peças: nos mesmos lugares, com as mesmas palavras, nada novo, nada faltando")
    flaws = "; ".join(args.flaws) if args.flaws else "toda marca que dá pra ver na original"
    print(f"  [ ] Todo defeito que aparece na original continua lá, no mesmo lugar: {flaws}")
    print("  [ ] Nada acrescentado nem tirado: nenhum objeto ou peça nova, e todo acessório da original está lá")
    print("  [ ] Nada cortado: o item inteiro aparece na foto")
    print("  [ ] Não parece mais novo, mais limpo ou melhor do que é")
    print("ALGUM ITEM SEM MARCAR   Não use. Fique com a foto original da pessoa e diga por quê.")


def cmd_page(args):
    out = folder(args.item)
    rows = []
    for pair in args.pairs:
        if "=" not in pair:
            print(f"PULEI    {pair}: use original=estudio")
            continue
        a, b = (Path(x).expanduser().resolve() for x in pair.split("=", 1))
        rows.append((a, b))
    if not rows:
        print("PAROU    Nada pra mostrar. Passe pares assim: original.jpg=studio-1.jpg")
        sys.exit(2)
    cells = "\n".join(
        f'<div class="pair"><figure><img src="{html.escape(a.as_uri())}"><figcaption>Sua foto</figcaption></figure>'
        f'<figure><img src="{html.escape(b.as_uri())}"><figcaption>Foto de estúdio</figcaption></figure></div>'
        for a, b in rows)
    page = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>{html.escape(args.item)}: fotos de estúdio</title>
<style>
body {{ font: 16px/1.4 -apple-system, system-ui, sans-serif; margin: 24px; color: #1d1d1f; background: #f5f5f7; }}
h1 {{ font-size: 22px; margin: 0 0 4px; }} p {{ margin: 0 0 20px; color: #555; }}
.pair {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 28px; }}
figure {{ margin: 0; background: #fff; border-radius: 12px; padding: 12px; }}
img {{ width: 100%; height: 420px; object-fit: contain; display: block; }}
figcaption {{ text-align: center; margin-top: 8px; font-weight: 600; }}
</style></head><body>
<h1>{html.escape(args.item)}: suas fotos e as versões de estúdio</h1>
<p>Confira cada par: mesmo item, mesmas marcas e o mesmo desgaste, nada acrescentado. Use uma foto de estúdio
como primeira do anúncio, e depois todas as suas fotos.</p>
{cells}
</body></html>
"""
    path = out / "compare.html"
    path.write_text(page, encoding="utf-8")
    print(f"PÁGINA   {path}")
    print(f"ABRA     open \"{path}\"" if sys.platform == "darwin" else "ABRA     com dois cliques no arquivo")


def main():
    ap = argparse.ArgumentParser(description="O ajudante do estúdio de fotos.")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("prep")
    p.add_argument("photos", nargs="+")
    p.add_argument("--item", required=True)
    p = sub.add_parser("prompt")
    p.add_argument("--look", choices=sorted(LOOKS), default="white")
    p = sub.add_parser("check")
    p.add_argument("--item", required=True)
    p.add_argument("--flaws", nargs="*")
    p = sub.add_parser("page")
    p.add_argument("pairs", nargs="+")
    p.add_argument("--item", required=True)
    args = ap.parse_args()
    if not args.cmd:
        ap.print_help()
        return
    {"prep": cmd_prep, "prompt": cmd_prompt, "check": cmd_check, "page": cmd_page}[args.cmd](args)


if __name__ == "__main__":
    main()
