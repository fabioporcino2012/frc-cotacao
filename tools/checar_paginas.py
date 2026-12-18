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
    alvo = re.search(r"<!-- frc-redirect https://cotacao\.floridarentalcar\.com\.br/dicas/([a-z0-9-]+)/ -->", t)
    if alvo:  # endereço antigo que leva ao guia novo: só confere o destino e o PDF que já foi enviado a clientes
        if not (raiz / alvo.group(1) / "material.json").is_file():
            erro(p, f"redirecionamento aponta para guia que não existe: {alvo.group(1)}")
        if not (p.parent / "guia.pdf").is_file():
            erro(p, "falta guia.pdf no endereço antigo")
        continue
    if p.parent.name == "revisao":
        continue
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

# tarefa 20215 (18/12/2026): nenhuma imagem sem conferência por visão; título nunca é a palavra-gatilho
def slug_(x):
    return re.sub(r"[^a-z0-9]+", "-", x.lower()).strip("-")
for f in sorted(raiz.glob("*/material.json")):
    m = json.loads(f.read_text(encoding="utf-8"))
    if not m.get("publicado"):
        continue
    pasta = f.parent
    if slug_(m["titulo"]) == slug_(m.get("palavra", "")) or len(slug_(m["titulo"]).split("-")) < 3:
        erro(f, f"título não é uma manchete: {m['titulo']!r}")
    if (m.get("revisao") or {}).get("estado") not in ("em_revisao", "revisada"):
        erro(f, "falta revisao.estado (em_revisao ou revisada)")
    cv = m["capa"]
    if not (pasta / cv["arquivo"]).is_file():
        erro(f, "capa não existe")
    if not cv.get("padrao") and not (cv.get("visao") or {}).get("aprovada"):
        erro(f, "capa sem aprovação da visão (capa.visao.aprovada)")
    for it in m["itens"]:
        if it.get("foto"):
            if not (pasta / it["foto"]).is_file():
                erro(f, f"foto não existe: {it['foto']}")
            if not (it.get("visao") or {}).get("aprovada"):
                erro(f, f"foto sem aprovação da visão: {it['foto']}")
    fotos = [it["foto"] for it in m["itens"] if it.get("foto")]
    hashes = [__import__("hashlib").sha1((pasta / x).read_bytes()).hexdigest() for x in fotos if (pasta / x).is_file()]
    if len(hashes) != len(set(hashes)):
        erro(f, "a mesma foto aparece em dois lugares do guia")

js = (raiz / "assets/rastreio.js").read_text() + (raiz / "assets/dicas.js").read_text()
for k in ["946623723392200", "fbq('track','PageView')", "fbq('track','Lead'", "eventID", "hq-step1-capture", "frc-pagina-evento", "source:'instagram_post'"]:
    if k not in js:
        erro(raiz / "assets/dicas.js", f"falta {k}")
print("ok" if not erros else f"{erros} erro(s)"); sys.exit(1 if erros else 0)
