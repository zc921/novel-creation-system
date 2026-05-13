# 全流程小说与配套剧本创作多Agent系统

> 基于11个分工明确的专属Agent，通过多智能体协作完成从策划到成品的全链路小说与剧本创作。集成Dramatica叙事理论、P0-P4提示词分层系统、多候选评分、四层记忆架构与12维度质量审计。

[![CI](https://github.com/your-org/novel-creation-system/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/novel-creation-system/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://docs.astral.sh/ruff/)

---

## 目录

- [核心特性](#核心特性)
- [系统架构](#系统架构)
- [Agent分工](#agent分工)
- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [API接口](#api接口)
- [项目结构](#项目结构)
- [开发指南](#开发指南)
- [部署方案](#部署方案)
- [合规说明](#合规说明)
- [常见问题](#常见问题)
- [贡献指南](#贡献指南)
- [许可证](#许可证)
- [联系方式](#联系方式)

---

## 核心特性

### V3.0 核心升级

- **P0-P4提示词分层系统**：五级优先级分层 + 7层AI痕迹消除 + Show Don't Tell写作技法 + 反合理化约束
- **多候选评分生成**：生成N个候选版本，6维纯规则评分，段落级樱桃采摘选择最佳
- **四层记忆架构(L1-L4)**：会话工作记忆 → 项目运行记忆 → 结构治理记忆 → 宪法记忆，消歧优先级L4>L3>L2>L1
- **一致性校验系统**：6维度后生成校验（章纲覆盖率/伏笔使用/世界观冲突/角色一致性/时间线/场景连续性）
- **章节管道命令**：8种命令（next/expand/fine/rewrite/simplify/continue/review/audit）

### 质量保障体系

| 维度 | 说明 |
|------|------|
| 多候选生成 | 生成3个候选版本，段落级樱桃采摘选择最佳 |
| 7层AI去味 | 零容忍词/套话转折/心理直述/总结腔/段落等长/集体反应/机械动作 |
| 6维评分 | 情节连贯性/角色一致性/文笔质量/大纲遵循度/对话丰富度/AI腔检测 |
| 12维质量审计 | 语言3维+叙事3维+结构3维+AI痕迹3维，SABCD等级评定 |
| 6维一致性校验 | 章纲覆盖率/伏笔使用/世界观冲突/角色一致性/时间线/场景连续性 |

### 叙事理论集成

- **Dramatica四线叙事结构**：整体故事线(OS)、主角故事线(MC)、影响角色故事线(IC)、关系故事线(RS)
- **8种角色原型**：Protagonist、Antagonist、Guardian、Contagonist、Reason、Emotion、Sidekick、Skeptic
- **故事驱动力分析**：目标驱动/需求驱动、故事限制、结局类型

---

## 系统架构

```
┌─────────────────────────────────────────────────┐
│              接入层 (Access Layer)                │
│   Web前端 / API Gateway / SDK / WebSocket        │
└──────────────────────┬──────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────┐
│            编排层 (Orchestration Layer)           │
│   Workflow Engine / Agent Registry / Compliance   │
└──────────────────────┬──────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────┐
│            能力层 (Capability Layer)              │
│   LLM Service / Knowledge Base / External APIs   │
└──────────────────────┬──────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────┐
│              数据层 (Data Layer)                  │
│   PostgreSQL / Redis / Milvus / MinIO            │
└─────────────────────────────────────────────────┘
```

### 技术栈

| 层级 | 技术 |
|------|------|
| Web框架 | FastAPI |
| 工作流引擎 | 自研状态机 |
| LLM适配 | LiteLLM |
| Agent框架 | 自研BaseAgent |
| 关系数据库 | PostgreSQL + SQLAlchemy |
| 缓存 | Redis |
| 向量数据库 | Milvus |
| 对象存储 | MinIO |
| 认证 | JWT (python-jose) |
| 日志 | structlog |
| 容器化 | Docker + K8s |
| CI/CD | GitHub Actions |

---

## Agent分工

系统包含11个分工明确的专属Agent：

| Agent | 职责 | 输出 |
|-------|------|------|
| **策划Agent** | 接收用户指令，结合市场热点与Dramatica理论，生成创作大纲 | 核心大纲（含四线叙事结构） |
| **架构Agent** | 生成世界观、角色（含Dramatica原型）、势力、场景等全量设定 | 全量设定 + 卷纲章纲 |
| **写手Agent** | 依据设定与章纲，遵循叙事线推进要求，生成小说章节正文 | 初始章节内容 |
| **去AI味Agent** | 消除AI模板感，强化角色原型特征，注入人工创作质感 | 优化章节内容 |
| **审核Agent** | 三重审核：Dramatica叙事一致性 + 内容一致性 + 合规性 | 审核结果（含文学质量评分） |
| **改编Agent** | 小说章节 → 专业剧本改编，通过视觉语言强化原型特征 | 配套剧本 |
| **编辑Agent** | 整体评估市场适配性与爆款潜力，含Dramatica结构完整性评估 | 评估报告 + 优化建议 |
| **记忆Agent** | 四层记忆架构(L1-L4)管理，伏笔生命周期追踪 | 角色状态 + 伏笔追踪 + 矛盾预警 |
| **质量Agent** | 12维度文学质量审计，AI痕迹检测，生成SABCD等级评定 | 质量报告 + 改进建议 |
| **多候选评分Agent** | 生成多候选版本，6维纯规则评分，选择最佳版本 | 最佳候选 + 评分详情 |
| **一致性校验Agent** | 6维度后生成校验，确保内容与整体叙事一致 | 一致性报告 + 问题清单 |

### 章节处理流水线

```
写手Agent → 去AI味Agent → 审核Agent → [质量审计Agent] → [记忆管理Agent] → 改编Agent
                                              ↓ (低于阈值时)
                                         质量修订循环
```

---

## 快速开始

### 环境要求

- Python 3.11+
- PostgreSQL 16+
- Redis 7+
- Docker & Docker Compose (推荐)

### 方式一：Docker Compose（推荐）

```bash
# 1. 克隆仓库
git clone https://github.com/your-org/novel-creation-system.git
cd novel-creation-system

# 2. 复制并编辑环境变量
cp .env.example .env
# 编辑 .env，至少配置 LLM_API_KEY

# 3. 一键启动
docker-compose up -d

# 4. 访问 API 文档
# Windows: start http://localhost:8000/docs
# macOS: open http://localhost:8000/docs
# Linux: xdg-open http://localhost:8000/docs
```

### 方式二：本地开发

```bash
# 1. 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 2. 安装依赖
pip install -e ".[dev]"

# 3. 配置环境变量
cp .env.example .env
# 编辑 .env

# 4. 执行数据库迁移
make db-upgrade

# 5. 启动服务
make dev
# 或直接运行
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### 方式三：Kubernetes

```bash
# 1. 创建命名空间
kubectl apply -f k8s/namespace.yaml

# 2. 创建配置和密钥
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secrets.yaml

# 3. 部署所有服务
kubectl apply -f k8s/

# 4. 检查部署状态
kubectl get pods -n novel-creation
```

---

## 配置说明

### 环境变量

系统通过 `.env` 文件进行配置，主要配置项包括：

```bash
# ═══════════════════════════════════════════════
# 系统配置
# ═══════════════════════════════════════════════
APP_NAME=novel-creation-system
APP_ENV=production                    # production/development
APP_DEBUG=false
APP_HOST=0.0.0.0
APP_PORT=8000
APP_SECRET_KEY=change-me-to-a-random-secret-key

# ═══════════════════════════════════════════════
# 数据库配置 (PostgreSQL)
# ═══════════════════════════════════════════════
DB_HOST=localhost
DB_PORT=5432
DB_USER=novel_system
DB_PASSWORD=change-me
DB_NAME=novel_creation

# ═══════════════════════════════════════════════
# Redis配置
# ═══════════════════════════════════════════════
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=

# ═══════════════════════════════════════════════
# LLM服务配置
# ═══════════════════════════════════════════════
# 支持: openai, azure, anthropic, zhipu, qwen, ollama
LLM_PROVIDER=openai
LLM_API_KEY=sk-xxx
LLM_API_BASE=https://api.openai.com/v1
LLM_MODEL_NAME=gpt-4o
LLM_TEMPERATURE=0.7
LLM_MAX_TOKENS=4096

# 本地模型配置 (私有化部署时使用)
LOCAL_LLM_ENABLED=false
LOCAL_LLM_BASE_URL=http://localhost:11434
LOCAL_LLM_MODEL=llama3

# ═══════════════════════════════════════════════
# 向量数据库配置 (Milvus)
# ═══════════════════════════════════════════════
MILVUS_HOST=localhost
MILVUS_PORT=19530
MILVUS_COLLECTION=knowledge_base

# ═══════════════════════════════════════════════
# 对象存储配置 (MinIO)
# ═══════════════════════════════════════════════
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET=novel-creation

# ═══════════════════════════════════════════════
# 合规配置
# ═══════════════════════════════════════════════
COMPLIANCE_ENABLED=true
COMPLIANCE_SENSITIVE_WORDS_FILE=config/sensitive_words.txt
COMPLIANCE_MAX_RETRY=3

# ═══════════════════════════════════════════════
# 系统限制配置
# ═══════════════════════════════════════════════
MAX_CONCURRENT_USERS=5
MAX_CHAPTER_WORD_COUNT=8000
MIN_CHAPTER_WORD_COUNT=2000
MAX_CHAPTERS_PER_VOLUME=50
MAX_VOLUMES=20
```

### LLM服务配置

系统通过LiteLLM支持多种LLM服务商：

| 服务商 | 配置示例 |
|--------|----------|
| OpenAI | `LLM_PROVIDER=openai`, `LLM_API_KEY=sk-xxx` |
| Azure | `LLM_PROVIDER=azure`, `LLM_API_BASE=https://xxx.openai.azure.com/` |
| Anthropic | `LLM_PROVIDER=anthropic`, `LLM_API_KEY=sk-ant-xxx` |
| 智谱AI | `LLM_PROVIDER=zhipu`, `LLM_API_KEY=xxx` |
| 通义千问 | `LLM_PROVIDER=qwen`, `LLM_API_KEY=xxx` |
| Ollama | `LOCAL_LLM_ENABLED=true`, `LOCAL_LLM_MODEL=llama3` |

### 工作流配置

启动创作工作流时可配置以下参数：

```json
{
  "custom_prompt": "创作指令",
  "writer_prompt": "写作风格",
  "humanizer_prompt": "去AI味风格",
  "script_format": "web_drama",
  "config": {
    "genre": "fantasy",
    "quality_threshold": 75,
    "max_quality_retry": 3,
    "enable_memory_tracking": true,
    "enable_quality_audit": true
  }
}
```

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `custom_prompt` | 创作指令 | - |
| `writer_prompt` | 写作风格 | - |
| `humanizer_prompt` | 去AI味风格 | - |
| `script_format` | 剧本格式 | `web_drama` |
| `config.genre` | 小说类型 | `fantasy` |
| `config.quality_threshold` | 质量阈值(0-100) | `70` |
| `config.max_quality_retry` | 质量不达标最大重试次数 | `2` |
| `config.enable_memory_tracking` | 启用记忆追踪 | `true` |
| `config.enable_quality_audit` | 启用质量审计 | `true` |

---

## API接口

启动服务后访问 [http://localhost:8000/docs](http://localhost:8000/docs) 查看完整的Swagger文档。

### 核心接口

```
# 系统健康检查
GET    /api/v1/system/health

# 用户认证
POST   /api/v1/auth/register          # 用户注册
POST   /api/v1/auth/login             # 用户登录

# 项目管理
POST   /api/v1/projects               # 创建项目
GET    /api/v1/projects               # 获取项目列表

# 工作流管理
POST   /api/v1/workflows/start        # 启动创作工作流
GET    /api/v1/workflows/{id}/status  # 查询工作流进度
POST   /api/v1/workflows/{id}/cancel  # 取消工作流

# Agent调用
POST   /api/v1/agents/{id}/execute    # 独立调用Agent

# 知识库管理
POST   /api/v1/knowledge/documents    # 上传知识文档
POST   /api/v1/knowledge/search       # 知识检索
```

### 使用示例

```bash
# 注册用户
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "author1", "email": "author@example.com", "password": "securepass123"}'

# 登录获取Token
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "author1", "password": "securepass123"}'

# 创建项目
curl -X POST http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"title": "我的小说", "genre": "fantasy"}'

# 启动创作工作流
curl -X POST "http://localhost:8000/api/v1/workflows/start?project_id=<id>" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "custom_prompt": "写一部关于少年修炼的玄幻小说",
    "writer_prompt": "华丽",
    "config": {
      "quality_threshold": 75,
      "max_quality_retry": 3,
      "enable_memory_tracking": true,
      "enable_quality_audit": true
    }
  }'

# 查询工作流状态
curl -X GET "http://localhost:8000/api/v1/workflows/<workflow_id>/status" \
  -H "Authorization: Bearer <token>"

# 健康检查
curl http://localhost:8000/api/v1/system/health
```

---

## 项目结构

```
novel-creation-system/
├── src/
│   ├── main.py                         # FastAPI应用入口
│   ├── config/                         # 配置管理与Prompt模板
│   │   ├── settings.py                 # 环境变量配置
│   │   ├── prompts.py                  # Agent提示词模板
│   │   └── prompt_engine.py            # 提示词工程引擎
│   ├── models/                         # 数据模型与Schema
│   │   ├── entities.py                 # 数据库实体
│   │   ├── schemas.py                  # Pydantic Schema
│   │   └── database.py                 # 数据库连接
│   ├── agents/                         # 11个专属Agent实现
│   │   ├── base.py                     # Agent基类
│   │   ├── planner.py                  # 策划Agent（含Dramatica理论）
│   │   ├── architect.py                # 架构Agent（含角色原型体系）
│   │   ├── writer.py                   # 写手Agent（含叙事线写作指导）
│   │   ├── humanizer.py                # 去AI味Agent（含原型强化）
│   │   ├── reviewer.py                 # 审核Agent（三重审核机制）
│   │   ├── adapter.py                  # 改编Agent
│   │   ├── editor.py                   # 编辑Agent
│   │   ├── memory.py                   # 记忆Agent（四层记忆架构）
│   │   ├── quality.py                  # 质量Agent（12维度审计）
│   │   ├── candidate_scorer.py         # 多候选评分Agent
│   │   └── consistency_checker.py      # 一致性校验Agent
│   ├── workflow/                       # 工作流引擎
│   │   └── engine.py                   # 流水线与章节管道命令
│   ├── compliance/                     # 合规校验模块
│   │   └── gateway.py                  # 三层合规网关
│   ├── services/                       # 基础服务
│   │   ├── llm_service.py              # LLM调用服务
│   │   ├── knowledge_service.py        # 知识库服务
│   │   └── hotdata_service.py          # 热点数据服务
│   ├── api/                            # API路由与中间件
│   │   ├── routes/                     # 路由模块
│   │   │   ├── auth.py                 # 认证路由
│   │   │   ├── projects.py             # 项目路由
│   │   │   ├── workflows.py            # 工作流路由
│   │   │   ├── agents.py               # Agent路由
│   │   │   └── knowledge.py            # 知识库路由
│   │   ├── deps.py                     # 依赖注入
│   │   └── middleware.py               # 中间件
│   └── utils/                          # 工具函数
│       ├── helpers.py                  # 辅助函数
│       └── logger.py                   # 日志配置
├── tests/                              # 单元测试
│   ├── test_agents.py                  # Agent测试
│   └── test_compliance.py              # 合规测试
├── k8s/                                # Kubernetes部署配置
│   ├── namespace.yaml                  # 命名空间
│   ├── configmap.yaml                  # 配置映射
│   ├── secrets.yaml                    # 密钥
│   ├── deployment.yaml                 # 部署配置
│   └── hpa.yaml                        # 水平自动伸缩
├── alembic/                            # 数据库迁移
│   ├── versions/                       # 迁移版本
│   ├── env.py                          # 迁移环境
│   └── script.py.mako                  # 迁移模板
├── config/                             # 运行时配置
│   └── sensitive_words.txt             # 敏感词库
├── scripts/                            # 脚本工具
│   └── start.sh                        # 启动脚本
├── docs/                               # 文档
│   ├── architecture.md                 # 架构文档
│   └── deployment.md                   # 部署文档
├── .github/                            # GitHub配置
│   ├── workflows/                      # CI/CD工作流
│   ├── ISSUE_TEMPLATE/                 # Issue模板
│   ├── PULL_REQUEST_TEMPLATE.md        # PR模板
│   ├── dependabot.yml                  # 依赖更新
│   └── CODEOWNERS                      # 代码所有者
├── CHANGELOG.md                        # 更新日志
├── CONTRIBUTING.md                     # 贡献指南
├── CODE_OF_CONDUCT.md                  # 行为准则
├── SECURITY.md                         # 安全策略
├── ITERATION_REPORT.md                 # 迭代报告
├── docker-compose.yml                  # Docker Compose配置
├── Dockerfile                          # Docker镜像构建
├── Makefile                            # 常用命令
├── pyproject.toml                      # 项目配置
├── alembic.ini                         # Alembic配置
├── .env.example                        # 环境变量示例
├── .gitignore                          # Git忽略规则
├── .dockerignore                       # Docker忽略规则
├── .editorconfig                       # 编辑器配置
└── .pre-commit-config.yaml             # Pre-commit配置
```

---

## 开发指南

### 安装开发环境

```bash
# 克隆仓库
git clone https://github.com/your-org/novel-creation-system.git
cd novel-creation-system

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 安装依赖（包含开发依赖）
pip install -e ".[dev]"

# 安装pre-commit hooks
pre-commit install

# 复制环境变量
cp .env.example .env
```

### 常用命令

```bash
# 查看所有可用命令
make help

# 启动开发服务器
make dev

# 运行测试
make test

# 运行单元测试（排除集成测试）
make test-unit

# 生成覆盖率报告
make coverage

# Lint检查
make lint

# 格式化代码
make format

# 类型检查
make typecheck

# 运行所有代码质量检查
make check

# 数据库迁移
make db-migrate msg="add new table"
make db-upgrade
make db-downgrade

# Docker操作
make docker-build
make docker-up
make docker-down
make docker-logs

# 清理临时文件
make clean
```

### 代码质量工具

| 工具 | 用途 | 命令 |
|------|------|------|
| Ruff | 代码格式化与Lint | `make format` / `make lint` |
| mypy | 类型检查 | `make typecheck` |
| pytest | 测试框架 | `make test` |
| pre-commit | 提交前检查 | 自动运行 |
| coverage | 测试覆盖率 | `make coverage` |

### 数据库迁移

```bash
# 生成迁移文件
alembic revision --autogenerate -m "description"

# 执行迁移
alembic upgrade head

# 回滚迁移
alembic downgrade -1

# 查看迁移历史
alembic history
```

---

## 部署方案

### 方式一：Docker Compose（推荐）

适用于个人使用、小团队、私有化部署场景。

```bash
# 1. 配置环境变量
cp .env.example .env
# 编辑 .env，配置以下必填项：
#   - LLM_API_KEY: LLM服务的API密钥
#   - APP_SECRET_KEY: JWT签名密钥
#   - DB_PASSWORD: 数据库密码

# 2. 启动服务
docker-compose up -d

# 3. 查看服务状态
docker-compose ps

# 4. 访问服务
# API文档: http://localhost:8000/docs
# MinIO控制台: http://localhost:9001
```

**服务端口：**

| 服务 | 端口 | 说明 |
|------|------|------|
| API服务 | 8000 | FastAPI应用 |
| PostgreSQL | 5432 | 数据库 |
| Redis | 6379 | 缓存 |
| Milvus | 19530 | 向量数据库 |
| MinIO | 9000/9001 | 对象存储 |

### 方式二：Kubernetes

适用于团队协作、云原生、弹性伸缩场景。

```bash
# 1. 创建命名空间
kubectl apply -f k8s/namespace.yaml

# 2. 创建配置和密钥
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secrets.yaml

# 3. 部署所有服务
kubectl apply -f k8s/

# 4. 检查部署状态
kubectl get pods -n novel-creation
```

### 方式三：本地开发

```bash
# 1. 安装依赖
pip install -e ".[dev]"

# 2. 配置环境变量
cp .env.example .env

# 3. 执行数据库迁移
make db-upgrade

# 4. 启动服务
make dev
```

详见 [部署文档](docs/deployment.md)。

---

## 合规说明

系统内置三层合规校验机制，所有生成内容必须符合中国相关法律法规：

```
内容生成 → 第一层: 敏感词快速过滤
              │ (通过)
              ▼
         第二层: LLM语义级合规审核
              │ (通过)
              ▼
         第三层: 全文通审 + 人工抽检
              │ (通过)
              ▼
         最终输出
```

- **第一层**：敏感词快速过滤（前置拦截）
- **第二层**：LLM语义级合规审核（深度审核）
- **第三层**：全文通审 + 人工抽检（最终兜底）

---

## 常见问题

### Q: 服务启动失败怎么办？

**检查日志：**
```bash
# Docker Compose
docker-compose logs api-gateway

# Kubernetes
kubectl logs -f deployment/novel-creation-api -n novel-creation
```

**常见原因：**
1. 数据库未就绪 → 等待数据库健康检查通过
2. 环境变量未配置 → 检查 `.env` 文件
3. 端口冲突 → 修改端口映射
4. 依赖服务未启动 → 确保 PostgreSQL、Redis 等服务正常运行

### Q: LLM调用超时？

1. 检查网络连接
2. 增加 `LLM_TIMEOUT` 值（默认120秒）
3. 考虑使用本地模型（Ollama）

### Q: 如何使用本地模型？

```bash
# 安装Ollama
curl -fsSL https://ollama.com/install.sh | sh

# 拉取模型
ollama pull llama3

# 配置环境变量
LOCAL_LLM_ENABLED=true
LOCAL_LLM_BASE_URL=http://localhost:11434
LOCAL_LLM_MODEL=llama3
```

### Q: 如何备份数据？

```bash
# 备份数据库
docker-compose exec postgres pg_dump -U novel_system novel_creation > backup.sql

# 恢复数据库
docker-compose exec -T postgres psql -U novel_system novel_creation < backup.sql
```

### Q: 如何扩展系统容量？

1. **垂直扩展**：增加服务器资源（CPU/内存）
2. **水平扩展**：使用Kubernetes HPA自动伸缩
3. **数据库优化**：调整连接池大小（`DB_POOL_SIZE`、`DB_MAX_OVERFLOW`）
4. **并发控制**：调整 `MAX_CONCURRENT_USERS` 参数

### Q: 支持哪些LLM服务商？

系统通过LiteLLM支持多种LLM服务商，包括：
- OpenAI (GPT-4o, GPT-4, GPT-3.5)
- Azure OpenAI
- Anthropic (Claude)
- 智谱AI (GLM-4)
- 通义千问 (Qwen)
- Ollama (本地模型)

详见 [LiteLLM文档](https://docs.litellm.ai/)。

---

## 贡献指南

欢迎贡献！请先阅读 [贡献指南](CONTRIBUTING.md)。

### 快速贡献流程

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feature/amazing-feature`
3. 提交修改：`git commit -m 'feat: add amazing feature'`
4. 推送分支：`git push origin feature/amazing-feature`
5. 创建 Pull Request

### 代码规范

- 使用 Ruff 进行代码格式化和Lint
- 使用 mypy 进行类型检查
- 运行 `make check` 确保所有检查通过
- 新功能必须附带单元测试
- Bug修复必须附带回归测试

### 提交信息格式

使用 [Conventional Commits](https://www.conventionalcommits.org/) 格式：

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

类型说明：
- `feat`: 新功能
- `fix`: Bug修复
- `docs`: 文档更新
- `style`: 代码格式调整（不影响逻辑）
- `refactor`: 代码重构
- `test`: 测试相关
- `chore`: 构建/工具链相关

---

## 许可证

本项目基于 [MIT License](LICENSE) 开源。

---

## 联系方式

- **Issues**: [GitHub Issues](https://github.com/your-org/novel-creation-system/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-org/novel-creation-system/discussions)
- **安全漏洞**: [安全策略](SECURITY.md)
- **更新日志**: [CHANGELOG.md](CHANGELOG.md)
