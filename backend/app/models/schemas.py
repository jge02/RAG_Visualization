"""后端 Pydantic 数据模型。

这是前后端 `/api` 契约的单一来源，字段名与前端
`frontend/src/types/index.ts` 保持一致，请勿随意改名。

说明：`Settings` 是 API 层的「请求/响应 DTO」（普通 BaseModel）；
运行时从 `.env` 读取配置的类是 `app/config.py` 中的
`Settings(BaseSettings)`，两者字段一致，用途不同。
"""

from typing import Literal

from pydantic import BaseModel, Field


# ---------- 解析 ----------


class PageText(BaseModel):
    """单页文本。"""

    page_number: int
    text: str


class ParsedDocument(BaseModel):
    """解析器输出。`metadata` 含 `filename`、`page_count`。"""

    text: str
    pages: list[PageText]
    metadata: dict = Field(default_factory=dict)


# ---------- 分块 ----------


class Chunk(BaseModel):
    """分块结果。`chunk_id` 形如 `{file_id}_000123`。"""

    chunk_id: str
    text: str
    page_number: int
    chunk_index: int
    char_count: int


# ---------- 管线追踪 ----------

StageStatus = Literal["pending", "running", "success", "failed"]


class PipelineStageTrace(BaseModel):
    """单个管线阶段追踪。

    `stage` ∈ 索引流程 `save/parse/chunk/embed/index`、
    查询流程 `query_embed/retrieve/context/generate`。
    """

    stage: str
    status: StageStatus = "pending"
    duration_ms: float = 0.0
    metrics: dict = Field(default_factory=dict)
    error: str | None = None


# ---------- 文件 ----------

FileStatus = Literal["processing", "ready", "failed"]


class FileInfo(BaseModel):
    """文件信息。`status` ∈ `processing/ready/failed`；
    `collection_name` 为 ChromaDB 集合名 `doc_{file_id}`。"""

    file_id: str
    filename: str
    file_type: str
    size_bytes: int
    status: FileStatus
    uploaded_at: str
    page_count: int = 0
    char_count: int = 0
    chunk_count: int = 0
    collection_name: str | None = None
    error: str | None = None


class UploadResult(BaseModel):
    """上传处理后的完整管线追踪。"""

    file: FileInfo
    stages: list[PipelineStageTrace]


# ---------- 检索与问答 ----------


class RetrievalHit(BaseModel):
    """检索命中。`score` 为相似度（1 = 最相似）。"""

    chunk_id: str
    document_id: str
    filename: str
    page_number: int
    content: str
    score: float


class QueryRequest(BaseModel):
    """问答请求。`collection_name=None` 表示检索全部集合。"""

    question: str
    collection_name: str | None = None
    top_k: int = 4
    temperature: float = 0.3


class GenerationInfo(BaseModel):
    """LLM 生成统计。"""

    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: float


class QueryResult(BaseModel):
    """问答完整返回。"""

    question: str
    answer: str
    hits: list[RetrievalHit]
    stages: list[PipelineStageTrace]
    generation: GenerationInfo


# ---------- 集合 ----------


class CollectionInfo(BaseModel):
    """ChromaDB 集合状态。"""

    name: str
    count: int
    metadata: dict = Field(default_factory=dict)


# ---------- 设置 ----------


class Settings(BaseModel):
    """设置（API 契约）。

    `GET /api/settings` 返回时 `api_key` 会脱敏（仅保留后 4 位）。
    """

    api_base_url: str = "https://api.openai.com/v1"
    api_key: str = ""
    llm_model: str = "gpt-3.5-turbo"
    embedding_model: str = "text-embedding-3-small"
    chunk_size: int = 1000
    chunk_overlap: int = 200
    top_k: int = 4
    temperature: float = 0.3


# ---------- 健康检查 ----------


class HealthResponse(BaseModel):
    status: str
