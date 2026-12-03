"""API HTTP do uptime-monitor."""

from importlib.metadata import version

from fastapi import FastAPI

app = FastAPI(title="uptime-monitor")


@app.get("/health")
def health() -> dict[str, str]:
    """Responde se o serviço está vivo. Não acessa nenhum alvo externo."""
    return {"status": "ok", "version": version("uptime-monitor")}