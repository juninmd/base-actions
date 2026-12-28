<div align="center">

<img src=".github/assets/readme-header.svg" alt="Banner do base-actions: guardrails de CI/CD para a frota juninmd" width="860" />

# Base Actions

**Workflows reutilizáveis e composite actions para padronizar CI/CD, segurança e automação nos repositórios juninmd.**<br/>
15 reusable workflows, 9 composite actions públicas e 1 action interna; scanners com versão e SHA-256 fixados, defesa em camadas e regressões que executam as próprias actions.

[![CI](https://img.shields.io/github/actions/workflow/status/juninmd/base-actions/ci.yml?branch=main&style=for-the-badge&label=CI)](https://github.com/juninmd/base-actions/actions/workflows/ci.yml)
[![Comments Scan](https://img.shields.io/github/actions/workflow/status/juninmd/base-actions/comments-scan.yml?branch=main&style=for-the-badge&label=comments%20scan)](https://github.com/juninmd/base-actions/actions/workflows/comments-scan.yml)
[![Security Scan](https://img.shields.io/github/actions/workflow/status/juninmd/base-actions/security-scan.yml?branch=main&style=for-the-badge&label=security%20scan)](https://github.com/juninmd/base-actions/actions/workflows/security-scan.yml)
[![SAST](https://img.shields.io/github/actions/workflow/status/juninmd/base-actions/sast.yml?branch=main&style=for-the-badge&label=SAST)](https://github.com/juninmd/base-actions/actions/workflows/sast.yml)
[![Gitleaks contract](https://img.shields.io/github/actions/workflow/status/juninmd/base-actions/test-gitleaks-config.yml?branch=main&style=for-the-badge&label=gitleaks%20contract)](https://github.com/juninmd/base-actions/actions/workflows/test-gitleaks-config.yml)
[![License](https://img.shields.io/github/license/juninmd/base-actions?style=for-the-badge)](#licença)

</div>

> **Um lugar central para os guardrails de CI/CD da frota.** Chame um workflow com
> `uses: juninmd/base-actions/.github/workflows/<arquivo>@main` ou uma composite action com
> `uses: juninmd/base-actions/<action>@main`, declare as permissões mínimas do chamador e
> receba validação, build, deploy, release e varredura de segredos com comportamento
> padronizado e testado neste repositório.

## Por que base-actions

O escopo é deliberadamente focado: **centralizar os guardrails que todos os repositórios
juninmd precisam**, sem obrigar cada projeto a copiar YAML, versões de scanner ou lógica de
segurança.

- 🛡️ **Segredos em todas as superfícies.** Gitleaks e TruffleHog no histórico git, em
  issues/PRs/comentários/reviews e no filesystem atual com Trivy, Semgrep e zizmor.
- 🔒 **Cadeia de suprimentos verificada.** Actions de terceiros fixadas por SHA de 40
  caracteres; scanners baixados do release oficial e conferidos contra SHA-256 fixado no
  repositório (`scripts/install-tool.sh`), inclusive quando restaurados do cache.
- 🧱 **Permissões mínimas e previsíveis.** Reusable workflows só pedem o que usam; testes
  reproduzem um caller com token restrito para pegar `startup_failure` antes do merge.
- 🧪 **As actions são testadas de verdade.** O CI executa `./validate-pr`, `./security-scan`,
  `./sast` e `./comments-scan` contra fixtures verdes, vermelhas e segredos plantados.
- 🔁 **Um contrato estável para a frota.** Nomes de workflows, actions, jobs, inputs, outputs,
  secrets e defaults são preservados; correções internas entram sem quebrar chamadores.

## Início rápido

Não há instalação no repositório consumidor. Adicione os workflows abaixo em
`.github/workflows/` e use sempre a referência `@main` enquanto não houver tag publicada
(veja [Versionamento](#versionamento)).

```yaml
# .github/workflows/validate.yml
name: Validate

on: [pull_request]

permissions:
  contents: read

jobs:
  validate:
    permissions:
      contents: read
    uses: juninmd/base-actions/.github/workflows/reusable-validate.yml@main
```

```yaml
# .github/workflows/security-scan.yml
name: Security Scan

on:
  push:
    branches: [main]
  pull_request:
  schedule:
    - cron: '0 6 * * 1'

permissions:
  contents: read

jobs:
  scan:
    permissions:
      contents: read
    uses: juninmd/base-actions/.github/workflows/reusable-security-scan.yml@main
```

Para o restante dos workflows e das composite actions, use o catálogo abaixo. O exemplo de
cada item já inclui as permissões necessárias no chamador.

## Visão geral

```mermaid
flowchart LR
  PR[push / pull_request] --> V[reusable-validate.yml]
  PR --> S[reusable-security-scan.yml]
  PR --> T[reusable-sast.yml]
  COM[issues / PRs / comentários / reviews] --> CS[reusable-comments-scan.yml]

  V --> VP[validate-pr/action.yml]
  S --> SS[security-scan/action.yml]
  T --> SA[sast/action.yml]
  CS --> CA[comments-scan/action.yml]

  VP --> IT[scripts/install-tool.sh]
  SS --> IT
  SA --> IT
  CA --> IT
  IT --> SC[Gitleaks · TruffleHog · Trivy · Semgrep · zizmor]
```

- **Reusable workflows** orquestram checkout, permissões, concorrência e timeouts.
- **Composite actions** concentram a lógica reutilizável e podem ser chamadas diretamente.
- **`scripts/install-tool.sh`** é o único instalador dos scanners: valida versão, arquitetura,
  SHA-256 do tarball e do binário restaurado do cache antes de publicá-lo no `PATH`.
- **`lint-actions.py`** valida schema, injeção de `${{ }}` em `run:`, shellcheck, pins por SHA
  e consistência de versões entre actions e reusables.
- **`gitleaks.toml` + `testdata/`** formam o ruleset central e seu contrato executável.

## Versionamento

O repositório **ainda não tem tags publicadas**; por isso todos os exemplos usam `@main`.
Quando o primeiro release `v1.0.0` for publicado, o workflow `update-major-tag.yml` mantém a
tag móvel `vMAJOR` (`v1`, `v2`, ...) apontando para o último `vMAJOR.MINOR.PATCH`. A partir
daí os consumidores podem migrar de `@main` para `@v1` quando quiserem reduzir a exposição a
commits novos.

Toda action de terceiro usada neste repositório é fixada por SHA de commit com a versão no
comentário; o Dependabot atualiza SHA e comentário.

## Workflows reutilizáveis

### Catálogo

| Workflow | Para que serve | Permissões mínimas do chamador | Secrets |
|---|---|---|---|
| [`reusable-validate.yml`](#reusable-validateyml--validação-de-pr) | Validação de PR agnóstica: segredos, Node (npm/pnpm/yarn/bun), Python (uv/pip), Go, Rust, Helm e auditoria de dependências | `contents: read` | — |
| [`reusable-security-scan.yml`](#reusable-security-scanyml--varredura-de-segredos-no-histórico) | Gitleaks + TruffleHog no histórico git completo | `contents: read` | — |
| [`reusable-sast.yml`](#reusable-sastyml--sast-do-filesystem) | TruffleHog + Trivy + Semgrep + zizmor no filesystem atual | `contents: read` | — |
| [`reusable-comments-scan.yml`](#reusable-comments-scanyml--segredos-em-issues-prs-e-comentários) | Segredos em issues, PRs, comentários, reviews e releases | `contents: read`, `issues: read`, `pull-requests: read` | — |
| [`reusable-docker-build.yml`](#reusable-docker-buildyml--docker-build--push) | Build/push multi-arch para GHCR com cache, SBOM/proveniência e pin opcional em charts | `contents: read`, `packages: write` | `GH_TOKEN` (opcional), `CHARTS_TOKEN` (opcional), `BUILD_SECRETS` (opcional) |
| [`reusable-deploy.yml`](#reusable-deployyml--deploy-no-argocd) | Sync de aplicação no ArgoCD via API | `contents: read` | `ARGOCD_AUTH_TOKEN` (opcional) |
| [`reusable-node-ci.yml`](#reusable-node-ciyml--node-ci) | CI Node/pnpm: typecheck, build e lint | `contents: read` | — |
| [`reusable-commit-lint.yml`](#reusable-commit-lintyml--commit-lint) | Conventional Commits em PRs e pushes | `contents: read` | — |
| [`reusable-release.yml`](#reusable-releaseyml--release--tagging) | Tag e GitHub Release (data ou semver) | `contents: write` (ou `GH_TOKEN` com escrita) | `GH_TOKEN` (opcional) |
| [`reusable-release-drafter.yml`](#reusable-release-drafteryml--release-drafter--autolabeler) | Draft de release notes e autolabeler por Conventional Commits | `contents: write`, `pull-requests: write`, `issues: write` | — |
| [`reusable-pages.yml`](#reusable-pagesyml--deploy-no-github-pages) | Deploy padronizado no GitHub Pages | `contents: read`, `pages: write`, `id-token: write` | — |
| [`reusable-codeql.yml`](#reusable-codeqlyml--codeql) | Análise CodeQL | `contents: read`, `security-events: write` | — |
| [`reusable-stale.yml`](#reusable-staleyml--stale-de-issues-e-prs) | Marca e fecha issues/PRs inativos | `issues: write`, `pull-requests: write` | — |
| [`reusable-pr-labeler.yml`](#reusable-pr-labeleryml--labeler-de-prs) | Rotula PRs por caminho de arquivo | `contents: read`, `pull-requests: write` | — |
| [`reusable-dependabot-auto-merge.yml`](#reusable-dependabot-auto-mergeyml--auto-merge-do-dependabot) | Aprova e habilita auto-merge squash para Dependabot | `contents: write`, `pull-requests: write` | — |

### `reusable-validate.yml` — Validação de PR

Detecta a stack pelo repositório: Node com npm, pnpm, yarn ou bun (pelo lockfile), Python com
`uv.lock`/`pyproject.toml`/`requirements.txt`, audit de Go (`govulncheck`), Rust
(`cargo-audit`), lint de charts Helm e verificação de arquivos secretos versionados. O cache de
dependências é automático (npm via `setup-node`, pnpm via store, `cargo-audit` via cache do
binário quando há Rust).

```yaml
name: Validate

on: [pull_request]

permissions:
  contents: read

jobs:
  check:
    permissions:
      contents: read
    uses: juninmd/base-actions/.github/workflows/reusable-validate.yml@main
    with:
      node-version: '22'
      test-script: 'test'
      lint-blocking: false
      strict-install: false
      audit: true
      audit-level: 'high'
      audit-blocking: false
      install-ffmpeg: false
      persist-credentials: false
```

| Input | Tipo | Obrigatório | Default | Descrição |
|---|---|---|---|---|
| `node-version` | string | não | `'22'` | Versão do Node.js repassada ao `validate-pr`. |
| `python-version` | string | não | `'3.13'` | Versão do Python repassada ao `validate-pr`. |
| `pnpm-version` | string | não | `'latest'` | Versão do pnpm usada quando não há `packageManager` no `package.json`. |
| `test-script` | string | não | `'test'` | Script do `package.json` executado na etapa de teste. |
| `lint-blocking` | boolean | não | `false` | `true` = falha do lint reprova o gate; padrão apenas warning. |
| `strict-install` | boolean | não | `false` | `true` = lockfile desatualizado reprova em vez de cair no install não-frozen. |
| `audit` | boolean | não | `true` | Executa auditoria de segurança de dependências (Node, Python, Go e Rust). |
| `audit-level` | string | não | `'high'` | Severidade mínima para auditoria Node (`low`, `moderate`, `high`, `critical`). |
| `audit-blocking` | boolean | não | `false` | `true` = vulnerabilidade reprova o gate; padrão apenas warning. |
| `install-ffmpeg` | boolean | não | `false` | `true` = instala ffmpeg antes da validação (testes que renderizam mídia). |
| `persist-credentials` | boolean | não | `false` | Mantém o header de auth do checkout no `.git/config`. Ligue só para dependência `git+https://github.com/...` privada. |

Sem `secrets` e sem `outputs` declarados. `audit-level` controla o limiar de npm/pnpm/yarn/bun;
`pip-audit`, `cargo-audit` e `govulncheck` reportam os avisos do próprio ecossistema.

### `reusable-security-scan.yml` — Varredura de segredos no histórico

Varre o histórico completo com Gitleaks (formato + ruleset central) e TruffleHog (verificação
ao vivo), lado a lado. O Gitleaks pega segredo já revogado e padrões internos; o TruffleHog só
reprova credencial que ainda autentica. No intervalo do PR, use a composite
[`validate-pr`](#validate-practionyml--validação-de-pr) ou a
[`security-scan`](#security-scanactionyml--varredura-de-segredos-no-histórico) diretamente.

```yaml
name: Security Scan

on:
  push:
    branches: [main]
  pull_request:
  schedule:
    - cron: '0 6 * * 1'

permissions:
  contents: read

jobs:
  scan:
    permissions:
      contents: read
    uses: juninmd/base-actions/.github/workflows/reusable-security-scan.yml@main
    with:
      fail-on-findings: true
      trufflehog: true
      trufflehog-verify: true
```

| Input | Tipo | Obrigatório | Default | Descrição |
|---|---|---|---|---|
| `gitleaks-version` | string | não | `'8.30.1'` | Versão fixada do Gitleaks. |
| `fail-on-findings` | boolean | não | `true` | Falha o job quando encontrar segredo. |
| `trufflehog` | boolean | não | `true` | Roda TruffleHog ao lado do Gitleaks. |
| `trufflehog-version` | string | não | `'3.99.8'` | Versão fixada do TruffleHog. |
| `trufflehog-verify` | boolean | não | `true` | `true` = só credencial confirmada ao vivo reprova; `false` = inventário. |

Sem `secrets` e sem `outputs` declarados. O workflow **não** declara `secrets: GITHUB_TOKEN`
porque esse nome é reservado em `workflow_call`; a action usa `github.token`.

### `reusable-sast.yml` — SAST do filesystem

Roda TruffleHog, Trivy (CVE + IaC + segredo), Semgrep e zizmor no conteúdo atual do
repositório. Todos os scanners rodam e um único gate reprova no fim; erro de execução de um
scanner também derruba o job.

```yaml
name: SAST

on:
  push:
    branches: [main, master]
  workflow_dispatch:

permissions:
  contents: read

jobs:
  sast:
    permissions:
      contents: read
    uses: juninmd/base-actions/.github/workflows/reusable-sast.yml@main
    with:
      fail-semgrep: false   # relatório no primeiro ciclo; true reprova
      fail-zizmor: false    # zizmor em modo relatório por padrão
```

| Input | Tipo | Obrigatório | Default | Descrição |
|---|---|---|---|---|
| `trufflehog-version` | string | não | `'3.99.8'` | Versão fixada do TruffleHog. |
| `trivy-version` | string | não | `'0.76.2'` | Versão fixada do Trivy. |
| `semgrep-version` | string | não | `'1.120.0'` | Versão fixada do Semgrep. |
| `trufflehog-args` | string | não | `''` | Args extras para o TruffleHog. |
| `trufflehog-verify` | string | não | `'true'` | `true` verifica credenciais ao vivo; `false` = inventário. |
| `trivy-scanners` | string | não | `'vuln,secret,misconfig'` | Scanners do Trivy. |
| `trivy-severity` | string | não | `'CRITICAL,HIGH'` | Severidades reportadas pelo Trivy. |
| `trivy-skip-dirs` | string | não | `''` | Diretórios ignorados pelo Trivy. |
| `trivy-skip-files` | string | não | `''` | Arquivos ignorados pelo Trivy. |
| `semgrep-configs` | string | não | `'p/default'` | Regras Semgrep separadas por espaço. |
| `fail-trufflehog` | boolean | não | `true` | Falha o job em achado do TruffleHog. |
| `fail-trivy` | boolean | não | `true` | Falha o job em achado do Trivy. |
| `fail-semgrep` | boolean | não | `true` | Falha o job em achado do Semgrep (ou se ele não puder ser instalado). |
| `zizmor` | boolean | não | `true` | Audita workflows e actions com zizmor. |
| `zizmor-version` | string | não | `'1.32.0'` | Versão fixada do zizmor. |
| `zizmor-min-severity` | string | não | `'high'` | Severidade mínima do zizmor (`informational`, `low`, `medium`, `high`). |
| `fail-zizmor` | boolean | não | `false` | `true` = achado do zizmor reprova; padrão relatório. |

Sem `secrets` e sem `outputs` declarados. Para fixtures com segredo falso proposital, use
`trivy-skip-dirs`, `trivy-skip-files` ou `.trivyignore`.

### `reusable-comments-scan.yml` — Segredos em issues, PRs e comentários

Segredo colado em comentário não está no git: nenhum gate de código enxerga. Este workflow
varre cada texto novo na hora (payload do evento, sem API) e o repositório inteiro no
agendamento, com Gitleaks + TruffleHog. A action trata o texto como dado: nunca interpola nem
executa o conteúdo do comentário.

```yaml
name: Comments Scan

on:
  issue_comment:
    types: [created, edited]
  issues:
    types: [opened, edited]
  pull_request_review:
    types: [submitted, edited]
  pull_request_review_comment:
    types: [created, edited]
  schedule:
    - cron: '17 4 * * 1'
  workflow_dispatch:

permissions:
  contents: read

jobs:
  comments:
    permissions:
      contents: read
      issues: read
      pull-requests: read
    uses: juninmd/base-actions/.github/workflows/reusable-comments-scan.yml@main
```

| Input | Tipo | Obrigatório | Default | Descrição |
|---|---|---|---|---|
| `mode` | string | não | `'auto'` | `auto` = payload do evento quando carrega texto, senão repositório inteiro; `event` = só payload; `full` = sempre repositório inteiro. |
| `since` | string | não | `''` | Modo full: só itens atualizados desde então (`30d` ou data ISO). |
| `trufflehog-verify` | boolean | não | `true` | Verifica segredos ao vivo. |
| `fail-on-findings` | boolean | não | `true` | Falha o job quando encontrar segredo. |
| `ignore` | string | não | `''` | Baseline de achados já triados (`<tipo>-<id>:<regra>`, separados por espaço ou linha). |

Sem `secrets` e sem `outputs` declarados.

> [!WARNING]
> Achou segredo em comentário: **revogue a credencial e apague o comentário**. Editar não
> remove o valor do histórico de edições do GitHub. Falso positivo confirmado (ou credencial
> já revogada) entra no baseline pelo input `ignore`, com a chave mostrada na coluna
> "Ignore" do resumo (`ignore: issue-25:juninmd-hardcoded-password`).

### `reusable-docker-build.yml` — Docker Build & Push

Builda e publica imagens no GHCR com cache por imagem/workflow, proveniência SLSA ligada por
padrão e SBOM opcional. Com `charts-path`, faz commit da nova tag `${github.sha}` no
`juninmd/app-charts` para o ArgoCD sincronizar.

```yaml
name: Build

on:
  push:
    branches: [main]

permissions:
  contents: read
  packages: write

jobs:
  docker:
    permissions:
      contents: read
      packages: write
    uses: juninmd/base-actions/.github/workflows/reusable-docker-build.yml@main
    with:
      image-name: ${{ github.repository }}
      push: ${{ github.event_name != 'pull_request' }}
      provenance: true
      sbom: false
      charts-path: apps/my-app
    secrets:
      GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
      CHARTS_TOKEN: ${{ secrets.CHARTS_TOKEN }}
      BUILD_SECRETS: ${{ format('npmrc=//npm.pkg.github.com/:_authToken={0}', secrets.GITHUB_TOKEN) }}
```

Tags publicadas: `latest` (somente na branch default) e o SHA completo do commit.

| Input | Tipo | Obrigatório | Default | Descrição |
|---|---|---|---|---|
| `image-name` | string | sim | — | Nome da imagem (ex.: `owner/repo`). |
| `context` | string | não | `'.'` | Contexto de build. |
| `file` | string | não | `''` | Caminho do Dockerfile. |
| `build-args` | string | não | `''` | Build args separados por linha. |
| `push` | boolean | não | `true` | `false` = build-only (útil em PR). |
| `provenance` | boolean | não | `true` | Attestation de proveniência (SLSA). |
| `sbom` | boolean | não | `false` | Attestation de SBOM. |
| `charts-path` | string | não | `''` | Caminho no `juninmd/app-charts` para fixar a tag da imagem; vazio = só build. |

| Secret | Obrigatório | Descrição |
|---|---|---|
| `GH_TOKEN` | não | Token para push no GHCR (default: `GITHUB_TOKEN` do caller). |
| `CHARTS_TOKEN` | não | Token com escrita em `juninmd/app-charts` para o pin da imagem. |
| `BUILD_SECRETS` | não | BuildKit secrets, `id=value` por linha, para `RUN --mount=type=secret`. |

Sem `outputs` declarados. A composite `docker-build-push` aceita `secrets` no mesmo formato;
nunca use `build-args` para token, pois ele fica no histórico da imagem. O cache do buildx é
escopado por workflow + imagem para duas imagens do mesmo repo não disputarem a mesma
entrada.

### `reusable-deploy.yml` — Deploy no ArgoCD

Dispara sync de uma aplicação ArgoCD pela API. Deploy nunca é cancelado no meio: a
concorrência apenas serializa por app.

```yaml
name: Deploy

on:
  workflow_run:
    workflows: ["Build"]
    types: [completed]

permissions:
  contents: read

jobs:
  sync:
    if: ${{ github.event.workflow_run.conclusion == 'success' }}
    permissions:
      contents: read
    uses: juninmd/base-actions/.github/workflows/reusable-deploy.yml@main
    with:
      app-name: my-app
      wait-timeout: 300
    secrets:
      ARGOCD_AUTH_TOKEN: ${{ secrets.ARGOCD_AUTH_TOKEN }}
```

| Input | Tipo | Obrigatório | Default | Descrição |
|---|---|---|---|---|
| `app-name` | string | sim | — | Nome da aplicação no ArgoCD. |
| `image-tag` | string | não | `latest` | Tag informativa exibida no log. |
| `argocd-server` | string | não | `argocd.antonio-code.duckdns.org` | Hostname do ArgoCD (sem esquema). |
| `require-token` | boolean | não | `false` | `true` = `ARGOCD_AUTH_TOKEN` ausente reprova; padrão pula com warning. |
| `force` | boolean | não | `false` | Envia `force=true` no sync. |
| `prune` | boolean | não | `false` | Envia `prune=true` no sync. |
| `wait-timeout` | number | não | `0` | Segundos aguardando `Synced`/`Healthy`; `0` = só dispara. |

| Secret | Obrigatório | Descrição |
|---|---|---|
| `ARGOCD_AUTH_TOKEN` | não | Token da API do ArgoCD. Ausente = sync pulado com warning, salvo `require-token: true`. |

Sem `outputs` declarados.

### `reusable-node-ci.yml` — Node CI

CI Node/pnpm com detecção opcional de `tsconfig.json` ou script `typecheck`, build e lint.

```yaml
name: CI

on: [push, pull_request]

permissions:
  contents: read

jobs:
  build:
    permissions:
      contents: read
    uses: juninmd/base-actions/.github/workflows/reusable-node-ci.yml@main
    with:
      node-version: '22'
      run-build: true
      run-typecheck: true
```

| Input | Tipo | Obrigatório | Default | Descrição |
|---|---|---|---|---|
| `node-version` | string | não | `'20'` | Versão do Node.js. |
| `run-build` | boolean | não | `true` | Executa `pnpm run build` se o script existir. |
| `run-typecheck` | boolean | não | `true` | Executa `pnpx tsc --noEmit` ou `pnpm run typecheck` conforme o projeto. |

Sem `secrets` e sem `outputs` declarados.

### `reusable-commit-lint.yml` — Commit Lint

Valida Conventional Commits em todos os commits do PR ou no último commit em push.

```yaml
name: Commit Lint

on: [pull_request]

permissions:
  contents: read

jobs:
  lint:
    permissions:
      contents: read
    uses: juninmd/base-actions/.github/workflows/reusable-commit-lint.yml@main
```

Sem `inputs`, `secrets` ou `outputs` declarados. Usa `@commitlint/cli` e
`@commitlint/config-conventional`. Se o repositório tem configuração própria
(`commitlint.config.*`, `.commitlintrc*` ou a chave `commitlint` no `package.json`), ela vale;
sem nenhuma, vale o `config-conventional`.

### `reusable-release.yml` — Release & Tagging

Gera tag e GitHub Release. O modo padrão é data (`vYYYY.MM.DD-sha`); o modo `semver` deriva
`vX.Y.Z` dos Conventional Commits (`feat` = minor, `fix`/demais = patch,
`!`/`BREAKING CHANGE` = major).

```yaml
name: Release

on:
  push:
    branches: [main]

permissions:
  contents: write

jobs:
  release:
    permissions:
      contents: write
    uses: juninmd/base-actions/.github/workflows/reusable-release.yml@main
    with:
      branch: 'main'
      versioning: date
      generate-release: true
    secrets:
      GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

| Input | Tipo | Obrigatório | Default | Descrição |
|---|---|---|---|---|
| `branch` | string | não | `'main'` | Branch alvo para criar a tag. |
| `versioning` | string | não | `'date'` | `date` (`vYYYY.MM.DD-sha`) ou `semver` (`vX.Y.Z`). |
| `generate-release` | boolean | não | `true` | Cria a GitHub Release além da tag. |

| Secret | Obrigatório | Descrição |
|---|---|---|
| `GH_TOKEN` | não | Token com escrita; default `GITHUB_TOKEN`. |

| Output | Descrição |
|---|---|
| `tag` | Tag deste commit, nova ou já existente. |
| `created` | `'true'` só quando esta execução criou a tag. |

Refazer o job num commit já publicado reaproveita a tag dele em vez de criar outra versão. Use
`created` para um job seguinte publicar pacote ou imagem apenas quando há versão nova.

### `reusable-release-drafter.yml` — Release Drafter & Autolabeler

Mantém o rascunho de release notes e aplica labels por Conventional Commits. Em job `draft`
(events de push) garante as labels padrão e atualiza o draft; em `autolabel` (PR) apenas
rotula. O workflow interno deste repositório e o reusable compartilham a action interna
`.github/actions/ensure-labels`.

```yaml
name: Release Drafter

on:
  push:
    branches: [main]
  pull_request_target:
    types: [opened, reopened, synchronize]

permissions:
  contents: write
  issues: write
  pull-requests: write

jobs:
  draft:
    permissions:
      contents: write
      issues: write
      pull-requests: write
    uses: juninmd/base-actions/.github/workflows/reusable-release-drafter.yml@main
    with:
      config-name: release-drafter.yml
      ensure-labels: true
```

| Input | Tipo | Obrigatório | Default | Descrição |
|---|---|---|---|---|
| `config-name` | string | não | `'release-drafter.yml'` | Nome do arquivo de config em `.github/` do caller. |
| `ensure-labels` | boolean | não | `true` | Garante que as labels padrão existem antes do autolabeler. |

Sem `secrets` e sem `outputs` declarados. O job `autolabel` não faz checkout nem executa
conteúdo do PR; ele só fala com a API do GitHub.

### `reusable-pages.yml` — Deploy no GitHub Pages

Faz checkout, configura Pages, roda build opcional, envia o artefato e faz deploy.

```yaml
name: Deploy Pages

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

jobs:
  pages:
    permissions:
      contents: read
      pages: write
      id-token: write
    uses: juninmd/base-actions/.github/workflows/reusable-pages.yml@main
    with:
      artifact-path: 'dist'
```

| Input | Tipo | Obrigatório | Default | Descrição |
|---|---|---|---|---|
| `build-command` | string | não | `''` | Comando opcional de build antes do upload. |
| `artifact-path` | string | não | `'dist'` | Diretório com os arquivos estáticos gerados. |

Sem `secrets` e sem `outputs` declarados.

### `reusable-codeql.yml` — CodeQL

Inicializa e executa a análise CodeQL para a linguagem informada.

```yaml
name: CodeQL

on:
  push:
    branches: [main]
  pull_request:
  schedule:
    - cron: '0 3 * * 1'

permissions:
  contents: read
  security-events: write

jobs:
  analyze:
    permissions:
      contents: read
      security-events: write
    uses: juninmd/base-actions/.github/workflows/reusable-codeql.yml@main
    with:
      language: 'javascript-typescript'
```

| Input | Tipo | Obrigatório | Default | Descrição |
|---|---|---|---|---|
| `language` | string | sim | — | Linguagem a analisar (ex.: `javascript-typescript`, `python`, `go`, `actions`). |

Sem `secrets` e sem `outputs` declarados.

### `reusable-stale.yml` — Stale de issues e PRs

Marca issues/PRs inativos e fecha após o período configurado.

```yaml
name: Stale

on:
  schedule:
    - cron: '30 1 * * *'
  workflow_dispatch:

permissions:
  issues: write
  pull-requests: write

jobs:
  stale:
    permissions:
      issues: write
      pull-requests: write
    uses: juninmd/base-actions/.github/workflows/reusable-stale.yml@main
```

| Input | Tipo | Obrigatório | Default | Descrição |
|---|---|---|---|---|
| `days-before-stale` | number | não | `60` | Dias de inatividade antes de marcar como stale. |
| `days-before-close` | number | não | `7` | Dias após marcar stale antes de fechar. |
| `stale-issue-message` | string | não | `Esta issue foi marcada como stale devido a inatividade. Sera fechada se nenhuma nova atividade ocorrer.` | Mensagem na issue marcada. |
| `stale-pr-message` | string | não | `Este PR foi marcado como stale devido a inatividade. Sera fechado se nenhuma nova atividade ocorrer.` | Mensagem no PR marcado. |

Sem `secrets` e sem `outputs` declarados.

### `reusable-pr-labeler.yml` — Labeler de PRs

Aplica labels conforme o arquivo de configuração do `actions/labeler`.

```yaml
name: PR Labeler

on: [pull_request_target]

permissions:
  contents: read
  pull-requests: write

jobs:
  label:
    permissions:
      contents: read
      pull-requests: write
    uses: juninmd/base-actions/.github/workflows/reusable-pr-labeler.yml@main
    with:
      configuration-path: '.github/labeler.yml'
      sync-labels: false
```

| Input | Tipo | Obrigatório | Default | Descrição |
|---|---|---|---|---|
| `configuration-path` | string | não | `'.github/labeler.yml'` | Caminho da configuração do labeler. |
| `sync-labels` | boolean | não | `false` | Remove labels que não correspondem mais aos arquivos. |

Sem `secrets` e sem `outputs` declarados.

### `reusable-dependabot-auto-merge.yml` — Auto-merge do Dependabot

Só roda para PR cujo autor é `dependabot[bot]`; aprova (opcional) e habilita auto-merge
squash para os tipos de update permitidos. A checagem usa o autor do PR, não
`github.actor` (que é forjável), e o `fetch-metadata` barra commits humanos empilhados.

```yaml
name: Dependabot Auto-Merge

on: [pull_request]

permissions:
  contents: write
  pull-requests: write

jobs:
  auto-merge:
    permissions:
      contents: write
      pull-requests: write
    uses: juninmd/base-actions/.github/workflows/reusable-dependabot-auto-merge.yml@main
    with:
      target-update-types: 'version-update:semver-patch,version-update:semver-minor'
      approve-pr: true
```

| Input | Tipo | Obrigatório | Default | Descrição |
|---|---|---|---|---|
| `target-update-types` | string | não | `'version-update:semver-patch,version-update:semver-minor'` | Tipos de update para auto-merge, separados por vírgula, ou `all`. |
| `approve-pr` | boolean | não | `true` | Aprova o PR antes de habilitar o auto-merge. |

Sem `secrets` e sem `outputs` declarados.

## Composite actions

| Action | Para que serve | Arquivo |
|---|---|---|
| `validate-pr` | Validação universal de PR: segredos + build/lint/test para Node, Python, Go, Rust e Helm | [`validate-pr/action.yml`](validate-pr/action.yml) |
| `security-scan` | Gitleaks + TruffleHog no histórico completo ou em intervalo `base..head` | [`security-scan/action.yml`](security-scan/action.yml) |
| `comments-scan` | Gitleaks + TruffleHog em issues, PRs, comentários, reviews e releases | [`comments-scan/action.yml`](comments-scan/action.yml) |
| `sast` | TruffleHog + Trivy + Semgrep + zizmor no filesystem atual | [`sast/action.yml`](sast/action.yml) |
| `docker-build-push` | Build e push Docker/GHCR com cache, secrets de BuildKit, proveniência e SBOM | [`docker-build-push/action.yml`](docker-build-push/action.yml) |
| `deploy-to-argocd` | Sync de app ArgoCD via API, com espera opcional por `Synced`/`Healthy` | [`deploy-to-argocd/action.yml`](deploy-to-argocd/action.yml) |
| `quality-check` | Lint e testes com pnpm; script ausente é erro de configuração | [`quality-check/action.yml`](quality-check/action.yml) |
| `setup-node-pnpm` | Node + pnpm (versão do `packageManager` ou input) e install com cache | [`setup-node-pnpm/action.yml`](setup-node-pnpm/action.yml) |
| `setup-ollama` | Ollama com versão fixa, checksum verificado, cache de modelos e pull | [`setup-ollama/action.yml`](setup-ollama/action.yml) |

### `validate-pr/action.yml` — Validação de PR

Recusa rodar em `pull_request_target`, bloqueia arquivos secretos versionados
(`.env`, `.pem`, `.key`, `id_rsa` fora de `tests/`/`fixtures/`/`examples/`/`mocks/`),
varre segredos via `security-scan` no intervalo do evento e executa a stack detectada.

```yaml
- uses: juninmd/base-actions/validate-pr@main
  with:
    node-version: '22'
    python-version: '3.13'
    pnpm-version: 'latest'
    test-script: 'test'
    lint-blocking: false
    strict-install: false
    audit: true
    audit-level: 'high'
    audit-blocking: false
```

| Input | Obrigatório | Default | Descrição |
|---|---|---|---|
| `node-version` | não | `'22'` | Versão do Node.js (sobrescrita por `.nvmrc`/`.node-version`; heurística de Node 10 para projetos Angular 2/Ionic 3). |
| `python-version` | não | `'3.13'` | Versão do Python (sobrescrita por `.python-version`; heurística de Python 3.11 para RealtimeTTS). |
| `pnpm-version` | não | `'latest'` | Versão do pnpm quando não há `packageManager`. |
| `test-script` | não | `'test'` | Script do `package.json` executado na etapa de teste. |
| `lint-blocking` | não | `'false'` | `'true'` = falha de lint reprova. |
| `strict-install` | não | `'false'` | `'true'` = lockfile desatualizado reprova. |
| `audit` | não | `'true'` | Executa auditoria de dependências. |
| `audit-level` | não | `'high'` | Severidade mínima da auditoria Node. |
| `audit-blocking` | não | `'false'` | `'true'` = vulnerabilidade reprova. |

Sem `outputs` declarados.

### `security-scan/action.yml` — Varredura de segredos no histórico

```yaml
- uses: juninmd/base-actions/security-scan@main
  with:
    log-opts: 'base..head'   # vazio = histórico completo
    fail-on-findings: 'true'
    trufflehog: 'true'
    trufflehog-verify: 'true'
```

| Input | Obrigatório | Default | Descrição |
|---|---|---|---|
| `gitleaks-version` | não | `'8.30.1'` | Versão fixada do Gitleaks. |
| `fail-on-findings` | não | `'true'` | Falha o job quando encontrar segredo. |
| `log-opts` | não | `''` | Intervalo git `base..head`; vazio varre o histórico completo. |
| `trufflehog` | não | `'true'` | Roda TruffleHog ao lado do Gitleaks. |
| `trufflehog-version` | não | `'3.99.8'` | Versão fixada do TruffleHog. |
| `trufflehog-verify` | não | `'true'` | `'true'` = só credencial ativa reprova; `'false'` = inventário. |
| `trufflehog-args` | não | `''` | Args extras para o TruffleHog. |

| Output | Descrição |
|---|---|
| `findings` | Ocorrências encontradas pelo Gitleaks. |
| `trufflehog-findings` | Segredos que reprovam pelo TruffleHog. |
| `trufflehog-unknown` | Segredos cuja verificação ao vivo falhou (não reprovam). |

### `comments-scan/action.yml` — Segredos fora do git

```yaml
- uses: juninmd/base-actions/comments-scan@main
  with:
    mode: 'auto'
    fail-on-findings: 'true'
    ignore: 'issue-25:juninmd-hardcoded-password'
```

| Input | Obrigatório | Default | Descrição |
|---|---|---|---|
| `github-token` | não | `${{ github.token }}` | Token para a API; precisa de `contents`, `issues` e `pull-requests: read`. |
| `repository` | não | `${{ github.repository }}` | Repositório a varrer (`owner/nome`). |
| `mode` | não | `'auto'` | `auto`, `event` ou `full`. |
| `since` | não | `''` | Modo full: `30d` ou data ISO. |
| `include-reviews` | não | `'true'` | Modo full: baixa também corpos de reviews. |
| `event-path` | não | `''` | Caminho alternativo do payload do evento (para teste). |
| `gitleaks-version` | não | `'8.30.1'` | Versão fixada do Gitleaks. |
| `trufflehog-version` | não | `'3.99.8'` | Versão fixada do TruffleHog. |
| `trufflehog-verify` | não | `'true'` | Verifica credenciais ao vivo. |
| `fail-on-findings` | não | `'true'` | Falha quando encontrar segredo. |
| `ignore` | não | `''` | Baseline de achados já triados. |

| Output | Descrição |
|---|---|
| `scanned` | Quantidade de textos varridos. |
| `findings` | Ocorrências do Gitleaks. |
| `trufflehog-findings` | Segredos que reprovam pelo TruffleHog. |

### `sast/action.yml` — SAST do filesystem

```yaml
- uses: juninmd/base-actions/sast@main
  with:
    trivy-scanners: 'vuln,secret,misconfig'
    trivy-severity: 'CRITICAL,HIGH'
    fail-semgrep: 'false'
    fail-zizmor: 'false'
```

| Input | Obrigatório | Default | Descrição |
|---|---|---|---|
| `trufflehog-version` | não | `'3.99.8'` | Versão fixada do TruffleHog. |
| `trufflehog-args` | não | `''` | Args extras para o TruffleHog. |
| `trufflehog-verify` | não | `'true'` | `'true'` = só credencial ativa; `'false'` = inventário. |
| `trivy-version` | não | `'0.76.2'` | Versão fixada do Trivy. |
| `trivy-scanners` | não | `'vuln,secret,misconfig'` | Scanners do Trivy. |
| `trivy-severity` | não | `'CRITICAL,HIGH'` | Severidades do Trivy. |
| `trivy-skip-dirs` | não | `''` | Diretórios ignorados pelo Trivy. |
| `trivy-skip-files` | não | `''` | Arquivos ignorados pelo Trivy. |
| `semgrep-version` | não | `'1.120.0'` | Versão fixada do Semgrep. |
| `semgrep-configs` | não | `'p/default'` | Regras Semgrep separadas por espaço. |
| `zizmor` | não | `'true'` | Audita workflows/actions com zizmor. |
| `zizmor-version` | não | `'1.32.0'` | Versão fixada do zizmor. |
| `zizmor-min-severity` | não | `'high'` | Severidade mínima do zizmor. |
| `fail-trufflehog` | não | `'true'` | Falha em achado do TruffleHog. |
| `fail-trivy` | não | `'true'` | Falha em achado do Trivy. |
| `fail-semgrep` | não | `'true'` | Falha em achado do Semgrep (ou se não instalar). |
| `fail-zizmor` | não | `'false'` | Falha em achado do zizmor. |

| Output | Descrição |
|---|---|
| `trufflehog-findings` | Número de segredos verificados. |
| `trivy-findings` | Número de vulnerabilidades, segredos e misconfigs. |
| `semgrep-findings` | Número de achados de SAST. |
| `zizmor-findings` | Número de achados nos workflows (vazio quando pulado). |

### `docker-build-push/action.yml` — Docker Build & Push

```yaml
- uses: juninmd/base-actions/docker-build-push@main
  with:
    image-name: owner/repo
    github-token: ${{ secrets.GITHUB_TOKEN }}
    push: 'true'
    provenance: 'true'
    sbom: 'false'
```

| Input | Obrigatório | Default | Descrição |
|---|---|---|---|
| `image-name` | sim | — | Nome da imagem (ex.: `owner/repo`). |
| `github-token` | sim | — | Token para login no GHCR. |
| `context` | não | `'.'` | Contexto de build. |
| `file` | não | `''` | Caminho do Dockerfile. |
| `build-args` | não | `''` | Build args separados por linha. |
| `secrets` | não | `''` | BuildKit secrets (`id=value` por linha). |
| `push` | não | `'true'` | `'false'` = build only. |
| `provenance` | não | `'true'` | Proveniência SLSA. |
| `sbom` | não | `'false'` | Attestation de SBOM. |

Sem `outputs` declarados.

### `deploy-to-argocd/action.yml` — Deploy no ArgoCD

```yaml
- uses: juninmd/base-actions/deploy-to-argocd@main
  with:
    app-name: my-app
    argocd-token: ${{ secrets.ARGOCD_AUTH_TOKEN }}
    require-token: 'true'
    wait-timeout: '300'
```

| Input | Obrigatório | Default | Descrição |
|---|---|---|---|
| `app-name` | sim | — | Nome da aplicação ArgoCD. |
| `image-tag` | não | `latest` | Tag informativa. |
| `argocd-server` | não | `argocd.antonio-code.duckdns.org` | Hostname do ArgoCD (sem esquema). |
| `argocd-token` | não | `''` | Token da API; se vazio, cai em `ARGOCD_AUTH_TOKEN`. |
| `require-token` | não | `'false'` | `'true'` = token ausente reprova. |
| `revision` | não | `HEAD` | Revisão a sincronizar. |
| `force` | não | `'false'` | Envia `force=true` no sync. |
| `prune` | não | `'false'` | Envia `prune=true` no sync. |
| `wait-timeout` | não | `'0'` | Segundos esperando o sync disparado terminar e a app ficar `Synced`/`Healthy`; `'0'` = não espera. O token precisa de `applications, get`. |
| `fail-on-error` | não | `'true'` | Falha o job quando o sync retorna erro. |
| `charts-token` | não | `''` | Deprecated, sem efeito; mantido para compatibilidade. |

Sem `outputs` declarados.

### `quality-check/action.yml` — Quality Check

```yaml
- uses: juninmd/base-actions/quality-check@main
  with:
    node-version: '22'
    run-lint: 'true'
    run-test: 'true'
```

| Input | Obrigatório | Default | Descrição |
|---|---|---|---|
| `node-version` | não | `'22'` | Versão do Node.js. |
| `run-lint` | não | `'true'` | Roda `pnpm lint` (falha se o script `lint` não existir). |
| `run-test` | não | `'true'` | Roda `pnpm test` (falha se o script `test` não existir). |

Sem `outputs` declarados.

### `setup-node-pnpm/action.yml` — Setup Node + pnpm

```yaml
- uses: juninmd/base-actions/setup-node-pnpm@main
  with:
    node-version: '22'
    pnpm-version: 'latest'
    install-deps: 'true'
```

| Input | Obrigatório | Default | Descrição |
|---|---|---|---|
| `node-version` | não | `'22'` | Versão do Node.js. |
| `pnpm-version` | não | `'latest'` | Versão do pnpm quando o `package.json` não tem `packageManager`. |
| `install-deps` | não | `'true'` | Roda `pnpm install` com fallback não-frozen (com warning). |

Sem `outputs` declarados.

### `setup-ollama/action.yml` — Setup Ollama com modelo

Baixa o Ollama em versão fixa do release oficial, confere o `sha256sum.txt` publicado, inicia
o serviço, usa cache de modelos e faz pull com timeout. Somente runners Linux (x64/arm64).

```yaml
- uses: juninmd/base-actions/setup-ollama@main
  with:
    model: gemma3:1b
    cache-enabled: 'true'
```

| Input | Obrigatório | Default | Descrição |
|---|---|---|---|
| `version` | não | `'0.40.6'` | Versão do Ollama (sem `v`), conferida por checksum. |
| `model` | sim | — | Nome do modelo Ollama (ex.: `gemma3:1b`). |
| `ollama-host` | não | `'http://localhost:11434'` | Host/URL da API (validado; sem espaços ou quebras de linha). |
| `wait-timeout` | não | `'180'` | Timeout de prontidão em segundos. |
| `pull-timeout` | não | `'15'` | Timeout do pull em minutos. |
| `cache-enabled` | não | `'true'` | Habilita cache de modelos. |

| Output | Descrição |
|---|---|
| `model-cached` | Booleano indicando se o modelo veio do cache. |

Detalhes adicionais em [`setup-ollama/README.md`](setup-ollama/README.md).

## Automação central da frota

| Workflow | Quando | O que faz |
|---|---|---|
| `daily-maintenance.yml` | 04:00 America/Sao_Paulo (`0 7 * * *` UTC) e `workflow_dispatch` | Varre os repositórios públicos do owner com `FLEET_TOKEN`: relata pipelines vermelhas (billing x infra x código), reexecuta falha de infra, aponta workflow lento/action sem SHA/sem `permissions`/`timeout`/`concurrency`/cron, abre PR trocando pin de base-actions por `@main` e publica relatório na issue `fleet-report`. Dry-run por padrão no dispatch. |
| `pr-guard.yml` | a cada 30 min e `workflow_dispatch` | PR aberto em repo **sem** uso de base-actions recebe *request changes* e vira draft. Dry-run por padrão no dispatch. |
| `auto-merge-billing-blocked.yml` | a cada 30 min e `workflow_dispatch` | Mescla PRs da allowlist (`juninmd` e `juninmd-bot[bot]` por padrão) bloqueados apenas por billing/spending limit. Respeita labels de opt-out (`do-not-merge`, `wip`, `blocked`, `hold`), branch default e limite de merges; usa `AUTOMERGE_TOKEN`. |
| `comments-scan.yml` | eventos de comentário/issue/review + semanal | Guardrail de segredos fora do git neste repositório, com baseline triado para falsos positivos conhecidos. |
| `release-drafter.yml` | push em `main`/`master` e `pull_request_target` | Draft de release e autolabeler deste repositório; usa a action interna `ensure-labels`. |
| `update-major-tag.yml` | release publicado | Move a tag móvel `vMAJOR` para o último `vMAJOR.MINOR.PATCH` (ignora pré-releases). |
| `validate.yml` | `pull_request` e `workflow_dispatch` | Exercita `reusable-validate.yml@main` neste repositório. |
| `security-scan.yml` | push em `main`, PR e dispatch | Exercita `reusable-security-scan.yml@main`. |
| `sast.yml` | push em `main`/`master` e dispatch | Exercita `reusable-sast.yml@main`. |
| `ci.yml` | push em `main`, PR e dispatch | Gate único: lint de workflows/actions, zizmor, regressões, contrato do Gitleaks, smokes das actions, `startup_failure` e inputs honrados. |
| `test-comments-scan.yml` | mudanças em `comments-scan/**`, `scripts/**`, `gitleaks.toml` e reusable | Roda `./comments-scan` contra o repo e prova que um segredo plantado reprova. |
| `test-gitleaks-config.yml` | mudanças em `gitleaks.toml`/`testdata/**` e chamada pelo CI | Instala Gitleaks e valida `testdata/assert.py gitleaks`. |
| `test-restricted-token.yml` | PR e dispatch | Reproduz caller com token restrito para pegar `startup_failure` em reusable. |
| `test-sast.yml` | mudanças em `sast/**`, `scripts/**` e reusable | Prova TruffleHog e Trivy reprovando fixtures plantadas e roda SAST no próprio repo. |
| `test-security-scan.yml` | mudanças em `security-scan/**`, `scripts/**`, `gitleaks.toml` e reusable | Prova Gitleaks, TruffleHog, intervalo inválido e repositório SHA-256. |
| `test-validate-pr-branch.yml` | PR e dispatch | Usa `./validate-pr` e `./security-scan` da própria branch com token restrito. |

Regras testadas em `.github/scripts/test-fleet-audit.py` e
`.github/scripts/test-auto-merge-billing.py`. Secrets/variáveis dos workflows centrais:
`FLEET_TOKEN` (PAT fine-grained com Contents, Pull requests, Actions, Issues e Workflows) e
`AUTOMERGE_TOKEN` (PAT fine-grained com Contents, Pull requests, Checks e Metadata);
`AUTOMERGE_AUTHORS`, `AUTOMERGE_DENY_LABELS` e `AUTOMERGE_MAX_MERGES` são variáveis opcionais.

## Camadas de segurança

| Camada | Onde | Ferramentas | Reprova por padrão? |
|---|---|---|---|
| Segredo no histórico git (PR: só o intervalo do PR) | `validate-pr`, `security-scan`, `reusable-security-scan.yml` | **Gitleaks** (formato, ruleset central) + **TruffleHog** (credencial verificada ao vivo) | sim |
| Segredo fora do git | `comments-scan`, `reusable-comments-scan.yml` | Gitleaks + TruffleHog | sim |
| Filesystem atual | `sast`, `reusable-sast.yml` | TruffleHog, **Trivy** (CVE + IaC + segredo), **Semgrep** | sim |
| Workflows do GitHub Actions | `sast` (scanner `zizmor`) | **zizmor** | não (`fail-zizmor: true` liga) |
| Dependências | `validate-pr` (`audit`) | npm/pnpm/yarn/bun audit, pip-audit, cargo-audit, govulncheck | não (`audit-blocking: true` liga) |
| SAST semântico | `reusable-codeql.yml` | CodeQL | conforme o repo |

Gitleaks e TruffleHog rodam **lado a lado** e se complementam: o Gitleaks casa formato
(pega segredo já revogado e os padrões internos do `gitleaks.toml`), o TruffleHog testa a
credencial na API do provedor e só reprova a que **ainda autentica** — por isso não sofre
com fixture nem exemplo de documentação. `trufflehog-verify: false` troca para modo
inventário; `trufflehog: false` desliga.

Os binários (gitleaks, trufflehog, trivy, cargo-audit) são instalados por
`scripts/install-tool.sh`, que confere o **sha256 fixado no repo** — do tarball baixado e do
binário restaurado do cache. Versão customizada (sem hash fixado) cai no `checksums.txt` do
próprio release, com aviso. Os relatórios temporários dos scanners são removidos ao fim de
cada execução.

## Ruleset de secrets (`gitleaks.toml`)

`validate-pr` e `security-scan` usam o ruleset central deste repositório, que estende o
padrão do Gitleaks com regras nascidas de vazamentos reais encontrados nos repositórios:

| Regra | Pega |
|---|---|
| `juninmd-hardcoded-password` | `password: 'algo'` literal em código ou config |
| `juninmd-oracle-connect-string` | `connectString: 'host:porta/SID'` |
| `juninmd-db-uri-credentials` | `mysql://user:senha@host`, `postgres://`, `mongodb://`, `amqp://`… |
| `juninmd-internal-hostname` | host de rede interna (`*.intranet`, `*.corp`, `*.internal`, `*.lan`) |
| `juninmd-aws-rds-endpoint` | endpoint de RDS / Redshift / ElastiCache |
| `juninmd-google-gemini-auth-key` | chave nova do Gemini/AI Studio (`AQ.Ab...`) |
| `juninmd-openrouter-api-key` | `sk-or-v1-...` |
| `juninmd-groq-api-key` | `gsk_...` |
| `juninmd-xai-api-key` | `xai-...` (xAI/Grok) |
| `juninmd-google-oauth-client-secret` | `GOCSPX-...` |
| `juninmd-authorization-header` | `Bearer …` / `Basic …` hardcoded |

O ruleset padrão do Gitleaks não cobria vários desses formatos. O catálogo completo — **72
regras custom**, regex, origem e os padrões que ficaram de fora por risco de falso positivo —
está em [`SECRET-PATTERNS.md`](SECRET-PATTERNS.md).

### Sobrepor a configuração num repositório específico

Um `gitleaks.toml` (ou `.gitleaks.toml`) na raiz do repositório tem precedência — a action
detecta e não copia o central. Para aceitar um achado pontual, use `.gitleaksignore` com o
fingerprint, que é o mecanismo nativo do Gitleaks.

### Mexer nas regras

`testdata/` é o contrato: `leaky/` tem uma amostra por regra e **precisa** ser detectado,
`clean/` tem os placeholders que **não** podem acusar. O workflow `test-gitleaks-config.yml`
roda `testdata/assert.py` e falha se qualquer um dos dois lados quebrar. Regra nova só entra
com caso de teste junto.

```bash
python3 testdata/assert.py gitleaks   # roda igual na máquina (requer gitleaks no PATH)
```

> `setup-ollama` baixa a versão fixada do release oficial e confere o tarball contra o
> `sha256sum.txt` publicado (sem `curl | sh`).

## Permissões exigidas do repositório chamador

Um reusable workflow só consegue **reduzir** as permissões do token do chamador. Se o seu
workflow declara `permissions:` no topo, o job que chama precisa conceder:

| Workflow chamado | Permissões necessárias no caller |
|---|---|
| `reusable-validate.yml` | `contents: read` |
| `reusable-node-ci.yml` | `contents: read` |
| `reusable-commit-lint.yml` | `contents: read` |
| `reusable-security-scan.yml` | `contents: read` |
| `reusable-sast.yml` | `contents: read` |
| `reusable-comments-scan.yml` | `contents: read`, **`issues: read`**, **`pull-requests: read`** |
| `reusable-docker-build.yml` | `contents: read`, **`packages: write`** |
| `reusable-deploy.yml` | `contents: read` |
| `reusable-codeql.yml` | `contents: read`, **`security-events: write`** |
| `reusable-pages.yml` | `contents: read`, **`pages: write`**, **`id-token: write`** |
| `reusable-stale.yml` | **`issues: write`**, **`pull-requests: write`** |
| `reusable-pr-labeler.yml` | `contents: read`, **`pull-requests: write`** |
| `reusable-release-drafter.yml` | **`contents: write`**, **`pull-requests: write`**, **`issues: write`** |
| `reusable-release.yml` | **`contents: write`** (ou secret `GH_TOKEN` com escrita) |
| `reusable-dependabot-auto-merge.yml` | **`contents: write`**, **`pull-requests: write`** |

> [!NOTE]
> Omitir o bloco `permissions:` no caller também funciona (herda o default do repo). O que
> **não** funciona é declarar menos do que o workflow chamado pede — isso vira
> `startup_failure` sem log de step. Coberto por `test-restricted-token.yml`.

## Mudanças de comportamento

- `security-scan` / `validate-pr`: o **TruffleHog** passou a rodar ao lado do Gitleaks.
  Credencial verificada ao vivo no intervalo do PR (ou no histórico, no
  `reusable-security-scan`) reprova. Desligue com `trufflehog: 'false'`.
- `security-scan`: intervalo que o git não resolve (clone raso, force-push) não passa mais
  verde. Antes o Gitleaks recebia `bad object`, varria **0 commits** e reportava "no leaks
  found"; agora cai na varredura do histórico disponível, com warning.
- `sast`: os achados do scanner `secret` do Trivy passaram a **contar** (eram descartados em
  silêncio). Fixture com segredo falso de propósito: `trivy-skip-dirs`, `trivy-skip-files`
  ou `.trivyignore`.
- `sast`: todos os scanners rodam e um único gate reprova no fim (antes o primeiro com
  achado pulava os seguintes). Semgrep que não instala **reprova** com `fail-semgrep: true`.
- `sast`: novo scanner **zizmor** nos workflows, em modo relatório (`fail-zizmor: 'false'`).
- `reusable-dependabot-auto-merge.yml`: a guarda passou de `github.actor` (forjável) para o
  autor do PR (`pull_request.user.login`).
- `setup-ollama`: `ollama-host` com espaço ou quebra de linha é rejeitado (o valor vai para
  o `GITHUB_ENV`).
- `validate-pr`: recusa rodar em `pull_request_target` (executaria código do PR com o token
  e os secrets do repositório base). Use `pull_request`.
- `validate-pr`: teste Python vermelho agora **derruba o job** (antes era engolido por
  `2>/dev/null || echo "No tests found"`).
- `reusable-validate.yml`: os inputs `node-version`/`python-version`/`pnpm-version` são
  repassados para a action (antes eram aceitos e ignorados em silêncio).
- `reusable-validate.yml`: o checkout usa `persist-credentials: false` por padrão. O
  `validate-pr` instala as dependências do PR, e um `postinstall` malicioso leria o header de
  auth do `.git/config` para usar o `GITHUB_TOKEN` do job. **Se o seu repositório tem
  dependência `git+https://github.com/...` privada**, o install passa a dar 403 — ligue de
  volta com `persist-credentials: true`.
- `deploy-to-argocd`: um sync com erro agora **derruba o job** (antes só imprimia aviso). Use
  `fail-on-error: 'false'` para voltar ao comportamento antigo.
- `docker-build-push`: a tag `:latest` só é publicada na branch default. Manifesto que aponte
  para `:latest` a partir de build de branch deixa de receber a imagem nova — use a tag de
  SHA.
- `reusable-docker-build.yml`: com `charts-path` preenchido, não achar nenhum manifesto
  referenciando a imagem agora é **erro** (antes era aviso com job verde).
- `quality-check`: com `run-test: 'true'` e sem script `test` no `package.json` agora falha,
  em vez de passar verde.
- `quality-check`: o step interno usava `uses: ./setup-node-pnpm`, e caminho relativo em
  composite action resolve contra o workspace do CHAMADOR — passou a referenciar
  `juninmd/base-actions/setup-node-pnpm@main`.
- `setup-ollama`: a verificação do modelo passou a ser exata. `grep -F` era substring, então
  pedir `llama3` com `llama3.2:3b` em cache pulava o pull e o job ficava verde com o modelo
  errado.
- `docker-build-push`: as attestations de proveniência (SLSA) continuam **ligadas**. O input
  `provenance` existe para desligar quando o consumidor não entende OCI image index.

## Desenvolvimento

Requisitos locais: `actionlint`, `shellcheck`, Python 3 com `pyyaml` (`pip install pyyaml`) e
`zizmor` (`pip install zizmor==1.32.0`); para o contrato do ruleset, `gitleaks`. Os runtimes
das actions (Node, Python, Docker) vêm do runner do GitHub, não da sua máquina.

```bash
make lint                      # actionlint + lint-actions.py + shellcheck + zizmor + regressões + higiene
make test                      # todas as regressões Python + contrato do gitleaks.toml
python3 .github/scripts/test-commit-lint.py          # baixa o commitlint do npm
python3 .github/scripts/test-comments-scan.py
python3 .github/scripts/test-validate-pr-secrets.py
python3 .github/scripts/test-auto-merge-billing.py
python3 .github/scripts/test-reusable-release.py
python3 .github/scripts/test-deploy-to-argocd.py
python3 .github/scripts/test-fleet-audit.py
python3 testdata/assert.py gitleaks
```

`make lint` reproduz os gates do job `lint`: `actionlint`, `lint-actions.py` (schema,
injeção, shellcheck, pins/versões — inclusive em `.github/actions/`), shellcheck de
`scripts/*.sh`, `zizmor`, regressões Python e as verificações de higiene de `node -e`/`"$PM"
test`. O workflow `ci.yml` roda também smoke tests que executam as actions de verdade:
`validate-pr` em projetos Node (npm/pnpm/yarn), gate de teste vermelho, `test-script`,
`lint-blocking`, `node-version`, `call-reusable-validate` e o contrato do Gitleaks.

## Documentação

| Documento | Conteúdo |
|---|---|
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Regras antes do commit, linters, Conventional Commits e release |
| [`SECURITY.md`](SECURITY.md) | Como reportar vulnerabilidades e práticas de segurança |
| [`SECRET-PATTERNS.md`](SECRET-PATTERNS.md) | Catálogo completo das 72 regras custom e fontes pesquisadas |
| [`setup-ollama/README.md`](setup-ollama/README.md) | Uso e funcionamento da action de Ollama |
| [`AGENTS.md`](AGENTS.md) | Contexto operacional do repositório para agentes e mantenedores |

## Licença

MIT © 2026 [juninmd](https://github.com/juninmd). Veja [`LICENSE`](LICENSE).

<div align="center"><sub>Guardrails padronizados para a frota juninmd.</sub></div>
