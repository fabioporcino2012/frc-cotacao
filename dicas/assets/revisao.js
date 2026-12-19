// T-22084: botões da revisão de capas. Só equipe de Marketing (código de acesso pedido no 1º clique, guardado só neste aparelho).
(function () {
  var API = "https://abjzskmxfcqsxcoybsdg.supabase.co/functions/v1/capa-revisao";
  function codigo(forcar) {
    var c = forcar ? null : localStorage.getItem("frc_capa_codigo");
    if (!c) { c = (prompt("Código de acesso da equipe de Marketing:") || "").trim(); if (c) localStorage.setItem("frc_capa_codigo", c); }
    return c;
  }
  function nome() {
    var n = localStorage.getItem("frc_capa_nome");
    if (!n) { n = (prompt("Seu nome (para registrar quem pediu):") || "").trim().slice(0, 60); if (n) localStorage.setItem("frc_capa_nome", n); }
    return n;
  }
  function enviar(box, corpo, tentou) {
    var msg = box.querySelector(".rev-msg"), c = codigo(!!tentou);
    if (!c) { msg.textContent = "Sem o código não dá para enviar."; return; }
    corpo.codigo = c; corpo.por = nome();
    msg.textContent = "Enviando...";
    fetch(API, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) })
      .then(function (r) { return r.json().then(function (j) { return { s: r.status, j: j }; }); })
      .then(function (x) {
        if (x.j.ok) { msg.textContent = corpo.acao === "aprovar" ? "Pedido de aprovação enviado. A Vera publica em alguns minutos." : "Pedido de correção enviado. A Vera troca a capa e avisa no grupo Mkt."; box.querySelectorAll("button").forEach(function (b) { b.disabled = true; }); }
        else if (x.s === 401) { localStorage.removeItem("frc_capa_codigo"); if (!tentou) enviar(box, corpo, true); else msg.textContent = "Código inválido."; }
        else { msg.textContent = x.j.erro === "falta_motivo" ? "Conte o que está errado na capa." : "Não consegui enviar (" + (x.j.erro || "erro") + ")."; }
      }).catch(function () { msg.textContent = "Sem conexão. Tente de novo."; });
  }
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest("button[data-rev]"); if (!b) return;
    var box = b.closest(".rev");
    if (b.dataset.rev === "abrir-corrigir") { var f = box.querySelector(".rev-corrigir"); f.hidden = !f.hidden; return; }
    if (b.dataset.rev === "aprovar" && confirm("Aprovar e publicar este guia?")) enviar(box, { slug: b.dataset.slug, acao: "aprovar" });
  });
  document.addEventListener("submit", function (ev) {
    var f = ev.target.closest(".rev-corrigir"); if (!f) return;
    ev.preventDefault();
    var box = f.closest(".rev"), foto = f.foto_url.value.trim() || f.foto_guia.value || null;
    enviar(box, { slug: box.dataset.slug, acao: "corrigir", motivo: f.motivo.value, foto_url: foto });
  });
})();
