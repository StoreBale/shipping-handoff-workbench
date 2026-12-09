"""只保存已驗證的模型證據選取；訂單事實及檢索結果不快取。"""
from collections import OrderedDict
from copy import deepcopy
import hashlib
import json
from threading import Lock
from time import monotonic


class SelectionCache:
    def __init__(self, ttl_seconds=300, capacity=128, clock=monotonic):
        self.ttl = ttl_seconds
        self.capacity = capacity
        self.clock = clock
        self.entries = OrderedDict()
        self.lock = Lock()

    def get(self, key):
        with self.lock:
            entry = self.entries.get(key)
            if not entry:
                return None
            expires, value = entry
            if self.clock() >= expires:
                del self.entries[key]
                return None
            self.entries.move_to_end(key)
            return deepcopy(value)

    def put(self, key, value):
        with self.lock:
            self.entries[key] = (self.clock() + self.ttl, deepcopy(value))
            self.entries.move_to_end(key)
            while len(self.entries) > self.capacity:
                self.entries.popitem(last=False)

    def clear(self):
        with self.lock:
            self.entries.clear()


def selection_key(question, hits, model, schema, instructions, policy):
    transient = {"score", "cosine_distance", "band", "keyword_overlap", "keyword_coverage"}
    # 保留順序：E1/E2的對應取決於本次hits順序，不能只使用ID集合。
    sources = [{k: v for k, v in hit.items() if k not in transient} for hit in hits]
    body = {"question": question, "sources": sources, "model": model, "schema": schema,
            "instructions": instructions, "policy": policy}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


selection_cache = SelectionCache()
