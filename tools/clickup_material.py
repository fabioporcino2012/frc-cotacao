#!/usr/bin/env python3
"""Lê o ClickUp do Marketing (lista Gestão | Conteúdos) e cria dicas/<slug>/ para cada post com
"AUTOMAÇÃO | PALAVRA-CHAVE: X" que traga o material escrito. Depois rode tools/gerar.py --pdf <slug>.

Uso: frc-cofre-exec SUPABASE_SERVICE_ROLE_KEY SRK -- python3 -I tools/clickup_material.py [--tarefa <id>] [--max 2]
Imprime uma linha JSON por página criada: {"slug","tarefa","palavra","titulo","alertas"}. Nunca refaz página que já existe.

Regras (tarefa 20215, correção de 18/12/2026, T20845):
1. A palavra-gatilho é a linha inteira depois de "PALAVRA-CHAVE:" (EU QUERO, não só EU). O título e o slug vêm da MANCHETE do
   material (primeiro bloco depois dessa linha), nunca da palavra-gatilho. Título igual à palavra, curto ou vazio = não publica
   e abre tarefa no quadro.
2. Foto só é usada depois que um passo de VISÃO a aprova (é o tema? tem pessoa em destaque, cartaz, texto indevido, concorrente,
   algo ofensivo?). Recusada, erro ou resposta inválida = recusada. Capa sem foto aprovada = capa padrão da marca + tarefa no quadro.
   Item sem foto aprovada fica sem foto (nunca foto de outro lugar).
3. Toda página nasce com revisao.estado = "em_revisao"; a Alciara e a Lara veem a capa em /dicas/revisao/.
Se a própria visão estiver fora do ar (não é recusa), a rodada para sem criar página e tenta de novo na próxima.
"""
import hashlib, json, os, pathlib, re, shutil, subprocess, sys, time, unicodedata, urllib.parse, urllib.request
from datetime import date

RAIZ = pathlib.Path(__file__).resolve().parent.parent
D = RAIZ / "dicas"
BASE_API = "https://abjzskmxfcqsxcoybsdg.supabase.co"
UA = {"User-Agent": "site-build-script/1.0 (https://cotacao.floridarentalcar.com.br)"}
VISAO_CMD = os.environ.get("FRC_VISAO_CMD", "/usr/local/bin/frc-claude-bot")
PRAZO_FOTOS = 780  # segundos para todas as fotos de uma página
EMOJI = re.compile("[\U0001F000-\U0001FFFF☀-➿⬀-⯿⏩-⏺️‍]")
END = re.compile(r"(\b\d{1,6}\s+.+,\s*FL(\s+\d{5})?\b)|(,\s*FL\s+\d{5}\b)")
URL = re.compile(r"https?://\S+")
MARCAS = ["Orlando", "Miami", "Flórida", "Florida", "Kissimmee", "Winter Park", "Winter Garden", "Disney", "Dollar Tree", "Dollar Trees",
          "Carter's", "American Eagle", "OshKosh", "Tommy Hilfiger", "Tommy", "Macy's", "Marshalls", "Nordstrom Rack", "Walmart", "Target", "Sephora"]
INICIO = time.time()


class VisaoFora(Exception):
    """A ferramenta de visão não respondeu (não é recusa da foto): a rodada para e tenta de novo depois."""


def limpa(s):
    return re.sub(r"\s+", " ", EMOJI.sub("", s)).strip(" *_-·")


def slugar(s):
    s = s.replace("'", "").replace("’", "")  # Carter's -> carters (não carter-s)
    s = unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60].strip("-")


def frase(s):
    if s.isupper():
        s = s.lower()
        for n in MARCAS:
            s = re.sub(r"(?<![\w'])" + re.escape(n) + r"(?![\w])", n, s, flags=re.I)
        i = next((k for k, c in enumerate(s) if c.isalpha()), 0)
        s = s[:i] + s[i:i + 1].upper() + s[i + 1:]
    return s


def titulo_valido(titulo, palavra):
    """Manchete de verdade: não é a palavra-gatilho e tem pelo menos 3 palavras."""
    t, p = slugar(titulo), slugar(palavra)
    return bool(t) and t != p and len(t.split("-")) >= 3


def extrair(desc):
    m = re.search(r"AUTOMA[ÇC][ÃA]O\s*\|\s*PALAVRA-CHAVE:\s*\**\s*([^\n*]+)\**", desc, re.I)
    if not m:
        return None
    palavra = limpa(m.group(1))
    corpo = re.split(r"Pasta no Drive", desc[m.end():])[0]
    blocos = [b.strip() for b in re.split(r"\n\s*\n", corpo) if b.strip()]
    if not blocos or not palavra:
        return None
    titulo = frase(limpa(blocos[0].splitlines()[0]).rstrip("!.:"))
    resumo, dicas, itens = "", [], []
    for b in blocos[1:]:
        linhas = [l.strip() for l in b.splitlines() if l.strip()]
        if linhas[0].startswith("💡"):
            dicas.append(limpa(b))
            continue
        if re.match(r"^google maps\b", limpa(linhas[0]), re.I) or all(URL.fullmatch(l) for l in linhas):
            continue  # bloco do link do mapa: o gerador monta o link sozinho, não é um lugar
        pares = [re.match(r"^([^:]{3,60}):\s*(.+)$", l) for l in linhas]
        if len(linhas) > 1 and all(x and END.search(x.group(2)) for x in pares):
            for x in pares:
                itens.append({"titulo": limpa(x.group(1)), "endereco": limpa(x.group(2)), "texto": ""})
        elif linhas[0][:1] in ("📍", "🏁"):
            nome = re.sub(r"^\d+[.)]\s*", "", limpa(linhas[0]))
            resto = [limpa(l) for l in linhas[1:] if not URL.search(l)]
            quando = resto.pop(0) if resto and linhas[1].startswith("⏱") else ""
            rua = re.compile(r"\b\d{1,6}\s+.+,\s*FL(\s+\d{5})?\b")  # rua + número + FL
            end = next((l for l in resto if rua.search(l)), "")
            if not end:
                for k in range(len(resto) - 1):  # endereço em duas linhas: "2613 W Osceola Pkwy, Space B-39" + "Kissimmee, FL 34741"
                    if rua.search(", ".join(resto[k:k + 2])):
                        end = ", ".join(resto[k:k + 2])
                        resto = resto[:k] + resto[k + 2:]
                        break
            if not end:
                end = next((l for l in resto if END.search(l)), "")
            resto = [l for l in resto if l != end]
            itens.append({"titulo": nome, "endereco": end or nome + ", Florida", "quando": quando, "texto": " ".join(resto)})
        elif not resumo and not itens:
            resumo = limpa(b)
    itens = [i for i in itens if not END.search(i["titulo"])]  # título que é um endereço = bloco mal escrito
    # 1 lugar só vale se o endereço for de verdade (rua, número, FL); post sem endereço fica para a equipe corrigir
    if len(itens) < 2 and not (itens and END.search(itens[0]["endereco"])):
        return None
    return {"palavra": palavra, "titulo": titulo, "resumo": resumo, "dicas": dicas, "itens": itens}


# ---------- quadro de tarefas (alertas) ----------
def _rest(metodo, caminho, corpo=None, perfil=None):
    h = {"apikey": os.environ["SRK"], "Authorization": "Bearer " + os.environ["SRK"], "Content-Type": "application/json"}
    if perfil:
        h["Accept-Profile" if metodo == "GET" else "Content-Profile"] = perfil
    r = urllib.request.Request(BASE_API + "/rest/v1/" + caminho, data=json.dumps(corpo).encode() if corpo is not None else None, headers=h, method=metodo)
    return json.load(urllib.request.urlopen(r, timeout=40))


def abrir_tarefa(titulo, descricao, contexto):
    """Abre tarefa no quadro (agent_mesh) uma vez só: se já existe uma viva com o mesmo título, não repete."""
    try:
        if _rest("GET", "quadro_tarefas?select=id&titulo=eq." + urllib.parse.quote(titulo), perfil="agent_mesh"):
            return
        _rest("POST", "rpc/tarefa_criar", {"p_titulo": titulo, "p_responsavel": "claude-code", "p_criado_por": "claude-code",
                                           "p_descricao": descricao, "p_prioridade": "normal", "p_contexto": contexto}, perfil="agent_mesh")
    except Exception as ex:
        print("quadro:", type(ex).__name__, str(ex)[:160], file=sys.stderr)


# ---------- visão ----------
PROMPT = """Leia o arquivo de imagem {arq} com a ferramenta Read e confira se ela serve como foto de um guia de compras e passeios da Florida Rental Car.
Tema esperado: {tema}.
Responda SOMENTE um JSON em uma linha, sem texto antes nem depois, com estas chaves:
"mostra": o que a foto mostra, em português, uma frase curta;
"e_o_tema": true só se a foto mostra de fato o lugar, a loja ou a marca do tema; se o tema cita uma marca, o nome ou logo dessa marca precisa estar visível na foto (outro lugar, outra marca, mapa, retrato ou foto histórica = false);
"pessoa_em_destaque": true se há rosto ou pessoa em primeiro plano (gente pequena e distante não conta);
"cartaz_ou_texto_indevido": true se há cartaz de procurado, aviso, política, propaganda de outra empresa, marca d'água ou texto sem relação com o tema;
"marca_concorrente": true se aparece locadora de carros concorrente (Hertz, Avis, Enterprise, Alamo, Budget, Sixt, National, Thrifty, Dollar Rent A Car, Fox, Localiza); a loja Dollar Tree não é concorrente;
"ofensivo_ou_policia": true se há polícia, arma, violência, nudez, tragédia ou algo ofensivo;
"foto_ruim": true se está escura, borrada, cortada ou é só céu ou chão."""


def visao(arquivo, tema):
    """Devolve o veredito {"aprovada": bool, "mostra": str, ...}. Recusa por qualquer dúvida; levanta VisaoFora se a ferramenta não respondeu."""
    arquivo = pathlib.Path(arquivo)
    cmd = [VISAO_CMD, "-p", "--allowedTools", "Read", "--output-format", "text", PROMPT.format(arq=arquivo.name, tema=tema)]
    try:
        p = subprocess.run(cmd, cwd=arquivo.parent, capture_output=True, text=True, timeout=240)
    except Exception as ex:
        raise VisaoFora(f"{type(ex).__name__}")
    if p.returncode:
        raise VisaoFora(f"rc={p.returncode} {(p.stderr or '')[-120:]}")
    achou = re.findall(r"\{[^{}]*\}", p.stdout)
    try:
        v = json.loads(achou[-1])
        ruins = [k for k in ("pessoa_em_destaque", "cartaz_ou_texto_indevido", "marca_concorrente", "ofensivo_ou_policia", "foto_ruim") if v[k] is not False]
        ok = v["e_o_tema"] is True and not ruins and bool(str(v["mostra"]).strip())
        return {"aprovada": ok, "mostra": str(v["mostra"]).strip()[:160], "motivo": "" if ok else ("fora do tema" if v["e_o_tema"] is not True else ",".join(ruins)),
                "conferido_em": date.today().isoformat(), "por": "visão automática (frc-claude-bot)"}
    except Exception:
        return {"aprovada": False, "mostra": "", "motivo": "resposta da visão inválida", "conferido_em": date.today().isoformat(), "por": "visão automática (frc-claude-bot)"}


# ---------- busca de foto (Wikimedia Commons) ----------
def commons(consulta, n=6):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrsearch": consulta, "gsrnamespace": 6, "gsrlimit": n,
        "prop": "imageinfo", "iiprop": "url|extmetadata|mime|size", "iiurlwidth": 880})
    d = {}
    for t in range(4):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30))
        except Exception:
            d = {"error": 1}
        if "error" not in d:
            break
        time.sleep(4 * (t + 1))
    out = []
    for pg in sorted((d.get("query", {}).get("pages") or {}).values(), key=lambda z: z.get("index", 99)):
        ii = (pg.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata", {})
        lic = meta.get("LicenseShortName", {}).get("value", "")
        if ii.get("mime") != "image/jpeg" or not re.search(r"CC|Public domain|PD", lic, re.I) or (ii.get("width") or 0) < 800:
            continue
        autor = limpa(re.sub(r"<[^>]+>", "", meta.get("Artist", {}).get("value", "")))[:60] or "Wikimedia Commons"
        out.append({"url": ii.get("thumburl") or ii["url"], "credito": f"{autor}, {lic}"})
    return out


def achar_foto(consultas, destino, tema, usados, limite=3):
    """Primeira foto aprovada pela visão, de qualquer consulta. Devolve {"credito","visao"} ou None. Nunca devolve foto repetida."""
    testadas = 0
    for q in consultas:
        for c in commons(q):
            if testadas >= limite or time.time() - INICIO > PRAZO_FOTOS:
                return None
            try:
                dados = urllib.request.urlopen(urllib.request.Request(c["url"], headers=UA), timeout=40).read(4_000_000)
            except Exception:
                continue
            h = hashlib.sha1(dados).hexdigest()
            if dados[:2] != b"\xff\xd8" or h in usados:
                continue
            tmp = destino.with_name("_teste_" + destino.name)
            tmp.write_bytes(dados)
            testadas += 1
            v = {"aprovada": False}
            try:
                v = visao(tmp, tema)
            finally:
                if not v.get("aprovada"):
                    tmp.unlink(missing_ok=True)
            time.sleep(1.5)
            if v["aprovada"]:
                tmp.replace(destino)
                usados.add(h)
                return {"credito": c["credito"], "visao": v}
            print(f"foto recusada ({v['motivo']}): {q} -> {v['mostra'][:80]}", file=sys.stderr)
    return None


def planejar(x):
    """Pede ao modelo (só texto) o tema e as consultas de busca da capa; se falhar, usa o título e o primeiro lugar."""
    ini = x["itens"][0]["titulo"].split("—")[0].strip()
    plano = {"tema": f"fachada ou interior de loja/lugar do guia \"{x['titulo']}\" (por exemplo {ini})", "consultas": [x["titulo"], ini + " store", ini]}
    lugares = "; ".join(i["titulo"] for i in x["itens"][:6])
    try:
        p = subprocess.run([VISAO_CMD, "-p", "--output-format", "text",
                            f"Guia de compras/passeios da Florida Rental Car. Título: \"{x['titulo']}\". Resumo: \"{x.get('resumo', '')[:240]}\". Lugares: {lugares}. "
                            "Regra: se o título cita uma marca ou tipo de loja (ex.: Carter's, Tommy Hilfiger, American Eagle, Macy's, Dollar Tree, perfumes), "
                            "a capa precisa mostrar ESSA marca ou tipo de loja (fachada ou vitrine com o nome visível), e não o shopping. Se o título é de passeios ou cidades, "
                            "a capa mostra o lugar principal. Responda SOMENTE um JSON em uma linha com \"tema\" (frase em português dizendo o que a foto de capa precisa mostrar, "
                            "ex.: fachada de uma loja Carter's de roupa infantil com o nome visível) e \"consultas\" (lista de 3 buscas curtas em inglês para o Wikimedia Commons "
                            "que achem foto REAL dessa marca ou lugar, ex.: [\"Carter's store\", \"Carter's babies and kids\"]). Não invente marca que não esteja no título."],
                           capture_output=True, text=True, timeout=180, cwd="/tmp")
        j = json.loads(re.findall(r"\{.*\}", p.stdout)[-1])
        if isinstance(j.get("consultas"), list) and j["consultas"] and isinstance(j.get("tema"), str):
            plano = {"tema": j["tema"][:200], "consultas": [str(c)[:80] for c in j["consultas"][:4]]}
    except Exception as ex:
        print("plano:", type(ex).__name__, file=sys.stderr)
    return plano


def criar(t, x):
    slug = slugar(x["titulo"])
    pasta = D / slug
    if not titulo_valido(x["titulo"], x["palavra"]) or not slug:
        abrir_tarefa(f"Dicas: título inválido no post {t['id']}", f"A rotina não publicou o post {t['id']} porque a manchete do material ({x['titulo']!r}) "
                     f"é igual à palavra-gatilho ({x['palavra']!r}) ou é curta demais. Ajustar o texto no ClickUp: a manchete é o primeiro bloco depois da linha "
                     "'AUTOMAÇÃO | PALAVRA-CHAVE'.", {"clickup": t["id"], "origem": "frc-dicas-clickup", "tarefa_pai": 20215})
        print("titulo inválido, não publicado:", t["id"], x["titulo"], file=sys.stderr)
        return None
    if pasta.exists():
        return None
    (pasta / "fotos").mkdir(parents=True)
    usados, alertas = set(), []
    plano = planejar(x)
    capa_f = achar_foto(plano["consultas"], pasta / "capa.jpg", plano["tema"], usados)
    if capa_f:
        capa = {"arquivo": "capa.jpg", "alt": capa_f["visao"]["mostra"] or x["titulo"], "credito": capa_f["credito"], "visao": capa_f["visao"]}
    else:
        shutil.copyfile(D / "assets/og-frc.png", pasta / "capa.png")
        capa = {"arquivo": "capa.png", "alt": f"Florida Rental Car: {x['titulo']}", "credito": "Arte Florida Rental Car", "padrao": True}
        alertas.append("capa-padrao")
        abrir_tarefa(f"Dicas: achar capa real para {slug}", f"A rotina não achou foto aprovada pela visão para a capa de /dicas/{slug}/ e usou a capa padrão da marca. "
                     f"Tema pedido: {plano['tema']}. Trocar por foto real da loja/lugar (conferida por visão) e republicar pela fila.",
                     {"clickup": t["id"], "slug": slug, "origem": "frc-dicas-clickup", "tarefa_pai": 20215})
    itens, sem = [], 0
    for n, it in enumerate(x["itens"], 1):
        arq = f"fotos/{n:02d}.jpg"
        marca, _, lugar = (p.strip() for p in it["titulo"].partition("—"))
        cons = [f"{marca} {lugar}".strip(), lugar or marca, marca + " Florida"]
        f = achar_foto([c for c in cons if c], pasta / arq, f"o lugar \"{it['titulo']}\" ({it['endereco']}): fachada ou área do shopping/loja", usados, limite=2)
        if not f:
            sem += 1
        itens.append({"titulo": it["titulo"], "foto": arq if f else "", "alt": f["visao"]["mostra"] if f else "", "credito": f["credito"] if f else "",
                      "visao": f["visao"] if f else None, "quando": it.get("quando", ""), "local": it["titulo"], "endereco": it["endereco"], "texto": it["texto"]})
        time.sleep(1)
    if sem:
        alertas.append(f"itens-sem-foto:{sem}")
    nomes = ", ".join(i["titulo"] for i in itens)
    faq = [{"p": f"O que tem no guia {x['titulo']}?", "r": f"O guia traz {len(itens)} {'lugar' if len(itens) == 1 else 'lugares'}: {nomes}. Cada um com o endereço e o link do Google Maps."},
           {"p": "O guia é gratuito?", "r": "Sim. Você informa o nome e o WhatsApp, o guia completo abre na tela e o PDF chega no seu WhatsApp."}]
    if x["dicas"]:
        faq.append({"p": "O que preciso saber antes de ir?", "r": " ".join(x["dicas"])})
    m = {"slug": slug, "publicado": True, "indexar": True, "campanha": slugar(x["palavra"]), "palavra": x["palavra"], "clickup": t["id"],
         "material": x["titulo"], "titulo": x["titulo"], "titulo_seo": f'{x["titulo"]} | Florida Rental Car',
         "descricao": (x["resumo"] or f"Guia gratuito em português com {len(itens)} {'lugar' if len(itens) == 1 else 'lugares'}, endereço e link do Google Maps.")[:200],
         "resumo": x["resumo"] or f"{len(itens)} {'lugar' if len(itens) == 1 else 'lugares'} para colocar no roteiro, com endereço e mapa.",
         "conferido_em": date.today().isoformat(), "capa": capa,
         "revisao": {"estado": "em_revisao", "desde": date.today().isoformat()},
         "gratis": 2 if len(itens) > 3 else 1, "itens": itens, "faq": faq}
    (pasta / "material.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"slug": slug, "tarefa": t["id"], "palavra": x["palavra"], "titulo": x["titulo"], "alertas": alertas}


def main():
    maximo = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 2
    feitas = {json.loads(f.read_text()).get("clickup") for f in D.glob("*/material.json")}
    u = BASE_API + "/functions/v1/frc-dicas-clickup"
    if "--tarefa" in sys.argv:
        u += "?tarefa=" + urllib.parse.quote(sys.argv[sys.argv.index("--tarefa") + 1])
    r = urllib.request.Request(u, headers={"Authorization": "Bearer " + os.environ["SRK"]})
    tarefas = json.load(urllib.request.urlopen(r, timeout=120))
    n = 0
    for t in tarefas:
        if n >= maximo:
            break
        if t["id"] in feitas:
            continue
        x = extrair(t.get("description") or t.get("text_content") or "")
        if not x:
            continue
        try:
            r = criar(t, x)
        except VisaoFora as ex:
            shutil.rmtree(D / slugar(x["titulo"]), ignore_errors=True)
            print("visão fora do ar, tento de novo na próxima rodada:", ex, file=sys.stderr)
            return
        if r:
            print(json.dumps(r, ensure_ascii=False))
            n += 1


if __name__ == "__main__":
    main()
