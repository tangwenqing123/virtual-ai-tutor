# 🎓 Virtual AI Tutor

基于 **LangGraph + DeepSeek** 的个性化 AI 教学助手。输入想学的主题和水平，AI 自动生成结构化教学大纲并逐课教学。

## ✨ 功能

- 🎯 **个性化学习** — 支持 beginner/intermediate/advanced 三级水平
- 📚 **自动生成大纲** — 5-8 章结构化教学大纲
- 📖 **交互式教学** — 按章节逐课教学，代码示例 + 生活类比
- 🌐 **Web 界面** — 浏览器打开即用，深色主题

## 🚀 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置 API Key
cp .env.example .env
# 编辑 .env，填入你的 DeepSeek / OpenAI API Key

# 3. 启动
python server.py

# 4. 浏览器打开
# http://localhost:8000
```

## 🏗️ 架构

```
agent.py      ← LangGraph 核心引擎（生成大纲 + 课程内容）
server.py     ← FastAPI 后端，提供 API + 前端静态文件
static/
├── index.html   ← 前端页面
├── style.css    ← 暗色主题样式
└── script.js    ← 前端交互逻辑
```

## 🧪 技术栈

| 层 | 技术 |
|---|------|
| AI 引擎 | LangGraph + ChatOpenAI (DeepSeek) |
| 后端 | FastAPI + uvicorn |
| 前端 | 原生 HTML/CSS/JS + marked.js + highlight.js |
| 依赖管理 | pip + requirements.txt |

## 💡 使用方式

```bash
# Web 界面（推荐）
python server.py
# → http://localhost:8000

# 或命令行
python agent.py --topic "线性回归" --level intermediate
```
