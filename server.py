"""
Virtual AI Tutor - FastAPI Backend

Serves the frontend and provides API endpoints for the AI tutor.
"""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
from agent import generate_syllabus, generate_lesson

app = FastAPI(title="Virtual AI Tutor")

# CORS - 允许本地开发
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态文件（不挂载在根路径，避免劫持 API 路由）
app.mount("/static", StaticFiles(directory="static"), name="static")


# ==================== 数据模型 ====================

class SyllabusRequest(BaseModel):
    topic: str
    level: str = "beginner"


class LessonRequest(BaseModel):
    topic: str
    level: str = "beginner"
    syllabus: str
    lesson_number: int = 1


# ==================== API 路由 ====================

@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "ok"}


@app.post("/api/syllabus")
async def api_syllabus(req: SyllabusRequest):
    """生成教学大纲"""
    try:
        syllabus = generate_syllabus(req.topic, req.level)
        return {"syllabus": syllabus}
    except Exception as e:
        return {"error": f"生成大纲失败: {str(e)}"}


@app.post("/api/lesson")
async def api_lesson(req: LessonRequest):
    """生成课程内容"""
    try:
        lesson = generate_lesson(req.topic, req.level, req.syllabus, req.lesson_number)
        return {"lesson": lesson}
    except Exception as e:
        return {"error": f"生成课程失败: {str(e)}"}


@app.get("/")
async def root():
    """首页"""
    return FileResponse("static/index.html")


# ==================== 启动 ====================

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
