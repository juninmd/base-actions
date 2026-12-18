#!/usr/bin/env python3
"""Regression dos passos shell do validate-pr.

Gate de segredos: executa o bloco `run:` real de "Check for committed secrets
(Basic)" num repo git temporario. Pina:
  - .env, .pem e .key na raiz e em subpastas continuam reprovando;
  - fixtures de teste (tests/, fixtures/ na raiz ou aninhados) passam.

Audit Python: executa o bloco real de "Audit Python dependencies" com uv/pip
falsos no PATH. Pina que o caminho uv.lock exporta o lock e audita o
requirements (nao `uvx pip-audit --local`, que auditava o proprio pip-audit) e
que falha de infraestrutura com audit-blocking=true reprova o job.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
ACTION = ROOT / "validate-pr" / "action.yml"
STEP_NAME = "Check for committed secrets (Basic)"
AUDIT_STEP_NAME = "Audit Python dependencies"
PLACEHOLDER = "placeholder-not-a-secret\n"
# Windows: `bash` no PATH costuma ser o WSL; BASH_BIN aponta para o Git Bash local
BASH = os.environ.get("BASH_BIN", "bash")


def load_script(name: str = STEP_NAME) -> str:
    steps = yaml.safe_load(ACTION.read_text(encoding="utf-8"))["runs"]["steps"]
    step = next(s for s in steps if s.get("name") == name)
    return step["run"]


def run_gate(script: str, files: list[str]) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        for rel in files:
            target = repo / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(PLACEHOLDER, encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
        result = subprocess.run(
            [BASH, "-e", "-c", script], cwd=repo, capture_output=True, text=True
        )
        # exit 127/126 = bash ausente: nao pode passar como "reprovou"
        if result.returncode in (126, 127) or "WSL" in result.stderr:
            raise SystemExit(f"bash indisponivel ({BASH}): {result.stderr.strip()}")
        return result.returncode


CASES = [
    # (descricao, arquivos, exit esperado)
    ("env na raiz reprova", [".env"], 1),
    ("pem em subpasta reprova", ["config/prod.pem"], 1),
    ("key em subpasta reprova", ["certs/server.key"], 1),
    ("fixture .key em tests/ na raiz passa", ["tests/servers/ca.key"], 0),
    ("fixture .key em fixtures/ na raiz passa", ["fixtures/x.key"], 0),
    ("fixture aninhada em tests/ passa", ["pkg/tests/unit/a.key"], 0),
    ("repo limpo passa", ["src/index.ts"], 0),
]


def write_exe(path: Path, body: str) -> None:
    path.write_text("#!/bin/sh\nset -eu\n" + body + "\n", encoding="utf-8")
    path.chmod(0o755)


def run_python_audit(script: str, with_lock: bool, blocking: bool,
                     uv_export_fail: bool = False, vuln: bool = False) -> tuple[int, str, str]:
    """Roda o passo de audit com fakes no PATH; devolve (exit, stdout, log de chamadas)."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        project = root / "project"
        project.mkdir()
        if with_lock:
            (project / "uv.lock").write_text("version = 1\n", encoding="utf-8")
        runner_temp = root / "runner-temp"
        runner_temp.mkdir()
        fakebin = root / "bin"
        fakebin.mkdir()
        log = root / "calls.log"
        log.write_text("", encoding="utf-8")
        write_exe(fakebin / "uv", f"""
printf 'uv %s\\n' "$*" >> "$AUDIT_PROBE_LOG"
[ "${{AUDIT_UV_EXPORT_FAIL:-0}}" = "0" ] || exit 1
if [ "$1" = "export" ]; then
  out=""
  while [ $# -gt 0 ]; do
    if [ "$1" = "-o" ]; then out="$2"; shift; fi
    shift
  done
  printf 'requests==2.19.0\\n' > "$out"
fi
""")
        write_exe(fakebin / "uvx", f"""
printf 'uvx %s\\n' "$*" >> "$AUDIT_PROBE_LOG"
exit "${{AUDIT_VULN_EXIT:-0}}"
""")
        write_exe(fakebin / "pip", f"""
printf 'pip %s\\n' "$*" >> "$AUDIT_PROBE_LOG"
""")
        write_exe(fakebin / "pip-audit", f"""
printf 'pip-audit %s\\n' "$*" >> "$AUDIT_PROBE_LOG"
exit "${{AUDIT_VULN_EXIT:-0}}"
""")
        env = {
            "PATH": f"{fakebin}:/usr/bin:/bin",
            "RUNNER_TEMP": str(runner_temp),
            "AUDIT_LEVEL": "high",
            "AUDIT_BLOCKING": "true" if blocking else "false",
            "AUDIT_PROBE_LOG": str(log),
            "AUDIT_UV_EXPORT_FAIL": "1" if uv_export_fail else "0",
            "AUDIT_VULN_EXIT": "1" if vuln else "0",
        }
        result = subprocess.run([BASH, "-c", script], cwd=project, env=env,
                                capture_output=True, text=True)
        calls = log.read_text(encoding="utf-8")
        req_left = (runner_temp / "pip-audit-requirements.txt").exists()
        if req_left:
            calls += "LEFTOVER_REQUIREMENTS\n"
        return result.returncode, result.stdout + result.stderr, calls


def check_python_audit(failures: int) -> int:
    script = load_script(AUDIT_STEP_NAME)

    def record(desc: str, cond: bool, detail: str = "") -> None:
        nonlocal failures
        failures += 0 if cond else 1
        print(f"{'ok  ' if cond else 'FAIL'} {desc}{(' — ' + detail) if detail and not cond else ''}")

    code, out, calls = run_python_audit(script, with_lock=True, blocking=False, vuln=True)
    record("uv.lock: audita requirements exportado e nao --local",
           code == 0 and "uv export" in calls and "uvx pip-audit -r " in calls
           and "--local" not in calls and "--progress-spinner off" in calls
           and "Vulnerabilidades encontradas" in out and "LEFTOVER" not in calls,
           f"code={code} calls={calls!r} out={out!r}")

    code, _, _ = run_python_audit(script, with_lock=True, blocking=True, vuln=True)
    record("uv.lock: vulnerabilidade com audit-blocking=true reprova", code == 1, f"code={code}")

    code, out, calls = run_python_audit(script, with_lock=True, blocking=False, uv_export_fail=True)
    record("uv.lock: falha no uv export nao finge auditoria limpa",
           code == 0 and "Audit Python nao executou" in out and "uvx" not in calls,
           f"code={code} calls={calls!r} out={out!r}")

    code, out, _ = run_python_audit(script, with_lock=True, blocking=True, uv_export_fail=True)
    record("uv.lock: falha de preparo com audit-blocking=true reprova",
           code == 1 and "audit-blocking=true e o audit Python nao rodou" in out,
           f"code={code} out={out!r}")

    code, out, calls = run_python_audit(script, with_lock=False, blocking=False, vuln=True)
    record("pip: instala pip-audit e audita ambiente local",
           code == 0 and "pip install --quiet pip-audit" in calls
           and "pip-audit --local" in calls and "--local" in calls,
           f"code={code} calls={calls!r} out={out!r}")

    code, _, _ = run_python_audit(script, with_lock=False, blocking=True, vuln=True)
    record("pip: vulnerabilidade com audit-blocking=true reprova", code == 1, f"code={code}")
    return failures


def main() -> int:
    script = load_script()
    failures = 0
    for desc, files, expected in CASES:
        got = run_gate(script, files)
        ok = got == expected
        failures += 0 if ok else 1
        print(f"{'ok  ' if ok else 'FAIL'} {desc} (exit {got}, esperado {expected})")
    failures = check_python_audit(failures)
    if failures:
        print(f"{failures} caso(s) falharam", file=sys.stderr)
        return 1
    print(f"{len(CASES)} casos ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
