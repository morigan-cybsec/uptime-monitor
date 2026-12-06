# ============================================================
# Etapa 1: builder. Tem tudo que a construção precisa.
# ============================================================
FROM python:3.14-slim@sha256:f57c4c23b985d95deea5bc5249e2f9c8a512b4cc9d5d3fd31900cbd2f5f0a604 AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Ambiente isolado com SÓ as dependências de execução (sem pytest/ruff).
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Camada das dependências: depende só do lockfile.
# --require-hashes: o pip recusa qualquer pacote cujo hash não bata com o lockfile.
# Mudar o código (ou a versão no pyproject) NÃO invalida esta camada.
COPY requirements.txt ./
RUN pip install --require-hashes -r requirements.txt

# Camada do código: muda sempre, fica por último.
# --no-deps: as dependências já vieram do lockfile; aqui entra só o pacote.
COPY pyproject.toml ./
COPY src/ src/
RUN pip install --no-deps .

# ============================================================
# Etapa 2: runtime. Só o que a execução precisa.
# Mesma família (slim) do builder: pacotes compilados continuam compatíveis.
# ============================================================
FROM python:3.14-slim@sha256:f57c4c23b985d95deea5bc5249e2f9c8a512b4cc9d5d3fd31900cbd2f5f0a604

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Usuário sem privilégios: se o serviço for explorado, o invasor não é root.
RUN useradd --create-home --uid 10001 app

# Da fábrica, só o ambiente pronto (código já instalado dentro dele).
COPY --from=builder /opt/venv /opt/venv

USER app

# Metadados mostrados na página do pacote no GHCR.
LABEL org.opencontainers.image.description="Monitor de disponibilidade com página de status (projeto de estudo de CI/CD)" \
      org.opencontainers.image.source="https://github.com/morigan-cybsec/uptime-monitor" \
      org.opencontainers.image.licenses="MIT"

EXPOSE 8000

CMD ["uvicorn", "uptime_monitor.app:app", "--host", "0.0.0.0", "--port", "8000"]