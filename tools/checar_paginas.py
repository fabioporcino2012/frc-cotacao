"""Valida páginas de /dicas/ no padrão E458: SEO, GEO, logo, Pixel, rodapé FRC e formulário com consentimento."""
import html, json, re, sys, pathlib
raiz = pathlib.Path(__file__).resolve().parent.parent / "dicas"
obrig = ["946623723392200", "fbq('track','PageView')", "fbq('track','Lead'", "eventID", "hq-step1-capture",
         "floridarentalcar.com.br", "+1 407 458 6695", "@floridarentalcar", "7502 S Orange Blossom Trail",
         "4121 NW 25th St", "Aceito receber dicas e ofertas da Florida Rental Car", "og:title", "<title>", 'name="description"',
         'rel="canonical"', "og:image", "summary_large_image", "/dicas/assets/logo-frc.png", "source:'instagram_post'"]
erros = 0
def erro(p, msg):
    global erros
    print(f"ERRO {p.relative_to(raiz)}: {msg}"); erros += 1
for p in sorted(raiz.glob("*/index.html")) + [raiz / "modelo-post.html"]:
    t = p.read_text(encoding="utf-8")
    for k in obrig:
        if k not in t:
            erro(p, f"falta {k}")
    img = re.search(r'property="og:image" content="https://cotacao\.floridarentalcar\.com\.br/(dicas/[^"]+)"', t)
    if not img or not (raiz.parent / img.group(1)).is_file():
        erro(p, "og:image precisa apontar para um arquivo deste repositório")
    m = re.search(r'ld\+json">(.*?)</script>', t, re.S)
    try:
        grafo = json.loads(m.group(1))["@graph"]
    except Exception as e:
        erro(p, f"JSON-LD inválido {e}"); continue
    org = [n for n in grafo if "Organization" in str(n.get("@type"))]
    if not org or not org[0].get("logo"):
        erro(p, "falta Organization com logo")
    faq = [n for n in grafo if n.get("@type") == "FAQPage"]
    if not faq:
        erro(p, "falta FAQPage"); continue
    visivel = html.unescape(t[m.end():])
    for q in faq[0]["mainEntity"]:
        for trecho in (q["name"], q["acceptedAnswer"]["text"]):
            if trecho not in visivel:
                erro(p, f"texto do FAQPage não aparece igual na página: {trecho[:70]}")
print("ok" if not erros else f"{erros} erro(s)"); sys.exit(1 if erros else 0)
