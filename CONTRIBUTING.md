# 贡献指南

感谢你对本项目的关注！我们欢迎各种形式的贡献。

## 如何贡献

### 报告Bug

1. 在 [Issues](https://github.com/your-org/novel-creation-system/issues) 中搜索是否已有相同问题
2. 如果没有，使用 **Bug Report** 模板创建新Issue
3. 提供尽可能详细的信息：复现步骤、预期行为、实际行为、环境信息

### 提交功能请求

1. 使用 **Feature Request** 模板创建新Issue
2. 清晰描述你的需求和使用场景
3. 等待维护者讨论确认后再开始开发

### 提交代码

1. Fork 本仓库
2. 创建你的特性分支：`git checkout -b feature/amazing-feature`
3. 提交你的修改：`git commit -m 'feat: add amazing feature'`
4. 推送到分支：`git push origin feature/amazing-feature`
5. 创建 Pull Request

## 开发环境搭建

```bash
# 克隆你的Fork
git clone https://github.com/your-username/novel-creation-system.git
cd novel-creation-system

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate

# 安装开发依赖
pip install -e ".[dev]"

# 安装pre-commit hooks
pre-commit install

# 复制环境变量
cp .env.example .env
```

## 代码规范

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

### 代码风格

- 使用 Ruff 进行代码格式化和Lint
- 使用 mypy 进行类型检查
- 运行 `make check` 确保所有检查通过

### 测试要求

- 新功能必须附带单元测试
- Bug修复必须附带回归测试
- 确保 `make test` 通过
- 目标覆盖率：80%+

## Pull Request 规范

- 一个PR只解决一个问题
- 包含清晰的描述说明修改内容和原因
- 确保CI通过
- 关联相关Issue（使用 `Closes #123` 语法）
- 至少需要一位维护者审核

## 行为准则

请阅读并遵守 [行为准则](CODE_OF_CONDUCT.md)。

## 问题？

如有任何问题，欢迎在 [Discussions](https://github.com/your-org/novel-creation-system/discussions) 中提问。
