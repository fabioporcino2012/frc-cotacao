# Página por post do Instagram (modelo FRC)

Cada post do Instagram que promete um material ganha uma página em
`https://cotacao.floridarentalcar.com.br/dicas/<slug>/`: conteúdo útil + formulário curto
(nome, WhatsApp com DDD, mês da viagem, aceite) que libera o material na tela.

## Como criar a próxima página
1. Copie `_modelo/exemplos/natal-orlando.json` para `_modelo/exemplos/<slug>.json` e troque textos,
   `slug`, `source` (ex.: `instagram_post_<tema>`), `utm_campaign`, `utm_content`, `lead_content_name` e `itens`.
   Só use informação conferida em fonte oficial (URL em `fonte_url`, data em `fontes`).
2. Na raiz do repo: `python3 _modelo/gerar.py _modelo/exemplos/<slug>.json` → cria `dicas/<slug>/index.html`.
3. Abra no navegador e confira. Branch + PR para `gh-pages` (o Pages publica dessa branch) e
   publique pela fila: `frc-publicar pedir fabioporcino2012/frc-cotacao <PR> <autor>`.
4. Link do post/bio: `https://cotacao.floridarentalcar.com.br/dicas/<slug>/`.

## O que a página faz
- **Meta Pixel** `946623723392200`: `PageView` ao abrir; `Lead` ao enviar, com `eventID` = UUID do envio.
- **Lead**: POST em `hq-step1-capture` (mesma captura do site/Melissa: contato + lead no Kommo, funil Leads Entrada,
  alerta interno). Vai `utm_source=instagram`, `utm_medium=post`, `utm_campaign`, `utm_content`,
  `source` próprio e `attempt_uuid` = o mesmo UUID do Pixel (grava em `hq_booking_leads.attempt_uuid`).
  A data da viagem vai como `pickup_date` (dia 01 do mês).
- A edge só aceita `Content-Type` no CORS: não envie `Authorization`/`apikey`.
- O aceite ("dicas e ofertas") é obrigatório no formulário, mas a edge não tem campo para ele: **não fica gravado**.
- O material fica no HTML (bloqueio visual, não é segredo). Nada confidencial nele.
- `Lead` só dispara se a edge responder `ok`; o material é liberado mesmo se a rede falhar.
- `_modelo/` começa com `_`, então o Pages (Jekyll) não a publica.

## Teste e limpeza
Cadastro de teste = nome `TESTE FRC Agente`, WhatsApp `+1 407 000 0000`. Depois: lead no Kommo para "Venda perdida"
e renomeado `[TESTE DELETAR]` (via `kommo-proxy-v2`, nunca API direta); marcar a linha em `hq_booking_leads`.

## Pendências conhecidas
- Sem imagem Open Graph (`og:image`): falta arte 1200x630 aprovada.
- Datas de eventos mudam: reconferir antes de reutilizar.
