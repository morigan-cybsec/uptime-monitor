import json
import runpy
import sys
from datetime import UTC, date, datetime

import pytest

from uptime_monitor import page
from uptime_monitor.config import Config, PageInfo, Target
from uptime_monitor.page import Day, color, daily, latest, load_history, render_page

NOW = datetime(2026, 12, 6, 12, 0, tzinfo=UTC)
TODAY = NOW.date()

CONFIG = Config(
    allowed_domains=["osmio.tech"],
    targets=[Target("quasar", "https://demoquasar.osmio.tech/")],
    page=PageInfo(
        title="Status Osmio",
        description="Demos públicas.",
        repository="https://github.com/morigan-cybsec/uptime-monitor",
        logo="logo.svg",
    ),
)


def record(name, status, when, elapsed=100):
    return {"checked_at": when, "name": name, "status": status, "elapsed_ms": elapsed}


# --- agregação por dia -------------------------------------------------------


def test_daily_counts_up_and_total_per_day():
    records = [
        record("quasar", "up", "2026-12-06T10:00:00+00:00"),
        record("quasar", "down", "2026-12-06T10:15:00+00:00"),
        record("quasar", "up", "2026-12-05T10:00:00+00:00"),
        record("flux", "down", "2026-12-06T10:00:00+00:00"),  # outro alvo
    ]
    days = daily(records, "quasar", TODAY, days=3)
    assert days == [
        Day(date(2026, 12, 4), 0, 0),
        Day(date(2026, 12, 5), 1, 1),
        Day(date(2026, 12, 6), 1, 2),
    ]


def test_daily_ignores_blocked_and_old_records():
    records = [
        record("quasar", "blocked", "2026-12-06T10:00:00+00:00"),
        record("quasar", "up", "2026-01-01T10:00:00+00:00"),  # fora da janela
    ]
    assert all(day.total == 0 for day in daily(records, "quasar", TODAY, days=90))


def test_daily_uses_utc_day():
    # 23h de 05/12 em São Paulo = 02h de 06/12 em UTC.
    records = [record("quasar", "up", "2026-12-05T23:00:00-03:00")]
    assert daily(records, "quasar", TODAY, days=2)[-1].total == 1


def test_day_uptime():
    assert Day(TODAY, 3, 4).uptime == 0.75
    assert Day(TODAY, 0, 0).uptime is None


@pytest.mark.parametrize(
    ("uptime", "expected"),
    [
        (None, "nodata"),
        (1, "ok"),
        (0.99, "partial"),
        (0.90, "partial"),
        (0.5, "outage"),
    ],
)
def test_color(uptime, expected):
    assert color(uptime) == expected


def test_latest_picks_most_recent():
    records = [
        record("quasar", "down", "2026-12-06T10:00:00+00:00"),
        record("quasar", "up", "2026-12-06T11:00:00+00:00"),
    ]
    assert latest(records, "quasar")["status"] == "up"
    assert latest(records, "flux") is None


def test_latest_compares_instants_not_text():
    records = [
        record("quasar", "down", "2026-12-06T09:00:00-03:00"),  # 12:00 UTC
        record("quasar", "up", "2026-12-06T11:00:00+00:00"),  # 11:00 UTC
    ]
    assert latest(records, "quasar")["status"] == "down"


# --- HTML --------------------------------------------------------------------


def test_page_shows_target_summary_and_texts():
    records = [record("quasar", "up", "2026-12-06T11:00:00+00:00", elapsed=120)]
    html = render_page(CONFIG, records, NOW)
    assert "<h1>Status Osmio</h1>" in html
    assert "Demos públicas." in html
    assert "Todos os sistemas operacionais" in html
    assert "100.00 % uptime" in html
    assert "mediana 120 ms" in html
    assert html.count('<span class="bar ') == 90
    assert '<img src="logo.svg" alt="">' in html


def test_page_banner_when_target_is_down():
    records = [record("quasar", "down", "2026-12-06T11:00:00+00:00")]
    html = render_page(CONFIG, records, NOW)
    assert "1 sistema(s) fora do ar" in html
    assert "Fora do ar" in html


def test_page_without_data():
    html = render_page(Config(["osmio.tech"], CONFIG.targets), [], NOW)
    assert "Verificação incompleta" in html
    assert "sem dados" in html
    assert "Sem dados" in html
    assert "<img" not in html  # sem logo configurado


def test_page_escapes_text_from_config():
    evil = Config(
        ["osmio.tech"],
        [Target("<script>alert(1)</script>", "https://a.osmio.tech/")],
        PageInfo(title="<b>x</b>", logo='x" onerror="alert(1)'),
    )
    html = render_page(evil, [], NOW)
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert "<b>x</b>" not in html
    assert 'onerror="alert(1)"' not in html


# --- arquivos e linha de comando --------------------------------------------


def test_load_history_reads_all_months_and_skips_blank_lines(tmp_path):
    (tmp_path / "2026-11.jsonl").write_text(
        json.dumps(record("quasar", "up", "2026-11-30T10:00:00+00:00")) + "\n\n",
        encoding="utf-8",
    )
    (tmp_path / "2026-12.jsonl").write_text(
        json.dumps(record("quasar", "up", "2026-12-01T10:00:00+00:00")) + "\n",
        encoding="utf-8",
    )
    assert len(load_history(tmp_path)) == 2


def test_main_writes_index_html(tmp_path):
    config = tmp_path / "targets.toml"
    config.write_text(
        'allowed_domains = ["osmio.tech"]\n'
        '[page]\ntitle = "Minha página"\n'
        '[[targets]]\nname = "quasar"\nurl = "https://demoquasar.osmio.tech/"\n',
        encoding="utf-8",
    )
    history = tmp_path / "history"
    history.mkdir()
    output = tmp_path / "index.html"
    code = page.main(
        ["--config", str(config), "--history", str(history), "--output", str(output)]
    )
    assert code == 0
    assert "<h1>Minha página</h1>" in output.read_text(encoding="utf-8")


def test_python_dash_m_runs_main(monkeypatch):
    monkeypatch.setattr("sys.argv", ["page", "--help"])
    # Roda o módulo do zero, como faria "python -m uptime_monitor.page".
    monkeypatch.delitem(sys.modules, "uptime_monitor.page", raising=False)
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_module("uptime_monitor.page", run_name="__main__")
    assert exit_info.value.code == 0
