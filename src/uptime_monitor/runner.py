"""Roda o check em todos os alvos de um arquivo de configuração.

Uso: python -m uptime_monitor --config targets.toml [--output results.jsonl]
                              [--summary arquivo.md] [--origin github-actions]

Saída: uma linha JSON por alvo (JSON Lines), no terminal e, se pedido, num arquivo.
Código de saída: 0 se todos estão "up"; 1 se algum está "down" ou "blocked".
No Actions, código 1 deixa o run vermelho e o GitHub avisa por e-mail.
"""

import argparse
import json
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import httpx2 as httpx

from uptime_monitor.check import Resolver, check, make_client, resolve

# Devolve o "agora". Nos testes entra um relógio fixo.
Clock = Callable[[], datetime]


@dataclass(frozen=True)
class Target:
    name: str
    url: str


@dataclass(frozen=True)
class Config:
    allowed_domains: list[str]
    targets: list[Target]


def load_config(path: Path) -> Config:
    """Lê o TOML de alvos. Falha cedo, com mensagem clara, se faltar algo."""
    with path.open("rb") as file:
        data = tomllib.load(file)

    allowed = data.get("allowed_domains")
    if not isinstance(allowed, list) or not allowed:
        raise ValueError("allowed_domains precisa ser uma lista não vazia")

    targets = []
    for item in data.get("targets", []):
        name, url = item.get("name"), item.get("url")
        if not name or not url:
            raise ValueError(f"alvo sem name ou url: {item}")
        targets.append(Target(name=name, url=url))
    if not targets:
        raise ValueError("nenhum alvo em [[targets]]")

    names = [target.name for target in targets]
    if len(names) != len(set(names)):
        raise ValueError("nomes de alvo repetidos")

    return Config(allowed_domains=allowed, targets=targets)


def run_all(
    config: Config,
    client: httpx.Client,
    resolver: Resolver = resolve,
    now: Clock = lambda: datetime.now(UTC),
    origin: str = "local",
) -> list[dict]:
    """Checa cada alvo e devolve um registro por alvo, com o horário em UTC.

    origin diz de onde a medição saiu: o tempo de resposta depende do caminho de
    rede, então o painel só compara medições da mesma origem.
    """
    records = []
    for target in config.targets:
        checked_at = now().isoformat(timespec="seconds")
        result = check(target.url, config.allowed_domains, client, resolver)
        records.append(
            {
                "checked_at": checked_at,
                "origin": origin,
                "name": target.name,
                "url": target.url,
                "final_url": result.url,
                "status": result.status,
                "http_status": result.http_status,
                "elapsed_ms": result.elapsed_ms,
                "reason": result.reason,
            }
        )
    return records


def to_markdown(records: list[dict]) -> str:
    """Tabela para o resumo do run no Actions (GITHUB_STEP_SUMMARY)."""
    lines = [
        "| Alvo | Status | HTTP | Tempo (ms) | Motivo |",
        "|---|---|---|---|---|",
    ]
    for record in records:
        lines.append(
            f"| {record['name']} | {record['status']} | {record['http_status'] or '-'}"
            f" | {record['elapsed_ms'] if record['elapsed_ms'] is not None else '-'}"
            f" | {record['reason'] or '-'} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="uptime_monitor")
    parser.add_argument("--config", type=Path, default=Path("targets.toml"))
    parser.add_argument("--output", type=Path, help="grava os resultados (JSON Lines)")
    parser.add_argument("--summary", type=Path, help="acrescenta tabela Markdown")
    parser.add_argument("--origin", default="local", help="de onde a medição sai")
    args = parser.parse_args(argv)

    config = load_config(args.config)
    with make_client() as client:
        records = run_all(config, client, resolve, origin=args.origin)

    lines = [json.dumps(record, ensure_ascii=False) for record in records]
    print("\n".join(lines))
    if args.output:
        args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if args.summary:
        with args.summary.open("a", encoding="utf-8") as file:
            file.write(to_markdown(records))

    return 0 if all(record["status"] == "up" for record in records) else 1
