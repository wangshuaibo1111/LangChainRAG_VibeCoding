---
name: rebuild-app
description: 重新构建项目 — 清理缓存、重新安装依赖、构建前端生产版本
---

# 重新构建应用技能

当用户说"重新构建""清理重建"等时，按以下流程执行。

## 执行流程

### 第 1 步：停止所有服务

```bash
for port in 8001 5173; do
  netstat -ano 2>/dev/null | grep ":$port" | grep "LISTENING" | awk '{print $5}' | while read pid; do taskkill //F //PID $pid 2>/dev/null; done
done
```

### 第 2 步：清理缓存

```bash
rm -rf backend/__pycache__ backend/app/**/__pycache__ backend/.pytest_cache
rm -rf frontend/node_modules/.vite frontend/dist
```

### 第 3 步：重新安装 Python 依赖

```bash
conda run -n langchain-rag pip install -r backend/requirements.txt
```

### 第 4 步：重新安装前端依赖

```bash
cd frontend && rm -rf node_modules && npm install
```

### 第 5 步：验证

```bash
conda run -n langchain-rag python -c "from app.main import app; print('Backend OK')"
cd frontend && npx tsc --noEmit && npx vite build
```

## 禁止行为

- ❌ 不停止旧进程就清理
- ❌ 构建失败不告知原因
