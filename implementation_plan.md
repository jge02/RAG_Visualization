# 实施计划：RAG 可视化工具

## 概览 Overview

构建一个帮助初学者理解 RAG 全流程的可视化工具：用户上传 PDF 文档，前端可视化展示「解析 → 分块 → 向量化 → 入库」的索引流程；用户提问时可视化展示「问题向量化 → 相似度检索 → 上下文组装 → LLM 生成」的问答流程，并在每个阶段展示实时状态与指标（耗时、字符数、块数、相似度分数等），提供直观的操作反馈。

技术栈：后端 **Python 3.11 + FastAPI**，前端 **React 18 + TypeScript + Vite + Ant Design（中文界面）**。向量存储使用 **ChromaDB（磁盘持久化）**，嵌入模型与生成 LLM 使用 **OpenAI 兼容 API**（可配置 `base_url`，兼容 OpenAI / DeepSeek / Moonshot 等）。

文件解析层采用**插件化设计**（`BaseParser` 抽象基类 + `ParserRegistry` 注册表），当前仅实现 PDF 解析；后续扩展 Word（.docx）、图片（OCR）只需新增 Parser 类并注册，无需改动管线与前端结构。

当前仓库为空（仅 `README.md` 与 `.git`，初始提交），属于从零搭建。环境已确认：Python 3.11.5、Node v18.17.1、Windows。

---

## Types 类型定义

### 后端 Pydantic 模型（`backend/app/models/schemas.py`）

| 模型 | 字段 | 说明 |
|---|---|---|
| `PageText` | `page_number: int`, `text: str` | 单页文本 |
| `ParsedDocument` | `text: str`, `pages: list[PageText]`, `metadata: dict` | Parser 输出，`metadata` 含 `filename`、`page_count` |
| `Chunk` | `chunk_id: str`, `text: str`, `page_number: int`, `chunk_index: int`, `char_count: int` | 分块结果，`chunk_id` 形如 `{file_id}_000123` |
| `PipelineStageTrace` | `stage: str`, `status: str`, `duration_ms: float`, `metrics: dict`, `error: str \| None` | 单个管线阶段追踪；`status` ∈ `pending/running/success/failed`；`stage` ∈ 索引流程 `save/parse/chunk/embed/index`、查询流程 `query_embed/retrieve/context/generate` |
| `FileInfo` | `file_id: str`, `filename: str`, `file_type: str`, `size_bytes: int`, `status: str`, `uploaded_at: str`, `page_count: int`, `char_count: int`, `chunk_count: int`, `collection_name: str \| None`, `error: str \| None` | `status` ∈ `processing/ready/failed`；`collection_name` 为 ChromaDB 集合名 `doc_{file_id}` |
| `UploadResult` | `file: FileInfo`, `stages: list[PipelineStageTrace]` | 上传处理后的完整管线追踪 |
| `RetrievalHit` | `chunk_id: str`, `document_id: str`, `filename: str`, `page_number: int`, `content: str`, `score: float` | 检索命中，`score` 为相似度（1 = 最相似） |
| `QueryRequest` | `question: str`, `collection_name: str \| None`, `top_k: int = 4`, `temperature: float = 0.3` | `collection_name=None` 表示检索全部集合 |
| `GenerationInfo` | `model: str`, `input_tokens: int`, `output_tokens: int`, `latency_ms: float` | LLM 生成统计 |
| `QueryResult` | `question: str`, `answer: str`, `hits: list[RetrievalHit]`, `stages: list[PipelineStageTrace]`, `generation: GenerationInfo` | 问答完整返回 |
| `CollectionInfo` | `name: str`, `count: int`, `metadata: dict` | ChromaDB 集合状态 |
| `Settings` | `api_base_url: str = "https://api.openai.com/v1"`, `api_key: str`, `llm_model: str = "gpt-3.5-turbo"`, `embedding_model: str = "text-embedding-3-small"`, `chunk_size: int = 1000`, `chunk_overlap: int = 200`, `top_k: int = 4`, `temperature: float = 0.3` | GET 时 `api_key` 脱敏（仅返回后 4 位）；持久化到 `.env` |
| `HealthResponse` | `status: str` | 健康检查 |

### 前端 TypeScript 类型（`frontend/src/types/index.ts`）

镜像后端全部 schema（`FileInfo`、`Chunk`、`PipelineStageTrace`、`UploadResult`、`RetrievalHit`、`QueryRequest`、`QueryResult`、`GenerationInfo`、`CollectionInfo`、`Settings`、`HealthResponse`）。前后端通过 `/api` 契约对齐，字段名与后端保持一致。

### 内部数据类（`backend/app/core/chunker.py`、`backend/app/parsers/base.py`）

- `@dataclass PageText`、`@dataclass ParsedDocument`（如上）
- `@dataclass Chunk`（如上）
- `class UnsupportedFileTypeError(Exception)`、`class ParsingError(Exception)`、`class EmbeddingConfigError(Exception)`：明确的分层错误类型，用于前端错误提示。

## Files 文件清单

### 新增后端文件（根目录 `backend/`）

| 路径 | 用途 |
|---|---|
| `backend/requirements.txt` | 后端依赖 |
| `backend/.env.example` | 环境变量模板（含注释），`.env` 由运行时生成 |
| `backend/.gitignore` | 忽略 `.env`、`storage/`、`__pycache__/`、`.pytest_cache/` |
| `backend/app/__init__.py` | 包标记 |
| `backend/app/main.py` | FastAPI 应用工厂：CORS、注册路由、`GET /api/health` |
| `backend/app/config.py` | `Settings`（pydantic-settings）、单例 `settings`、`save_settings()` 写回 `.env` |
| `backend/app/models/__init__.py` | 包标记 |
| `backend/app/models/schemas.py` | 全部 Pydantic schema（见 Types） |
| `backend/app/parsers/__init__.py` | 导出 `get_parser`、`UnsupportedFileTypeError` |
| `backend/app/parsers/base.py` | `BaseParser` 抽象类、`ParserRegistry` 注册表、`ParsedDocument`/`PageText` |
| `backend/app/parsers/pdf_parser.py` | `PDFParser`（基于 pypdf） |
| `backend/app/core/__init__.py` | 包标记 |
| `backend/app/core/chunker.py` | `Chunker` 分块器 |
| `backend/app/core/llm.py` | `LLMClient`：OpenAI 兼容客户端（嵌入 + 生成），含 `MockLLMClient`（测试用） |
| `backend/app/services/__init__.py` | 包标记 |
| `backend/app/services/vector_store.py` | `VectorStore`：ChromaDB 封装 |
| `backend/app/services/pipeline.py` | `IngestPipeline`：上传→解析→分块→嵌入→入库 编排 |
| `backend/app/services/rag.py` | `RAGService`：问答编排（检索 + 生成） |
| `backend/app/api/__init__.py` | 包标记 |
| `backend/app/api/files.py` | 文件路由：上传/列表/详情/删除/查看 chunks |
| `backend/app/api/query.py` | 问答路由 |
| `backend/app/api/collections.py` | 集合状态路由 |
| `backend/app/api/settings.py` | 设置读写 + 连接测试 |
| `backend/tests/__init__.py` | 测试包标记 |
| `backend/tests/conftest.py` | pytest fixtures：临时存储目录、Mock LLM、生成测试 PDF |
| `backend/tests/test_chunker.py` | 分块器单测 |
| `backend/tests/test_pdf_parser.py` | PDF 解析单测 |
| `backend/tests/test_vector_store.py` | ChromaDB 封装单测（临时目录） |
| `backend/tests/test_api.py` | 端到端 API 测试（TestClient + Mock LLM） |

运行时自动创建目录：`backend/storage/uploads/`（原始文件，UUID 重命名）、`backend/storage/chroma/`（ChromaDB 持久化目录）。

### 新增前端文件（根目录 `frontend/`）

| 路径 | 用途 |
|---|---|
| `frontend/package.json` | 前端依赖与脚本 |
| `frontend/vite.config.ts` | Vite 配置：React 插件、dev 代理 `/api` → `http://127.0.0.1:8000` |
| `frontend/tsconfig.json`、`frontend/tsconfig.node.json` | TS 配置 |
| `frontend/index.html` | 入口 HTML |
| `frontend/.gitignore` | 忽略 `node_modules/`、`dist/` |
| `frontend/src/main.tsx` | React 挂载入口 |
| `frontend/src/App.tsx` | 布局：Ant Design Layout + 侧边 Menu（文档管理 / 问答检索 / 设置）+ 路由 |
| `frontend/src/types/index.ts` | TS 类型（镜像后端） |
| `frontend/src/api/client.ts` | fetch 封装：`uploadFile`、`listFiles`、`deleteFile`、`getFileChunks`、`query`、`listCollections`、`getSettings`、`updateSettings`、`testSettings` |
| `frontend/src/context/AppContext.tsx` | 全局状态：文件列表、集合列表、设置、加载状态、刷新方法 |
| `frontend/src/pages/HomePage.tsx` | 文档管理页：上传 + 文件列表 + 上传后管线动画 |
| `frontend/src/pages/QueryPage.tsx` | 问答检索页：文档选择 + 聊天 + 检索可视化 + 查询管线动画 |
| `frontend/src/pages/SettingsPage.tsx` | 设置页 |
| `frontend/src/components/FileUploader.tsx` | 拖拽上传（`accept` 由后端支持列表动态生成，当前为 `.pdf`），错误提示（如「暂不支持 .docx」） |
| `frontend/src/components/FileList.tsx` | 文档表格/卡片：状态徽标、页数/字符数/块数、删除 |
| `frontend/src/components/PipelineFlow.tsx` | 核心可视化：把 `PipelineStageTrace[]` 渲染为纵向步骤流（图标 + 状态色 + 指标 chip + running 动画 + 失败红叉） |
| `frontend/src/components/RetrievalPanel.tsx` | 检索命中卡片：相似度分数条（色阶）、页码、可展开全文、来源文件 |
| `frontend/src/components/ChatPanel.tsx` | 问题输入 + 答案展示 + 生成统计 |
| `frontend/src/components/SettingsForm.tsx` | API 设置表单 + 「测试连接」按钮 |
| `frontend/src/styles/global.css` | 全局样式 |

### 根目录文件

| 路径 | 用途 |
|---|---|
| `.gitignore` | 合并前端/后端忽略规则 |
| `README.md` | **修改**：补充项目架构、启动方式、配置说明 |
| `implementation_plan.md` | 本计划文档 |

无需删除/移动任何现有文件（空项目）。

## Functions 函数清单

### 后端核心函数

| 函数 | 文件路径 | 签名与职责 |
|---|---|---|
| `get_parser` | `app/parsers/__init__.py` | `def get_parser(extension: str) -> BaseParser`；查注册表，未注册抛 `UnsupportedFileTypeError` |
| `save_settings` | `app/config.py` | `def save_settings(new: Settings) -> Settings`；将当前值写回 `.env` |
| `mask_key` | `app/api/settings.py` | `def mask_key(k: str) -> str`；`api_key` 脱敏，空串返回空 |
| `test_connection` | `app/api/settings.py` | `async def test_connection(req: Settings) -> dict`；用一段样例文本调用嵌入接口验证连通性 |
| `build_prompt` | `app/services/rag.py` | `def build_prompt(question: str, hits: list[RetrievalHit]) -> tuple[str, str]`；组装 system + user 提示词，含「资料 i（来源：文件名 第N页）」标注 |
| `merge_hits` | `app/services/rag.py` | `def merge_hits(collections: list[str], top_k: int, ...) -> list[RetrievalHit]`；跨集合检索后按分数合并排序 |

### API 端点（async）

| 方法/路径 | 文件 | 说明 |
|---|---|---|
| `GET /api/health` | `app/main.py` | 健康检查 |
| `POST /api/files/upload` | `app/api/files.py` | multipart 接收 `file`，调用 `IngestPipeline.run()`，返回 `UploadResult`（同步处理，返回全管线追踪） |
| `GET /api/files` | `app/api/files.py` | 文件列表 `list[FileInfo]`（从 storage 索引目录读取） |
| `GET /api/files/{file_id}` | `app/api/files.py` | 单文件详情 |
| `GET /api/files/{file_id}/chunks` | `app/api/files.py` | 分块预览 `list[Chunk]`（用于教学检查） |
| `DELETE /api/files/{file_id}` | `app/api/files.py` | 删除原文件 + 对应 ChromaDB 集合 |
| `GET /api/collections` | `app/api/collections.py` | 集合列表 `list[CollectionInfo]` |
| `POST /api/query` | `app/api/query.py` | 接收 `QueryRequest`，调用 `RAGService.answer()`，返回 `QueryResult` |
| `GET /api/settings` | `app/api/settings.py` | 返回脱敏设置 |
| `PUT /api/settings` | `app/api/settings.py` | 更新并持久化设置 |
| `POST /api/settings/test` | `app/api/settings.py` | 测试连接 |

### 前端函数

| 函数 | 文件 | 职责 |
|---|---|---|
| `apiFetch<T>` | `src/api/client.ts` | fetch 封装：JSON 序列化、统一错误处理（解析后端 `detail` 并抛带中文信息的异常） |
| `uploadFile` 等 9 个 API 方法 | `src/api/client.ts` | 对应后端端点 |
| `AppProvider` / `useApp` | `src/context/AppContext.tsx` | 全局状态与 `refresh()` 方法 |

## Classes 类清单

### 后端

| 类 | 文件 | 关键成员 |
|---|---|---|
| `BaseParser`（ABC） | `app/parsers/base.py` | `@abstractmethod parse(self, file_path: str) -> ParsedDocument`；`@property @abstractmethod supported_extensions -> set[str]`。**扩展点**：新文件类型继承此类即可 |
| `ParserRegistry` | `app/parsers/base.py` | `register(parser: BaseParser)`；`get(extension: str) -> BaseParser`；初始化时自动注册内置 Parser |
| `PDFParser(BaseParser)` | `app/parsers/pdf_parser.py` | `supported_extensions = {".pdf"}`；`parse()` 用 pypdf 逐页提取文本；全部页面无文本时抛 `ParsingError`（提示可能为扫描件，暂不支持 OCR） |
| `Chunker` | `app/core/chunker.py` | `__init__(chunk_size=1000, overlap=200)`；`chunk(document: ParsedDocument) -> list[Chunk]`：按段落累积到 `chunk_size`，滑动窗口加 `overlap`，跟踪页码，记录 `chunk_index` |
| `LLMClient` | `app/core/llm.py` | `__init__(api_base_url, api_key, embedding_model, llm_model)`；`embed_texts(texts: list[str], batch_size=16) -> list[list[float]]`；`generate(system, user, temperature, max_tokens) -> GenerationResult`；基于 `openai.OpenAI(base_url=...)` |
| `MockLLMClient(LLMClient)` | `app/core/llm.py` | 测试用：确定性哈希嵌入 + 固定生成文本，不联网 |
| `VectorStore` | `app/services/vector_store.py` | 封装 `chromadb.PersistentClient(persist_dir)`；`create_collection(name, metadata)`；`add_chunks(collection_name, chunks, embeddings)`；`query(collection_name, query_embedding, top_k) -> list[RetrievalHit]`（`include=["documents","metadatas","distances"]`，距离转相似度）；`delete_collection(name)`；`list_collections() -> list[CollectionInfo]`；`get_collection_names() -> list[str]` |
| `IngestPipeline` | `app/services/pipeline.py` | `run(upload: UploadFile, settings) -> UploadResult`：编排 save→parse→chunk→embed→index 五阶段，逐阶段产出 `PipelineStageTrace`（含各阶段指标与耗时）；任一步骤失败则标记 `failed` 并在 `error` 中给出中文原因，同时清理已写数据 |
| `RAGService` | `app/services/rag.py` | `answer(request: QueryRequest, settings) -> QueryResult`：编排 query_embed→retrieve→context→generate 四阶段；`collection_name=None` 时跨全部集合检索并按分数合并；prompt 强制要求「只依据资料回答，资料不足需明说」，语言为中文 |
| `Settings(BaseSettings)` | `app/config.py` | 字段见 Types；`model_config` 读取 `.env` |

### 前端

| 组件类 | 文件 | 关键成员/特性 |
|---|---|---|
| `App` | `src/App.tsx` | Ant Layout + Sider Menu（文档管理 / 问答检索 / 设置）+ react-router 路由 |
| `FileUploader` | `src/components/FileUploader.tsx` | `Upload.Dragger`，`accept` 来自后端 `supported_extensions`，上传中显示进度，失败展示后端 `error` 中文信息 |
| `FileList` | `src/components/FileList.tsx` | Table：文件名/状态（Badge：处理中/就绪/失败）/页数/字符数/块数/操作（查看块、删除） |
| `PipelineFlow` | `src/components/PipelineFlow.tsx` | 核心组件：`steps: PipelineStageTrace[]` → 纵向步骤条；`running` 动画、`success` 绿勾、`failed` 红叉 + 错误气泡；每个步骤显示 `metrics` 键值 chip（如 页数、块数、向量维度、耗时 ms） |
| `RetrievalPanel` | `src/components/RetrievalPanel.tsx` | 命中卡片列表：顶部相似度条形图（`score` 0~1 色阶绿→红）+ 分数；点击展开全文与页码 |
| `ChatPanel` | `src/components/ChatPanel.tsx` | 问题输入（回车发送）、答案 Markdown 渲染（`react-markdown`）、模型/耗时/token 统计条 |
| `SettingsForm` | `src/components/SettingsForm.tsx` | 表单校验 + 「测试连接」调用 `/api/settings/test` 显示成功/失败 |

## Dependencies 依赖

### 后端 `backend/requirements.txt`

| 包 | 版本 | 用途 |
|---|---|---|
| `fastapi` | >=0.115 | Web 框架 |
| `uvicorn[standard]` | >=0.30 | ASGI 服务器 |
| `python-multipart` | >=0.0.9 | multipart 文件上传 |
| `pydantic` / `pydantic-settings` | >=2 | 配置与校验 |
| `openai` | >=1.40 | OpenAI 兼容客户端（嵌入 + Chat Completions） |
| `chromadb` | >=0.5 | 持久化向量库（使用内置的 PersistentClient） |
| `pypdf` | >=4 | PDF 文本提取 |
| `python-dotenv` | >=1.0 | `.env` 加载 |
| `pytest` | >=8（dev） | 测试 |
| `httpx` | >=0.27（dev） | TestClient 依赖 |
| `reportlab` | >=4（dev） | 生成测试 PDF |

> 说明：嵌入向量由 API 返回后直接传给 ChromaDB（`chromadb` 不加载本地默认 embedding 函数，避免依赖 `onnxruntime` 体积问题）。

### 前端 `frontend/package.json`

| 包 | 版本 | 用途 |
|---|---|---|
| `react` / `react-dom` | ^18.3 | UI 框架 |
| `react-router-dom` | ^6 | 路由 |
| `antd` | ^5 | 中文友好的组件库（Upload/Table/Steps/Result 等） |
| `@ant-design/icons` | ^5 | 图标 |
| `react-markdown` | ^9 | 答案 Markdown 渲染 |
| `vite` | ^5 | 构建工具（Node 18 兼容） |
| `@vitejs/plugin-react` | ^4 | React 插件 |
| `typescript` | ^5 | 类型 |
| `vitest`、`@testing-library/react`、`jsdom` | dev | 组件测试 |

## Testing 测试策略

### 后端（pytest，`backend/tests/`）

| 测试文件 | 覆盖点 |
|---|---|
| `test_chunker.py` | 块大小不超过 `chunk_size + overlap`；overlap 边界正确；跨页时 `page_number` 正确；空文档返回空列表 |
| `test_pdf_parser.py` | 用 `reportlab` 生成 2 页带中文与英文的测试 PDF → 解析后页数与字符数正确；空文本 PDF 抛 `ParsingError`；`.docx` 传给 `get_parser` 抛 `UnsupportedFileTypeError` |
| `test_vector_store.py` | 临时目录建集合→add→query→delete；距离转相似度方向正确；删除不存在的集合不抛错 |
| `test_api.py` | `TestClient` + `MockLLMClient`（依赖注入）：上传 PDF 返回 200 且 stages 为 5 个且全 success；文件列表/删除；查询返回 200 且 hits 排序正确；无 Key 时查询返回 400 与中文错误 |

Mock 策略：`LLMClient` 的嵌入/生成通过依赖注入替换为 `MockLLMClient`（确定性哈希向量保证相似度可断言），不发起真实网络请求。

### 前端（vitest + Testing Library，`frontend/src/__tests__/`）

| 文件 | 覆盖点 |
|---|---|
| `FileUploader.test.tsx` | 渲染上传按钮；上传失败时展示后端错误信息 |
| `PipelineFlow.test.tsx` | 给定 `success/failed/running` 状态数组，渲染对应图标与指标 chip；`failed` 显示错误文案 |
| `RetrievalPanel.test.tsx` | 分数条与分数值渲染正确 |

### 端到端验证（手动）

1. `uvicorn app.main:app --reload`（backend 目录，venv）启动后端；`npm run dev` 启动前端。
2. 上传真实 PDF → 观察 5 阶段管线动画与指标。
3. 提问 → 观察 4 阶段查询管线、相似度分数条与答案。
4. 上传 `.docx` → 应提示「暂不支持」，验证扩展点。
5. 未配置 API Key 时上传/查询 → 设置页「测试连接」给出明确错误。

## 实施顺序 Implementation Order

1. **脚手架**：创建 `backend/`（venv、`requirements.txt`、FastAPI 骨架 + `/api/health`）与 `frontend/`（Vite + React + TS + antd 模板、代理配置、路由骨架）；更新 `.gitignore`、`.env.example`。验证两个服务可启动、前端可调通 `/api/health`。
2. **后端基础层**：`config.py`（Settings + 读写 `.env`）、`models/schemas.py` 全部 Pydantic 模型。
3. **解析层（扩展点）**：`parsers/base.py`（`BaseParser` + `ParserRegistry` + 异常）、`pdf_parser.py`；`core/chunker.py`。同步写 `test_chunker.py`、`test_pdf_parser.py`。
4. **服务层**：`core/llm.py`（含 `MockLLMClient`）、`services/vector_store.py`（ChromaDB 封装）；`test_vector_store.py`。
5. **编排层**：`services/pipeline.py`（IngestPipeline 五阶段追踪）、`services/rag.py`（RAGService 四阶段 + prompt 组装）。
6. **API 层**：`api/files.py`、`api/query.py`、`api/collections.py`、`api/settings.py`，注册到 `main.py`（含 CORS）；`test_api.py` 全绿。
7. **前端基础**：`types/index.ts`、`api/client.ts`、`context/AppContext.tsx`。
8. **前端页面一**：`HomePage`（`FileUploader` + `FileList` + `PipelineFlow` 上传管线）、`SettingsPage`（`SettingsForm` + 测试连接）。
9. **前端页面二**：`QueryPage`（`ChatPanel` + `RetrievalPanel` + 查询管线）、`README.md` 更新。
10. **联调与打磨**：端到端验证（上传真实 PDF → 提问），组件测试补齐，错误路径（未配置 Key、扫描件 PDF、`.docx`）验证，中文文案统一。

## 边界情况与决策记录

- **扫描件 PDF（无文本层）**：`PDFParser` 提取为空时抛 `ParsingError`，`FileInfo.status=failed`，前端显示「可能为扫描件，暂不支持 OCR」。
- **未配置/无效 API Key**：上传与查询返回 400 + 中文提示；设置页提供「测试连接」先行验证。
- **重复上传同名文件**：以 UUID 作为内部文件名与 `file_id`，不覆盖；前端列表显示原始文件名。
- **大型 PDF**：同步处理，上传接口会等待；计划注明后续可升级为后台任务 + 轮询（`UploadResult` 已预留 `stages` 结构，可平滑演进）。
- **跨集合检索**：`collection_name=None` 时遍历全部集合检索后按分数合并、截断 `top_k`。
- **扩展文件类型（Word/图片）**：新增 `WordParser`/`ImageParser` 子类并在 `ParserRegistry` 注册；`FileInfo.file_type`、前端 `accept`、上传大小限制按需配置。管线、schema、前端组件零改动。
