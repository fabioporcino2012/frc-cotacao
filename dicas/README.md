# Páginas de material por post do Instagram (`/dicas/<slug>/`)

Hospedagem: este repositório (`frc-cotacao`), branch `gh-pages`, domínio `cotacao.floridarentalcar.com.br`.
Central de guias: `/dicas/`. Suporte (link do Direct de quem reclamou): `/suporte/`.

## Fonte e geração
Cada material é uma pasta `dicas/<slug>/` com `material.json` (textos, cards, perguntas), `capa.jpg` e `fotos/`.
`index.html`, `guia.pdf`, a central `/dicas/`, `/suporte/` e `modelo-post.html` são **gerados**: não edite o HTML à mão.

```bash
python3 -I tools/gerar.py                 # páginas
python3 -I tools/gerar.py --pdf <slug>    # páginas + PDF do slug
python3 -I tools/checar_paginas.py        # padrão E458
```

Publicação: PR para `gh-pages` e merge pela fila `frc-publicar pedir frc-cotacao <PR> <autor>`.
A rotina `frc-dicas-clickup` no FRC-MAIN faz isso sozinha quando um post do ClickUp do Marketing tem automação de material.

## Como funciona
- Cadastro antes do conteúdo (nome, WhatsApp validado por país, aceite). Depois abre o guia completo na tela, sem recarregar.
- Lead: edge `hq-step1-capture` com `source=instagram_post` e `material=<slug>`. Contato com lead aberto recebe as etiquetas nesse lead;
  sem lead aberto, nasce em Follow-up > "Instagram - material" (etapa sem o menu de boas-vindas).
- WhatsApp: a mesma edge envia o modelo `frc_material_solicitado_v1` pelo 6695 com o botão para `/dicas/<slug>/guia.pdf`.
- Cliques: `assets/rastreio.js` manda cada botão ao Pixel (`CliqueBotao`) e à edge `frc-pagina-evento` (tabela `frc_pagina_eventos`);
  com cadastro, o resumo aparece no lead, campo "Página | Botões clicados".
- Endereço sempre com link do Google Maps (o gerador faz). Botão flutuante de WhatsApp em todas as páginas.
