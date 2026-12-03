"""Classificação do status de um alvo a partir do código HTTP."""

MIN_HTTP_STATUS = 100
MAX_HTTP_STATUS = 599


def classify(status_code: int) -> str:
    """Devolve "up" para 2xx e 3xx, "down" para o resto.

    Recusa valores fora da faixa HTTP (100-599): melhor falhar alto
    do que classificar lixo como "down" em silêncio.
    """
    if not MIN_HTTP_STATUS <= status_code <= MAX_HTTP_STATUS:
        raise ValueError(f"código HTTP inválido: {status_code}")
    if 200 <= status_code <= 399:
        return "up"
    return "down"