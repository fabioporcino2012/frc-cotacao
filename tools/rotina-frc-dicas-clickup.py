#!/usr/bin/python3
"""Página de material por post do Instagram, a partir do ClickUp do Marketing (tarefa 20215, FRC-MAIN).

Timer frc-dicas-clickup.timer (30 min). Cada rodada: atualiza o repositório frc-cotacao, procura post com
"AUTOMAÇÃO | PALAVRA-CHAVE: X" sem página, gera página + PDF, abre PR e pede publicação à fila frc-publicar.
Desligar: systemctl disable --now frc-dicas-clickup.timer. Teste de um post: frc-dicas-clickup.py --tarefa <id>
"""
import fcntl, json, subprocess, sys, time, urllib.request
from pathlib import Path

BASE = Path("/opt/frc-dicas-clickup")
REPO = BASE / "repo"
GH = "fabioporcino2012/frc-cotacao"
SITE = "https://cotacao.floridarentalcar.com.br/dicas/"


def run(*cmd, cwd=REPO, ok=True, timeout=300):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    if ok and p.returncode:
        raise RuntimeError(f"{' '.join(cmd[:4])}: {(p.stderr or p.stdout)[-400:]}")
    return p.stdout


def batimento(texto):
    corpo = json.dumps({"sid": "rotina-dicas-clickup", "pagina": "_rotina-dicas-clickup", "botao": "_rotina", "texto": texto[:120]}).encode()
    req = urllib.request.Request("https://abjzskmxfcqsxcoybsdg.supabase.co/functions/v1/frc-pagina-evento", data=corpo, headers={"Content-Type": "text/plain"})
    urllib.request.urlopen(req, timeout=20)


def ligar_paginas_a_ana():
    """Página no ar + campanha "comente X" da Ana com a mesma palavra = o Direct leva o link da página. Falha aqui não para a rotina."""
    try:
        paginas = []
        for f in sorted((BASE / "repo" / "dicas").glob("*/material.json")):
            m = json.loads(f.read_text())
            if not (m.get("publicado") and (m.get("palavra") or m.get("campanha"))):
                continue
            url = f"{SITE}{m['slug']}/"
            if subprocess.run(["curl", "-sfo", "/dev/null", "--max-time", "15", url]).returncode != 0:
                continue
            paginas.append({"slug": m["slug"], "palavra": m.get("palavra") or m["campanha"], "titulo": m["titulo"], "itens": len(m.get("itens") or [])})
        alvo = BASE / "paginas-no-ar.json"
        alvo.write_text(json.dumps(paginas, ensure_ascii=False))
        alvo.chmod(0o644)
        r = subprocess.run(["runuser", "-u", "frc-igdm", "--", "python3", "-B", str(BASE / "ligar_ana.py"), str(alvo), "--aplicar"], capture_output=True, text=True, timeout=120)
        print("ana:", (r.stdout + r.stderr).strip()[-600:])
    except Exception as ex:
        print("ana: falhou", repr(ex)[:300])


def main():
    trava = open(BASE / "rodando.lock", "w")
    fcntl.flock(trava, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if not REPO.exists():
        run("gh", "repo", "clone", GH, str(REPO), "--", "--branch", "gh-pages", cwd=BASE)
    abertos = json.loads(run("gh", "pr", "list", "--repo", GH, "--state", "open", "--json", "number,headRefName", cwd=BASE))
    ligar_paginas_a_ana()
    pendente = [p for p in abertos if p["headRefName"].startswith("dicas-auto/")]
    if pendente:
        print("aguardando publicar o PR", pendente[0]["number"])
        # a fila devolve quando a checagem ainda não terminou: pedir de novo é idempotente
        print(run("/usr/local/bin/frc-publicar", "pedir", GH, str(pendente[0]["number"]), "frc-dicas-clickup", "--tarefa", "20215", cwd=BASE, ok=False))
        return batimento(f"aguardando PR {pendente[0]['number']}")
    run("git", "fetch", "-q", "origin", "gh-pages")
    run("git", "checkout", "-q", "-f", "--detach", "origin/gh-pages")
    run("git", "clean", "-qfd")
    args = sys.argv[1:] or ["--max", "1"]
    # 18/12/2026 (T20845): cada foto passa pela visão antes de entrar (frc-claude-bot); a rodada leva alguns minutos
    saida = run("/usr/local/bin/frc-cofre-exec", "SUPABASE_SERVICE_ROLE_KEY", "SRK", "--", "python3", "-I", "tools/clickup_material.py", *args, timeout=1500)
    novas = [json.loads(l) for l in saida.splitlines() if l.startswith("{")]
    if not novas:
        print("nada novo")
        return batimento("nada novo")
    x = novas[0]
    run("python3", "-I", "tools/gerar.py", "--pdf", x["slug"], timeout=600)
    run("python3", "-I", "tools/checar_paginas.py")
    ramo = f"dicas-auto/{x['slug']}-{int(time.time())}"
    run("git", "checkout", "-q", "-b", ramo)
    run("git", "add", "-A", "dicas", "suporte", "sitemap.xml")
    run("git", "-c", "user.name=FRC rotina dicas", "-c", "user.email=contato@floridarentalcar.com.br", "commit", "-qm", f"Dicas: página do post {x['palavra']} ({x['slug']})\n\nClickUp {x['tarefa']}. Rotina frc-dicas-clickup, tarefa 20215.")
    run("git", "push", "-q", "-u", "origin", ramo)
    url = run("gh", "pr", "create", "--repo", GH, "--base", "gh-pages", "--head", ramo, "--title", f"Dicas (em revisão): {x['titulo']}",
              "--body", f"Página gerada automaticamente do ClickUp https://app.clickup.com/t/{x['tarefa']} (palavra {x['palavra']}).\nVai ao ar em {SITE}{x['slug']}/\n"
                        f"Entra com a tag EM REVISÃO: a capa e as fotos passaram pela conferência por visão e aparecem em {SITE}revisao/ para a Alciara e a Lara.\n"
                        f"Alertas da rodada: {', '.join(x.get('alertas') or []) or 'nenhum'}").strip()
    fila = run("/usr/local/bin/frc-publicar", "pedir", GH, url.rsplit("/", 1)[-1], "frc-dicas-clickup", "--tarefa", "20215")
    print(x["slug"], url, fila.strip())
    batimento(f"criada {x['slug']}")


if __name__ == "__main__":
    try:
        main()
    except BlockingIOError:
        print("outra rodada em andamento")
