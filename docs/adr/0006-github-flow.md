# 0006 — GitHub Flow, squash e ruleset

**Status:** aceito

## Contexto
Um desenvolvedor só, entregas pequenas e frequentes.

## Decisão
- GitHub Flow: branch curta a partir da `main`, PR, merge. Sem `develop` (GitFlow
  serve para releases raras e várias versões em paralelo, que não é o caso).
- Só *squash merge*: um commit por PR na `main`, com título em Conventional Commits.
- Ruleset na `main`: PR obrigatório (0 aprovações, por ser autor único), checks
  `lint`, `test` e `build` obrigatórios, sem force push, sem deleção, histórico linear.
- O ruleset vale só para a branch padrão: o bot escreve na `data`.

## Consequências
- `main` sempre verde e com histórico legível.
- Sem revisão humana obrigatória: a revisão é feita pelos gates e pelo checklist do
  template de PR.
