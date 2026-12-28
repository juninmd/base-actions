#!/usr/bin/env python3
"""Regression do reusable-commit-lint (issue 33). Precisa de node, npm e acesso ao npm.

Executa os blocos `run:` reais em repositorios temporarios. Pina:
  - repositorio sem configuracao e validado pelo config-conventional (antes: falhava
    sempre, com "Please add rules");
  - configuracao propria do repositorio continua valendo;
  - push do primeiro commit nao quebra por faltar HEAD~1.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "reusable-commit-lint.yml"
BASH = os.environ.get("BASH_BIN", "bash")

FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"{'ok  ' if ok else 'FAIL'} {name}{'' if ok else f' -- {detail}'}")
    if not ok:
        FAILURES.append(name)


def step(name: str) -> dict:
    steps = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["commit-lint"]["steps"]
    return next(s for s in steps if s.get("name") == name)


def run(name: str, cwd: Path, env: dict[str, str]) -> tuple[int, str]:
    # Valores fixos do `env:` do passo; os que vem de ${{ }} chegam pelo cenario
    fixed = {k: str(v) for k, v in step(name).get("env", {}).items() if "${{" not in str(v)}
    result = subprocess.run(
        [BASH, "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", step(name)["run"]],
        cwd=cwd, env={**os.environ, **fixed, **env}, capture_output=True, text=True, timeout=300,
    )
    return result.returncode, result.stdout + result.stderr


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        temp = {"RUNNER_TEMP": str(base / "runner")}
        (base / "runner").mkdir()
        code, out = run("Install commitlint", base, temp)
        check("instala o commitlint", code == 0, out)

        def lint(repo: str, messages: list[str], event: str = "pull_request", files: dict[str, str] | None = None):
            work = base / repo
            work.mkdir()

            def git(*args: str) -> str:
                return subprocess.run(["git", *args], cwd=work, check=True, capture_output=True, text=True).stdout.strip()

            git("init", "-q", "-b", "main")
            for key, value in {"user.name": "teste", "user.email": "teste@example.com", "commit.gpgsign": "false"}.items():
                git("config", key, value)
            for name, text in (files or {}).items():
                (work / name).write_text(text)
            git("add", "-A")
            shas = []
            for message in messages:
                git("commit", "-q", "--allow-empty", "-m", message)
                shas.append(git("rev-parse", "HEAD"))
            env = {**temp, "EVENT": event, "PR_BASE": "", "PR_HEAD": ""}
            if event == "pull_request":
                env.update(PR_BASE=shas[0], PR_HEAD=shas[-1])
            code, out = run("Run commitlint", work, env)
            check(f"{repo}: nada escrito no checkout", git("status", "--porcelain") == "")
            return code, out

        code, out = lint("sem-config", ["chore: base", "feat: novidade", "fix(api): corrige"])
        check("sem configuracao: commits validos passam", code == 0, out)
        code, out = lint("sem-config-ruim", ["chore: base", "arrumei umas coisas", "fix: outro"])
        check("sem configuracao: commit fora do padrao reprova, mesmo no meio do PR", code != 0 and "type may not be empty" in out, out)

        extends = {"commitlint.config.js": 'module.exports = { extends: ["@commitlint/config-conventional"] };\n'}
        code, out = lint("config-propria", ["chore: base", "feat: novidade"], files=extends)
        check("configuracao que estende o config-conventional e resolvida", code == 0, out)
        only = {"package.json": '{"commitlint": {"rules": {"type-enum": [2, "always", ["obra"]]}}}\n'}
        code, out = lint("config-regra", ["obra: base", "feat: novidade"], files=only)
        check("regra propria do repositorio vale mais que o padrao", code != 0 and "[obra]" in out, out)

        code, out = lint("push", ["chore: base", "ruim", "feat: ultimo"], event="push")
        check("push: valida so o ultimo commit", code == 0, out)
        code, out = lint("push-primeiro", ["feat: primeiro commit"], event="push")
        check("push: primeiro commit do repositorio", code == 0, out)

    print(f"\n{len(FAILURES)} falha(s)" if FAILURES else "\ntudo ok")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
