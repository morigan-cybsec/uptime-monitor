"""Leitura do targets.toml.

Só biblioteca padrão, de propósito: a página de status lê esta configuração no job
que tem permissão de escrita, e esse job não instala nenhuma dependência de terceiros.
"""

import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Target:
    name: str
    url: str


@dataclass(frozen=True)
class PageInfo:
    """Textos da página de status (seção [page] do targets.toml, opcional)."""

    title: str = "Status"
    description: str = ""
    repository: str = ""
    logo: str = ""  # caminho da imagem relativo à página (ex.: "logo.svg")


@dataclass(frozen=True)
class Config:
    allowed_domains: list[str]
    targets: list[Target]
    page: PageInfo = field(default_factory=PageInfo)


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

    page = data.get("page", {})
    return Config(
        allowed_domains=allowed,
        targets=targets,
        page=PageInfo(
            title=page.get("title", "Status"),
            description=page.get("description", ""),
            repository=page.get("repository", ""),
            logo=page.get("logo", ""),
        ),
    )
