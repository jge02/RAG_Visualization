"""FastAPI 应用入口。

使用应用工厂 `create_app()` 构建应用，并暴露模块级 `app` 供
`uvicorn app.main:app --reload` 直接启动。

块 2 阶段仅注册 `GET /api/health` 与 CORS；业务路由（files/query/
collections/settings）在后续块中通过 `create_app` 依次注册。
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.models.schemas import HealthResponse


def create_app() -> FastAPI:
    app = FastAPI(
        title="RAG 可视化工具",
        description="帮助初学者理解 RAG 全流程的可视化工具后端 API。",
        version="0.1.0",
    )

    # 开发期跨域：前端 Vite dev server 与后端分离部署时使用。
    # allow_credentials 需为 False 才能配合 allow_origins=["*"]。
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health", response_model=HealthResponse, tags=["health"])
    async def health() -> HealthResponse:
        """健康检查：仅确认服务存活与 HTTP 可达。"""
        return HealthResponse(status="ok")

    return app


app = create_app()
