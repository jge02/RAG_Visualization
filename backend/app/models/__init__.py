"""Pydantic 数据模型包：前后端 `/api` 契约的单一来源。

字段名与前端 `frontend/src/types/index.ts` 保持一致。
"""

from app.models.schemas import (
    Chunk,
    CollectionInfo,
    FileInfo,
    GenerationInfo,
    HealthResponse,
    PageText,
    ParsedDocument,
    PipelineStageTrace,
    QueryRequest,
    QueryResult,
    RetrievalHit,
    Settings,
    UploadResult,
)

__all__ = [
    "PageText",
    "ParsedDocument",
    "Chunk",
    "PipelineStageTrace",
    "FileInfo",
    "UploadResult",
    "RetrievalHit",
    "QueryRequest",
    "GenerationInfo",
    "QueryResult",
    "CollectionInfo",
    "Settings",
    "HealthResponse",
]
