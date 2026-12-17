#!/usr/bin/env python3
"""Gera dicas/<slug>/index.html a partir de _modelo/template.html + um JSON de post.
Uso (na raiz do repo):  python3 _modelo/gerar.py _modelo/exemplos/natal-orlando.json
"""
import json, sys, html, urllib.parse, pathlib

raiz = pathlib.Path(__file__).resolve().parent.parent
cfg = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
e = html.escape
url = f"https://cotacao.floridarentalcar.com.br/dicas/{cfg['slug']}/"

teaser = "".join(
    f'<section class="card"><h2>{e(i["nome"])}</h2><p class="teaser">{e(i["teaser"])}</p></section>\n'
    for i in cfg["itens"])
detalhe = "".join(
    f'<section class="card"><h2>{e(i["nome"])}</h2><p>{e(i["quando"])}</p>'
    f'<p>📍 {e(i["onde"])}</p><div class="detalhe">{e(i["obs"])} '
    f'<a href="{e(i["fonte_url"])}" rel="noopener" target="_blank">Página oficial</a></div></section>\n'
    for i in cfg["itens"])

org = {
  "@type": "AutoRental", "name": "Florida Rental Car",
  "url": "https://floridarentalcar.com.br", "telephone": "+1-407-458-6695",
  "sameAs": ["https://www.instagram.com/floridarentalcar/"],
  "location": [
    {"@type": "Place", "name": "Base Orlando", "address": {"@type": "PostalAddress", "streetAddress": "7502 S Orange Blossom Trail", "addressLocality": "Orlando", "addressRegion": "FL", "postalCode": "32809", "addressCountry": "US"}},
    {"@type": "Place", "name": "Base Miami", "address": {"@type": "PostalAddress", "streetAddress": "4121 NW 25th St", "addressLocality": "Miami", "addressRegion": "FL", "postalCode": "33142", "addressCountry": "US"}}]}
jsonld = {"@context": "https://schema.org", "@graph": [
  {"@type": "Article", "headline": cfg["h1"], "description": cfg["description"], "inLanguage": "pt-BR",
   "mainEntityOfPage": url, "dateModified": cfg["atualizado"], "datePublished": cfg["atualizado"],
   "author": {"@type": "Organization", "name": "Florida Rental Car"}, "publisher": {"@type": "Organization", "name": "Florida Rental Car", "url": "https://floridarentalcar.com.br"}},
  {"@type": "ItemList", "name": cfg["h1"], "itemListElement": [
    {"@type": "ListItem", "position": n + 1, "item": {"@type": "Event", "name": i["nome"], "startDate": i["inicio_iso"], "endDate": i["fim_iso"],
      "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode", "eventStatus": "https://schema.org/EventScheduled",
      "location": {"@type": "Place", "name": i["lugar"], "address": i["endereco_schema"]},
      "isAccessibleForFree": True, "url": i["fonte_url"],
      "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD", "availability": "https://schema.org/InStock", "url": i["fonte_url"]}}}
    for n, i in enumerate(cfg["itens"])]},
  org]}

subs = {
  "TITLE": e(cfg["title"]), "DESCRIPTION": e(cfg["description"]), "URL": url, "PIXEL_ID": cfg["pixel_id"],
  "H1": e(cfg["h1"]), "LEAD": e(cfg["lead"]), "FORM_TITULO": e(cfg["form_titulo"]), "FORM_TEXTO": e(cfg["form_texto"]),
  "BOTAO": e(cfg["botao"]), "LIBERADO_TITULO": e(cfg["liberado_titulo"]), "LIBERADO_TEXTO": e(cfg["liberado_texto"]),
  "FONTES": e(cfg["fontes"]), "WA_TEXTO": urllib.parse.quote(cfg["wa_texto"]),
  "SOURCE": cfg["source"], "UTM_CAMPAIGN": cfg["utm_campaign"], "UTM_CONTENT": cfg["utm_content"], "LEAD_CONTENT_NAME": cfg["lead_content_name"],
  "EVENTOS_TEASER": teaser, "EVENTOS_DETALHE": detalhe,
  "JSONLD": json.dumps(jsonld, ensure_ascii=False).replace("</", "<\\/"),
}
t = (raiz / "_modelo" / "template.html").read_text(encoding="utf-8")
for k, v in subs.items():
    t = t.replace("{{" + k + "}}", v)
assert "{{" not in t, "placeholder sem valor"
saida = raiz / "dicas" / cfg["slug"] / "index.html"
saida.parent.mkdir(parents=True, exist_ok=True)
saida.write_text(t, encoding="utf-8")
print("gerado", saida)
