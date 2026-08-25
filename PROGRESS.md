# 实施进度追踪

> 对照 `implementation_plan.md` 分块推进。最后更新：2026-08-25
> 分块方式：后端共 6 块（自底向上），每块独立可验证。

## 状态总览

| 块 | 内容 | 状态 | 验证 |
|---|---|---|---|
| 预置 | 根 `.gitignore` / `backend/requirements.txt` / `backend/.venv` | ✅ 完成 | 依赖全装好 |
| 块 1 | 配置 + 数据模型 | ✅ 完成 | `pytest` 7 passed |
| 块 2 | FastAPI 骨架 + `/api/health` | ✅ 完成 | uvicorn 冒烟 HTTP 200 |
| 块 3 | 解析层 + 分块器 + 单测 | ⬜ 未开始 | — |
| 块 4 | LLM 客户端 + 向量库 + 单测 | ⬜ 未开始 | — |
| 块 5 | 编排层（管线 + RAG） | ⬜ 未开始 | — |
| 块 6 | API 层 + 端到端测试 | ⬜ 未开始 | — |

## 已创建文件

### 块 1（配置 + 数据模型）
- `backend/app/__init__.py`
- `backend/app/models/__init__.py`
- `backend/app/models/schemas.py`
- `backend/app/config.py`
- `backend/.env.example`
- `backend/.gitignore`
- `backend/tests/__init__.py`
- `backend/tests/test_schemas.py`

### 块 2（FastAPI 骨架）
- `backend/app/main.py`

## 待办（按顺序）

1. **块 3**：`parsers/base.py`、`parsers/pdf_parser.py`、`parsers/__init__.py`、`core/chunker.py` + `tests/conftest.py`、`tests/test_chunker.py`、`tests/test_pdf_parser.py`
2. **块 4**：`core/llm.py`、`services/vector_store.py` + `tests/test_vector_store.py`
3. **块 5**：`services/pipeline.py`、`services/rag.py`
4. **块 6**：`api/files.py`、`api/query.py`、`api/collections.py`、`api/settings.py` + `main.py` 注册路由 + `tests/test_api.py`

## 常用命令

- 跑测试：`cd backend; .venv\Scripts\python.exe -m pytest -v`
- 启动后端：`cd backend; .venv\Scripts\python.exe -m uvicorn app.main:app --reload`
