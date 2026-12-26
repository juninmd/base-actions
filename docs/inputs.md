# Inputs, saidas e secrets

Gerado por `python .github/scripts/gen-inputs-doc.py` a partir dos YAML. Nao edite a mao.

## Composite actions

Uso: `uses: juninmd/base-actions/<nome>@main`

### `comments-scan`

| Input | Padrao | Descricao |
|---|---|---|
| `github-token` | `${{ github.token }}` | Token para ler issues/PRs/comentarios pela API. Padrao: github.token (o job precisa de contents, issues e pull-requests: read). So e usado no modo full. |
| `repository` | `${{ github.repository }}` | Repositorio a varrer (owner/nome). Padrao o proprio. |
| `mode` | `auto` | auto = le so o payload do evento quando ele carrega texto (issue_comment, issues, pull_request_review...), senao varre o repositorio inteiro pela API. event = so o payload. full = sempre o repositorio inteiro. |
| `since` | vazio | Modo full: limita a itens atualizados desde entao. '30d' (dias) ou data ISO (2026-01-31). Vazio = tudo. |
| `include-reviews` | `true` | Modo full: tambem baixa o corpo dos reviews (uma chamada de API por PR) |
| `event-path` | vazio | Caminho do payload do evento. Padrao o do proprio run; existe para teste. |
| `gitleaks-version` | `8.30.1` | Versao fixada do Gitleaks |
| `trufflehog-version` | `3.99.8` | Versao fixada do TruffleHog |
| `trufflehog-verify` | `true` | true = so credencial confirmada ao vivo conta como achado do TruffleHog. false = inventario (--no-verification). |
| `fail-on-findings` | `true` | Falha o job quando encontrar segredo |
| `ignore` | vazio | Baseline de achados ja triados, um por linha ou separados por espaco, no formato `<tipo>-<id>:<regra>` como aparece na coluna "Ignore" do resumo (ex. `issue-25:juninmd-hardcoded-password`). Use para falso positivo confirmado ou credencial JA revogada; credencial viva se resolve revogando, nao ignorando. |

| Saida | Descricao |
|---|---|
| `scanned` | Quantidade de textos varridos |
| `findings` | Ocorrencias do Gitleaks |
| `trufflehog-findings` | Segredos que reprovam pelo TruffleHog |

### `deploy-to-argocd`

| Input | Padrao | Descricao |
|---|---|---|
| `app-name` | **obrigatorio** | ArgoCD application name |
| `image-tag` | `latest` | Image tag (informational) |
| `argocd-server` | `argocd.antonio-code.duckdns.org` | ArgoCD server hostname (sem esquema) |
| `argocd-token` | vazio | ArgoCD API token. Se vazio, cai no env ARGOCD_AUTH_TOKEN (compatibilidade). Sem token o passo é pulado (ArgoCD auto-sync assume), a menos que require-token seja true. |
| `require-token` | `false` | true = token ausente reprova o job. Use quando o sync e a unica forma de o deploy acontecer: um typo no nome do secret deixaria o job verde sem deploy. |
| `revision` | `HEAD` | Revisao a sincronizar |
| `force` | `false` | Enviar force=true no sync. Recria recursos com campos imutaveis; so ligue quando o sync normal falhar por isso. |
| `prune` | `false` | Enviar prune=true no sync (remove recursos que sairam do git) |
| `wait-timeout` | `0` | Segundos esperando a app ficar Synced e Healthy depois do sync. 0 = nao espera (so dispara, como sempre foi). |
| `fail-on-error` | `true` | Falhar o job quando o sync retornar erro (recomendado) |
| `charts-token` | vazio | Deprecated, sem efeito. Mantido para compatibilidade de callers. |

### `docker-build-push`

| Input | Padrao | Descricao |
|---|---|---|
| `image-name` | **obrigatorio** | Image name (e.g. owner/repo) |
| `github-token` | **obrigatorio** | GitHub token for GHCR login |
| `context` | `.` | Build context |
| `file` | vazio | Dockerfile path |
| `build-args` | vazio | Newline-separated build args |
| `secrets` | vazio | Newline-separated BuildKit secrets (id=value), lidos no Dockerfile com RUN --mount=type=secret. Use para tokens de registry: build-args ficam gravados no historico da imagem, secrets nao. |
| `push` | `true` | Push the image (false = build only, para PRs) |
| `provenance` | `true` | Attestation de proveniencia (SLSA). Ligado por padrao pelo buildx e mantido assim: e a procedencia das imagens de ~140 repos. Desligue apenas se o consumidor nao entender OCI image index. |
| `sbom` | `false` | Attestation de SBOM. O padrao do buildx e desligado. |

### `quality-check`

| Input | Padrao | Descricao |
|---|---|---|
| `node-version` | `22` | Versão do Node.js |
| `run-lint` | `true` | Se deve rodar o lint |
| `run-test` | `true` | Se deve rodar os testes |

### `sast`

| Input | Padrao | Descricao |
|---|---|---|
| `trufflehog-version` | `3.99.8` | Versao fixada do TruffleHog |
| `trufflehog-args` | vazio | Args extras para o TruffleHog |
| `trufflehog-verify` | `true` | Verifica cada segredo ao vivo na API do provedor (--results=verified): so credenciais AINDA ATIVAS sao reportadas. Desligue para varredura de inventario (--no-verification: reporta segredo mesmo stale/revogado/fake). |
| `trivy-version` | `0.76.2` | Versao fixada do Trivy |
| `trivy-scanners` | `vuln,secret,misconfig` | Scanners do Trivy (comma-separated) |
| `trivy-severity` | `CRITICAL,HIGH` | Severidades a reportar do Trivy |
| `trivy-skip-dirs` | vazio | Diretorios que o Trivy ignora (comma-separated), ex. fixtures de teste com segredo falso de proposito. `.trivyignore` do repo tambem e respeitado. |
| `semgrep-version` | `1.120.0` | Versao fixada do Semgrep (pip) |
| `semgrep-configs` | `p/default` | Regras semgrep a usar (space-separated): pacote da registry (`p/default`), `auto`, ou caminho de arquivo/diretorio de regras do proprio repo. |
| `trivy-skip-files` | vazio | Arquivos que o Trivy ignora (comma-separated), ex. o codigo de um scanner de segredos, que carrega token falso como fixture. |
| `zizmor` | `true` | Audita .github/workflows e action.yml com o zizmor (injecao de template, pull_request_target perigoso, permissao excessiva, action sem pin, cache poisoning). Pulado sozinho quando o repo nao tem workflow. |
| `zizmor-version` | `1.32.0` | Versao fixada do zizmor (pip) |
| `zizmor-min-severity` | `high` | Severidade minima reportada pelo zizmor (informational, low, medium, high) |
| `fail-trufflehog` | `true` | Falha o job quando o TruffleHog reportar segredo verificado |
| `fail-trivy` | `true` | Falha o job quando o Trivy reportar acho |
| `fail-semgrep` | `true` | Falha o job quando o Semgrep reportar achado -- e tambem quando o Semgrep nao puder ser instalado (gate que nao roda nao e gate). |
| `fail-zizmor` | `false` | Falha o job quando o zizmor reportar achado. Padrao false: relatorio no primeiro ciclo, aperte para true depois do triage. |

| Saida | Descricao |
|---|---|
| `trufflehog-findings` | Numero de segredos verificados |
| `trivy-findings` | Numero de vulnerabilidades, segredos e misconfigs |
| `semgrep-findings` | Numero de achados de SAST |
| `zizmor-findings` | Numero de achados nos workflows (vazio quando pulado) |

### `security-scan`

| Input | Padrao | Descricao |
|---|---|---|
| `gitleaks-version` | `8.30.1` | Versao fixada do Gitleaks. Mesma usada em test-gitleaks-config.yml. |
| `fail-on-findings` | `true` | Falha o job quando encontrar segredo. Desligue apenas para inventario. |
| `log-opts` | vazio | Intervalo git a varrer, no formato "base..head". Vazio varre o historico completo. O gate de PR manda o intervalo do proprio PR; a varredura de historico do reusable-security-scan deixa vazio. |
| `trufflehog` | `true` | Roda o TruffleHog ao lado do Gitleaks. Os dois se complementam: o Gitleaks casa formato (pega segredo ja revogado e padroes internos do ruleset), o TruffleHog prova que a credencial AINDA autentica. Desligue so se o runner nao tiver saida de rede para as APIs dos provedores. |
| `trufflehog-version` | `3.99.8` | Versao fixada do TruffleHog. Mesma usada em sast/action.yml. |
| `trufflehog-verify` | `true` | true = so credencial confirmada ao vivo reprova (--results=verified,unknown; "unknown" = a verificacao falhou por rede e vira warning). false = modo inventario (--no-verification): todo formato reconhecido conta como achado. |
| `trufflehog-args` | vazio | Args extras para o TruffleHog (ex. --exclude-paths=.trufflehog-exclude) |

| Saida | Descricao |
|---|---|
| `findings` | Quantidade de ocorrencias encontradas pelo Gitleaks |
| `trufflehog-findings` | Quantidade de segredos que reprovam pelo TruffleHog (verificados ao vivo; no modo inventario, todos os detectados). Vazio quando trufflehog=false. |
| `trufflehog-unknown` | Segredos cuja verificacao ao vivo falhou (rede/API) — nao reprovam |

### `setup-node-pnpm`

| Input | Padrao | Descricao |
|---|---|---|
| `node-version` | `22` | Versão do Node.js |
| `pnpm-version` | `latest` | Versão do PNPM |
| `install-deps` | `true` | Se deve rodar pnpm install |

### `setup-ollama`

| Input | Padrao | Descricao |
|---|---|---|
| `version` | `0.40.6` | Versao do Ollama (sem o "v"). Baixada do release oficial e conferida contra o sha256sum.txt publicado, no lugar do `curl \| sh` do install.sh. |
| `model` | **obrigatorio** | Nome do modelo Ollama a usar (ex: gemma3:1b) |
| `ollama-host` | `http://localhost:11434` | Host do Ollama (padrão: http://localhost:11434) |
| `wait-timeout` | `180` | Timeout máximo para Ollama ficar pronto, em segundos |
| `pull-timeout` | `15` | Timeout máximo para fazer pull do modelo, em minutos |
| `cache-enabled` | `true` | Habilitar cache de modelos (true/false) |

| Saida | Descricao |
|---|---|
| `model-cached` | Booleano indicando se modelo veio do cache |

### `validate-pr`

| Input | Padrao | Descricao |
|---|---|---|
| `node-version` | `22` | Node.js version |
| `python-version` | `3.13` | Python version |
| `pnpm-version` | `latest` | pnpm version |
| `test-script` | `test` | Nome do script do package.json que a etapa "Test Node" executa. O padrao `test` preserva o comportamento atual; use outro (ex.: `test:unit`) quando `test` e uma suite pesada que o gate generico nao consegue montar (E2E que exige binario proprio). |
| `lint-blocking` | `false` | true = falha do lint (eslint/ruff) reprova o gate. O padrao false mantem o lint informativo (warning), como sempre foi. |
| `strict-install` | `false` | true = lockfile desatualizado reprova em vez de cair no install nao-frozen. O padrao false mantem o fallback com warning. |
| `audit` | `true` | true = executa auditoria de seguranca de dependencias (npm/pnpm/yarn/bun, Python, Go, Rust). Padrao true. |
| `audit-level` | `high` | Nivel minimo de severidade para auditoria (low, moderate, high, critical). Padrao high. |
| `audit-blocking` | `false` | true = vulnerabilidade encontrada reprova o gate. O padrao false mantem o audit informativo (warning), como o lint e strict-install. |

## Reusable workflows

Uso: `uses: juninmd/base-actions/.github/workflows/<arquivo>@main`

### `reusable-codeql.yml`

| Input | Padrao | Descricao |
|---|---|---|
| `language` | **obrigatorio** | Linguagem a analisar (ex: 'javascript-typescript', 'python', 'go', 'actions') |

### `reusable-comments-scan.yml`

| Input | Padrao | Descricao |
|---|---|---|
| `mode` | `auto` | auto = payload do evento quando ele carrega texto, senao o repositorio inteiro. event = so o payload. full = sempre o repositorio inteiro. |
| `since` | vazio | Modo full: so itens atualizados desde entao ('30d' ou data ISO). Vazio = tudo. |
| `trufflehog-verify` | `true` | Verifica segredos ao vivo (so credencial ativa conta para o TruffleHog) |
| `fail-on-findings` | `true` | Falha o job quando encontrar segredo |
| `ignore` | vazio | Baseline de achados ja triados (`<tipo>-<id>:<regra>`, separados por espaco ou linha), como aparece na coluna "Ignore" do resumo. |

### `reusable-commit-lint.yml`

Sem inputs.

### `reusable-dependabot-auto-merge.yml`

| Input | Padrao | Descricao |
|---|---|---|
| `target-update-types` | `version-update:semver-patch,version-update:semver-minor` | Tipos de update para auto-merge (separados por virgula, ou 'all') |
| `approve-pr` | `true` | Se deve aprovar o PR antes de habilitar o auto-merge |

### `reusable-deploy.yml`

| Input | Padrao | Descricao |
|---|---|---|
| `app-name` | **obrigatorio** |  |
| `image-tag` | `latest` |  |
| `argocd-server` | `argocd.antonio-code.duckdns.org` |  |
| `require-token` | `false` | true = ARGOCD_AUTH_TOKEN ausente reprova (padrao: pula com warning). |
| `force` | `false` |  |
| `prune` | `false` |  |
| `wait-timeout` | `0` | Segundos esperando Synced/Healthy depois do sync (0 = nao espera). |

| Secret | Obrigatorio | Descricao |
|---|---|---|
| `ARGOCD_AUTH_TOKEN` | nao |  |

### `reusable-docker-build.yml`

| Input | Padrao | Descricao |
|---|---|---|
| `image-name` | **obrigatorio** |  |
| `context` | `.` |  |
| `file` | vazio |  |
| `build-args` | vazio |  |
| `push` | `true` | false = build-only (útil em PR, valida o Dockerfile sem publicar). |
| `provenance` | `true` | Attestation de proveniencia (SLSA). Mesmo default da composite. |
| `sbom` | `false` | Attestation de SBOM. Mesmo default da composite. |
| `charts-path` | vazio | Path inside juninmd/app-charts to pin the freshly-built image tag into. When set (and CHARTS_TOKEN is provided) the new ${github.sha} tag is committed back so ArgoCD auto-sync rolls it out. Empty = build only. |

| Secret | Obrigatorio | Descricao |
|---|---|---|
| `GH_TOKEN` | nao | Token para push no GHCR (default: GITHUB_TOKEN do caller) |
| `CHARTS_TOKEN` | nao |  |
| `BUILD_SECRETS` | nao | BuildKit secrets, `id=value` por linha, lidos no Dockerfile com `RUN --mount=type=secret`. Use no lugar de build-args para tokens. |

### `reusable-node-ci.yml`

| Input | Padrao | Descricao |
|---|---|---|
| `node-version` | `20` | Node.js version |
| `run-build` | `true` | Whether to run pnpm build |
| `run-typecheck` | `true` | Whether to run pnpx typecheck |

### `reusable-pages.yml`

| Input | Padrao | Descricao |
|---|---|---|
| `build-command` | vazio | Comando opcional para build caso nao seja gerado antes |
| `artifact-path` | `dist` | Diretorio onde estao os arquivos estaticos gerados |

### `reusable-pr-labeler.yml`

| Input | Padrao | Descricao |
|---|---|---|
| `configuration-path` | `.github/labeler.yml` | Caminho para o arquivo de configuracao do labeler |
| `sync-labels` | `false` | Se deve remover labels que nao correspondem mais aos arquivos |

### `reusable-release-drafter.yml`

| Input | Padrao | Descricao |
|---|---|---|
| `config-name` | `release-drafter.yml` | Nome do arquivo de config dentro de .github/ do caller |
| `ensure-labels` | `true` | Garante que as labels padrao existem antes de rodar o autolabeler |

### `reusable-release.yml`

| Input | Padrao | Descricao |
|---|---|---|
| `branch` | `main` | Target branch for tagging |
| `versioning` | `date` | 'date' (padrao, vYYYY.MM.DD-sha) ou 'semver' (vX.Y.Z a partir de Conventional Commits) |
| `generate-release` | `true` | Whether to generate a GitHub release |

| Secret | Obrigatorio | Descricao |
|---|---|---|
| `GH_TOKEN` | nao | Personal Access Token |

| Saida | Descricao |
|---|---|
| `tag` | Tag deste commit (nova ou ja existente) |
| `created` | 'true' quando esta execucao criou a tag; 'false' quando o commit ja estava numa versao |

### `reusable-sast.yml`

| Input | Padrao | Descricao |
|---|---|---|
| `trufflehog-version` | `3.99.8` | Versao fixada do TruffleHog |
| `trivy-version` | `0.76.2` | Versao fixada do Trivy |
| `semgrep-version` | `1.120.0` | Versao fixada do Semgrep |
| `trufflehog-args` | vazio | Args extras para o TruffleHog |
| `trufflehog-verify` | `true` | Verifica segredos ao vivo (so reporta credenciais ativas) |
| `trivy-scanners` | `vuln,secret,misconfig` | Scanners do Trivy (comma-separated) |
| `trivy-severity` | `CRITICAL,HIGH` | Severidades a reportar do Trivy |
| `trivy-skip-dirs` | vazio | Diretorios ignorados pelo Trivy (comma-separated) |
| `trivy-skip-files` | vazio | Arquivos ignorados pelo Trivy (comma-separated) |
| `zizmor` | `true` | Audita os workflows do GitHub Actions com o zizmor |
| `zizmor-version` | `1.32.0` | Versao fixada do zizmor |
| `zizmor-min-severity` | `high` | Severidade minima do zizmor (informational, low, medium, high) |
| `fail-zizmor` | `false` | Falha o job no achado do zizmor (padrao false = relatorio) |
| `semgrep-configs` | `p/default` | Regras semgrep (space-separated) |
| `fail-trufflehog` | `true` | Falha o job no achado TruffleHog |
| `fail-trivy` | `true` | Falha o job no achado Trivy |
| `fail-semgrep` | `true` | Falha o job no achado Semgrep |

### `reusable-security-scan.yml`

| Input | Padrao | Descricao |
|---|---|---|
| `gitleaks-version` | `8.30.1` | Versao fixada do Gitleaks |
| `fail-on-findings` | `true` | Falha o job quando encontrar segredo |
| `trufflehog` | `true` | Roda o TruffleHog (verificacao ao vivo) ao lado do Gitleaks |
| `trufflehog-version` | `3.99.8` | Versao fixada do TruffleHog |
| `trufflehog-verify` | `true` | true = so credencial confirmada ao vivo reprova. false = inventario (todo formato reconhecido conta). |

### `reusable-stale.yml`

| Input | Padrao | Descricao |
|---|---|---|
| `days-before-stale` | `60` | Dias de inatividade antes de marcar como stale |
| `days-before-close` | `7` | Dias apos marcar stale antes de fechar |
| `stale-issue-message` | `Esta issue foi marcada como stale devido a inatividade. Sera fechada se nenhuma nova atividade ocorrer.` | Mensagem postada na issue marcada como stale |
| `stale-pr-message` | `Este PR foi marcado como stale devido a inatividade. Sera fechado se nenhuma nova atividade ocorrer.` | Mensagem postada no PR marcado como stale |

### `reusable-validate.yml`

| Input | Padrao | Descricao |
|---|---|---|
| `node-version` | `22` |  |
| `python-version` | `3.13` |  |
| `pnpm-version` | `latest` |  |
| `test-script` | `test` | Script do package.json executado na etapa de teste (padrao: test). |
| `lint-blocking` | `false` | true = falha do lint reprova o gate (padrao: so warning). |
| `strict-install` | `false` | true = lockfile desatualizado reprova em vez de cair no install nao-frozen. |
| `audit` | `true` | true = executa auditoria de seguranca de dependencias (npm/pnpm/yarn/bun, Python, Go, Rust). |
| `audit-level` | `high` | Nivel minimo de severidade para auditoria (low, moderate, high, critical). |
| `audit-blocking` | `false` | true = vulnerabilidade reprova o gate (padrao: false, apenas warning). |
| `install-ffmpeg` | `false` | true = instala ffmpeg antes da validacao (testes que renderizam midia). |
| `persist-credentials` | `false` | Manter o header de auth do checkout no .git/config. Default false: o validate-pr instala as dependencias do PR, e um postinstall malicioso leria esse header para usar o GITHUB_TOKEN (contents: read) do job. Ligue apenas se o repositorio tem dependencia `git+https://github.com/...` privada que precisa da credencial durante o install. |
