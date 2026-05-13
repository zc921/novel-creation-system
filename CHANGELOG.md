# 更新日志

本项目所有显著变更将记录在此文件。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.0.0] - 2026-05-08

### 新增

#### 核心系统
- 7个专属Agent：策划、架构、写手、去AI味、审核、改编、编辑
- 工作流引擎：支持全链路自动化创作流程
- 合规网关：三层合规校验机制

#### Agent功能
- **策划Agent**：市场热点分析、创作大纲生成
- **架构Agent**：世界观、角色、势力、场景全量设定生成
- **写手Agent**：小说章节正文生成，支持多风格/多视角
- **去AI味Agent**：消除AI模板感，可配置润色强度
- **审核Agent**：一致性审核 + 合规性审核双重校验
- **改编Agent**：小说 → 影视/网剧/短剧剧本改编
- **编辑Agent**：市场适配性评估、爆款潜力分析

#### API接口
- RESTful API：完整的项目管理、工作流管理接口
- WebSocket：流式内容生成推送
- Agent独立调用接口
- 知识库管理接口

#### 基础设施
- PostgreSQL数据库 + Alembic迁移
- Redis缓存
- Milvus向量数据库（知识库）
- MinIO对象存储

#### 部署
- Docker Compose私有化部署
- Kubernetes云原生部署
- GitHub Actions CI/CD

#### 开发工具
- Ruff代码格式化与Lint
- mypy类型检查
- pytest测试框架
- pre-commit hooks
