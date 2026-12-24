#!/usr/bin/env python3
"""Regression do passo "Tag generation" do reusable-release.

Executa o bloco `run:` real num clone temporario com remoto bare em disco. Pina:
  - rodar de novo no mesmo commit reaproveita a tag (antes: a data falhava com
    "tag already exists" e o semver publicava outra versao sem commit novo);
  - commit antigo, ja contido numa versao posterior, nao ganha versao nova;
  - o bump le o historico inteiro (antes: `echo | grep -q` com pipefail perdia o
    feat quando o historico nao cabia no pipe).
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "reusable-release.yml"
BASH = os.environ.get("BASH_BIN", "bash")

FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"{'ok  ' if ok else 'FAIL'} {name}{'' if ok else f' -- {detail}'}")
    if not ok:
        FAILURES.append(name)


def load_script() -> str:
    steps = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["release"]["steps"]
    return next(s for s in steps if s.get("name") == "Tag generation")["run"]


class Repo:
    """Clone de trabalho com um remoto bare, como o checkout do runner."""

    def __init__(self, tmp: str) -> None:
        self.tmp = Path(tmp)
        self.work = self.tmp / "work"
        subprocess.run(["git", "init", "-q", "--bare", str(self.tmp / "origin.git")], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.work)], check=True)
        self.git("config", "user.name", "teste")
        self.git("config", "user.email", "teste@example.com")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "tag.gpgsign", "false")
        self.git("remote", "add", "origin", str(self.tmp / "origin.git"))

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=self.work, check=True, capture_output=True, text=True
        ).stdout.strip()

    def commit(self, message: str) -> None:
        subprocess.run(
            ["git", "commit", "-q", "--allow-empty", "-F", "-"],
            cwd=self.work, check=True, input=message, text=True,
        )

    def release(self, versioning: str) -> tuple[int, dict[str, str], str]:
        output = self.tmp / "output"
        output.write_text("", encoding="utf-8")
        env = {**os.environ, "GITHUB_OUTPUT": str(output), "VERSIONING": versioning}
        run = subprocess.run(
            [BASH, "-e", "-c", load_script()], cwd=self.work, env=env, capture_output=True, text=True
        )
        lines = output.read_text(encoding="utf-8").splitlines()
        return run.returncode, dict(l.split("=", 1) for l in lines if "=" in l), run.stderr.strip()

    def remote_tags(self) -> list[str]:
        refs = self.git("ls-remote", "--tags", "origin").splitlines()
        return sorted(r.split("refs/tags/", 1)[1] for r in refs)


def scenario(fn) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        fn(Repo(tmp))


def date_rerun(r: Repo) -> None:
    r.commit("fix: primeiro")
    code, out, err = r.release("date")
    check("data: cria vYYYY.MM.DD-sha", code == 0 and bool(re.fullmatch(r"v\d{4}\.\d\d\.\d\d-[0-9a-f]{7,}", out.get("tag_name", ""))), err)
    code, again, err = r.release("date")
    check("data: segunda execucao nao falha", code == 0, err)
    check("data: segunda execucao reaproveita a tag", again.get("tag_name") == out.get("tag_name") and len(r.remote_tags()) == 1, str(r.remote_tags()))


def date_rerun_next_day(r: Repo) -> None:
    r.commit("fix: primeiro")
    old = f"v2020.01.01-{r.git('rev-parse', '--short', 'HEAD')}"
    r.git("tag", old)
    r.git("push", "-q", "origin", old)
    _, out, _ = r.release("date")
    check("data: refazer em outro dia nao cria segunda tag", out.get("tag_name") == old and r.remote_tags() == [old], str(r.remote_tags()))


def semver_rerun(r: Repo) -> None:
    r.commit("feat: primeiro")
    _, first, _ = r.release("semver")
    check("semver: primeiro feat vira v0.1.0", first.get("tag_name") == "v0.1.0", str(first))
    check("semver: created=true quando cria", first.get("created") == "true", str(first))
    code, again, err = r.release("semver")
    check("semver: refazer sem commit novo nao publica versao", code == 0 and r.remote_tags() == ["v0.1.0"], f"{r.remote_tags()} {err}")
    check("semver: created=false quando reaproveita", again.get("created") == "false" and again.get("tag_name") == "v0.1.0", str(again))
    r.commit("fix: segundo")
    _, nxt, _ = r.release("semver")
    check("semver: commit novo volta a subir a versao", nxt.get("tag_name") == "v0.1.1", str(nxt))


def semver_old_commit(r: Repo) -> None:
    r.commit("feat: primeiro")
    r.commit("fix: segundo")
    r.release("semver")
    r.git("checkout", "-q", "HEAD~1")
    _, out, _ = r.release("semver")
    check("semver: commit ja contido numa versao nao ganha outra", out.get("created") == "false" and r.remote_tags() == ["v0.1.0"], f"{out} {r.remote_tags()}")


def semver_long_history(r: Repo) -> None:
    r.commit("chore: antigo\n\n" + "linha de historico comprida o bastante\n" * 30000)
    r.commit("feat: novidade no topo")
    _, out, _ = r.release("semver")
    check("semver: feat conta mesmo com historico longo", out.get("tag_name") == "v0.1.0", str(out))


def semver_bumps(r: Repo) -> None:
    r.commit("feat: base")
    r.release("semver")
    r.commit("refactor(api)!: troca o contrato")
    _, out, _ = r.release("semver")
    check("semver: `!` vira major", out.get("tag_name") == "v1.0.0", str(out))
    r.commit("fix: corpo\n\nBREAKING CHANGE: remove campo")
    _, out, _ = r.release("semver")
    check("semver: BREAKING CHANGE no corpo vira major", out.get("tag_name") == "v2.0.0", str(out))


for fn in (date_rerun, date_rerun_next_day, semver_rerun, semver_old_commit, semver_long_history, semver_bumps):
    scenario(fn)

print(f"test-reusable-release: {len(FAILURES)} falha(s)")
raise SystemExit(1 if FAILURES else 0)
