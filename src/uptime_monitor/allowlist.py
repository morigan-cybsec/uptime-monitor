"""Allowlist de alvos: o monitor só acessa hosts dos domínios autorizados.

Esta é a primeira barreira contra SSRF (Server-Side Request Forgery). Ela olha
só o texto da URL. Conferir o IP depois da resolução DNS e a cada redirect é
a segunda barreira, e fica no módulo que faz a requisição HTTP.
"""

from collections.abc import Iterable
from urllib.parse import urlsplit


def is_allowed(url: str, allowed_domains: Iterable[str]) -> bool:
    """Devolve True só se a URL é https e o host pertence a um domínio autorizado.

    Um domínio autorizado cobre ele mesmo e os subdomínios:
    "osmio.tech" libera "osmio.tech" e "api.osmio.tech", mas não "evilosmio.tech".
    """
    parts = urlsplit(url)

    # Só https: em http, qualquer um no caminho pode ler ou alterar a resposta.
    if parts.scheme != "https":
        return False

    # Recusa usuário/senha na URL: em "https://osmio.tech@evil.com" o host real
    # é evil.com, e a parte antes do @ só serve para enganar quem lê.
    if parts.username is not None or parts.password is not None:
        return False

    # hostname já vem em minúsculas e sem a porta.
    host = parts.hostname
    if not host:
        return False
    host = host.rstrip(".")  # "osmio.tech." é o mesmo host que "osmio.tech"

    for domain in allowed_domains:
        domain = domain.strip().lower().rstrip(".")
        if not domain:
            continue
        # Compara com um ponto na frente: "evilosmio.tech" não termina em ".osmio.tech".
        if host == domain or host.endswith("." + domain):
            return True
    return False
