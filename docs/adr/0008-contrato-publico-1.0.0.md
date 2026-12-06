# 0008 — Contrato público da 1.0.0

**Status:** aceito

## Contexto
Em 0.x, qualquer mudança pode quebrar. A 1.0.0 declara o que passa a ser estável, e
quebrar isso depois exige versão MAJOR (`feat!` / `BREAKING CHANGE`).

## Decisão
São contrato público:
- Formato do `targets.toml`: `allowed_domains`, `[[targets]]` (`name`, `url`) e
  `[page]` (`title`, `description`, `repository`, `logo`).
- Linha de comando: `python -m uptime_monitor` (`--config`, `--output`, `--summary`,
  `--origin`) e `python -m uptime_monitor.page` (`--config`, `--history`, `--output`),
  incluindo o código de saída (0 = todos up; 1 = algum down/blocked).
- Registro do histórico (JSON Lines): `checked_at`, `origin`, `name`, `url`,
  `final_url`, `status` (`up`/`down`/`blocked`), `http_status`, `elapsed_ms`, `reason`.
- `GET /health` → `{"status": "ok", "version": "X.Y.Z"}`.
- Imagem `ghcr.io/morigan-cybsec/uptime-monitor:X.Y.Z`, uma tag por versão, sem `latest`.

Não são contrato: visual da página, funções internas dos módulos, textos de `reason`.

## Consequências
- Campo novo opcional = MINOR; remover ou renomear campo/flag = MAJOR.
