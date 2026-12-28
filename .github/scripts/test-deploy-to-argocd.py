#!/usr/bin/env python3
"""Regression do passo "Sync ArgoCD app" do deploy-to-argocd.

Executa o bloco `run:` real com um `curl` falso no PATH, que devolve as respostas da
API na ordem de cada cenario. Pina (issue 42):
  - Synced + Healthy da versao anterior nao encerra a espera;
  - estado antigo devolvido logo depois do sync (Succeeded ou Failed) nao conta;
  - token sem leitura falha na hora, com o codigo HTTP, em vez de esgotar o prazo.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
ACTION = ROOT / "deploy-to-argocd" / "action.yml"
BASH = os.environ.get("BASH_BIN", "bash")

FAILURES: list[str] = []

# Consome a proxima resposta da fila: "POST" para o sync, "GET" para a leitura da app.
# Fila vazia repete a ultima, como um servidor parado naquele estado.
FAKE_CURL = """#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
method = "POST" if "POST" in args else "GET"
path = os.path.join(os.environ["FAKE_DIR"], method + ".json")
queue = json.load(open(path))
code, body = queue[0]
if len(queue) > 1:
    json.dump(queue[1:], open(path, "w"))
with open(os.path.join(os.environ["FAKE_DIR"], "calls"), "a") as log:
    log.write(method + "\\n")
text = body if isinstance(body, str) else json.dumps(body)
if "-o" in args:
    # como o curl de verdade: sem conexao, o arquivo de saida nao e tocado
    code and open(args[args.index("-o") + 1], "w").write(text)
    print(code, end="")
else:
    print(text)
sys.exit(0 if code else 7)
"""


def app(sync="Synced", health="Healthy", op=None, requested=False, reconciled="10:00:00") -> dict:
    """App como a API devolve. op = (inicio, fim, fase)."""
    status: dict = {"sync": {"status": sync}, "health": {"status": health}, "reconciledAt": f"2026-01-01T{reconciled}Z"}
    if op:
        start, end, phase = op
        status["operationState"] = {"startedAt": f"2026-01-01T{start}Z", "phase": phase}
        if end:
            status["operationState"]["finishedAt"] = f"2026-01-01T{end}Z"
    out: dict = {"status": status}
    if requested:
        out["operation"] = {"sync": {}}
    return out


OLD = ("09:00:00", "09:00:05", "Succeeded")
BEFORE = app(op=OLD)
REQUESTED = app(requested=True)  # o ArgoCD zera operationState ao aceitar o sync
RUNNING = app("OutOfSync", "Healthy", ("10:00:01", None, "Running"), requested=True)
NOT_RECONCILED = app(op=("10:00:01", "10:00:06", "Succeeded"), reconciled="10:00:02")
ROLLING = app(health="Progressing", op=("10:00:01", "10:00:06", "Succeeded"), reconciled="10:00:07")
DONE = app(op=("10:00:01", "10:00:06", "Succeeded"), reconciled="10:00:30")


def run(gets, posts=((200, "{}"),), wait="5", **env) -> tuple[int, str, list[str]]:
    script = yaml.safe_load(ACTION.read_text(encoding="utf-8"))["runs"]["steps"][0]["run"]
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / "GET.json").write_text(json.dumps([[c, b] for c, b in gets]))
        (base / "POST.json").write_text(json.dumps([[c, b] for c, b in posts]))
        for name, text in {"curl": FAKE_CURL, "sleep": "#!/bin/sh\nexit 0\n"}.items():
            (base / name).write_text(text)
            (base / name).chmod(0o755)
        result = subprocess.run(
            [BASH, "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", script],
            env={
                **os.environ, "PATH": f"{tmp}:{os.environ['PATH']}", "FAKE_DIR": tmp,
                "ARGOCD_SERVER": "argocd.example", "ARGOCD_TOKEN_INPUT": "token-de-teste", "REQUIRE_TOKEN": "false",
                "APP_NAME": "loja", "IMAGE_TAG": "v2", "REVISION": "HEAD", "FORCE": "false", "PRUNE": "false",
                "WAIT_TIMEOUT": wait, "FAIL_ON_ERROR": "true", **env,
            },
            capture_output=True, text=True, timeout=30,
        )
        calls = (base / "calls").read_text().split() if (base / "calls").exists() else []
        return result.returncode, result.stdout + result.stderr, calls


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"{'ok  ' if ok else 'FAIL'} {name}{'' if ok else f' -- {detail}'}")
    if not ok:
        FAILURES.append(name)


def ok200(*apps):
    return [(200, a) for a in apps]


def main() -> int:
    code, out, calls = run(ok200(BEFORE, REQUESTED, RUNNING, NOT_RECONCILED, ROLLING, DONE))
    check("espera o deploy novo passar por todas as fases", code == 0 and calls.count("GET") == 6, f"{code} {calls} {out}")

    code, out, calls = run(ok200(BEFORE, BEFORE, REQUESTED, DONE))
    check("estado antigo devolvido depois do sync nao encerra", code == 0 and calls.count("GET") == 4, f"{code} {calls} {out}")

    failed = app(op=("09:00:00", "09:00:05", "Failed"))
    code, out, _ = run(ok200(failed, failed, DONE))
    check("falha antiga nao reprova o deploy novo", code == 0, out)

    code, out, _ = run(ok200(BEFORE, app(op=("10:00:01", "10:00:03", "Failed"))))
    check("falha nova reprova", code == 1 and "terminou em Failed" in out, out)

    code, out, calls = run(ok200(app(), REQUESTED, DONE))
    check("primeira operacao da app", code == 0, out)

    code, out, calls = run([(200, BEFORE), (403, "{}")])
    check("403 na leitura falha na hora com o codigo", code == 1 and "HTTP 403" in out and calls.count("GET") == 2, f"{calls} {out}")
    code, out, _ = run([(403, "{}")], FAIL_ON_ERROR="false")
    check("fail-on-error=false segue mesmo com 403", code == 0 and "seguindo mesmo com falha" in out, out)

    code, out, _ = run([(200, BEFORE), (502, "<html>"), (0, ""), (200, DONE)])
    check("502 e queda de conexao sao tentados de novo", code == 0 and "HTTP 502" in out, out)
    code, out, _ = run([(200, BEFORE), (200, "nao e json"), (200, DONE)])
    check("corpo ilegivel nao derruba a espera", code == 0, out)

    code, out, _ = run(ok200(BEFORE), wait="1")
    check("sync que nunca comeca estoura o prazo", code == 1 and "operation=Pending" in out, out)

    code, out, calls = run(ok200(BEFORE), wait="0")
    check("wait-timeout=0 so dispara, sem ler a app", code == 0 and calls == ["POST"], f"{code} {calls} {out}")
    code, out, calls = run(ok200(BEFORE), posts=[(400, "outra operacao")])
    check("sync recusado reprova", code == 1 and "HTTP 400" in out, out)
    code, out, _ = run(ok200(BEFORE), posts=[(0, "")])
    check("sync sem resposta nao mostra a app como erro", code == 1 and "operationState" not in out, out)
    code, out, calls = run([(502, "<html>"), (200, BEFORE), (200, BEFORE), (200, DONE)])
    check("leitura inicial instavel e repetida, sem aceitar o estado antigo", code == 0 and calls.count("GET") == 4, f"{calls} {out}")
    code, out, calls = run(ok200(BEFORE), ARGOCD_TOKEN_INPUT="")
    check("sem token pula sem chamar a API", code == 0 and calls == [], out)
    check("token nunca aparece no log", all("token-de-teste" not in run(ok200(a, DONE))[1] for a in (BEFORE, REQUESTED)))

    print(f"\n{len(FAILURES)} falha(s)" if FAILURES else "\ntudo ok")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
