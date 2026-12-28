.PHONY: lint test

PYTHON ?= python3
GITLEAKS ?= gitleaks

# Mesmos gates do job `lint` do CI. Requer actionlint e shellcheck no PATH
# (e `pip install pyyaml zizmor`): sem shellcheck o linter so avisa localmente.
lint:
	actionlint
	CI=1 $(PYTHON) .github/scripts/lint-actions.py
	shellcheck scripts/*.sh
	zizmor --offline --min-severity medium .
	$(PYTHON) .github/scripts/test-comments-scan.py
	$(PYTHON) .github/scripts/test-fleet-audit.py
	$(PYTHON) .github/scripts/test-auto-merge-billing.py
	$(PYTHON) .github/scripts/test-reusable-release.py
	$(PYTHON) .github/scripts/test-deploy-to-argocd.py
	$(PYTHON) .github/scripts/test-validate-pr-secrets.py
	@if grep -rnE --include=action.yml 'PM" test\b' .; then \
		echo "::error::use \"\$$PM\" run test: 'bun test' ignora o script do package.json"; exit 1; fi
	@if grep -rnE --include=action.yml 'node -e .*\?\.' .; then \
		echo "::error::optional chaining (?.) dentro de node -e quebra no Node 10"; exit 1; fi

# Regressoes locais + contrato do ruleset central (requer gitleaks no PATH).
test:
	$(PYTHON) .github/scripts/test-comments-scan.py
	$(PYTHON) .github/scripts/test-validate-pr-secrets.py
	$(PYTHON) .github/scripts/test-auto-merge-billing.py
	$(PYTHON) .github/scripts/test-reusable-release.py
	$(PYTHON) .github/scripts/test-deploy-to-argocd.py
	$(PYTHON) .github/scripts/test-fleet-audit.py
	$(PYTHON) .github/scripts/test-commit-lint.py
	$(PYTHON) testdata/assert.py $(GITLEAKS)
