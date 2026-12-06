# uptime-monitor

[![CI](https://github.com/morigan-cybsec/uptime-monitor/actions/workflows/ci.yml/badge.svg)](https://github.com/morigan-cybsec/uptime-monitor/actions/workflows/ci.yml)
[![Monitor](https://github.com/morigan-cybsec/uptime-monitor/actions/workflows/monitor.yml/badge.svg)](https://github.com/morigan-cybsec/uptime-monitor/actions/workflows/monitor.yml)

Monitor de disponibilidade com página de status, feito para estudar CI/CD na prática:
cada mudança entrou por PR, passou por gates automáticos e virou uma versão.

**Página de status:** https://morigan-cybsec.github.io/uptime-monitor/

## Como funciona

```text
a cada ~15 min (GitHub Actions, workflow Monitor)
  job check  (só leitura)  → checa cada alvo do targets.toml → resultados em JSON
  job save   (escrita)     → acrescenta em history/AAAA-MM.jsonl na branch data
                           → gera index.html (página de status) na branch data
GitHub Pages serve a branch data → página pública
```

- **check** roda as dependências do projeto, então não tem permissão de escrita.
- **save** não instala nada de terceiros (a página usa só a biblioteca padrão do
  Python) e é o único job que escreve, e só na branch `data`.
- Cada tag `vX.Y.Z` publica uma imagem em `ghcr.io/morigan-cybsec/uptime-monitor`
  (workflow Release).

## Segurança

O monitor faz requisições HTTP, então ele poderia ser usado para alcançar a rede
interna (SSRF). Duas barreiras, conferidas na URL inicial e em cada redirect:

1. **Allowlist** (`allowlist.py`): só `https` e só hosts dos domínios autorizados.
2. **IP público** (`check.py`): o host precisa resolver só para IPs públicos
   (bloqueia `127.0.0.1`, redes privadas e o `169.254.169.254` dos metadados da nuvem).

Além disso: actions fixadas por SHA, dependências travadas com hash (`requirements*.txt`),
imagem com usuário não-root e base fixada por digest, Dependabot com cooldown.
Limitações conhecidas estão nos [ADRs](docs/adr/).

## Use no seu projeto

1. **Fork** este repositório.
2. **Edite o `targets.toml`:**
   ```toml
   allowed_domains = ["meudominio.com"]   # cobre o domínio e os subdomínios

   [page]
   title = "Status do meu projeto"
   description = "O que está sendo monitorado e de onde."
   repository = "https://github.com/SEU-USUARIO/uptime-monitor"
   logo = "logo.svg"                      # opcional; o arquivo fica em assets/

   [[targets]]
   name = "api"
   url = "https://api.meudominio.com/health"
   ```
   - Este arquivo fica público: coloque só URLs que já são públicas.
   - Todo alvo precisa estar dentro de `allowed_domains`; um teste do CI confere isso.
   - Troque ou apague o `assets/logo.svg`. Sem `logo`, a página sai sem imagem.
3. **Crie a branch `data`** (uma vez só; é onde ficam histórico e página):
   ```bash
   git switch --orphan data
   echo "# Histórico do uptime-monitor" > README.md
   git add README.md
   git commit -m "data: init history branch"
   git push -u origin data
   git switch main
   ```
4. **Ligue o GitHub Pages:** Settings → Pages → *Deploy from a branch* → `data` / `(root)`.
5. **Rode o monitor:** Actions → Monitor → *Run workflow*. Em 1–2 minutos a página
   aparece em `https://SEU-USUARIO.github.io/uptime-monitor/`.

Se você usa ruleset ou proteção de branch, ela deve valer só para a branch padrão:
o bot precisa fazer push na `data`.

## Rodar localmente

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate   Windows: .\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest
python -m uptime_monitor --config targets.toml          # checa os alvos agora
python -m uptime_monitor.page --history history --output index.html
```

No Windows, use sempre `python -m pip` / `python -m pytest`. O lockfile com hash é
gerado para Linux (CI e imagem); localmente a instalação usa o `pyproject.toml`.

## Versões

[SemVer](https://semver.org/lang/pt-BR/) com [Conventional Commits](https://www.conventionalcommits.org/pt-br/).
O que conta como contrato público da 1.0.0 está no [ADR 0008](docs/adr/0008-contrato-publico-1.0.0.md).
Para publicar uma versão: atualize `version` no `pyproject.toml` por PR e, depois do
merge, crie a tag `vX.Y.Z` no commit da `main`.

## Decisões

As decisões de arquitetura estão em [`docs/adr/`](docs/adr/).

## Licença

[MIT](LICENSE)
