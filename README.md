# 📚 LangChain RAG 企业级知识库问答系统

基于 **LangChain + 阿里云通义千问** 的电商商品知识库智能问答系统。

## 功能特性

- 🔐 **用户认证**：注册/登录/JWT/修改密码，管理员权限隔离
- 📁 **知识库管理**：支持 PDF/Word/Excel/CSV/JSON/Markdown/TXT 上传，自动解析、分块、向量化
- 🤖 **RAG 智能问答**：混合检索（稠密+稀疏）+ Cross-Encoder 精排 + 阈值拒答 + 引用溯源，回答中展示知识库来源
- 🛡️ **安全与治理**：动作/注入意图拦截；文档版本元数据硬过滤，避免新旧政策串答
- 💬 **多用户多会话**：独立会话管理，历史记录持久化
- ⚡ **企业级优化**：语义缓存、流式输出、异步文档处理、API 限流

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | React 18 + TypeScript + Ant Design 5 + Vite |
| 后端 | Python FastAPI + LangChain + LangChain Community |
| 数据库 | SQLite (SQLAlchemy) + ChromaDB (向量存储) |
| LLM | 阿里云通义千问（qwen-plus 文本 / qwen3-vl-plus 多模态） |
| Rerank | DashScope `qwen3.7-text-rerank`（Cross-Encoder） |
| Embedding | text-embedding-v4 (1024维) |

## 快速开始

### 前置要求

- Python 3.11+（推荐 Anaconda）
- Node.js 20+
- 阿里云 DashScope API Key ([获取地址](https://dashscope.console.aliyun.com/apiKey))

### 1. 配置

```bash
# 编辑 .env 文件，填入你的 API Key
DASHSCOPE_API_KEY=sk-your-api-key-here
```

### 2. 安装依赖

```bash
# 创建 conda 环境
conda create -n langchain-rag python=3.11 -y
conda activate langchain-rag

# 安装 Python 依赖
cd backend
pip install -r requirements.txt

# 安装前端依赖
cd ../frontend
npm install
```

### 3. 启动

```bash
# Windows 一键启动
start.bat

# 或分别启动：
# 终端1 - 后端 (http://localhost:8001)
cd backend && python run.py

# 终端2 - 前端 (http://localhost:5173)
cd frontend && npm run dev
```

### 4. 访问

- 前端：http://localhost:5173
- API 文档：http://localhost:8001/docs
- 默认管理员：`admin` / `123456`

## 项目结构

```
langchain-rag/
├── start.bat              # Windows 一键启动
├── .env                   # 环境变量配置
├── data/                  # 运行时数据（SQLite + ChromaDB + 上传文件）
├── backend/
│   ├── requirements.txt
│   ├── run.py
│   └── app/
│       ├── main.py         # FastAPI 入口
│       ├── config.py       # 配置管理
│       ├── database.py     # SQLAlchemy 异步引擎
│       ├── models/         # 数据库模型
│       ├── schemas/        # Pydantic 请求/响应
│       ├── api/            # API 路由
│       ├── services/       # 业务逻辑
│       ├── rag/            # RAG 核心模块
│       │   ├── embeddings.py   # 向量化
│       │   ├── vector_store.py # ChromaDB 封装
│       │   ├── retriever.py    # 混合检索 + hybrid_rerank
│       │   ├── reranker.py     # DashScope Cross-Encoder 精排
│       │   └── chain.py        # LCEL RAG Chain
│       └── utils/           # 工具函数
└── frontend/
    └── src/
        ├── pages/          # 页面组件
        ├── components/     # UI 组件
        ├── api/            # API 请求层
        └── stores/         # Zustand 状态管理
```

## 核心 RAG 链路

```
用户问题
  ↓ 安全意图拦截（动作/角色扮演/注入 → 固定拒答）
  ↓ 版本意图解析（当前 / 旧版 / 草案 / 指定年份）
  ↓ 混合检索（ChromaDB 稠密 + BM25 稀疏，均应用版本硬过滤）
  ↓ RRF 融合
  ↓ Cross-Encoder 精排（qwen3.7-text-rerank，top20 → top5）
  ↓ 阈值拒答（低相关度直接返回固定话术，不调用 LLM）
  ↓ Prompt 组装（上下文 + 历史 + 问题）
  ↓ 通义千问生成回答（标注引用来源 [ref:0]）
  ↓ 引用提取 & 返回给前端展示
```

## 支持的文档格式

- PDF (.pdf) — 产品手册、规格书
- Word (.docx) — 产品说明文档
- Excel (.xlsx) — 价格表、规格参数表
- CSV (.csv) — 商品数据批量导入
- Markdown (.md) — FAQ、知识库文章
- JSON (.json) — 结构化商品数据
- 纯文本 (.txt)
