import json
from unittest.mock import patch
import pytest
from app.common import TZ
from datetime import datetime
from app.sop_documents import applicable
from tests.shipping_samples import sop_chunks
from app.api import collection, embed, embedding_revision
from app.rag import local_search, summarize
from app.rag_rules import EvidenceError, verify_selection


def test_local_embedding_api_and_collection_isolation():
    openai_collection = collection()
    with patch.dict("os.environ", {"RAG_PROVIDER": "ollama", "EMBEDDING_MODEL": "bge-m3"}), patch("app.api.request", return_value={"model": "bge-m3", "embeddings": [[0.1, 0.2]]}) as call:
        assert embed(["交班問題"]) == [[0.1, 0.2]]
        assert call.call_args.args[1].endswith("/api/embed")
        assert call.call_args.kwargs["json"]["truncate"] is False
        assert call.call_args.kwargs["json"]["keep_alive"] == -1
        assert collection() != openai_collection


def test_local_model_selection_api():
    chunk = sop_chunks()[0]
    selection = {"outcome": "supported", "evidence": [{"chunk_id": "E1"}]}
    data = {"done": True, "message": {"content": json.dumps(selection)}}
    with patch.dict("os.environ", {"RAG_PROVIDER": "ollama", "ANSWER_MODEL": "qwen3:1.7b"}), patch("app.api.request", return_value=data) as call:
        outcome, selected = summarize("交班怎麼做", [chunk])
    assert outcome == "supported" and selected == [chunk]
    assert call.call_args.args[1].endswith("/api/chat")
    assert call.call_args.kwargs["json"]["format"]["additionalProperties"] is False


def test_local_model_truncation_and_invalid_json():
    with patch.dict("os.environ", {"RAG_PROVIDER": "ollama"}):
        with patch("app.api.request", return_value={"done": True, "done_reason": "length"}):
            with pytest.raises(RuntimeError, match="未完成"):
                summarize("交班", sop_chunks()[:1])
        with patch("app.api.request", return_value={"done": True, "message": {"content": "沒有引用直接回答"}}):
            with pytest.raises(EvidenceError):
                summarize("交班", sop_chunks()[:1])


def test_source_status_needed_before_applicability():
    chunk = dict(sop_chunks()[2], order_status="已備貨", mode="pickup")
    ctx = {"shop": "蝦皮一店", "logistics": "新竹物流", "mode": "pickup", "source_status": "*"}
    with pytest.raises(ValueError, match="來源狀態"):
        applicable([chunk], ctx, datetime(2026, 12, 8, tzinfo=TZ))


def test_no_single_common_term_as_local_evidence():
    assert local_search("物流", sop_chunks()) == []


def test_duplicate_id_is_not_two_conflict_evidence():
    chunk = sop_chunks()[0]
    citation = {"chunk_id": chunk["id"]}
    with pytest.raises(EvidenceError):
        verify_selection({"outcome": "conflict", "evidence": [citation, citation]}, [chunk, sop_chunks()[1]])


def test_local_embedding_revision_is_real_model_digest():
    with patch.dict("os.environ", {"RAG_PROVIDER": "ollama", "EMBEDDING_MODEL": "bge-m3"}), patch("app.api.request", return_value={"models": [{"name": "bge-m3:latest", "digest": "sha256:model-version"}]}):
        assert embedding_revision() == "sha256:model-version"


def test_missing_local_model_is_not_claimed_available():
    with patch.dict("os.environ", {"RAG_PROVIDER": "ollama", "EMBEDDING_MODEL": "bge-m3"}), patch("app.api.request", return_value={"models": []}):
        with pytest.raises(RuntimeError, match="尚未下載"):
            embedding_revision()

@pytest.mark.parametrize('fake', ['E99','not-in-this-request'])
def test_short_alias_cannot_reference_unretrieved_chunk(fake):
    from app.rag_rules import EvidenceError
    chunk = sop_chunks()[0]
    response = json.dumps({'outcome':'supported','evidence':[{'chunk_id':fake}]})
    with patch('app.rag.model_response', return_value=response), pytest.raises(EvidenceError):
        summarize('交班', [chunk])
