# 部署指南

本文档介绍系统的三种部署方式。

## 方式一：Docker Compose（推荐）

适用于个人使用、小团队、私有化部署场景。

### 前提条件

- Docker 24.0+
- Docker Compose v2.0+
- 至少 16GB 内存
- 至少 50GB 可用磁盘空间

### 部署步骤

```bash
# 1. 克隆仓库
git clone https://github.com/your-org/novel-creation-system.git
cd novel-creation-system

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env 文件，配置以下必填项：
#   - LLM_API_KEY: LLM服务的API密钥
#   - APP_SECRET_KEY: JWT签名密钥（建议生成随机字符串）
#   - DB_PASSWORD: 数据库密码

# 3. 启动服务
docker-compose up -d

# 4. 查看服务状态
docker-compose ps

# 5. 访问服务
# API文档: http://localhost:8000/docs
# MinIO控制台: http://localhost:9001
```

### 服务端口

| 服务 | 端口 | 说明 |
|------|------|------|
| API服务 | 8000 | FastAPI应用 |
| PostgreSQL | 5432 | 数据库 |
| Redis | 6379 | 缓存 |
| Milvus | 19530 | 向量数据库 |
| MinIO | 9000/9001 | 对象存储 |

### 数据持久化

所有数据通过Docker Volume持久化：
- `postgres_data`: 数据库数据
- `redis_data`: 缓存数据
- `milvus_data`: 向量数据
- `minio_data`: 文件存储

### 备份

```bash
# 备份数据库
docker-compose exec postgres pg_dump -U novel_system novel_creation > backup.sql

# 恢复数据库
docker-compose exec -T postgres psql -U novel_system novel_creation < backup.sql
```

---

## 方式二：Kubernetes

适用于团队协作、云原生、弹性伸缩场景。

### 前提条件

- Kubernetes 1.28+
- kubectl
- Helm 3.0+ (可选)
- 至少 3 个节点，每节点 8GB+ 内存

### 部署步骤

```bash
# 1. 创建命名空间
kubectl apply -f k8s/namespace.yaml

# 2. 创建配置和密钥
# 先编辑 k8s/secrets.yaml，填入实际的密钥值
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secrets.yaml

# 3. 部署数据服务
# 注意：生产环境建议使用云数据库服务替代容器化部署
kubectl apply -f k8s/

# 4. 检查部署状态
kubectl get pods -n novel-creation

# 5. 查看服务
kubectl get svc -n novel-creation
```

### 弹性伸缩

系统配置了HPA（水平自动伸缩）：
- 最小副本数: 1
- 最大副本数: 5
- CPU阈值: 70%
- 内存阈值: 80%

### Ingress配置

编辑 `k8s/deployment.yaml` 中的Ingress规则，配置你的域名和TLS证书。

---

## 方式三：本地开发

适用于开发调试场景。

### 前提条件

- Python 3.11+
- PostgreSQL 16+
- Redis 7+

### 部署步骤

```bash
# 1. 创建虚拟环境
python -m venv .venv
source .venv/bin/activate

# 2. 安装依赖
pip install -e ".[dev]"

# 3. 配置环境变量
cp .env.example .env
# 编辑 .env，配置数据库和Redis连接信息

# 4. 执行数据库迁移
make db-upgrade

# 5. 启动服务
make dev
```

---

## LLM服务配置

### OpenAI

```env
LLM_PROVIDER=openai
LLM_API_KEY=sk-xxx
LLM_API_BASE=https://api.openai.com/v1
LLM_MODEL_NAME=gpt-4o
```

### 本地模型（Ollama）

```env
LOCAL_LLM_ENABLED=true
LOCAL_LLM_BASE_URL=http://localhost:11434
LOCAL_LLM_MODEL=llama3
```

### 其他服务商

系统通过LiteLLM支持多种LLM服务商，详见 [LiteLLM文档](https://docs.litellm.ai/)。

---

## 监控

### 健康检查

```bash
curl http://localhost:8000/api/v1/system/health
```

### 日志

```bash
# Docker Compose
docker-compose logs -f api-gateway

# Kubernetes
kubectl logs -f deployment/novel-creation-api -n novel-creation
```

---

## 常见问题

### Q: 服务启动失败怎么办？

检查日志：`docker-compose logs api-gateway`

常见原因：
1. 数据库未就绪 → 等待数据库健康检查通过
2. 环境变量未配置 → 检查 `.env` 文件
3. 端口冲突 → 修改端口映射

### Q: LLM调用超时？

1. 检查网络连接
2. 增加 `LLM_TIMEOUT` 值
3. 考虑使用本地模型
