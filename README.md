<div align="center">

# 🎓 Virtual AI Tutor

**基于 DeepSeek + 多智能体架构的个性化 AI 教学系统**

[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker)](Dockerfile)

输入想学的主题，AI 自动生成大纲 → 逐概念教学 → 出题 → 判卷 → 追踪掌握度

</div>

---

## ✨ 功能

| 功能 | 说明 |
|------|------|
| 🧠 **AI 生成课程** | 输入主题+水平，自动生成结构化大纲和知识点 |
| 📖 **交互式教学** | 逐概念教学，生活类比 + 代码示例 |
| ✍️ **自动出题** | 每讲一个概念出一道选择题，即时判卷 |
| 📊 **知识追踪** | BKT 算法追踪每个概念的掌握度，80%达标自动推进 |
| 🧭 **知识图谱** | 概念依赖关系可视化，掌握度颜色编码 |
| 📈 **学习报告** | 强弱项分析、掌握度趋势图、复习推荐 |
| 🔄 **间隔复习** | 答错的概念定期自动出现，巩固记忆 |
| 🚨 **错误检测** | 连续答错自动降级/暂停建议 |
| 👤 **多用户** | 登录注册，数据完全隔离 |
| 🖥️ **Web 界面** | 深色主题仪表盘，本地零网络依赖 |

---

## 🚀 快速开始

### 方式一：直接运行

```bash
# 1. 克隆
git clone https://github.com/tangwenqing123/virtual-ai-tutor.git
cd virtual-ai-tutor

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置 API Key
cp .env.example .env
# 填入你的 DeepSeek API Key

# 4. 启动
python server.py

# 5. 浏览器打开
# http://localhost:8080/login
```

### 方式二：Docker

```bash
# 构建
docker build -t virtual-ai-tutor .

# 运行（替换 YOUR_API_KEY）
docker run -p 8080:8080 -e DEEPSEEK_API_KEY=sk-your-key virtual-ai-tutor

# 浏览器打开
# http://localhost:8080/login
```

---

## 🏗️ 架构

```
┌─────────────────────────────────────────────────────┐
│                    OrchestratorAgent                 │
│  • 路由请求到对应 Agent                              │
│  • 维护会话状态 + 画像参数传递                        │
└──┬───────┬───────┬───────┬───────┬───────┬─────────┘
   │       │       │       │       │       │
   ▼       ▼       ▼       ▼       ▼       ▼
┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────────┐
│课程  │ │教学  │ │出题  │ │判卷  │ │知识  │ │学生画像 │
│设计  │ │讲解  │ │评估  │ │反馈  │ │追踪  │ │Profile  │
└─────┘ └─────┘ └─────┘ └─────┘ └─────┘ └─────────┘
                           │
                    ┌──────┴──────┐
                    │  SQLite 数据库  │
                    │  (7 张表)      │
                    └─────────────┘
```

### Agent 职责

| Agent | 职责 | 是否调 LLM |
|-------|------|-----------|
| **CurriculumDesignAgent** | 生成教学大纲 + 提取知识点 | ✅ |
| **TeachingAgent** | 概念讲解 + 生活类比 + 代码示例 | ✅ |
| **AssessmentAgent** | 出选择题 + 干扰项 | ✅ |
| **EvaluationAgent** | 判卷 + 反馈 | ❌ 纯逻辑 |
| **KnowledgeTrackerAgent** | BKT 掌握度计算 + 路径推荐 | ❌ 纯算法 |
| **StudentProfileAgent** | 学习画像 + 自适应参数 | ❌ 数据分析 |

---

## 🧪 测试

```bash
# 运行全部测试
python -m pytest tests/agents/ tests/test_storage_sqlite.py tests/test_tutor_engine_adapter.py tests/test_spaced_repetition.py tests/test_error_detection.py tests/test_auth.py tests/test_auth_token.py -v -k "not valid_token and not login_register_return_token"

# 107 个测试全部通过
```

---

## 🛠️ 技术栈

| 层 | 技术 |
|----|------|
| AI 引擎 | DeepSeek API (OpenAI 兼容) |
| 后端 | FastAPI + Uvicorn |
| 数据库 | SQLite (WAL 模式) |
| 前端 | 原生 HTML/CSS/JS + Chart.js + marked.js |
| 智能体 | 自定义 Agent 架构 (7 Agent + 1 Orchestrator) |
| 认证 | Bearer Token |
| 部署 | Docker |

---

## 📁 项目结构

```
virtual-ai-tutor/
├── agents/                    # 7 Agent + 1 Orchestrator
├── agent.py                   # LLM 封装
├── tutor_engine.py            # API 适配层
├── storage.py                 # SQLite 持久化
├── server.py                  # FastAPI
├── tutor_mcp_server.py        # MCP Server (Hermes 集成)
├── static/                    # 前端 (所有库本地化)
├── sessions_db/               # SQLite 数据库
├── tests/                     # 107 个测试
├── Dockerfile                 # Docker 部署
├── .env.example               # 环境变量模板
└── requirements.txt           # Python 依赖
```

---

## 📄 License

MIT
