# 0007 — Testes sem rede e sem relógio real

**Status:** aceito

## Contexto
Pirâmide de testes ou "troféu" (integração como maior fatia)? Neste projeto a
lógica é pequena e as bordas (rede, DNS, relógio) são onde estão os riscos.

## Decisão
- Testes de unidade para a lógica pura (classificação, allowlist, agregação diária).
- Integração das peças com dublês: `MockTransport` no lugar da rede, resolvedor de
  DNS falso e relógio injetado. Nenhum teste acessa a rede.
- Smoke test da imagem real no CI (`/health` respondendo, usuário não-root).
- Teste instável se corrige na causa (mock, relógio controlado), nunca com retry.
- Cobertura é acompanhada (hoje 100%), mas o critério é ter `assert` sobre o
  resultado, não executar linhas.

## Consequências
- Suíte rápida (< 2 s) e determinística.
- O comportamento real contra a internet só é provado nos workflows Monitor e
  Release, depois do merge.
