#!/usr/bin/env python3
"""Gera as páginas de material de /dicas/ a partir de dicas/<slug>/material.json (tarefa 20215, padrão E458).

Uso:
  python3 -I tools/gerar.py                 # páginas + central /dicas/ + modelo
  python3 -I tools/gerar.py --pdf <slug>    # também refaz dicas/<slug>/guia.pdf (precisa do Google Chrome)
"""
import html, json, os, pathlib, re, shutil, subprocess, sys, tempfile, urllib.parse

RAIZ = pathlib.Path(__file__).resolve().parent.parent
D = RAIZ / "dicas"
SITE = "https://cotacao.floridarentalcar.com.br"
ZAP = "14074586695"
FONTES = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
          '<link href="https://fonts.googleapis.com/css2?family=Sora:wght@400;600;700&family=Source+Sans+3:wght@400;600&display=swap" rel="stylesheet">')
BASES = {"Orlando": "7502 S Orange Blossom Trail, Orlando, FL 32809", "Miami": "4121 NW 25th St, Miami, FL 33142"}
e = lambda s: html.escape(str(s), quote=True)


def maps(endereco, local=""):
    q = f"{local}, {endereco}" if local else endereco
    return "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(q)


def zap(texto):
    return f"https://wa.me/{ZAP}?text=" + urllib.parse.quote(texto)


ICONE_ZAP = '<svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 3C8.8 3 3 8.8 3 16c0 2.3.6 4.5 1.7 6.4L3 29l6.8-1.8A13 13 0 0 0 16 29c7.2 0 13-5.8 13-13S23.2 3 16 3zm0 23.6c-2 0-3.9-.5-5.5-1.5l-.4-.2-4 1.1 1.1-3.9-.3-.4A10.6 10.6 0 1 1 16 26.6zm5.8-7.9c-.3-.2-1.9-.9-2.2-1s-.5-.2-.7.2-.8 1-1 1.2-.4.2-.7.1c-.3-.2-1.3-.5-2.5-1.6-.9-.8-1.6-1.9-1.800-2.200-.2-.3 0-.5.1-.6l.5-.6.3-.5v-.5l-1-2.400c-.3-.6-.5-.5-.7-.5h-.6c-.2 0-.5.1-.8.4s-1.1 1-1.1 2.500 1.1 2.900 1.2 3.1c.2.2 2.100 3.300 5.200 4.600 1.9.8 2.700.9 3.600.7.6-.1 1.900-.8 2.100-1.500.3-.7.3-1.400.2-1.500-.1-.2-.3-.3-.6-.4z"/></svg>'


def flutuante(texto):
    return f'<a class="zap" data-botao="whatsapp-flutuante" href="{e(zap(texto))}" target="_blank" rel="noopener" aria-label="Falar no WhatsApp">{ICONE_ZAP}<span>Falar no WhatsApp</span></a>'


def topo():
    return ('<header class="topo"><div class="wrap"><a href="https://floridarentalcar.com.br" data-botao="logo"><img src="/dicas/assets/logo-frc.png" alt="Florida Rental Car" width="231" height="30"></a>'
            '<nav><a href="/dicas/" data-botao="todos-os-guias">Todos os guias</a></nav></div></header>')


def rodape():
    b = "".join(f'<p><strong>{k}</strong><br><a href="{e(maps(v))}" data-botao="maps-base-{k.lower()}" target="_blank" rel="noopener">{e(v)}</a></p>' for k, v in BASES.items())
    return ('<footer class="rodape"><div class="wrap"><img src="/dicas/assets/logo-frc.png" alt="Florida Rental Car" width="185" height="24" loading="lazy"><div class="cols">'
            f'<p><a href="https://floridarentalcar.com.br">floridarentalcar.com.br</a><br>WhatsApp <a href="https://wa.me/{ZAP}">+1 407 458 6695</a><br>Instagram <a href="https://www.instagram.com/floridarentalcar">@floridarentalcar</a></p>{b}</div>'
            '<p>© 2026 Florida Rental Car</p></div></footer>')


def cabeca(titulo, desc, url, imagem, indexar, grafo, pagina):
    rob = "index,follow,max-image-preview:large" if indexar else "noindex,nofollow"
    ld = json.dumps({"@context": "https://schema.org", "@graph": grafo}, ensure_ascii=False).replace("</", "<\\/")
    return f'''<!doctype html>
<html lang="pt-BR"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="{rob}"><meta name="theme-color" content="#e32104">
<link rel="canonical" href="{e(url)}">
<meta property="og:type" content="article"><meta property="og:locale" content="pt_BR"><meta property="og:site_name" content="Florida Rental Car">
<meta property="og:title" content="{e(titulo)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}"><meta property="og:image" content="{e(imagem)}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(titulo)}"><meta name="twitter:description" content="{e(desc)}"><meta name="twitter:image" content="{e(imagem)}">
<link rel="icon" href="/dicas/assets/logo-frc.png">
{FONTES}
<link rel="stylesheet" href="/dicas/assets/dicas.css">
<script src="/dicas/assets/rastreio.js" data-pagina="{e(pagina)}"></script>
<script type="application/ld+json">{ld}</script>
</head><body>'''


ORG = {"@type": "Organization", "@id": "https://floridarentalcar.com.br/#org", "name": "Florida Rental Car", "url": "https://floridarentalcar.com.br",
       "logo": SITE + "/dicas/assets/logo-frc.png", "telephone": "+1-407-458-6695", "sameAs": ["https://www.instagram.com/floridarentalcar"]}


def card(m, it, gratis):
    base = f"/dicas/{m['slug']}/"
    foto = (f'<div class="foto"><img src="{e(base + it["foto"])}" alt="{e(it.get("alt") or it["titulo"])}" loading="lazy" width="880" height="495"><span class="tag">Grátis</span>'
            f'<span class="cred">Foto: {e(it.get("credito", ""))}</span></div>') if it.get("foto") else ""
    partes = []
    if it.get("quando"):
        partes.append(f'<p class="quando">{e(it["quando"])}</p>')
    if it.get("texto"):
        partes.append(f'<p>{e(it["texto"])}</p>')
    if it.get("endereco"):
        partes.append(f'<p class="end">{e(it.get("local", ""))}<br><a href="{e(maps(it["endereco"], it.get("local", "")))}" data-botao="maps" target="_blank" rel="noopener">📍 {e(it["endereco"])}</a></p>')
    if it.get("fonte_url"):
        partes.append(f'<p class="fonte">Fonte oficial: <a href="{e(it["fonte_url"])}" data-botao="fonte" target="_blank" rel="noopener">{e(it.get("fonte", "site oficial"))}</a></p>')
    if it.get("endereco"):
        partes.append(f'<a class="cta sec" data-botao="como-chegar" href="{e(maps(it["endereco"], it.get("local", "")))}" target="_blank" rel="noopener">Como chegar</a>')
    else:
        partes.append(f'<a class="cta sec" data-botao="whatsapp-card" href="{e(zap("Oi! Vi " + it["titulo"] + " no " + m["material"] + " e quero saber mais."))}" target="_blank" rel="noopener">Falar no WhatsApp</a>')
    return f'<article class="card">{foto}<div class="in"><h3>{e(it["titulo"])}</h3>{"".join(partes)}</div></article>'


def travado(m, it):
    base = f"/dicas/{m['slug']}/"
    foto = (f'<div class="foto"><img src="{e(base + it["foto"])}" alt="" loading="lazy" width="880" height="495"><span class="tag">No guia completo</span></div>') if it.get("foto") else ""
    return (f'<article class="card trava">{foto}'
            f'<div class="in"><h3>{e(it["titulo"])}</h3><p class="teaser">Datas, horários, endereço com mapa e o que é de graça. Abre assim que você fizer o cadastro.</p>'
            '<button type="button" class="cta" data-botao="desbloquear">Quero ver</button></div></article>')


def pagina(m, teste=False):
    slug = m["slug"]
    url = f"{SITE}/dicas/{slug}/"
    capa = f"/dicas/{slug}/{m['capa']['arquivo']}"
    g = int(m.get("gratis", 2))
    livres, resto = m["itens"][:g], m["itens"][g:]
    grafo = [ORG, {"@type": "Article", "headline": m["titulo"], "description": m["descricao"], "image": SITE + capa,
                   "dateModified": m["conferido_em"], "inLanguage": "pt-BR", "mainEntityOfPage": url, "publisher": {"@id": ORG["@id"]}}]
    faq = m.get("faq") or []
    grafo.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": x["p"], "acceptedAnswer": {"@type": "Answer", "text": x["r"]}} for x in faq]})
    d = m["conferido_em"].split("-")
    pdf = f"/dicas/{slug}/guia.pdf"
    cfg = json.dumps({"slug": slug, "campanha": m["campanha"], "material": m["material"], "teste": teste}, ensure_ascii=False).replace("</", "<\\/")
    faq_html = "".join(f'<details{" open" if i == 0 else ""}><summary><h3>{html.escape(x["p"], quote=False)}</h3></summary><p>{html.escape(x["r"], quote=False)}</p></details>' for i, x in enumerate(faq))
    extra = f'<h2 class="secao">No guia completo, mais {len(resto)}</h2>' if resto else ""
    cred = f'<p class="note">Foto de capa: {e(m["capa"]["credito"])}</p>' if m["capa"].get("credito") and not m["capa"].get("padrao") else ""
    return cabeca(m["titulo_seo"], m["descricao"], url, SITE + capa, m.get("indexar", True) and not teste, grafo, slug) + topo() + f'''
<main class="wrap">
<div class="abre">
<div class="hero"><img src="{e(capa)}" alt="{e(m['capa']['alt'])}" fetchpriority="high"><div class="txt">
<p class="rotulo">Dicas de Orlando</p><h1>{e(m['titulo'])}</h1><p>{e(m['resumo'])}</p>
<p class="conf">Informações conferidas em {d[2]}/{d[1]}/{d[0]}. Confirme antes de sair, porque podem mudar.</p></div></div>
<div>
<form class="caixa" id="lead" method="post" novalidate>
<p class="rotulo">Grátis, na hora</p>
<h2>Receba o guia completo</h2>
<p class="sub">Faça o cadastro: o guia completo abre aqui na tela e o PDF chega no seu WhatsApp.</p>
<label class="campo" for="nome">Seu nome</label><input id="nome" type="text" autocomplete="given-name" required>
<label class="campo" for="fone">Seu WhatsApp</label>
<div class="fone"><select id="ddi" aria-label="País"><option value="55">🇧🇷 +55</option><option value="1">🇺🇸 +1</option><option value="">🌎 Outro</option></select><input id="fone" type="tel" inputmode="tel" autocomplete="tel-national" required></div>
<label class="campo" for="mes">Quando é a viagem? <small>(opcional)</small></label><select id="mes"><option value="">Ainda não sei</option></select>
<label class="chk"><input id="ok" type="checkbox" required><span>Aceito receber dicas e ofertas da Florida Rental Car.</span></label>
<div class="err" id="err" role="alert"></div>
<div class="falha" id="falha" role="alert" hidden><p><strong>Não conseguimos registrar o seu cadastro agora.</strong> Tente de novo ou fale com a gente pelo WhatsApp.</p>
<a class="cta sec" data-botao="whatsapp-falha" href="{e(zap('Oi! Quero o ' + m['material'] + '.'))}" target="_blank" rel="noopener">Falar no WhatsApp</a>
<button class="linkbtn" id="semcadastro" type="button" data-botao="ver-assim-mesmo">Ver o guia assim mesmo</button></div>
<button class="cta" id="btn" type="submit" data-botao="liberar-guia" disabled>Liberar o guia completo</button>
<noscript><p class="note">Seu navegador está sem JavaScript. Peça o guia pelo <a href="https://wa.me/{ZAP}">WhatsApp</a>.</p></noscript>
<p class="note">Usamos os seus dados só para falar sobre a sua viagem. Você pode pedir para parar quando quiser.</p>
</form>
<div class="caixa" id="pronto" hidden>
<p class="rotulo">Liberado</p><h2>O seu guia está pronto</h2>
<p class="sub">Tudo já está aberto aqui embaixo. Se preferir, guarde o PDF no celular.</p>
<p class="note" id="pronto-wa" hidden>✅ Também mandamos o PDF no seu WhatsApp.</p>
<a class="cta" data-botao="pdf" href="{pdf}" target="_blank" rel="noopener">Abrir o guia em PDF</a>
<a class="cta sec" data-botao="cotacao" href="{e(zap('Oi! Peguei o ' + m['material'] + ' e quero uma cotação de carro.'))}" target="_blank" rel="noopener">Pedir cotação de carro</a>
</div>
</div>
</div>
<h2 class="secao">Para começar</h2>
<div class="cards">{"".join(card(m, x, True) for x in livres)}</div>
{extra}
<div id="travados" class="cards">{"".join(travado(m, x) for x in resto)}</div>
<template id="completo"><div class="cards">{"".join(card(m, x, False) for x in resto)}</div></template>
<section class="faq" id="perguntas"><h2>Perguntas e respostas</h2>{faq_html}</section>
{cred}
</main>
{flutuante('Oi! Estou vendo o ' + m['material'] + ' e queria falar com vocês.')}
{rodape()}
<script>window.FRC_MATERIAL={cfg}</script>
<script src="/dicas/assets/dicas.js"></script>
</body></html>
'''


def central(materiais):
    url = SITE + "/dicas/"
    t, desc = "Guias grátis de Orlando e Miami | Florida Rental Car", "Todos os guias e materiais gratuitos da Florida Rental Car para planejar a viagem a Orlando e Miami, em português."
    cards = ""
    for m in materiais:
        cards += (f'<article class="card"><div class="foto"><img src="/dicas/{m["slug"]}/{e(m["capa"]["arquivo"])}" alt="{e(m["capa"]["alt"])}" loading="lazy"><span class="tag">PDF grátis</span></div>'
                  f'<div class="in"><h3>{e(m["material"])}</h3><p>{e(m["descricao"])}</p>'
                  f'<a class="cta" data-botao="abrir-{m["slug"]}" href="/dicas/{m["slug"]}/">Quero este guia</a></div></article>')
    p, r = "Os guias da Florida Rental Car são gratuitos?", "Sim. Cada guia é gratuito: você informa o nome e o WhatsApp, o conteúdo completo abre na tela e o PDF chega no WhatsApp."
    grafo = [ORG, {"@type": "CollectionPage", "name": t, "url": url},
             {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": p, "acceptedAnswer": {"@type": "Answer", "text": r}}]}]
    primeira = materiais[0]
    return cabeca(t, desc, url, f'{SITE}/dicas/{primeira["slug"]}/{primeira["capa"]["arquivo"]}', True, grafo, "central-de-guias") + topo() + f'''
<main class="wrap"><div class="hub-head"><p class="rotulo" style="color:#e32104">Material grátis</p><h1>Guias para a sua viagem</h1>
<p>Escolha o guia, faça o cadastro e receba o material completo na tela e no WhatsApp.</p></div>
<div class="cards">{cards}</div>
<section class="faq"><h2>Perguntas e respostas</h2><details open><summary><h3>{p}</h3></summary><p>{r}</p></details></section>
</main>
{flutuante('Oi! Estou vendo os guias da Florida Rental Car e queria falar com vocês.')}
{rodape()}
</body></html>
'''


def suporte():
    url = SITE + "/suporte/"
    t, desc = "Suporte ao cliente | Florida Rental Car", "Precisa de ajuda com o seu aluguel de carro em Orlando ou Miami? Conte o que aconteceu e o Suporte da Florida Rental Car fala com você em português."
    faq = [("Como falo com o Suporte da Florida Rental Car?", "Preencha o formulário desta página com o seu nome e o seu WhatsApp ou chame no WhatsApp +1 407 458 6695. O atendimento é em português."),
           ("Preciso ter o número da reserva?", "Não é obrigatório. Se você tiver o número da reserva, informe, porque o atendimento começa mais rápido."),
           ("O que faço se estou com o carro e tive um problema agora?", "Escolha a opção Estou com o carro agora e tive um problema, que entra como urgente. Se houver feridos ou risco, ligue primeiro para o 911.")]
    grafo = [ORG, {"@type": "ContactPage", "name": t, "url": url},
             {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": p, "acceptedAnswer": {"@type": "Answer", "text": r}} for p, r in faq]}]
    fq = "".join(f'<details><summary><h3>{html.escape(p, quote=False)}</h3></summary><p>{html.escape(r, quote=False)}</p></details>' for p, r in faq)
    corpo = '''
<main class="wrap" style="max-width:620px;padding-top:26px">
<form class="caixa" id="sup" method="post" novalidate>
<p class="rotulo">Suporte em português</p><h1 style="font-size:25px;margin:.35em 0">Vamos resolver com você</h1>
<p class="sub">Conte o que aconteceu. O seu caso vai direto para o nosso Suporte e a gente continua com você pelo WhatsApp.</p>
<label class="campo" for="nome">Seu nome</label><input id="nome" type="text" autocomplete="name" required>
<label class="campo" for="fone">Seu WhatsApp</label>
<div class="fone"><select id="ddi" aria-label="País"><option value="55">🇧🇷 +55</option><option value="1">🇺🇸 +1</option><option value="">🌎 Outro</option></select><input id="fone" type="tel" inputmode="tel" autocomplete="tel-national" required></div>
<label class="campo" for="reserva">Número da reserva <small>(se tiver)</small></label><input id="reserva" type="text">
<label class="campo" for="motivo">Sobre o que é?</label>
<select id="motivo" required><option value="">Escolha uma opção</option><option value="agora">Estou com o carro agora e tive um problema</option><option value="carro">Problema com o carro</option><option value="cobranca">Cobrança ou pagamento</option><option value="reserva">Minha reserva</option><option value="atendimento">Não fui bem atendido</option><option value="outro">Outro assunto</option></select>
<label class="campo" for="detalhe">O que aconteceu? <small>(opcional)</small></label><textarea id="detalhe"></textarea>
<div class="err" id="err" role="alert"></div>
<div class="falha" id="falha" role="alert" hidden><p><strong>Não conseguimos registrar agora.</strong> Fale direto com a gente no WhatsApp pelo botão verde.</p></div>
<button class="cta" id="btn" type="submit" data-botao="enviar-suporte" disabled>Falar com o Suporte</button>
</form>
<div class="caixa" id="pronto" hidden>
<p class="rotulo">Recebido</p><h2>O seu caso já está com o Suporte</h2>
<p class="sub">Para ser atendido agora, continue pelo WhatsApp. A mensagem já vai escrita.</p>
<a class="cta" id="seguir" data-botao="whatsapp-suporte" href="https://wa.me/14074586695" target="_blank" rel="noopener">Continuar no WhatsApp</a>
</div>
<section class="faq"><h2>Perguntas e respostas</h2>''' + fq + '''</section>
</main>
'''
    return (cabeca(t, desc, url, SITE + "/dicas/natal-orlando/fotos/icon.jpg", True, grafo, "suporte") + topo() + corpo
            + flutuante("Oi! Preciso de ajuda do Suporte da Florida Rental Car.") + rodape()
            + '\n<script src="/dicas/assets/suporte.js"></script>\n</body></html>\n')


def pdf(m):
    slug = m["slug"]
    pasta = D / slug
    uri = lambda rel: (pasta / rel).as_uri()
    blocos = ""
    for n, it in enumerate(m["itens"], 1):
        end = (f'<p class="end">{e(it.get("local", ""))}<br><a href="{e(maps(it["endereco"], it.get("local", "")))}">{e(it["endereco"])} · abrir no Google Maps</a></p>' if it.get("endereco") else "")
        fonte = f'<p class="f">Fonte oficial: <a href="{e(it["fonte_url"])}">{e(it.get("fonte", "site oficial"))}</a></p>' if it.get("fonte_url") else ""
        img = f'<img src="{uri(it["foto"])}">' if it.get("foto") else ""
        cred_f = f'<p class="c">Foto: {e(it.get("credito", ""))}</p>' if it.get("foto") else ""
        blocos += (f'<article{"" if img else " class=sf"}>{img}<div><span>{n:02d}</span><h3>{e(it["titulo"])}</h3>'
                   f'{"<p class=q>" + e(it["quando"]) + "</p>" if it.get("quando") else ""}<p>{e(it.get("texto", ""))}</p>{end}{fonte}'
                   f'{cred_f}</div></article>')
    logo = (D / "assets/logo-frc.png").as_uri()
    d = m["conferido_em"].split("-")
    doc = f'''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>{e(m["material"])}</title>{FONTES}<style>
@page{{size:A4;margin:0}} body{{margin:0;font:11.5pt/1.45 "Source Sans 3",sans-serif;color:#1d1d1f}} h1,h2,h3{{font-family:Sora,sans-serif;line-height:1.2}}
.capa{{height:297mm;position:relative;page-break-after:always;overflow:hidden}} .capa .img{{height:175mm;background:url("{uri(m["capa"]["arquivo"])}") center/cover}}
.capa .t{{padding:16mm 18mm}} .capa .logo{{height:11mm}} .capa h1{{font-size:28pt;margin:10mm 0 5mm}} .capa .b{{height:3mm;width:34mm;background:#e32104}} .capa p{{font-size:13pt;color:#5d6066}}
main{{padding:12mm 16mm 0}} article{{display:grid;grid-template-columns:68mm 1fr;gap:7mm;padding:6mm 0;border-bottom:1px solid #e8e6e3;page-break-inside:avoid;min-height:56mm}}
article.sf{{grid-template-columns:1fr}} article img{{width:68mm;height:48mm;object-fit:cover;border-radius:4mm}} article span{{font:600 9pt Sora;color:#e32104;letter-spacing:.12em}} article h3{{font-size:13.5pt;margin:1mm 0 2mm}}
article p{{margin:0 0 1.6mm}} .q{{font-weight:600}} a{{color:#b91b03}} .end a{{font-weight:600}} .f,.c{{font-size:8.5pt;color:#5d6066}}
.fim{{margin:10mm 0;background:#e32104;color:#fff;border-radius:6mm;padding:8mm;page-break-inside:avoid}} .fim h2{{margin:0 0 3mm;font-size:16pt}} .fim a{{color:#fff;font-weight:600}} .fim p{{margin:1.5mm 0}}
</style>
<section class="capa"><div class="img"></div><div class="t"><img class="logo" src="{logo}"><h1>{e(m["titulo"])}</h1><div class="b"></div><p>{e(m["resumo"])}</p>
<p style="font-size:9.5pt">Informações conferidas em {d[2]}/{d[1]}/{d[0]}. Confirme antes de sair, porque podem mudar.{"" if m["capa"].get("padrao") else " Foto de capa: " + e(m["capa"].get("credito", ""))}</p></div></section>
<main>{blocos}
<div class="fim"><h2>Vai rodar pela Flórida?</h2><p>A Florida Rental Car monta a sua cotação de carro em português.</p>
<p><a href="{e(zap("Oi! Li o " + m["material"] + " e quero uma cotação de carro."))}">WhatsApp +1 407 458 6695</a> · <a href="https://floridarentalcar.com.br">floridarentalcar.com.br</a> · <a href="https://www.instagram.com/floridarentalcar">@floridarentalcar</a></p>
<p>Orlando: <a href="{e(maps(BASES["Orlando"]))}">{BASES["Orlando"]}</a><br>Miami: <a href="{e(maps(BASES["Miami"]))}">{BASES["Miami"]}</a></p></div></main></html>'''
    chrome = next((c for c in [shutil.which("google-chrome"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"] if c and os.path.exists(c)), None)
    if not chrome:
        sys.exit("Google Chrome não encontrado para gerar o PDF")
    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp) / "guia.html"
        src.write_text(doc, encoding="utf-8")
        out = pasta / "guia.pdf"
        out.unlink(missing_ok=True)
        cmd = [chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files", "--virtual-time-budget=15000",
               f"--user-data-dir={tmp}/perfil", f"--print-to-pdf={out}", src.as_uri()]
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            cmd.insert(1, "--no-sandbox")
        p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        import time
        for _ in range(90):  # o Chrome às vezes não encerra depois de gravar
            if p.poll() is not None or (out.exists() and out.stat().st_size > 1000):
                time.sleep(2)
                break
            time.sleep(1)
        if p.poll() is None:
            p.kill(); p.wait()
        if not out.exists() or out.stat().st_size < 1000:
            sys.exit("PDF não foi gerado")
    print("pdf", out, out.stat().st_size // 1024, "KB")


def redirecionamento(antigo, novo_slug):
    """Página no endereço antigo que leva ao guia novo (o GitHub Pages não faz 301). Marca <!-- frc-redirect --> para o checador."""
    alvo = f"{SITE}/dicas/{novo_slug}/"
    return f'''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Este guia mudou de endereço | Florida Rental Car</title>
<meta name="robots" content="noindex,follow"><link rel="canonical" href="{e(alvo)}">
<!-- frc-redirect {e(alvo)} -->
<script>location.replace({json.dumps(alvo)}+location.search+location.hash)</script>
<meta http-equiv="refresh" content="0;url={e(alvo)}">
</head><body><p>Este guia mudou de endereço. <a href="{e(alvo)}">Abrir o guia</a>.</p></body></html>
'''


def botoes_revisao(m, ok):
    """T-22084: Aprovar e Corrigir capa por guia (só equipe de Marketing; o código de acesso é pedido no 1º clique)."""
    slug = m["slug"]
    opcoes = '<option value="">Escolher outra foto do guia (opcional)</option>' + "".join(
        f'<option value="{e(SITE)}/dicas/{slug}/{e(i["foto"])}">{e(i["titulo"])}</option>' for i in m["itens"] if i.get("foto"))
    aprovar = "" if ok else f'<button type="button" class="cta" data-rev="aprovar" data-slug="{slug}">Aprovar e publicar</button> '
    return (f'<div class="rev" data-slug="{slug}" style="margin-top:12px">{aprovar}'
            f'<button type="button" class="cta sec" data-rev="abrir-corrigir" data-slug="{slug}">Corrigir capa</button>'
            f'<form class="rev-corrigir" hidden style="margin-top:10px"><label>O que está errado na capa?<br><textarea name="motivo" rows="3" required minlength="3" maxlength="500" style="width:100%"></textarea></label>'
            f'<label>Outra foto<br><select name="foto_guia" style="width:100%">{opcoes}</select></label>'
            f'<label>ou link (https) de outra foto<br><input name="foto_url" type="url" maxlength="500" placeholder="https://..." style="width:100%"></label>'
            f'<button type="submit" class="cta" style="margin-top:8px">Enviar pedido de correção</button></form>'
            f'<p class="rev-msg note" role="status"></p></div>')


def revisao(materiais):
    """/dicas/revisao/: capas de todos os guias com a tag de revisão, para a Alciara e a Lara conferirem (fora do Google)."""
    url = SITE + "/dicas/revisao/"
    cards = ""
    for m in materiais:
        rv = m.get("revisao") or {}
        ok = rv.get("estado") == "revisada"
        tag = (f'<span class="tag" style="background:#1a7f37">Revisada{(" por " + e(rv["por"])) if rv.get("por") else ""}</span>' if ok
               else '<span class="tag">EM REVISÃO</span>')
        v = (m["capa"].get("visao") or {})
        capa_txt = ("Capa padrão da marca (sem foto aprovada)" if m["capa"].get("padrao") else
                    f'Conferida por visão em {e(v.get("conferido_em", "?"))}: {e(v.get("mostra") or m["capa"]["alt"])}')
        sem = sum(1 for i in m["itens"] if not i.get("foto"))
        fotos = f"{len(m['itens']) - sem} de {len(m['itens'])} lugares com foto conferida" + (f"; {sem} sem foto de propósito" if sem else "")
        click = f' · <a href="https://app.clickup.com/t/{e(m["clickup"])}" target="_blank" rel="noopener">post no ClickUp</a>' if m.get("clickup") else ""
        cards += (f'<article class="card"><div class="foto"><img src="/dicas/{m["slug"]}/{e(m["capa"]["arquivo"])}" alt="{e(m["capa"]["alt"])}" loading="lazy">{tag}</div>'
                  f'<div class="in"><h3>{e(m["material"])}</h3><p>{capa_txt}</p><p class="note">{fotos}. Crédito: {e(m["capa"].get("credito", ""))}</p>'
                  f'<p class="note"><a href="/dicas/{m["slug"]}/">Abrir a página</a> · <a href="/dicas/{m["slug"]}/guia.pdf">Abrir o PDF</a>{click}</p>'
                  + botoes_revisao(m, ok) + '</div></article>')
    return cabeca("Revisão das capas | Florida Rental Car", "Conferência interna das capas dos guias.", url, SITE + "/dicas/assets/og-frc.png", False, [ORG], "revisao-de-capas") + topo() + f'''
<main class="wrap"><div class="hub-head"><p class="rotulo" style="color:#e32104">Uso interno · Marketing</p><h1>Revisão das capas dos guias</h1>
<p>Todo guia novo nasce <strong>EM REVISÃO</strong>. A capa já passou pela conferência por visão (é o tema? tem pessoa, cartaz, texto indevido, concorrente?). Em cada guia: <strong>Aprovar e publicar</strong> tira da revisão; <strong>Corrigir capa</strong> pede a troca (diga o que está errado e, se quiser, escolha outra foto). Na primeira vez a página pede o código de acesso da equipe de Marketing.</p></div>
<div class="cards">{cards}</div></main>
{rodape()}
<script src="/dicas/assets/revisao.js" defer></script>
</body></html>
'''


def sitemap(materiais):
    urls = [SITE + "/"] + [f"{SITE}/dicas/{m['slug']}/" for m in materiais if m.get("indexar", True)]
    (RAIZ / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"<url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")


def main():
    materiais = []
    for f in sorted(D.glob("*/material.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        if not m.get("publicado"):
            continue
        # tarefa 19993 (achado 5): o slug vira caminho de saída; só aceita o nome da própria pasta, em minúsculas
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(m.get("slug", ""))) or m["slug"] != f.parent.name:
            sys.exit(f"slug inválido em {f}: {m.get('slug')!r} (precisa ser igual ao nome da pasta, só a-z, 0-9 e hífen)")
        (f.parent / "index.html").write_text(pagina(m), encoding="utf-8")
        materiais.append(m)
    materiais.sort(key=lambda m: m["conferido_em"], reverse=True)
    (D / "index.html").write_text(central(materiais), encoding="utf-8")
    # endereços antigos que viraram redirecionamento (dicas/redirecionamentos.json: {"antigo": "novo-slug"})
    arq_red = D / "redirecionamentos.json"
    red = json.loads(arq_red.read_text(encoding="utf-8")) if arq_red.is_file() else {}
    slugs = {m["slug"] for m in materiais}
    for antigo, novo_slug in red.items():
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", antigo) or novo_slug not in slugs or antigo in slugs:
            sys.exit(f"redirecionamento inválido: {antigo} -> {novo_slug}")
        (D / antigo).mkdir(exist_ok=True)
        (D / antigo / "index.html").write_text(redirecionamento(antigo, novo_slug), encoding="utf-8")
        if (D / novo_slug / "guia.pdf").is_file():  # o modelo de WhatsApp já mandou o PDF do endereço antigo a clientes
            shutil.copyfile(D / novo_slug / "guia.pdf", D / antigo / "guia.pdf")
    (D / "revisao").mkdir(exist_ok=True)
    (D / "revisao" / "index.html").write_text(revisao(materiais), encoding="utf-8")
    sitemap(materiais)
    modelo = next(m for m in materiais if m["slug"] == "natal-orlando")
    (D / "modelo-post.html").write_text(pagina(modelo, teste=True), encoding="utf-8")
    (RAIZ / "suporte").mkdir(exist_ok=True)
    (RAIZ / "suporte" / "index.html").write_text(suporte(), encoding="utf-8")
    print("páginas:",", ".join(m["slug"] for m in materiais))
    if "--pdf" in sys.argv:
        alvo = sys.argv[sys.argv.index("--pdf") + 1]
        pdf(next(m for m in materiais if m["slug"] == alvo))
        for antigo, novo_slug in red.items():
            if novo_slug == alvo:
                shutil.copyfile(D / alvo / "guia.pdf", D / antigo / "guia.pdf")


if __name__ == "__main__":
    main()
