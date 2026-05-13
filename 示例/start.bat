@echo off
chcp 65001 >nul
setlocal

echo ═══════════════════════════════════════════════
echo   小说创作系统 - 本地部署启动脚本
echo ═══════════════════════════════════════════════
echo.

set PROJECT_DIR=%~dp0..

echo [1/4] 检查 Python 环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到 Python，请先安装 Python 3.11+
    pause
    exit /b 1
)
echo      Python 已就绪

echo.
echo [2/4] 安装项目依赖...
cd /d "%PROJECT_DIR%"
pip install -e . 2>nul
if errorlevel 1 (
    echo      使用 pip 直接安装依赖...
    pip install fastapi uvicorn pydantic pydantic-settings sqlalchemy alembic asyncpg redis httpx litellm pymilvus minio python-jose passlib python-multipart websockets structlog tenacity tiktoken aiofiles
)
echo      依赖安装完成

echo.
echo [3/4] 设置环境变量...
if not exist "%PROJECT_DIR%\.env" (
    copy "%~dp0.env" "%PROJECT_DIR%\.env" >nul
    echo      已复制 .env 配置文件
) else (
    echo      .env 文件已存在，跳过
)

echo.
echo [4/4] 启动服务...
echo ═══════════════════════════════════════════════
echo   服务启动后访问地址:
echo   API 文档: http://localhost:8000/docs
echo   健康检查: http://localhost:8000/api/v1/system/health
echo   系统配置: http://localhost:8000/api/v1/system/config
echo ═══════════════════════════════════════════════
echo.

cd /d "%PROJECT_DIR%"
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload

pause
