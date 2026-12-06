# 0003 — Página de status estática na branch `data`

**Status:** aceito

## Contexto
O monitor precisa mostrar histórico de disponibilidade publicamente, sem servidor
próprio para manter.

## Decisão
- Histórico em JSON Lines (`history/AAAA-MM.jsonl`) na branch órfã `data`.
- Página HTML estática gerada a cada execução e salva na mesma branch.
- GitHub Pages serve a `data` diretamente (*Deploy from a branch*).
- O gerador (`page.py`) e a leitura de configuração (`config.py`) usam só a
  biblioteca padrão, para o job com escrita não instalar código de terceiros.

## Consequências
- Sem servidor, sem banco, sem custo.
- Um commit do bot por execução na `data` (histórico Git cresce; dados ficam
  separados do código por ser branch órfã).
- Página atualiza só quando o monitor roda (ver ADR 0004).
