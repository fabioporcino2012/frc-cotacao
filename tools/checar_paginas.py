"""Valida páginas de /dicas/: JSON-LD, Pixel, rodapé FRC e formulário com consentimento."""
import json, re, sys, pathlib
raiz = pathlib.Path(__file__).resolve().parent.parent / "dicas"
obrig = ["946623723392200", "fbq('track','PageView')", "fbq('track','Lead'", "eventID", "hq-step1-capture",
         "floridarentalcar.com.br", "+1 407 458 6695", "@floridarentalcar", "7502 S Orange Blossom Trail",
         "4121 NW 25th St", "Aceito receber dicas e ofertas da Florida Rental Car", "og:title", "<title>", 'name="description"']
erros = 0
for p in sorted(raiz.glob("*/index.html")) + [raiz / "modelo-post.html"]:
    t = p.read_text(encoding="utf-8")
    for k in obrig:
        if k not in t:
            print(f"ERRO {p.name}: falta {k}"); erros += 1
    m = re.search(r'ld\+json">(.*?)</script>', t, re.S)
    try: json.loads(m.group(1))
    except Exception as e: print(f"ERRO {p}: JSON-LD inválido {e}"); erros += 1
print("ok" if not erros else f"{erros} erro(s)"); sys.exit(1 if erros else 0)
