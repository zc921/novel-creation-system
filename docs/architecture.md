# 系统架构

## 分层架构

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

## Agent协作流程

```
用户请求
   │
   ▼
策划Agent → 架构Agent
   │            │
   │            ▼
   │     ┌── 章节循环 ──────────────────────┐
   │     │  写手Agent → 去AI味Agent → 审核Agent│
   │     │      ↑                    │       │
   │     │      └── 不通过 ──────────┘       │
   │     │           通过 ↓                   │
   │     │       改编Agent                    │
   │     └───────────────────────────────────┘
   │                    │
   ▼                    ▼
编辑Agent ← 最终评估
   │
   ▼
成品输出
```

## 数据模型

### 核心实体关系

```
User (1) ──→ (N) Project
Project (1) ──→ (1) Outline
Project (1) ──→ (N) Setting
Project (1) ──→ (N) Volume
Volume (1) ──→ (N) Chapter
Chapter (1) ──→ (N) Script
Project (1) ──→ (N) WorkflowRun
```

## 合规架构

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

## 技术栈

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
