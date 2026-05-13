# 小说创作系统 - 本地部署示例

## 快速启动

### 方式一：直接运行（已安装 Python 3.11+）

```bash
# Windows
start.bat

# Linux/Mac
chmod +x start.sh && ./start.sh
```

### 方式二：Docker Compose（需安装 Docker）

```bash
docker compose up -d
```

## 访问地址

服务启动后，可通过以下地址访问：

| 功能 | 地址 |
|------|------|
| API 交互文档 (Swagger) | http://localhost:8000/docs |
| API 文档 (ReDoc) | http://localhost:8000/redoc |
| 健康检查 | http://localhost:8000/api/v1/system/health |
| 系统配置 | http://localhost:8000/api/v1/system/config |
| WebSocket 流式 | ws://localhost:8000/ws/stream/{client_id} |

## API 端点一览

### 认证
- `POST /api/v1/auth/register` - 用户注册
- `POST /api/v1/auth/login` - 用户登录

### 项目管理
- `POST /api/v1/projects` - 创建项目
- `GET /api/v1/projects` - 项目列表
- `GET /api/v1/projects/{id}` - 项目详情

### 工作流
- `POST /api/v1/workflows/start?project_id={id}` - 启动创作工作流
- `GET /api/v1/workflows/{id}/status` - 查询工作流状态
- `POST /api/v1/workflows/{id}/cancel` - 取消工作流

### Agent 管理
- `GET /api/v1/agents` - Agent 列表
- `POST /api/v1/agents/{agent_id}/execute` - 执行指定 Agent

### 知识库
- `POST /api/v1/knowledge/documents` - 上传文档
- `POST /api/v1/knowledge/search` - 语义搜索

## 配置说明

编辑 `.env` 文件配置各项参数：

- `LLM_API_KEY` - 大模型 API Key（必填）
- `LLM_PROVIDER` - 模型提供商（openai/azure/anthropic/zhipu/qwen/ollama）
- `DB_*` - PostgreSQL 数据库配置
- `REDIS_*` - Redis 缓存配置

## 注意事项

1. 首次运行需要配置 `LLM_API_KEY`，否则 Agent 无法调用大模型
2. PostgreSQL 和 Redis 为可选依赖，缺失时系统以降级模式运行
3. 生产环境请修改 `APP_SECRET_KEY` 为随机密钥
