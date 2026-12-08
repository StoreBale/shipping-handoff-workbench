"""外部 API 集中於此：HTTP、Embedding、模型、Qdrant、n8n。

此檔負責連線與回應格式；出貨、拒答、交班規則放在各自的模組。
"""
import hashlib
import math
from urllib.parse import urlparse
import requests
from app.config import config

def request(method, url, **kwargs):
    """共用 HTTP 連線、逾時及錯誤訊息，呼叫端可指定實際等待秒數。"""
    timeout = kwargs.pop("timeout", 20)
    try:
        response = requests.request(method, url, timeout=timeout, **kwargs)
        response.raise_for_status()
        return response.json()
    except requests.Timeout as exc:
        raise RuntimeError(f"服務逾時（{timeout} 秒），本次未取得結果；可重新產生") from exc
    except (requests.RequestException, ValueError) as exc:
        code = getattr(getattr(exc, "response", None), "status_code", None)
        raise RuntimeError(f"服務無法使用（HTTP {code or '未連線／非 JSON 回應'}），請檢查後端設定") from exc


def embedding_model():
    return config("EMBEDDING_MODEL", "bge-m3" if config("RAG_PROVIDER", "openai") == "ollama" else "text-embedding-3-small")


def embedding_revision():
    model = embedding_model()
    if config("RAG_PROVIDER", "openai") != "ollama":
        return model
    data = request("GET", config("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/") + "/api/tags", timeout=5)
    try:
        matches = [m for m in data["models"] if m["name"] in [model, model+":latest"]]
        if not matches or not isinstance(matches[0].get("digest"), str) or not matches[0]["digest"]:
            raise ValueError("模型尚未下載或缺少 digest")
        return matches[0]["digest"]
    except (KeyError, TypeError, ValueError) as exc:
        raise RuntimeError("本機 Embedding 模型尚未下載或模型版本無法驗證") from exc


def embed(texts):
    """用設定的 Embedding API 將文件或問題轉換成向量。"""
    model = embedding_model()
    provider = config("RAG_PROVIDER", "openai")
    if provider == "ollama":
        data = request("POST", config("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/") + "/api/embed",
                       json={"model": model, "input": texts, "truncate": False, "options": {"num_thread": 4}}, timeout=90)
    elif provider == "openai":
        token = config("OPENAI_API_KEY")
        if not token:
            raise RuntimeError("Embedding API 未設定")
        data = request("POST", "https://api.openai.com/v1/embeddings", headers={"Authorization": f"Bearer {token}"},
                       json={"model": model, "input": texts})
    else:
        raise RuntimeError("RAG_PROVIDER 只接受 openai 或 ollama")
    try:
        if provider == "ollama":
            vectors = data["embeddings"]
        else:
            items = sorted(data["data"], key=lambda x: x["index"])
            vectors = [d["embedding"] for d in items]
            if [d["index"] for d in items] != list(range(len(texts))):
                raise ValueError("Embedding 序號不符")
        if data["model"] != model or not isinstance(vectors, list) or len(vectors) != len(texts) or not vectors:
            raise ValueError("Embedding 模型或筆數不符")
        size = len(vectors[0])
        if not size or any(not isinstance(v, list) or len(v) != size or any(not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n) for n in v) or not any(v) for v in vectors):
            raise ValueError("Embedding 向量格式無效")
    except (KeyError, TypeError, ValueError) as exc:
        raise RuntimeError("Embedding 回應模型、筆數或向量格式不符，停止檢索") from exc
    return vectors


def collection():
    # 模型改變即使用不同 collection；文件和問題一定使用相同設定。
    signature = config("RAG_PROVIDER", "openai") + ":" + embedding_model()
    return "shipping_" + hashlib.sha256(signature.encode()).hexdigest()[:12]


def qdrant(method, path, body=None):
    """使用後端網址與 API key 呼叫 Qdrant。"""
    url = config("QDRANT_URL").rstrip("/")
    if not url:
        raise RuntimeError("Qdrant 未設定")
    return request(method, url + path, headers={"api-key": config("QDRANT_API_KEY")}, **({"json": body} if body is not None else {}))


def model_response(inputs, schema, instructions):
    """取得模型原始文字；證據 ID 的驗證由 RAG 模組負責。"""
    if config("RAG_PROVIDER", "openai") == "ollama":
        data = request("POST", config("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/") + "/api/chat", timeout=90, json={
            "model": config("ANSWER_MODEL", "qwen3:1.7b"), "stream": False, "think": False, "format": schema,
            "messages": [{"role": "system", "content": instructions}, {"role": "user", "content": inputs}],
            "options": {"temperature": 0, "num_predict": 1536, "num_ctx": 4096, "num_thread": 4}})
        if not data.get("done") or data.get("done_reason") == "length":
            raise RuntimeError("本機模型回應未完成，未產生可驗證的答案")
        answer = data.get("message", {}).get("content", "")
    else:
        data = request("POST", "https://api.openai.com/v1/responses", headers={"Authorization": f"Bearer {config('OPENAI_API_KEY')}"}, json={
            "model": config("ANSWER_MODEL", "gpt-4.1-mini"), "store": False, "instructions": instructions,
            "text": {"format": {"type": "json_schema", "name": "sop_evidence", "strict": True, "schema": schema}}, "input": inputs})
        if data.get("status") != "completed":
            raise RuntimeError("模型回應未完成，未產生可驗證的答案")
        answer = "\n".join(c["text"] for o in data.get("output", []) for c in o.get("content", []) if c.get("type") == "output_text")
    return answer


def handoff_webhook(payload):
    """送出已判定的交班 JSON；回傳清單核對由 handoff 模組負責。"""
    url, token = config("N8N_WEBHOOK_URL"), config("N8N_HEADER_TOKEN")
    if not url or not token:
        raise RuntimeError("n8n 未設定 Webhook URL 或 Header Auth；可使用本機交班預覽")
    if urlparse(url).scheme != "https" and urlparse(url).hostname not in ["localhost", "127.0.0.1"]:
        raise RuntimeError("遠端 Webhook 必須使用 HTTPS")
    return request("POST", url, headers={"X-Workbench-Key": token}, json=payload)
