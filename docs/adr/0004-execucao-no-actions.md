# 0004 — Checks agendados no GitHub Actions

**Status:** aceito, com limitação medida

## Contexto
O check precisa rodar de fora da VPS das demos: se rodasse nela, uma queda da VPS
derrubaria o monitor junto.

## Decisão
Workflow `Monitor` com `schedule` a cada 15 minutos (minutos 7, 22, 37, 52, fora do
horário cheio) e `workflow_dispatch` para execução manual.

## Medição
- Primeira execução agendada: ~5 h depois do merge do workflow.
- Atraso observado sobre o horário agendado: ~9 min.
- Em ~40 h, 7 execuções registradas de ~160 esperadas.

## Consequências
- Bom para estudo e para histórico aproximado; **não serve para alerta crítico**.
- Dias sem nenhuma execução aparecem em cinza na página ("sem verificação"), e o
  rodapé explica, para não parecer queda.
- Em repositório público, agendamento é desativado após 60 dias sem atividade.
- Alternativa futura: agendador externo disparando `workflow_dispatch`, ou rodar o
  check em outro provedor.
