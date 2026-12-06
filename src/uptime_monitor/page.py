"""Página de status estática (um index.html) a partir do histórico de checks.

Só biblioteca padrão: roda no job "save", o único com permissão de escrita,
sem instalar nenhuma dependência de terceiros.

Uso: python -m uptime_monitor.page --config targets.toml --history history
                                   --output index.html
"""

import argparse
import html
import json
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from statistics import median

from uptime_monitor.config import Config, load_config

DAYS = 90
MOBILE_DAYS = 30  # em tela estreita, mostra só os últimos 30 dias

STATUS_LABEL = {
    "up": "Operacional",
    "down": "Fora do ar",
    "blocked": "Bloqueado pela configuração",
    None: "Sem dados",
}


@dataclass(frozen=True)
class Day:
    day: date
    up: int
    total: int

    @property
    def uptime(self) -> float | None:
        """Fração de checks "up" no dia; None quando o dia não tem dado."""
        return None if self.total == 0 else self.up / self.total


def load_history(folder: Path) -> list[dict]:
    """Lê todos os history/AAAA-MM.jsonl, ignorando linhas vazias."""
    records = []
    for path in sorted(folder.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                records.append(json.loads(line))
    return records


def _day_of(record: dict) -> date:
    return datetime.fromisoformat(record["checked_at"]).astimezone(UTC).date()


def daily(
    records: Iterable[dict], name: str, today: date, days: int = DAYS
) -> list[Day]:
    """Um Day por dia da janela, do mais antigo ao de hoje.

    "blocked" fica fora da conta: é erro de configuração, não queda do serviço.
    """
    counts: dict[date, list[int]] = defaultdict(lambda: [0, 0])
    for record in records:
        if record.get("name") != name or record.get("status") not in ("up", "down"):
            continue
        day = counts[_day_of(record)]
        day[1] += 1
        if record["status"] == "up":
            day[0] += 1

    start = today - timedelta(days=days - 1)
    window = [start + timedelta(days=offset) for offset in range(days)]
    return [Day(day, *counts.get(day, (0, 0))) for day in window]


def color(uptime: float | None) -> str:
    """Classe CSS da barra do dia."""
    if uptime is None:
        return "nodata"
    if uptime == 1:
        return "ok"
    if uptime >= 0.90:
        return "partial"
    return "outage"


def latest(records: Iterable[dict], name: str) -> dict | None:
    """Registro mais recente do alvo (por checked_at)."""
    mine = [record for record in records if record.get("name") == name]
    # Compara como data, não como texto: "-03:00" e "+00:00" ordenam errado como texto.
    return max(
        mine,
        key=lambda record: datetime.fromisoformat(record["checked_at"]),
        default=None,
    )


def _percent(days: list[Day]) -> str:
    total = sum(day.total for day in days)
    if total == 0:
        return "sem dados"
    return f"{100 * sum(day.up for day in days) / total:.2f} % uptime"


def _banner(statuses: list[str | None]) -> tuple[str, str]:
    down = statuses.count("down")
    if down:
        return "outage", f"{down} sistema(s) fora do ar"
    if all(status == "up" for status in statuses):
        return "ok", "Todos os sistemas operacionais"
    return "nodata", "Verificação incompleta"


def _row(name: str, url: str, records: list[dict], today: date) -> str:
    days = daily(records, name, today)
    last = latest(records, name)
    status = last["status"] if last else None
    times = [
        r["elapsed_ms"]
        for r in records
        if r.get("name") == name and r.get("elapsed_ms")
    ]

    bars = []
    for day in days:
        uptime = day.uptime
        detail = (
            "sem dados"
            if uptime is None
            else f"{100 * uptime:.1f} % ({day.total} checks)"
        )
        bars.append(
            f'<span class="bar {color(uptime)}" '
            f'title="{day.day:%d/%m/%Y}: {html.escape(detail)}"></span>'
        )

    summary = [_percent(days)]
    if times:
        summary.append(f"mediana {median(times):.0f} ms")
    if last:
        checked = datetime.fromisoformat(last["checked_at"]).astimezone(UTC)
        summary.append(f"última verificação {checked:%d/%m %H:%M} UTC")

    return f"""
    <section class="target">
      <div class="head">
        <a href="{html.escape(url)}" rel="noopener">{html.escape(name)}</a>
        <span class="status {html.escape(status or "nodata")}">
          {STATUS_LABEL[status]}
        </span>
      </div>
      <div class="bars">{"".join(bars)}</div>
      <div class="axis">
        <span>
          <span class="wide">{DAYS} dias atrás</span>
          <span class="narrow">{MOBILE_DAYS} dias atrás</span>
        </span>
        <span class="summary">{html.escape(" · ".join(summary))}</span>
        <span>Hoje</span>
      </div>
    </section>"""


CSS = """
  :root {
    --bg: #181a1c; --card: #1f2224; --line: #2c3033; --text: #f2efe9;
    --muted: #8c9196; --red: #bc2a2c; --red-dark: #7e2223; --red-deep: #3a1111;
    --blue: #09a5be; --blue-light: #52bfd3; --blue-pale: #a0dbe5; --teal-deep: #092732;
  }
  body { margin: 0; background: var(--bg); color: var(--text);
         font-family: "Sora", system-ui, sans-serif; }
  main { max-width: 860px; margin: 0 auto; padding: 40px 16px; }
  header { display: flex; gap: 20px; align-items: center; margin-bottom: 28px;
           padding-bottom: 24px; border-bottom: 2px solid var(--red); }
  header img { width: 44px; height: auto; flex: none; }
  h1 { margin: 0; font-size: 1.5rem; font-weight: 600; letter-spacing: .01em; }
  .description { margin: 6px 0 0; color: var(--muted); line-height: 1.55;
                 font-weight: 300; }
  .banner { padding: 16px 20px; border-radius: 6px; font-weight: 600;
            margin-bottom: 24px; border-left: 4px solid; }
  .banner.ok { background: var(--teal-deep); color: var(--blue-pale);
               border-color: var(--blue); }
  .banner.outage { background: var(--red-deep); color: #f3c9c9;
                   border-color: var(--red); }
  .banner.nodata { background: var(--card); color: var(--muted);
                   border-color: var(--line); }
  .target { background: var(--card); border: 1px solid var(--line);
            padding: 18px 20px; border-bottom: none; }
  .target:first-of-type { border-radius: 6px 6px 0 0; }
  .target:last-of-type { border-bottom: 1px solid var(--line);
                         border-radius: 0 0 6px 6px; }
  .head { display: flex; justify-content: space-between; margin-bottom: 12px; }
  .head a { color: var(--text); font-weight: 600; text-decoration: none; }
  .head a:hover { color: var(--blue-light); }
  .status { font-weight: 400; }
  .status.up { color: var(--blue-light); } .status.down { color: var(--red); }
  .status.blocked, .status.nodata { color: var(--muted); }
  .bars { display: flex; gap: 2px; height: 34px; }
  .bar { flex: 1; border-radius: 2px; }
  .bar.ok { background: var(--blue); }
  .bar.partial { background: var(--red-dark); }
  .bar.outage { background: var(--red); }
  .bar.nodata { background: var(--line); }
  .axis { display: flex; justify-content: space-between; gap: 12px; margin-top: 8px;
          font-size: .78rem; color: var(--muted); font-weight: 300; }
  .summary { text-align: center; }
  .axis > span:first-child, .axis > span:last-child { white-space: nowrap; }
  .narrow { display: none; }
  .legend { display: flex; gap: 16px; flex-wrap: wrap; margin-top: 14px;
            font-size: .75rem; color: var(--muted); }
  .legend i { display: inline-block; width: 10px; height: 10px; border-radius: 2px;
              margin-right: 6px; vertical-align: -1px; }
  footer { margin-top: 28px; font-size: .78rem; color: var(--muted); line-height: 1.6;
           font-weight: 300; }
  footer a { color: var(--blue-light); }
  @media (max-width: 600px) {
    .bar:nth-child(-n+%(hidden)d) { display: none; }
    .wide { display: none; } .narrow { display: inline; }
  }
""" % {"hidden": DAYS - MOBILE_DAYS}

LEGEND = """
  <div class="legend">
    <span><i class="bar ok"></i>100 %</span>
    <span><i class="bar partial"></i>90–99 %</span>
    <span><i class="bar outage"></i>abaixo de 90 %</span>
    <span><i class="bar nodata"></i>sem verificação</span>
  </div>"""


def render_page(config: Config, records: list[dict], now: datetime) -> str:
    """Monta o HTML completo. Todo texto vindo de fora passa por html.escape."""
    today = now.astimezone(UTC).date()
    statuses = [
        (latest(records, target.name) or {}).get("status") for target in config.targets
    ]
    banner_class, banner_text = _banner(statuses)
    rows = "".join(_row(t.name, t.url, records, today) for t in config.targets)
    page = config.page
    logo = f'<img src="{html.escape(page.logo)}" alt="">' if page.logo else ""
    repository = (
        f' · <a href="{html.escape(page.repository)}" rel="noopener">código</a>'
        if page.repository
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(page.title)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet"
  href="https://fonts.googleapis.com/css2?family=Sora:wght@300;400;600&display=swap">
<style>{CSS}</style>
</head>
<body>
<main>
  <header>
    {logo}
    <div>
      <h1>{html.escape(page.title)}</h1>
      <p class="description">{html.escape(page.description)}</p>
    </div>
  </header>
  <div class="banner {banner_class}">{banner_text}</div>
  {rows}
  {LEGEND}
  <footer>
    Atualizado em {now.astimezone(UTC):%d/%m/%Y %H:%M} UTC. Verificação a cada ~15 min
    pelo GitHub Actions; o agendador pode atrasar ou pular execuções, e dias cinza
    não tiveram nenhuma verificação.{repository}
  </footer>
</main>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="uptime_monitor.page")
    parser.add_argument("--config", type=Path, default=Path("targets.toml"))
    parser.add_argument("--history", type=Path, default=Path("history"))
    parser.add_argument("--output", type=Path, default=Path("index.html"))
    args = parser.parse_args(argv)

    config = load_config(args.config)
    records = load_history(args.history)
    args.output.write_text(
        render_page(config, records, datetime.now(UTC)), encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
