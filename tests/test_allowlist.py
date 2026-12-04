import pytest

from uptime_monitor.allowlist import is_allowed

ALLOWED = ["osmio.tech"]


@pytest.mark.parametrize(
    "url",
    [
        "https://osmio.tech/health",
        "https://api.osmio.tech/health",  # subdomínio
        "https://OSMIO.TECH/health",  # maiúsculas no host
        "https://osmio.tech./health",  # ponto final do DNS
        "https://osmio.tech:8443/health",  # porta não muda o host
    ],
)
def test_allowed_urls(url):
    assert is_allowed(url, ALLOWED) is True


@pytest.mark.parametrize(
    "url",
    [
        "http://osmio.tech/health",  # sem TLS
        "ftp://osmio.tech/health",  # outro protocolo
        "osmio.tech/health",  # sem esquema
        "https://evilosmio.tech/health",  # termina igual, mas é outro domínio
        "https://osmio.tech.evil.com/health",  # domínio autorizado como prefixo
        "https://osmio.tech@evil.com/health",  # host real é evil.com
        "https://user:pass@api.osmio.tech/health",  # credencial na URL
        "https://169.254.169.254/latest/meta-data/",  # metadados da nuvem
        "https://127.0.0.1/health",  # loopback
        "https:///health",  # sem host
    ],
)
def test_blocked_urls(url):
    assert is_allowed(url, ALLOWED) is False


def test_empty_allowlist_blocks_everything():
    assert is_allowed("https://osmio.tech/health", []) is False


def test_blank_entries_in_allowlist_are_ignored():
    assert is_allowed("https://evil.com/", ["", "  "]) is False


def test_allowlist_entries_are_normalized():
    assert is_allowed("https://api.osmio.tech/", [" OSMIO.TECH. "]) is True
