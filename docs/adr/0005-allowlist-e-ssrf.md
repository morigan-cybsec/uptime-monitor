# 0005 — Allowlist e IP público contra SSRF

**Status:** aceito

## Contexto
Um serviço que faz requisições HTTP para URLs configuráveis pode ser usado para
alcançar a rede interna ou o endpoint de metadados da nuvem (SSRF).

## Decisão
Duas barreiras, conferidas na URL inicial e em cada redirect (redirects nunca são
seguidos automaticamente):
1. `is_allowed`: só `https`, sem usuário/senha na URL, host dentro de
   `allowed_domains` (comparação com ponto: `evilosmio.tech` não passa).
2. `check`: os dois parsers de URL (allowlist e cliente HTTP) precisam concordar
   sobre o host, e o host precisa resolver só para IPs públicos.

Cliente com `follow_redirects=False` e `trust_env=False` (ignora proxy do ambiente).
Allowlist vazia bloqueia tudo.

## Consequências
- Resultado `blocked` separado de `down`: é erro de configuração e não entra no uptime.
- **Limitação:** o IP é conferido numa resolução DNS própria e o cliente resolve de
  novo ao conectar (DNS rebinding). Risco baixo com alvos só de domínios próprios;
  correção (conectar no IP conferido) fica para a trilha de DevSecOps.
