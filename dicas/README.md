# Páginas por post do Instagram (`/dicas/<slug>/`)

Hospedagem: este repositório (`frc-cotacao`), branch `gh-pages`, domínio `cotacao.floridarentalcar.com.br`.
Primeira página: `/dicas/natal-orlando/` (post "Eventos gratuitos de Natal em Orlando").

## Como criar a próxima
1. `cp dicas/modelo-post.html dicas/<slug>/index.html` (slug em minúsculas, sem acento).
2. Troque título, descrição, canonical, Open Graph, JSON-LD, os cards de conteúdo e `robots` para `index,follow`.
3. No script, edite o objeto `POST`: `utm_campaign`, `utm_content` (ex.: `post-<slug>`), `leadLabel`. Mantenha `source:'instagram_post'`, `utm_source:'instagram'`, `utm_medium:'post'`.
4. Só publique conteúdo conferido em fonte oficial, com a data da conferência na página e o link da fonte.
5. PR para `gh-pages` e merge pela fila: `frc-publicar pedir frc-cotacao <PR> <autor>`.

## Como funciona
- Formulário: nome, WhatsApp com DDD, mês aproximado da viagem e caixa obrigatória de aceite. O envio só ocorre com a caixa marcada.
- Lead: POST na edge `hq-step1-capture` (a mesma do site), que grava em `hq_booking_leads` e cria o lead no Kommo. Não alterar a edge. A data vai como `pickup_date` (dia 1 do mês).
- Pixel Meta `946623723392200`: `PageView` ao abrir; `Lead` ao enviar, com `eventID` = `attempt_uuid` enviado no lead (serve para deduplicar com a API de Conversões no futuro).
- O material é liberado mesmo se a edge falhar (timeout de 6 s).
- Limitação conhecida: a edge usa o ramo genérico, então o lead do Kommo recebe a tag `site_modal` e o nome "<Nome> — Site FRC". Origem real: `source=instagram_post` e UTMs (`utm_content` identifica o post).
- Teste: use nome "TESTE FRC Agente", depois renomeie o lead no Kommo para `[TESTE DELETAR]` (pelo `kommo-proxy-v2`) e apague a linha de teste de `hq_booking_leads`.
