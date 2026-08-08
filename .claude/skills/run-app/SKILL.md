---
name: run-app
description: 启动 LangChain RAG 开发服务器 — 检查环境、启动前后端、验证运行状态
---

# 启动应用技能

当用户说"启动应用""运行项目""跑起来""打开项目"等时，按以下流程执行。

## 项目架构

- 后端：Python/FastAPI，conda 环境 `langchain-rag`，端口 8001
- 前端：React/Vite，端口 5173
- 一键启动：`start.bat`

## 执行流程

### 第 1 步：确认 Conda 环境

```bash
conda info --envs | grep langchain-rag
```
- ✅ 存在 → 跳到第 2 步
- ❌ 不存在 → `conda create -n langchain-rag python=3.11 -y`，然后 `pip install -r backend/requirements.txt`

### 第 2 步：确认依赖

```bash
conda run -n langchain-rag python -c "import fastapi, langchain; print('Deps OK')"
ls frontend/node_modules/.package-lock.json 2>/dev/null && echo "npm deps OK"
```

- ❌ Python 依赖缺失 → `conda run -n langchain-rag pip install -r backend/requirements.txt`
- ❌ npm 依赖缺失 → `cd frontend && npm install`

### 第 3 步：清理旧进程

```bash
for port in 8001 5173; do
  netstat -ano 2>/dev/null | grep ":$port" | grep "LISTENING" | awk '{print $5}' | while read pid; do taskkill //F //PID $pid 2>/dev/null; done
done
```

### 第 4 步：启动服务

```bash
cd backend && conda run -n langchain-rag python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```
```bash
cd frontend && npx vite --host
```

两个服务都以后台方式运行。

### 第 5 步：验证

```bash
sleep 8 && curl -s http://127.0.0.1:8001/
curl -s -o /dev/null -w "%{http_code}" http://localhost:5173/
```

成功后：
> "服务已启动！后端: http://localhost:8001 | 前端: http://localhost:5173 | 管理员: admin / 123456"

## 禁止行为

- ❌ 不检查环境就直接启动
- ❌ 启动失败不告知用户
- ❌ 旧进程未清理导致端口冲突
