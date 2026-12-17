"""Valida as páginas de /dicas/ e /suporte/ no padrão E458: SEO, GEO, logo, rastreio, WhatsApp flutuante, cadastro antes do conteúdo."""
import html, json, re, sys, pathlib
repo = pathlib.Path(__file__).resolve().parent.parent
raiz = repo / "dicas"
erros = 0
def erro(p, msg):
    global erros
    print(f"ERRO {p.relative_to(repo)}: {msg}"); erros += 1

comum = ["floridarentalcar.com.br", "+1 407 458 6695", "@floridarentalcar", "7502 S Orange Blossom Trail", "4121 NW 25th St",
         "og:title", "<title>", 'name="description"', 'rel="canonical"', "og:image", "summary_large_image",
         "/dicas/assets/logo-frc.png", "/dicas/assets/rastreio.js", 'class="zap"', "google.com/maps/search"]
material = ["Aceito receber dicas e ofertas da Florida Rental Car", "/dicas/assets/dicas.js", 'id="lead"', "window.FRC_MATERIAL"]

paginas = sorted(raiz.glob("*/index.html")) + [raiz / "modelo-post.html", raiz / "index.html", repo / "suporte/index.html"]
for p in paginas:
    t = p.read_text(encoding="utf-8")
    de_material = (p.parent / "material.json").is_file() or p.name == "modelo-post.html"
    for k in comum + (material if de_material else []):
        if k not in t:
            erro(p, f"falta {k}")
    if de_material:
        if t.find('id="lead"') > t.find('class="cards"') > -1:
            erro(p, "o cadastro precisa vir antes do conteúdo")
        if p.name != "modelo-post.html" and not (p.parent / "guia.pdf").is_file():
            erro(p, "falta guia.pdf")
    img = re.search(r'property="og:image" content="https://cotacao\.floridarentalcar\.com\.br/(dicas/[^"]+)"', t)
    if not img or not (repo / img.group(1)).is_file():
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

js = (raiz / "assets/rastreio.js").read_text() + (raiz / "assets/dicas.js").read_text()
for k in ["946623723392200", "fbq('track','PageView')", "fbq('track','Lead'", "eventID", "hq-step1-capture", "frc-pagina-evento", "source:'instagram_post'"]:
    if k not in js:
        erro(raiz / "assets/dicas.js", f"falta {k}")
print("ok" if not erros else f"{erros} erro(s)"); sys.exit(1 if erros else 0)
