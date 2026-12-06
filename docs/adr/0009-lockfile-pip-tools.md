# 0009 — Lockfile com hash via pip-tools

**Status:** aceito

## Contexto
Sem versões travadas, o `opentelemetry-api` 1.46.0 saiu e quebrou a `main` sem
nenhuma mudança no código: todo install novo puxava a versão nova.

## Decisão
- `requirements.txt` / `requirements-dev.txt` gerados pelo pip-tools a partir do
  `pyproject.toml`, com hash de cada pacote.
- CI e imagem instalam com `--require-hashes` e depois o pacote com `--no-deps`.
- Dependabot atualiza o lockfile por PR, com cooldown.
- pip-tools e não uv: roda como `python -m piptools` (Python puro), sem executável
  bloqueado pelo Smart App Control do Windows.

## Consequências
- Atualização de dependência vira PR que passa pelos gates.
- O lockfile resolve para Linux (CI e imagem); no Windows, `--require-hashes` falha
  (falta `colorama`), então o ambiente local instala pelo `pyproject.toml`.
- O limite `opentelemetry-api<1.46` continua no `pyproject.toml`: registra uma
  incompatibilidade conhecida, que o lockfile não substitui.
- Lacuna: o `setuptools` baixado para construir o pacote ainda não é conferido por hash.
