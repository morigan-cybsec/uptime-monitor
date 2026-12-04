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

# Camada das dependências: depende só do pyproject.toml.
# O pacote "vazio" existe só para o pip conseguir resolver as dependências
# sem o código; assim, mudar o código NÃO invalida esta camada.
COPY pyproject.toml ./
RUN mkdir -p src/uptime_monitor \
    && touch src/uptime_monitor/__init__.py \
    && pip install .

# Camada do código: muda sempre, fica por último.
COPY src/ src/
RUN pip install --no-deps --force-reinstall .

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

EXPOSE 8000

CMD ["uvicorn", "uptime_monitor.app:app", "--host", "0.0.0.0", "--port", "8000"]