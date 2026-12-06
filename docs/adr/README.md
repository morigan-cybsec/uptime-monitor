# Decisões de arquitetura (ADRs)

Cada ADR registra uma decisão: o contexto, o que foi decidido e o que isso custa.
Decisão nova não reescreve ADR antigo: cria outro que o substitui.

| ADR | Decisão |
|---|---|
| [0001](0001-stack.md) | Python + FastAPI, empacotado com pyproject |
| [0002](0002-idioma.md) | Documentação em português |
| [0003](0003-pagina-de-status.md) | Página de status estática na branch `data`, servida pelo GitHub Pages |
| [0004](0004-execucao-no-actions.md) | Checks agendados no GitHub Actions |
| [0005](0005-allowlist-e-ssrf.md) | Allowlist + IP público contra SSRF |
| [0006](0006-github-flow.md) | GitHub Flow, squash e ruleset na `main` |
| [0007](0007-estrategia-de-testes.md) | Testes sem rede e sem relógio real |
| [0008](0008-contrato-publico-1.0.0.md) | O que é contrato público na 1.0.0 |
| [0009](0009-lockfile-pip-tools.md) | Lockfile com hash via pip-tools |
