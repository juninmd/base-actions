#!/usr/bin/env python3
"""Gera docs/inputs.md: todos os inputs, saidas e secrets de cada action e reusable.

    python .github/scripts/gen-inputs-doc.py           # regrava o arquivo
    python .github/scripts/gen-inputs-doc.py --check   # exit 1 se estiver desatualizado
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs" / "inputs.md"
HEADER = """# Inputs, saidas e secrets

Gerado por `python .github/scripts/gen-inputs-doc.py` a partir dos YAML. Nao edite a mao.
"""


def cell(value: object) -> str:
    return " ".join(str(value).split()).replace("|", "\\|")


def default(spec: dict) -> str:
    if spec.get("required"):
        return "**obrigatorio**"
    value = spec.get("default", "")
    value = str(value).lower() if isinstance(value, bool) else cell(value)
    return f"`{value}`" if value else "vazio"


def table(kind: str, items: dict | None) -> list[str]:
    if not items:
        return []
    specs = {name: spec or {} for name, spec in items.items()}
    if kind == "Input":
        rows = [f"| `{n}` | {default(s)} | {cell(s.get('description', ''))} |" for n, s in specs.items()]
        return ["", "| Input | Padrao | Descricao |", "|---|---|---|", *rows]
    if kind == "Secret":
        rows = [f"| `{n}` | {'sim' if s.get('required') else 'nao'} | {cell(s.get('description', ''))} |" for n, s in specs.items()]
        return ["", "| Secret | Obrigatorio | Descricao |", "|---|---|---|", *rows]
    return ["", "| Saida | Descricao |", "|---|---|", *(f"| `{n}` | {cell(s.get('description', ''))} |" for n, s in specs.items())]


def section(title: str, spec: dict) -> list[str]:
    body = [
        *table("Input", spec.get("inputs")),
        *table("Secret", spec.get("secrets")),
        *table("Saida", spec.get("outputs")),
    ]
    return ["", f"### `{title}`", *(body or ["", "Sem inputs."])]


def load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def render() -> str:
    lines = [HEADER.rstrip(), "", "## Composite actions", "", "Uso: `uses: juninmd/base-actions/<nome>@main`"]
    for path in sorted(ROOT.glob("*/action.yml")):
        lines += section(path.parent.name, load(path))
    lines += ["", "## Reusable workflows", "", "Uso: `uses: juninmd/base-actions/.github/workflows/<arquivo>@main`"]
    for path in sorted((ROOT / ".github" / "workflows").glob("reusable-*.yml")):
        # YAML 1.1 le a chave `on:` como o booleano True
        triggers = load(path)[True]
        lines += section(path.name, triggers["workflow_call"] or {})
    return "\n".join(lines) + "\n"


def main() -> int:
    text = render()
    if "--check" not in sys.argv[1:]:
        DOC.write_text(text, encoding="utf-8", newline="\n")
        return 0
    if DOC.exists() and DOC.read_text(encoding="utf-8") == text:
        print("inputs-doc: ok")
        return 0
    print("::error::docs/inputs.md desatualizado: rode `python .github/scripts/gen-inputs-doc.py`")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
