"""同義問法參與真實索引輸入與本機查詢，不改舊文件文字。"""
from unittest.mock import patch
import pytest
from app.rag import index_documents, local_search


def chunk(**extra):
    return dict({"id":"operator-alias-step", "document_id":"operator_alias", "title":"一般工具", "section":"用法",
                 "text":"1. 依規範辦理。", "shop":"*", "logistics":"*", "mode":"*", "order_status":"*", "step_order":0}, **extra)


def test_index_includes_aliases_and_preserves_original_text_when_absent():
    plain = chunk(id="plain")
    empty = chunk(id="empty", aliases=[])
    named = chunk(id="named", aliases=["如何載入假資料開始展示", "範例從哪裡加入"])
    with patch("app.rag.documents", return_value=[plain, empty, named]), \
         patch("app.rag.embedding_revision", return_value="test-model-revision"), \
         patch("app.rag.collection", return_value="test_collection"), \
         patch("app.rag.embed", return_value=[[.1,.2],[.1,.2],[.1,.2]]) as embedding, \
         patch("app.rag.qdrant", side_effect=[{"result":{"collections":[]}}, {}, {}, {}, {}]) as vector:
        assert index_documents() == 3
    original = "一般工具\n用法\n1. 依規範辦理。"
    assert embedding.call_args.args[0] == [original, original, original + "\n如何載入假資料開始展示\n範例從哪裡加入"]
    upsert = next(call for call in vector.call_args_list if call.args[0] == "PUT" and "/points?" in call.args[1])
    assert upsert.args[2]["points"][2]["payload"]["aliases"] == named["aliases"]


def test_local_search_can_find_an_alias_only_question_without_editing_original():
    source = chunk()
    assert local_search("載入假資料", [source]) == []
    named = chunk(aliases=["如何載入假資料開始展示"])
    hits = local_search("載入假資料", [named])
    assert len(hits) == 1 and hits[0]["id"] == named["id"]
    assert hits[0]["text"] == source["text"]
    assert "score" not in hits[0]  # 本機關鍵字命中不能偽裝成向量分數。


def test_large_index_is_batched_and_no_points_are_published_if_a_batch_fails():
    chunks = [chunk(id=f"chunk-{i}") for i in range(17)]
    with patch("app.rag.documents", return_value=chunks), patch("app.rag.embedding_revision", return_value="revision"), \
         patch("app.rag.embed", side_effect=[[[.1, .2]] * 16, RuntimeError("batch timeout")]) as embedding, \
         patch("app.rag.qdrant") as vector:
        with pytest.raises(RuntimeError, match="batch timeout"):
            index_documents()
        assert [len(call.args[0]) for call in embedding.call_args_list] == [16, 1]
        assert not vector.called


def test_generic_question_words_in_aliases_do_not_become_off_topic_evidence():
    named = chunk(text="1. 缺少政策依據時停止建議。", aliases=["這是什麼", "可以查哪些內容"])
    assert local_search("火星量子退款政策是什麼？", [named]) == []


@pytest.mark.parametrize("aliases", ["載入範例", None, [""], ["同義問法", 3]])
def test_invalid_aliases_stop_before_embedding_or_vector_calls(aliases):
    bad = chunk(aliases=aliases)
    with patch("app.rag.documents", return_value=[bad]), patch("app.rag.embedding_revision") as revision, \
         patch("app.rag.embed") as embedding, patch("app.rag.qdrant") as vector:
        with pytest.raises(ValueError, match="aliases"):
            index_documents()
        assert not revision.called and not embedding.called and not vector.called
    with pytest.raises(ValueError, match="aliases"):
        local_search("載入範例", [bad])
