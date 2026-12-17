#!/usr/bin/env python3
"""Lê o ClickUp do Marketing (lista Gestão | Conteúdos) e cria dicas/<slug>/ para cada post com
"AUTOMAÇÃO | PALAVRA-CHAVE: X" que traga o material escrito. Depois rode tools/gerar.py --pdf <slug>.

Uso: CT=<token> python3 -I tools/clickup_material.py [--tarefa <id>] [--max 2]
Imprime uma linha JSON por página criada: {"slug","tarefa","palavra","titulo"}. Nunca refaz página que já existe.
"""
import json, os, pathlib, re, shutil, sys, time, unicodedata, urllib.parse, urllib.request
from datetime import date

RAIZ = pathlib.Path(__file__).resolve().parent.parent
D = RAIZ / "dicas"
LISTA = "901324642383"
DIAS = 21  # só posts mexidos nas últimas 3 semanas
RESERVA = ("natal-orlando/fotos/filme.jpg", "Miosotis Jade, CC BY-SA 4.0")
EMOJI = re.compile("[\U0001F000-\U0001FFFF☀-➿⬀-⯿⏩-⏺️‍]")
END = re.compile(r"(\b\d{1,6}\s+.+,\s*FL(\s+\d{5})?\b)|(,\s*FL\s+\d{5}\b)")


def api(p):
    r = urllib.request.Request("https://api.clickup.com/api/v2/" + p, headers={"Authorization": os.environ["CT"]})
    return json.load(urllib.request.urlopen(r, timeout=40))


def limpa(s):
    return re.sub(r"\s+", " ", EMOJI.sub("", s)).strip(" *_-·")


def slugar(s):
    s = unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60].strip("-")


def frase(s):
    if s.isupper():
        s = s.lower()
        s = s[:1].upper() + s[1:]
        for n in ["Orlando", "Miami", "Flórida", "Florida", "Kissimmee", "Winter Park", "Disney", "Dollar Tree", "Dollar Trees"]:
            s = re.sub(re.escape(n), n, s, flags=re.I)
    return s


def extrair(desc):
    m = re.search(r"AUTOMA[ÇC][ÃA]O\s*\|\s*PALAVRA-CHAVE:\s*\**\s*([^\s*]+)", desc, re.I)
    if not m:
        return None
    corpo = re.split(r"Pasta no Drive", desc[m.end():])[0]
    blocos = [b.strip() for b in re.split(r"\n\s*\n", corpo) if b.strip()]
    if not blocos:
        return None
    titulo = frase(limpa(blocos[0].splitlines()[0]).rstrip("!.:"))
    resumo, dicas, itens = "", [], []
    for b in blocos[1:]:
        linhas = [l.strip() for l in b.splitlines() if l.strip()]
        if linhas[0].startswith("💡"):
            dicas.append(limpa(b))
            continue
        pares = [re.match(r"^([^:]{3,60}):\s*(.+)$", l) for l in linhas]
        if len(linhas) > 1 and all(x and END.search(x.group(2)) for x in pares):
            for x in pares:
                itens.append({"titulo": limpa(x.group(1)), "endereco": limpa(x.group(2)), "texto": ""})
        elif linhas[0][:1] in ("📍", "🏁"):
            nome = re.sub(r"^\d+[.)]\s*", "", limpa(linhas[0]))
            end = next((limpa(l) for l in linhas[1:] if END.search(l)), "")
            resto = [limpa(l) for l in linhas[1:] if limpa(l) != end]
            quando = resto.pop(0) if resto and linhas[1].startswith("⏱") else ""
            itens.append({"titulo": nome, "endereco": end or nome + ", Florida", "quando": quando, "texto": " ".join(resto)})
        elif not resumo and not itens:
            resumo = limpa(b)
    if len(itens) < 2:
        return None
    return {"palavra": limpa(m.group(1)), "titulo": titulo, "resumo": resumo, "dicas": dicas, "itens": itens}


def foto(consulta, destino):
    """Foto real e de licença livre pelo artigo da Wikipedia do lugar; sem foto, usa a reserva de Orlando."""
    ua = {"User-Agent": "site-build-script/1.0 (https://cotacao.floridarentalcar.com.br)"}
    def wiki(params):
        u = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", **params})
        return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=ua), timeout=25))
    try:
        d = wiki({"generator": "search", "gsrsearch": consulta + " Florida", "gsrlimit": 3, "prop": "pageimages", "piprop": "thumbnail|name", "pithumbsize": 880, "pilicense": "free"})
        for pg in sorted((d.get("query", {}).get("pages") or {}).values(), key=lambda z: z.get("index", 9)):
            src, nome = (pg.get("thumbnail") or {}).get("source"), pg.get("pageimage", "")
            if not src or not re.search(r"\.jpe?g$", nome, re.I):
                continue
            dados = urllib.request.urlopen(urllib.request.Request(src, headers=ua), timeout=25).read(4_000_000)
            if dados[:2] != b"\xff\xd8":
                continue
            destino.write_bytes(dados)
            i = wiki({"titles": "File:" + nome, "prop": "imageinfo", "iiprop": "extmetadata"})
            meta = next(iter(i["query"]["pages"].values())).get("imageinfo", [{}])[0].get("extmetadata", {})
            autor = limpa(re.sub(r"<[^>]+>", "", meta.get("Artist", {}).get("value", "")))[:60] or "Wikimedia Commons"
            return f'{autor}, {meta.get("LicenseShortName", {}).get("value", "licença livre")}'
    except Exception as ex:
        print("foto:", type(ex).__name__, consulta, file=sys.stderr)
    shutil.copyfile(D / RESERVA[0], destino)
    return "foto ilustrativa de Orlando · " + RESERVA[1]


def criar(t, x):
    slug = slugar(x["titulo"])
    pasta = D / slug
    if not slug or pasta.exists():
        return None
    (pasta / "fotos").mkdir(parents=True)
    itens = []
    for n, it in enumerate(x["itens"], 1):
        arq = f"fotos/{n:02d}.jpg"
        local = it["titulo"].split("—")[0].strip()
        it["credito"] = foto(local, pasta / arq)
        itens.append({"titulo": it["titulo"], "foto": arq, "credito": it["credito"], "quando": it.get("quando", ""),
                      "local": it["titulo"], "endereco": it["endereco"], "texto": it["texto"]})
        time.sleep(3)
    cred = foto(x["itens"][0]["titulo"].split("—")[0].strip(), pasta / "capa.jpg")
    nomes = ", ".join(i["titulo"] for i in itens)
    faq = [{"p": f"O que tem no guia {x['titulo']}?", "r": f"O guia traz {len(itens)} lugares: {nomes}. Cada um com o endereço e o link do Google Maps."},
           {"p": "O guia é gratuito?", "r": "Sim. Você informa o nome e o WhatsApp, o guia completo abre na tela e o PDF chega no seu WhatsApp."}]
    if x["dicas"]:
        faq.append({"p": "O que preciso saber antes de ir?", "r": " ".join(x["dicas"])})
    m = {"slug": slug, "publicado": True, "indexar": True, "campanha": slugar(x["palavra"]), "palavra": x["palavra"], "clickup": t["id"],
         "material": x["titulo"], "titulo": x["titulo"], "titulo_seo": f'{x["titulo"]} | Florida Rental Car',
         "descricao": (x["resumo"] or f"Guia gratuito em português com {len(itens)} lugares, endereço e link do Google Maps.")[:200],
         "resumo": x["resumo"] or f"{len(itens)} lugares para colocar no roteiro, com endereço e mapa.",
         "conferido_em": date.today().isoformat(), "capa": {"arquivo": "capa.jpg", "alt": x["titulo"], "credito": cred},
         "gratis": 2 if len(itens) > 3 else 1, "itens": itens, "faq": faq}
    (pasta / "material.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"slug": slug, "tarefa": t["id"], "palavra": x["palavra"], "titulo": x["titulo"]}


def main():
    maximo = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 2
    feitas = {json.loads(f.read_text()).get("clickup") for f in D.glob("*/material.json")}
    if "--tarefa" in sys.argv:
        tarefas = [api("task/" + sys.argv[sys.argv.index("--tarefa") + 1])]
    else:
        desde = int((time.time() - DIAS * 86400) * 1000)
        tarefas, pg = [], 0
        while pg < 15:
            r = api(f"list/{LISTA}/task?include_closed=true&date_updated_gt={desde}&page={pg}")
            tarefas += r["tasks"]
            if r.get("last_page", True) or not r["tasks"]:
                break
            pg += 1
    n = 0
    for t in tarefas:
        if n >= maximo:
            break
        if t["id"] in feitas:
            continue
        x = extrair(t.get("description") or t.get("text_content") or "")
        if not x:
            continue
        r = criar(t, x)
        if r:
            print(json.dumps(r, ensure_ascii=False))
            n += 1


if __name__ == "__main__":
    main()
