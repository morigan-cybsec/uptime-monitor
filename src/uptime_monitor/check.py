"""Check HTTP de um alvo, com a segunda barreira contra SSRF.

Primeira barreira (allowlist.py): o texto da URL precisa ser https e de um domínio
autorizado. Segunda barreira (aqui): o host precisa resolver só para IPs públicos,
e as duas regras são conferidas de novo a cada redirect, porque um alvo autorizado
pode redirecionar para fora ou para a rede interna.

Limitação conhecida: o IP é conferido numa resolução DNS própria, e o cliente HTTP
resolve de novo ao conectar. Um DNS malicioso pode responder diferente nas duas
vezes (DNS rebinding). Com alvos só de domínios próprios o risco é baixo; fechar
isso (conectar direto no IP conferido) fica para a trilha de DevSecOps.
"""

import ipaddress
import socket
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from urllib.parse import urlsplit

import httpx2 as httpx

from uptime_monitor.allowlist import is_allowed
from uptime_monitor.status import classify

MAX_REDIRECTS = 3
TIMEOUT_SECONDS = 5.0

# Recebe um host e devolve os IPs dele. Nos testes entra um resolvedor falso.
Resolver = Callable[[str], list[str]]


@dataclass(frozen=True)
class CheckResult:
    url: str  # URL que deu a resposta final (depois dos redirects)
    status: str  # "up", "down" ou "blocked"
    http_status: int | None = None
    elapsed_ms: int | None = None
    reason: str = ""


def resolve(host: str) -> list[str]:
    """Resolve o host pelo DNS do sistema e devolve os IPs sem repetição."""
    infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    return sorted({str(info[4][0]) for info in infos})


def is_public_ip(ip: str) -> bool:
    """True só para IP roteável na internet: barra loopback, rede privada,
    link-local (onde fica o 169.254.169.254 dos metadados) e reservados."""
    address = ipaddress.ip_address(ip)
    # "::ffff:127.0.0.1" é o 127.0.0.1 escrito em IPv6: confere o IPv4 de dentro.
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
        address = address.ipv4_mapped
    return address.is_global


def make_client() -> httpx.Client:
    """Cliente HTTP do monitor.

    follow_redirects=False: cada redirect volta para o check() passar pelas barreiras.
    trust_env=False: ignora HTTP_PROXY/HTTPS_PROXY do ambiente, que poderiam desviar
    as requisições para outro lugar.
    """
    return httpx.Client(
        follow_redirects=False, timeout=TIMEOUT_SECONDS, trust_env=False
    )


def check(
    url: str,
    allowed_domains: Iterable[str],
    client: httpx.Client,
    resolver: Resolver = resolve,
) -> CheckResult:
    """Faz GET no alvo e classifica: "up", "down" ou "blocked" (barrado)."""
    allowed_domains = list(allowed_domains)
    current = url

    for _ in range(MAX_REDIRECTS + 1):
        if not is_allowed(current, allowed_domains):
            return CheckResult(current, "blocked", reason="fora da allowlist")

        # Dois parsers de URL (o da allowlist e o do cliente HTTP) precisam concordar
        # sobre o host; se discordarem, a allowlist conferiu um host e a requisição
        # iria para outro.
        host = (urlsplit(current).hostname or "").rstrip(".")
        try:
            client_host = httpx.URL(current).host.rstrip(".")
        except httpx.InvalidURL:
            return CheckResult(current, "blocked", reason="URL inválida")
        if host != client_host:
            return CheckResult(current, "blocked", reason="host ambíguo na URL")

        try:
            ips = resolver(host)
        except OSError:
            return CheckResult(current, "down", reason="falha de DNS")
        if not ips or not all(is_public_ip(ip) for ip in ips):
            return CheckResult(
                current, "blocked", reason="host resolve para IP não público"
            )

        try:
            # stream: lê só status e cabeçalhos, sem baixar o corpo da resposta.
            with client.stream("GET", current) as response:
                pass
        except httpx.TimeoutException:
            return CheckResult(current, "down", reason="timeout")
        except httpx.HTTPError:
            return CheckResult(current, "down", reason="erro de conexão")

        elapsed_ms = int(response.elapsed.total_seconds() * 1000)
        location = response.headers.get("location")
        if response.is_redirect and location:
            # Location pode ser relativa; join monta a URL completa.
            current = str(response.url.join(location))
            continue

        return CheckResult(
            current,
            classify(response.status_code),
            http_status=response.status_code,
            elapsed_ms=elapsed_ms,
        )

    return CheckResult(current, "down", reason="redirects demais")
