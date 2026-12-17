# Páginas por post do Instagram (`/dicas/<slug>/`)

Hospedagem: este repositório (`frc-cotacao`), branch `gh-pages`, domínio `cotacao.floridarentalcar.com.br`.
Primeira página: `/dicas/natal-orlando/` (post "Eventos gratuitos de Natal em Orlando").

## Padrão obrigatório (regra E458)
Página só está pronta depois de conferida contra esta lista, em 390 px e em 1280 px:
- Visual de página de cliente FRC: logo oficial (`/dicas/assets/logo-frc.png`), `#e32104`, Sora + Source Sans 3, cartões com raio 18, coluna de 560 px.
- SEO: title, description, canonical, Open Graph e Twitter com imagem 1200x630 no próprio repositório (foto real, com licença e crédito na página).
- GEO: bloco "Perguntas e respostas" visível, com o mesmo texto do schema `FAQPage`; `Event` para cada evento; `Organization` com logo.
- Fatos conferidos em fonte oficial, com a data da conferência e o link da fonte.

## Como criar a próxima
1. `cp dicas/modelo-post.html dicas/<slug>/index.html` (slug em minúsculas, sem acento).
2. Troque metadados, capa, JSON-LD, perguntas, cards e `robots` para `index,follow,max-image-preview:large`.
3. No script, edite o objeto `POST`: `utm_campaign`, `utm_content` (sempre `post-<slug>`, vira etiqueta no Kommo), `leadLabel`. Mantenha `source:'instagram_post'`, `utm_source:'instagram'`, `utm_medium:'post'`.
4. `python3 -I tools/checar_paginas.py`
5. PR para `gh-pages` e merge pela fila: `frc-publicar pedir frc-cotacao <PR> <autor>`.

## Como funciona
- Formulário: nome, WhatsApp com DDD, mês aproximado da viagem e caixa obrigatória de aceite. Sem JavaScript o botão fica desligado.
- Lead: POST na edge `hq-step1-capture` (a mesma do site), que grava em `hq_booking_leads` e cria o lead no Kommo. A data vai como `pickup_date` (dia 1 do mês).
- No Kommo, `source=instagram_post` entra como "<Nome> — Instagram post", com as etiquetas `instagram_post`, `post-<slug>` e `aceita_dicas_ofertas`. O campo `utm_content` é normalizado depois para "Instagram Orgânico"; quem identifica o post é a etiqueta.
- Pixel Meta `946623723392200`: `PageView` ao abrir; `Lead` só quando o cadastro é confirmado, com `eventID` = `attempt_uuid`.
- Se o envio falhar ou passar de 15 s, a página avisa e oferece tentar de novo, WhatsApp ou ver o guia sem cadastro.
- Teste: use nome "TESTE FRC Agente", depois renomeie o lead no Kommo para `[TESTE DELETAR]` e feche como perdido (pelo `kommo-proxy-v2`), e apague a linha de teste de `hq_booking_leads`.
