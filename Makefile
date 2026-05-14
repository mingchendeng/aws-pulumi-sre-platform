.PHONY: install lint preview up destroy clean scan test format bootstrap

STACK ?= dev

# =============================================================================
# 开发命令
# =============================================================================

install:
	pip install -r requirements.txt
	pip install -r dashboard/requirements.txt

lint:
	ruff check src/ tests/ dashboard/src/ --fix
	ruff format src/ tests/ dashboard/src/

format:
	ruff format src/ tests/ dashboard/src/

clean:
	rm -rf __pycache__ .pytest_cache
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

# =============================================================================
# Pulumi 命令
# =============================================================================

select-stack:
	pulumi stack select $(STACK)

preview:
	pulumi preview --stack $(STACK) --diff

up:
	pulumi up --stack $(STACK) --yes

destroy:
	pulumi destroy --stack $(STACK) --yes

refresh:
	pulumi refresh --stack $(STACK) --yes

output:
	pulumi stack output --stack $(STACK)

# =============================================================================
# 堆栈管理
# =============================================================================

stack-init:
	pulumi stack init $(STACK)

stack-rm:
	pulumi stack rm $(STACK)

stack-list:
	pulumi stack ls

# =============================================================================
# 安全与质量
# =============================================================================

scan:
	checkov --directory . --framework pulumi --soft-fail --config-file policies/.checkov.yaml 2>/dev/null || true

scan-ci:
	checkov --directory . --framework pulumi

test:
	python -m pytest tests/ -v --tb=short

test-cov:
	python -m pytest tests/ -v --tb=short --cov=src

# =============================================================================
# 引导初始化
# =============================================================================

bootstrap:
	@echo "=== Bootstrapping Pulumi state backend ==="
	@bash scripts/bootstrap.sh

# =============================================================================
# 多环境部署
# =============================================================================

deploy-all:
	@for env in dev staging prod; do \
		echo "=== Deploying $$env ==="; \
		pulumi up --stack $$env --yes --skip-preview; \
	done

preview-all:
	@for env in dev staging prod; do \
		echo "=== Preview $$env ==="; \
		pulumi preview --stack $$env --diff; \
	done

# =============================================================================
# 仪表盘与可视化
# =============================================================================

dashboard-install:
	pip install -r dashboard/requirements.txt

dashboard:
	cd dashboard && python src/server.py

diagram:
	cd dashboard && python src/diagram.py

help:
	@echo "Usage:"
	@echo "  make install         Install dependencies"
	@echo "  make lint            Lint & format code (ruff)"
	@echo "  make preview         Preview stack changes (STACK=dev)"
	@echo "  make up              Deploy stack (STACK=dev)"
	@echo "  make destroy         Destroy stack (STACK=dev)"
	@echo "  make scan            Security scan with checkov"
	@echo "  make test            Run pytest tests"
	@echo "  make bootstrap       Bootstrap Pulumi S3 backend"
	@echo "  make deploy-all      Deploy all environments"
	@echo ""
	@echo "Dashboard:"
	@echo "  make dashboard-install  Install dashboard dependencies"
	@echo "  make dashboard          Start web dashboard (http://localhost:3333)"
	@echo "  make diagram            Generate architecture diagram (MMD)"
	@echo ""
	@echo "Variables:"
	@echo "  STACK                Stack name (default: dev)"
