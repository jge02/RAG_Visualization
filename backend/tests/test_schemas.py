"""块 1：数据模型与配置的单测。"""

import pytest
from pydantic import ValidationError

from app.config import ENV_FILE, Settings as ConfigSettings, save_settings
from app.models.schemas import (
    FileInfo,
    HealthResponse,
    PipelineStageTrace,
    QueryRequest,
    Settings,
)


def test_query_request_defaults():
    req = QueryRequest(question="什么是 RAG？")
    assert req.question == "什么是 RAG？"
    assert req.collection_name is None
    assert req.top_k == 4
    assert req.temperature == 0.3


def test_settings_schema_defaults():
    s = Settings()
    assert s.api_base_url == "https://api.openai.com/v1"
    assert s.api_key == ""
    assert s.llm_model == "gpt-3.5-turbo"
    assert s.embedding_model == "text-embedding-3-small"
    assert s.chunk_size == 1000
    assert s.chunk_overlap == 200
    assert s.top_k == 4
    assert s.temperature == 0.3


def test_pipeline_stage_status_validation():
    trace = PipelineStageTrace(
        stage="parse", status="success", duration_ms=1.2, metrics={"pages": 2}
    )
    assert trace.status == "success"
    assert trace.error is None
    with pytest.raises(ValidationError):
        PipelineStageTrace(stage="parse", status="unknown")


def test_file_info_status_validation():
    info = FileInfo(
        file_id="abc",
        filename="a.pdf",
        file_type=".pdf",
        size_bytes=100,
        status="ready",
        uploaded_at="2026-08-25T00:00:00",
    )
    assert info.status == "ready"
    assert info.collection_name is None
    with pytest.raises(ValidationError):
        FileInfo(
            file_id="abc",
            filename="a.pdf",
            file_type=".pdf",
            size_bytes=100,
            status="bogus",
            uploaded_at="x",
        )


def test_health_response():
    assert HealthResponse(status="ok").status == "ok"


def test_config_settings_defaults():
    cfg = ConfigSettings(_env_file=None)
    assert cfg.api_key == ""
    assert cfg.api_base_url == "https://api.openai.com/v1"
    assert cfg.chunk_size == 1000
    assert cfg.chunk_overlap == 200
    assert cfg.top_k == 4
    assert cfg.temperature == 0.3


def test_save_settings_roundtrip(tmp_path, monkeypatch):
    # 将写入目标重定向到临时目录，避免污染真实 .env
    monkeypatch.setattr("app.config.ENV_FILE", tmp_path / ".env")
    new = ConfigSettings(
        api_key="sk-test-1234",
        chunk_size=500,
        temperature=0.7,
        _env_file=None,
    )
    saved = save_settings(new)

    # 从刚写出的临时 .env 重新读取
    reloaded = ConfigSettings(_env_file=tmp_path / ".env")
    assert reloaded.api_key == "sk-test-1234"
    assert reloaded.chunk_size == 500
    assert reloaded.temperature == 0.7

    assert saved.api_key == "sk-test-1234"
    assert saved.chunk_size == 500
    assert saved.temperature == 0.7
