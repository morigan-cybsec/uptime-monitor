import json
import runpy
from datetime import UTC, datetime
from pathlib import Path

import httpx2 as httpx
import pytest

from uptime_monitor import runner
from uptime_monitor.allowlist import is_allowed
from uptime_monitor.runner import Config, Target, load_config, run_all, to_markdown

FIXED_NOW = datetime(2026, 12, 4, 22, 0, tzinfo=UTC)


def fixed_clock():
    return FIXED_NOW


def public_resolver(host):
    return ["93.184.216.34"]


def mock_client(statuses):
    """Cliente falso: responde com o status configurado para cada host."""

    def handler(request):
        return httpx.Response(statuses[request.url.host])

    return httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False)


CONFIG = Config(
    allowed_domains=["osmio.tech"],
    targets=[
        Target("quasar", "https://demoquasar.osmio.tech/"),
        Target("flux", "https://demoflux.osmio.tech/"),
    ],
)


# --- configuração ------------------------------------------------------------


def write(tmp_path, text):
    path = tmp_path / "targets.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_load_config_reads_domains_and_targets(tmp_path):
    path = write(
        tmp_path,
        'allowed_domains = ["osmio.tech"]\n'
        '[[targets]]\nname = "quasar"\nurl = "https://demoquasar.osmio.tech/"\n',
    )
    assert load_config(path) == Config(
        ["osmio.tech"], [Target("quasar", "https://demoquasar.osmio.tech/")]
    )


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ('[[targets]]\nname = "a"\nurl = "https://a.osmio.tech/"\n', "allowed_domains"),
        ('allowed_domains = ["osmio.tech"]\n', "nenhum alvo"),
        (
            'allowed_domains = ["osmio.tech"]\n[[targets]]\nname = "a"\n',
            "sem name ou url",
        ),
        (
            'allowed_domains = ["osmio.tech"]\n'
            '[[targets]]\nname = "a"\nurl = "https://a.osmio.tech/"\n'
            '[[targets]]\nname = "a"\nurl = "https://b.osmio.tech/"\n',
            "repetidos",
        ),
    ],
)
def test_load_config_rejects_invalid_files(tmp_path, text, message):
    with pytest.raises(ValueError, match=message):
        load_config(write(tmp_path, text))


def test_repository_targets_file_is_valid_and_allowed():
    # O targets.toml do repositório também passa pela validação no CI.
    config = load_config(Path(__file__).parent.parent / "targets.toml")
    for target in config.targets:
        assert is_allowed(target.url, config.allowed_domains), target.url


# --- execução ----------------------------------------------------------------


def test_run_all_returns_one_record_per_target():
    client = mock_client({"demoquasar.osmio.tech": 200, "demoflux.osmio.tech": 503})
    records = run_all(CONFIG, client, public_resolver, fixed_clock)

    assert [(r["name"], r["status"], r["http_status"]) for r in records] == [
        ("quasar", "up", 200),
        ("flux", "down", 503),
    ]
    assert records[0]["checked_at"] == "2026-12-04T22:00:00+00:00"
    assert records[0]["origin"] == "local"


def test_run_all_records_the_origin():
    client = mock_client({"demoquasar.osmio.tech": 200, "demoflux.osmio.tech": 200})
    records = run_all(CONFIG, client, public_resolver, fixed_clock, origin="ci")
    assert {record["origin"] for record in records} == {"ci"}


def test_to_markdown_has_one_row_per_record():
    records = [
        {
            "name": "quasar",
            "status": "up",
            "http_status": 200,
            "elapsed_ms": 0,
            "reason": "",
        },
        {
            "name": "flux",
            "status": "down",
            "http_status": None,
            "elapsed_ms": None,
            "reason": "timeout",
        },
    ]
    table = to_markdown(records)
    assert "| quasar | up | 200 | 0 | - |" in table
    assert "| flux | down | - | - | timeout |" in table


# --- linha de comando --------------------------------------------------------


def run_main(monkeypatch, tmp_path, statuses, extra_args=()):
    config = write(
        tmp_path,
        'allowed_domains = ["osmio.tech"]\n'
        '[[targets]]\nname = "quasar"\nurl = "https://demoquasar.osmio.tech/"\n',
    )
    monkeypatch.setattr(runner, "make_client", lambda: mock_client(statuses))
    monkeypatch.setattr(runner, "resolve", public_resolver)
    output, summary = tmp_path / "results.jsonl", tmp_path / "summary.md"
    code = runner.main(
        ["--config", str(config), "--output", str(output), "--summary", str(summary)]
        + list(extra_args)
    )
    return code, output, summary


def test_main_returns_0_when_all_up(monkeypatch, tmp_path):
    code, output, summary = run_main(
        monkeypatch, tmp_path, {"demoquasar.osmio.tech": 200}
    )
    assert code == 0
    record = json.loads(output.read_text(encoding="utf-8"))
    assert record["status"] == "up"
    assert "| quasar | up | 200 |" in summary.read_text(encoding="utf-8")


def test_main_passes_origin_to_records(monkeypatch, tmp_path):
    _, output, _ = run_main(
        monkeypatch,
        tmp_path,
        {"demoquasar.osmio.tech": 200},
        extra_args=["--origin", "github-actions"],
    )
    assert json.loads(output.read_text(encoding="utf-8"))["origin"] == "github-actions"


def test_main_returns_1_when_any_target_is_down(monkeypatch, tmp_path):
    code, _, _ = run_main(monkeypatch, tmp_path, {"demoquasar.osmio.tech": 500})
    assert code == 1


def test_python_dash_m_calls_main(monkeypatch):
    monkeypatch.setattr(runner, "main", lambda: 0)
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_module("uptime_monitor", run_name="__main__")
    assert exit_info.value.code == 0
