.PHONY: help dev install lint format typecheck test coverage check clean docker-build docker-up docker-down db-migrate db-upgrade

PYTHON ?= python
PIP ?= pip
PYTEST ?= pytest

help: ## 显示帮助信息
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ── 安装 ──

install: ## 安装项目依赖
	$(PIP) install -e ".[dev]"
	pre-commit install

install-prod: ## 仅安装生产依赖
	$(PIP) install -e .

# ── 开发 ──

dev: ## 以开发模式启动服务
	uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# ── 代码质量 ──

lint: ## 运行Lint检查
	ruff check src/ tests/

format: ## 格式化代码
	ruff format src/ tests/
	ruff check --fix src/ tests/

typecheck: ## 运行类型检查
	mypy src/ --ignore-missing-imports

check: lint typecheck ## 运行所有代码质量检查

# ── 测试 ──

test: ## 运行测试
	$(PYTEST) tests/ -v

test-unit: ## 运行单元测试
	$(PYTEST) tests/ -v -m "not integration"

coverage: ## 运行测试并生成覆盖率报告
	$(PYTEST) tests/ -v --cov=src --cov-report=html --cov-report=term-missing
	@echo "覆盖率报告已生成: htmlcov/index.html"

# ── 数据库 ──

db-migrate: ## 生成数据库迁移
	alembic revision --autogenerate -m "$(msg)"

db-upgrade: ## 执行数据库迁移
	alembic upgrade head

db-downgrade: ## 回滚数据库迁移
	alembic downgrade -1

db-history: ## 查看迁移历史
	alembic history

# ── Docker ──

docker-build: ## 构建Docker镜像
	docker build -t novel-creation-system .

docker-up: ## 启动Docker Compose服务
	docker-compose up -d

docker-down: ## 停止Docker Compose服务
	docker-compose down

docker-logs: ## 查看Docker日志
	docker-compose logs -f

docker-restart: ## 重启Docker Compose服务
	docker-compose restart

# ── 清理 ──

clean: ## 清理临时文件和缓存
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage dist build
	@echo "清理完成"
