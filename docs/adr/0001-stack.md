# 0001 — Python + FastAPI

**Status:** aceito

## Contexto
Projeto de estudo de CI/CD. A stack precisava ser conhecida pelo autor, para o foco
ficar no pipeline e não na linguagem.

## Decisão
Python 3.14, FastAPI para o endpoint `/health`, pacote instalável via `pyproject.toml`
(layout `src/`). Lint com ruff (inclui regras de segurança `S`), testes com pytest.

## Consequências
- Um ecossistema só para app, testes e scripts do pipeline.
- Muitas dependências transitivas para pouco código (mais de uma dezena): exigiu lockfile
  (ADR 0009) depois que uma versão nova de dependência quebrou a `main`.
