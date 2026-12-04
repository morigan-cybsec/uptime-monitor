import httpx2 as httpx
import pytest

from uptime_monitor import check as check_module
from uptime_monitor.check import (
    MAX_REDIRECTS,
    check,
    is_public_ip,
    make_client,
    resolve,
)

ALLOWED = ["osmio.tech"]
PUBLIC_IP = "93.184.216.34"


def public_resolver(host):
    return [PUBLIC_IP]


def client_for(handler):
    """Cliente HTTP falso: nenhuma requisição sai para a rede."""
    return httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False)


def respond(status, headers=None):
    return lambda request: httpx.Response(status, headers=headers)


# --- IP público ou não -------------------------------------------------------


@pytest.mark.parametrize(
    "ip",
    [
        "127.0.0.1",  # loopback
        "10.0.0.5",  # rede privada
        "192.168.1.10",  # rede privada
        "169.254.169.254",  # metadados da nuvem (link-local)
        "::1",  # loopback IPv6
        "::ffff:127.0.0.1",  # loopback IPv4 escrito em IPv6
        "fd00::1",  # rede privada IPv6
    ],
)
def test_non_public_ips(ip):
    assert is_public_ip(ip) is False


def test_public_ip():
    assert is_public_ip(PUBLIC_IP) is True


# --- resultado do check ------------------------------------------------------


def test_2xx_is_up():
    result = check(
        "https://osmio.tech/health", ALLOWED, client_for(respond(200)), public_resolver
    )
    assert result.status == "up"
    assert result.http_status == 200
    assert result.elapsed_ms is not None


def test_5xx_is_down():
    result = check(
        "https://osmio.tech/health", ALLOWED, client_for(respond(503)), public_resolver
    )
    assert result.status == "down"
    assert result.http_status == 503


def test_url_outside_allowlist_is_blocked_before_any_request():
    def handler(request):
        raise AssertionError("não deveria fazer requisição")

    result = check("https://evil.com/", ALLOWED, client_for(handler), public_resolver)
    assert result.status == "blocked"
    assert result.reason == "fora da allowlist"


@pytest.mark.parametrize(
    "ips", [["127.0.0.1"], ["169.254.169.254"], [PUBLIC_IP, "10.0.0.1"], []]
)
def test_host_resolving_to_non_public_ip_is_blocked(ips):
    def handler(request):
        raise AssertionError("não deveria fazer requisição")

    result = check(
        "https://osmio.tech/health", ALLOWED, client_for(handler), lambda host: ips
    )
    assert result.status == "blocked"
    assert result.reason == "host resolve para IP não público"


def test_dns_failure_is_down():
    def broken_resolver(host):
        raise OSError("Name or service not known")

    result = check(
        "https://osmio.tech/health", ALLOWED, client_for(respond(200)), broken_resolver
    )
    assert result.status == "down"
    assert result.reason == "falha de DNS"


def test_timeout_is_down():
    def handler(request):
        raise httpx.ReadTimeout("timeout", request=request)

    result = check(
        "https://osmio.tech/health", ALLOWED, client_for(handler), public_resolver
    )
    assert result.status == "down"
    assert result.reason == "timeout"


def test_connection_error_is_down():
    def handler(request):
        raise httpx.ConnectError("recusado", request=request)

    result = check(
        "https://osmio.tech/health", ALLOWED, client_for(handler), public_resolver
    )
    assert result.status == "down"
    assert result.reason == "erro de conexão"


# --- redirects ---------------------------------------------------------------


def test_redirect_inside_allowlist_is_followed():
    def handler(request):
        if request.url.path == "/old":
            return httpx.Response(301, headers={"location": "/health"})
        return httpx.Response(200)

    result = check(
        "https://osmio.tech/old", ALLOWED, client_for(handler), public_resolver
    )
    assert result.status == "up"
    assert result.url == "https://osmio.tech/health"


def test_redirect_outside_allowlist_is_blocked():
    calls = []

    def handler(request):
        calls.append(str(request.url))
        return httpx.Response(302, headers={"location": "https://evil.com/"})

    result = check("https://osmio.tech/", ALLOWED, client_for(handler), public_resolver)
    assert result.status == "blocked"
    assert result.url == "https://evil.com/"
    assert calls == ["https://osmio.tech/"]  # evil.com nunca recebeu requisição


def test_redirect_to_host_with_internal_ip_is_blocked():
    def handler(request):
        return httpx.Response(302, headers={"location": "https://internal.osmio.tech/"})

    def resolver(host):
        return ["10.0.0.7"] if host == "internal.osmio.tech" else [PUBLIC_IP]

    result = check("https://osmio.tech/", ALLOWED, client_for(handler), resolver)
    assert result.status == "blocked"
    assert result.reason == "host resolve para IP não público"


def test_redirect_loop_stops():
    calls = []

    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(302, headers={"location": "/loop"})

    result = check(
        "https://osmio.tech/loop", ALLOWED, client_for(handler), public_resolver
    )
    assert result.status == "down"
    assert result.reason == "redirects demais"
    assert len(calls) == MAX_REDIRECTS + 1


# --- parsers de URL que discordam -------------------------------------------


def test_url_rejected_by_http_client_parser_is_blocked():
    # urlsplit remove o TAB e enxerga "ab.osmio.tech"; o cliente HTTP recusa a URL.
    result = check(
        "https://a\tb.osmio.tech/", ALLOWED, client_for(respond(200)), public_resolver
    )
    assert result.status == "blocked"
    assert result.reason == "URL inválida"


def test_parsers_disagreeing_on_host_is_blocked():
    # urlsplit lê "ev il.osmio.tech"; o cliente HTTP lê "ev%20il.osmio.tech".
    result = check(
        "https://ev il.osmio.tech/", ALLOWED, client_for(respond(200)), public_resolver
    )
    assert result.status == "blocked"
    assert result.reason == "host ambíguo na URL"


# --- peças de infraestrutura -------------------------------------------------


def test_resolve_returns_unique_ips(monkeypatch):
    def fake_getaddrinfo(host, port, type):
        return [
            (2, 1, 6, "", (PUBLIC_IP, port)),
            (2, 1, 6, "", (PUBLIC_IP, port)),
            (10, 1, 6, "", ("2606:2800:220:1::248", port, 0, 0)),
        ]

    monkeypatch.setattr(check_module.socket, "getaddrinfo", fake_getaddrinfo)
    assert resolve("osmio.tech") == ["2606:2800:220:1::248", PUBLIC_IP]


def test_client_does_not_follow_redirects_or_trust_env():
    client = make_client()
    assert client.follow_redirects is False
    assert client.trust_env is False
